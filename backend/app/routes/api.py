from pathlib import Path
import re

from flask import Blueprint, current_app, jsonify, request, redirect, send_file
from flask_jwt_extended import jwt_required

from app.auth import current_user, roles_required
from app.extensions import db
from app.models import (
    AnalysisResult, Document, LearningHistory, LearningProfile, SavedContent, StudentAnswer,
    StudyQuestion, Subject, TeacherExplanation, TeacherProfile, TeacherRecommendation, Topic, User, VideoUpload,
)
from app.services.extractor import extract_upload
from app.services.recommendations import build_recommendations
from app.services.storage import ALLOWED_DOCUMENTS, ALLOWED_MEDIA, ALLOWED_VIDEOS, VideoStorage, delete_document_upload, save_upload
from app.services.text_engine import ai_detection, analyze, keywords, similarity
from app.services.llm_provider import ParaphraseProviderError, enrich_analysis, paraphrase_with_ollama


api_bp = Blueprint("api", __name__)


def success(data, status=200):
    return jsonify({"success": True, "data": data}), status


def input_data():
    return request.get_json(silent=True) or request.form.to_dict() or {}


def as_bool(value):
    return str(value).strip().lower() in {"1", "true", "yes", "on"}


def normalize_answer(value):
    return " ".join(str(value or "").casefold().split())


def detect_language(text):
    """Use Arabic script as the reliable signal; otherwise retain the input language as English."""
    arabic_letters = len(re.findall(r"[\u0600-\u06ff\u0750-\u077f\u08a0-\u08ff]", text or ""))
    latin_letters = len(re.findall(r"[A-Za-z]", text or ""))
    return "ar" if arabic_letters > latin_letters else "en"


def grade_answer(question, submitted):
    """Deterministic grading; short answers must address the key concept."""
    answer, expected = normalize_answer(submitted), normalize_answer(question.correct_answer)
    if not answer:
        return False, "No answer was submitted. Review the key concept and try again."
    if question.question_type in {"multiple_choice", "true_false"}:
        correct = answer == expected
        return correct, question.explanation if correct else f"The correct answer is: {question.correct_answer}. {question.explanation}"
    expected_terms = set(re.findall(r"[a-z0-9]+|[\u0621-\u064A]+", expected))
    answer_terms = set(re.findall(r"[a-z0-9]+|[\u0621-\u064A]+", answer))
    correct = bool(expected_terms) and (expected in answer or len(expected_terms & answer_terms) / len(expected_terms) >= 0.6)
    if correct:
        return True, question.explanation or "Correct — you identified the central concept."
    missing = ", ".join(sorted(expected_terms - answer_terms)[:3]) or question.correct_answer
    return False, f"Not quite. Your response did not clearly address: {missing}. {question.explanation}"


def own_document(document_id):
    document = Document.query.get_or_404(document_id)
    user = current_user()
    if document.user_id != user.id and user.role != "admin":
        raise ValueError("You cannot access this document.")
    return document


def infer_topic(text):
    lower = (text or "").lower()
    topics = Topic.query.all()
    match = next((topic for topic in topics if topic.name.lower() in lower), None)
    if match:
        return match.subject_id, match.id
    term_set = {item["term"] for item in keywords(text, 10)}
    for topic in topics:
        if set(topic.name.lower().split()) & term_set:
            return topic.subject_id, topic.id
    return None, None


def persist_document(text, filename, file_type="text", storage_url=None, subject_id=None, topic_id=None):
    user = current_user()
    if not text:
        raise ValueError("No readable text was found in the document.")
    inferred_subject, inferred_topic = infer_topic(text)
    document = Document(
        user_id=user.id, filename=filename, storage_url=storage_url, file_type=file_type,
        extracted_text=text, subject_id=subject_id or inferred_subject, topic_id=topic_id or inferred_topic,
    )
    db.session.add(document)
    db.session.flush()
    return document


def document_from_request():
    payload = input_data()
    if request.files.get("file"):
        upload = request.files["file"]
        text, filename = extract_upload(upload)
        upload.stream.seek(0)
        url, _, file_type = save_upload(upload, current_app.config["UPLOAD_FOLDER"], "documents", ALLOWED_DOCUMENTS)
        return persist_document(text, filename, file_type, url, payload.get("subject_id"), payload.get("topic_id"))
    document_id = payload.get("document_id")
    if document_id:
        return own_document(int(document_id))
    text = (payload.get("text") or "").strip()
    return persist_document(text, payload.get("name") or "Untitled study note", "text", None, payload.get("subject_id"), payload.get("topic_id"))


def valid_study_questions(items):
    """Accept only complete provider items; keep the local set on malformed AI output."""
    valid = []
    for item in items or []:
        question_type = item.get("question_type", "short_answer")
        question = str(item.get("question") or "").strip()
        answer = str(item.get("correct_answer") or "").strip()
        options = item.get("options", [])
        if question_type not in {"short_answer", "multiple_choice", "true_false"} or not question or not answer:
            continue
        if question_type == "multiple_choice" and (not isinstance(options, list) or len(options) != 4 or answer not in options):
            continue
        if question_type == "true_false" and (not isinstance(options, list) or len(options) != 2 or answer not in options):
            continue
        valid.append({"question": question, "question_type": question_type, "options": options if isinstance(options, list) else [], "correct_answer": answer, "explanation": str(item.get("explanation") or "").strip()})
    return valid


def make_analysis(document, level, persist_analysis=True):
    report = analyze(document.extracted_text, level)
    report = enrich_analysis(document.extracted_text, level, report)
    detection = ai_detection(document.extracted_text)
    if persist_analysis:
        db.session.add(AnalysisResult(
            document_id=document.id, ai_probability=detection["ai_probability"], human_probability=detection["human_probability"],
            summary=report["summary"], key_points_json=report["key_points"], keywords_json=report["keywords"],
        ))
    if not document.questions:
        questions = valid_study_questions(report.get("study_questions"))
        if not questions:
            questions = valid_study_questions(analyze(document.extracted_text, level)["study_questions"])
        for item in questions:
            db.session.add(StudyQuestion(
                document_id=document.id,
                topic_id=document.topic_id,
                question=item["question"],
                question_type=item["question_type"],
                options_json=item.get("options", []),
                correct_answer=item["correct_answer"],
                explanation=item.get("explanation", ""),
            ))
    db.session.commit()
    report["study_questions"] = [question.to_dict() for question in document.questions]
    return report, detection


@api_bp.get("/subjects")
def subjects():
    return success({"subjects": [subject.to_dict(include_topics=True) for subject in Subject.query.order_by(Subject.name).all()]})


@api_bp.get("/teachers")
def teachers():
    query = TeacherProfile.query
    subject = request.args.get("subject")
    difficulty = request.args.get("difficulty")
    if subject:
        query = query.join(TeacherExplanation).join(Subject).filter(Subject.name.ilike(f"%{subject}%"))
    if difficulty:
        query = query.join(TeacherExplanation).filter(TeacherExplanation.difficulty_level == difficulty)
    profiles = query.order_by(TeacherProfile.rating.desc()).distinct().all()
    return success({"teachers": [profile.to_dict() for profile in profiles]})


@api_bp.get("/teachers/<int:teacher_id>")
def teacher_detail(teacher_id):
    profile = TeacherProfile.query.get_or_404(teacher_id)
    return success({"teacher": profile.to_dict(include_content=True)})


@api_bp.get("/teacher/explanations")
@roles_required("teacher")
def teacher_explanations():
    profile = current_user().teacher_profile
    if not profile:
        raise ValueError("Create a teacher profile before managing content.")
    return success({"profile": profile.to_dict(), "explanations": [item.to_dict() for item in profile.explanations]})


@api_bp.put("/teacher/profile")
@roles_required("teacher")
def update_teacher_profile():
    profile = current_user().teacher_profile
    if not profile:
        raise ValueError("Teacher profile was not found.")
    payload = input_data()
    for field in ("biography", "qualifications"):
        if field in payload:
            setattr(profile, field, str(payload[field]).strip())
    if "experience_years" in payload:
        profile.experience_years = max(0, int(payload["experience_years"]))
    db.session.commit()
    return success({"profile": profile.to_dict()})


@api_bp.post("/documents/upload")
@jwt_required()
def upload_document():
    if not request.files.get("file"):
        raise ValueError("Select a PDF, DOCX, or TXT file.")
    document = document_from_request()
    db.session.commit()
    return success({"document": document.to_dict()}, 201)


@api_bp.get("/documents")
@jwt_required()
def documents():
    entries = Document.query.filter_by(user_id=current_user().id).order_by(Document.created_at.desc()).all()
    return success({"documents": [entry.to_dict() for entry in entries]})


@api_bp.get("/documents/<int:document_id>")
@jwt_required()
def document_detail(document_id):
    """Return a user's extracted text for the in-app document viewer."""
    return success({"document": own_document(document_id).to_dict(include_text=True)})


@api_bp.delete("/documents/<int:document_id>")
@jwt_required()
def delete_document(document_id):
    """Delete an owned document's stored file before removing its database row."""
    document = Document.query.get_or_404(document_id)
    user = current_user()
    if document.user_id != user.id and user.role != "admin":
        return jsonify({"success": False, "error": {"message": "You cannot delete this document."}}), 403
    try:
        delete_document_upload(document.storage_url, current_app.config["UPLOAD_FOLDER"])
        db.session.delete(document)
        db.session.commit()
    except Exception:
        db.session.rollback()
        return jsonify({"success": False, "error": {"message": "Document storage is unavailable; nothing was deleted."}}), 503
    return success({"message": "Document deleted."})


@api_bp.post("/videos/upload")
@roles_required("teacher")
def upload_video():
    """Persist one authenticated user's video; never expose its storage key."""
    upload = request.files.get("video")
    if not upload or not upload.filename:
        raise ValueError("Select an MP4, MOV, or WebM video.")
    try:
        subject_id, topic_id = int(request.form["subject_id"]), int(request.form["topic_id"])
    except (KeyError, TypeError, ValueError):
        raise ValueError("Select a subject and topic before uploading a video.")
    subject = db.session.get(Subject, subject_id)
    topic = db.session.get(Topic, topic_id)
    if subject is None or topic is None or topic.subject_id != subject.id:
        raise ValueError("Select a topic that belongs to the selected subject.")
    storage = VideoStorage(current_app.config)
    try:
        key, filename, mime_type, size = storage.save_video(upload, current_user().id)
        video = VideoUpload(user_id=current_user().id, original_filename=filename, storage_key=key, file_size=size, mime_type=mime_type, subject_id=subject.id, topic_id=topic.id)
        db.session.add(video)
        db.session.commit()
    except Exception:
        db.session.rollback()
        if 'key' in locals():
            storage.delete(key)
        raise
    return success({"video": video.to_dict()}, 201)


@api_bp.get("/videos")
@roles_required("teacher")
def videos():
    entries = VideoUpload.query.filter_by(user_id=current_user().id).order_by(VideoUpload.created_at.desc()).all()
    return success({"videos": [entry.to_dict() for entry in entries]})


@api_bp.get("/teacher-videos")
@roles_required("student")
def published_teacher_videos():
    """List teachers' explicitly published videos for students."""
    entries = (VideoUpload.query.join(User, VideoUpload.user_id == User.id)
               .join(TeacherProfile, TeacherProfile.user_id == User.id)
               .join(Subject, VideoUpload.subject_id == Subject.id)
               .join(Topic, VideoUpload.topic_id == Topic.id)
               .filter(User.role == "teacher", VideoUpload.status == "published")
               .order_by(Subject.name, Topic.name, VideoUpload.created_at.desc()).all())
    videos = []
    for entry in entries:
        item = entry.to_dict()
        explanation = TeacherExplanation.query.filter_by(
            media_url=f"/api/videos/{entry.id}/download", is_published=True
        ).first()
        item.update({"title": explanation.title if explanation else entry.original_filename, "teacher_name": entry.user.name})
        videos.append(item)
    return success({"videos": videos})


@api_bp.delete("/videos/<int:video_id>")
@roles_required("teacher")
def delete_video(video_id):
    """Delete an owned video's object (local or S3) before its metadata record."""
    video = VideoUpload.query.get_or_404(video_id)
    if video.user_id != current_user().id:
        return jsonify({"success": False, "error": {"message": "This video is not available to you."}}), 403
    try:
        VideoStorage(current_app.config).delete(video.storage_key)
        # Remove the only generated reference so an explanation never points to deleted media.
        TeacherExplanation.query.filter_by(media_url=f"/api/videos/{video.id}/download").update({"media_url": None})
        db.session.delete(video)
        db.session.commit()
    except Exception:
        db.session.rollback()
        return jsonify({"success": False, "error": {"message": "Video storage is unavailable; nothing was deleted."}}), 503
    return success({"message": "Video deleted."})


@api_bp.put("/videos/<int:video_id>/publication")
@roles_required("teacher")
def change_video_publication(video_id):
    """Allow a teacher to publish or unpublish only a video they own."""
    video = VideoUpload.query.get_or_404(video_id)
    if video.user_id != current_user().id:
        return jsonify({"success": False, "error": {"message": "You can only manage your own videos."}}), 403
    published = as_bool(input_data().get("published"))
    video.status = "published" if published else "unpublished"
    TeacherExplanation.query.filter_by(media_url=f"/api/videos/{video.id}/download").update(
        {"is_published": published}, synchronize_session=False
    )
    db.session.commit()
    return success({"video": video.to_dict(), "message": "Video published." if published else "Video unpublished."})


@api_bp.get("/videos/<int:video_id>/download")
@jwt_required()
def download_video(video_id):
    video = VideoUpload.query.get_or_404(video_id)
    user = current_user()
    is_owner = video.user_id == user.id
    is_published_teacher_video = (
        user.role == "student" and video.status == "published" and video.user.role == "teacher"
    )
    if not is_owner and not is_published_teacher_video:
        return jsonify({"success": False, "error": {"message": "This video is not available to you."}}), 403
    url, path = VideoStorage(current_app.config).open_or_url(video.storage_key)
    if url:
        return redirect(url)
    if not path or not path.is_file():
        return jsonify({"success": False, "error": {"message": "Video storage is unavailable."}}), 404
    return send_file(path, mimetype=video.mime_type, as_attachment=False, download_name=video.original_filename)


@api_bp.post("/analyze")
@jwt_required()
def analyze_document():
    document = document_from_request()
    level = input_data().get("level", "intermediate")
    report, detection = make_analysis(document, level)
    return success({"document": document.to_dict(), "analysis": report, "detection": detection})


@api_bp.post("/detect")
@jwt_required()
def detect():
    payload = input_data()
    text = payload.get("text") or ""
    if payload.get("document_id"):
        text = own_document(int(payload["document_id"])).extracted_text
    if not text.strip():
        raise ValueError("Enter text or select an uploaded document.")
    return success({"detection": ai_detection(text)})


@api_bp.post("/paraphrase")
@jwt_required()
def paraphrase_text():
    payload = input_data()
    text = (payload.get("text") or "").strip()
    if not text.strip():
        raise ValueError("Enter text to paraphrase.")
    max_chars = current_app.config.get("PARAPHRASE_MAX_CHARS", 12000)
    if len(text) > max_chars:
        raise ValueError(f"Paraphrasing supports up to {max_chars:,} characters at a time.")
    style = (payload.get("style") or "academic").strip().lower()
    if style not in {"academic", "professional", "simple", "natural", "formal"}:
        raise ValueError("Choose Academic, Professional, Simple, Natural, or Formal style.")
    language = detect_language(text)
    try:
        rewritten = paraphrase_with_ollama(text, style, language)
    except ParaphraseProviderError as error:
        return jsonify({"success": False, "error": {"message": str(error)}}), error.status
    return success({"paraphrased_text": rewritten, "style": style, "language": language})


@api_bp.post("/questions/generate")
@jwt_required()
def generate_questions():
    document = own_document(int(input_data().get("document_id")))
    if document.questions:
        return success({"document_id": document.id, "questions": [question.to_dict() for question in document.questions]})
    report, _ = make_analysis(document, "intermediate", persist_analysis=False)
    return success({"document_id": document.id, "questions": report["study_questions"]})


@api_bp.post("/questions/submit")
@jwt_required()
def submit_questions():
    payload = input_data()
    answers = payload.get("answers") or []
    if not isinstance(answers, list) or not answers:
        raise ValueError("Submit at least one answer.")
    user = current_user()
    correct_count = 0
    results = []
    for answer_data in answers:
        question = StudyQuestion.query.get(answer_data.get("question_id"))
        if question is None or question.document.user_id != user.id:
            raise ValueError("A submitted question is not available to you.")
        answer = (answer_data.get("answer") or "").strip()
        correct, feedback = grade_answer(question, answer)
        correct_count += int(correct)
        db.session.add(StudentAnswer(user_id=user.id, question_id=question.id, answer=answer, is_correct=correct))
        if question.topic_id and question.document.subject_id:
            profile = LearningProfile.query.filter_by(user_id=user.id, subject_id=question.document.subject_id, topic_id=question.topic_id).first()
            if profile is None:
                profile = LearningProfile(user_id=user.id, subject_id=question.document.subject_id, topic_id=question.topic_id)
                db.session.add(profile)
            new_score = 100 if correct else 0
            previous_score = profile.performance_score or 0
            previous_attempts = profile.attempts or 0
            profile.performance_score = ((previous_score * previous_attempts) + new_score) / (previous_attempts + 1)
            profile.attempts = previous_attempts + 1
            profile.weakness_score = 100 - profile.performance_score
        results.append({"question_id": question.id, "is_correct": correct, "explanation": question.explanation, "feedback": feedback, "correct_answer": question.correct_answer})
    db.session.commit()
    return success({"score": round(100 * correct_count / len(answers)), "results": results})


@api_bp.post("/documents/compare")
@jwt_required()
def compare_documents():
    payload = input_data()
    documents_payload = payload.get("documents") or []
    if not isinstance(documents_payload, list) or len(documents_payload) < 2:
        raise ValueError("Provide at least two documents to compare.")
    pairs, similarities = [], []
    for index, left in enumerate(documents_payload):
        for right in documents_payload[index + 1:]:
            if not isinstance(left, dict) or not isinstance(right, dict):
                raise ValueError("Each comparison item must be a document.")
            left_text, right_text = (left.get("text") or "").strip(), (right.get("text") or "").strip()
            if not left_text or not right_text:
                raise ValueError("Each document needs text before it can be compared.")
            left_terms = {item["term"] for item in keywords(left_text, 20)}
            right_terms = {item["term"] for item in keywords(right_text, 20)}
            score = similarity(left_text, right_text)
            similarities.append(score)
            pairs.append({"left": left.get("name", "Document A"), "right": right.get("name", "Document B"), "similarity": score, "common_keywords": sorted(left_terms & right_terms), "left_unique_keywords": sorted(left_terms - right_terms), "right_unique_keywords": sorted(right_terms - left_terms)})
    return success({"comparison": {"document_count": len(documents_payload), "average_similarity": round(sum(similarities) / len(similarities)), "pairs": pairs}})


@api_bp.post("/documents/compare/extract")
@jwt_required()
def extract_comparison_document():
    """Extract a comparison upload in memory; comparison uploads are never stored."""
    upload = request.files.get("file")
    if upload is None:
        raise ValueError("Choose a document to upload.")
    text, filename = extract_upload(upload, current_app.config["MAX_COMPARE_UPLOAD_BYTES"])
    return success({"filename": filename, "text": text, "character_count": len(text)})


@api_bp.get("/learning-profile")
@jwt_required()
def learning_profile():
    user = current_user()
    profiles = LearningProfile.query.filter_by(user_id=user.id).order_by(LearningProfile.weakness_score.desc()).all()
    answers = db.session.query(StudentAnswer.is_correct, StudyQuestion.document_id).join(
        StudyQuestion, StudentAnswer.question_id == StudyQuestion.id
    ).filter(StudentAnswer.user_id == user.id).all()
    total_answers = len(answers)
    correct_answers = sum(bool(answer.is_correct) for answer in answers)
    return success({
        "profiles": [profile.to_dict() for profile in profiles],
        "statistics": {
            "total_answers": total_answers,
            "correct_answers": correct_answers,
            "average_score": round((correct_answers / total_answers) * 100, 1) if total_answers else 0,
            "quizzes_completed": len({answer.document_id for answer in answers}),
        },
    })


@api_bp.get("/recommendations")
@jwt_required()
def recommendations():
    user = current_user()
    profiles = LearningProfile.query.filter_by(user_id=user.id).order_by(LearningProfile.weakness_score.desc()).limit(2).all()
    items = []
    for profile in profiles:
        for item in build_recommendations(profile, user.academic_level):
            items.append({"recommendation_score": item["score"], "recommendation_reason": item["reason"], "profile": profile.to_dict(), "teacher": item["explanation"].teacher.to_dict(), "explanation": item["explanation"].to_dict()})
    return success({"recommendations": sorted(items, key=lambda item: item["recommendation_score"], reverse=True)[:5]})


@api_bp.post("/explanations/<int:explanation_id>/complete")
@jwt_required()
def complete_explanation(explanation_id):
    explanation = TeacherExplanation.query.get_or_404(explanation_id)
    percentage = max(0, min(100, float(input_data().get("completion_percentage", 100))))
    db.session.add(LearningHistory(user_id=current_user().id, explanation_id=explanation.id, content_type=explanation.content_type, completion_percentage=percentage))
    explanation.view_count += 1
    db.session.commit()
    return success({"message": "Learning activity recorded."})


@api_bp.get("/history")
@jwt_required()
def history():
    records = LearningHistory.query.filter_by(user_id=current_user().id).order_by(LearningHistory.viewed_at.desc()).limit(10).all()
    return success({"history": [{"id": record.id, "completion_percentage": record.completion_percentage, "viewed_at": record.viewed_at.isoformat(), "explanation": record.explanation.to_dict() if record.explanation else None} for record in records]})


@api_bp.post("/saved-content/<int:explanation_id>")
@jwt_required()
def save_content(explanation_id):
    TeacherExplanation.query.get_or_404(explanation_id)
    exists = SavedContent.query.filter_by(user_id=current_user().id, explanation_id=explanation_id).first()
    if not exists:
        db.session.add(SavedContent(user_id=current_user().id, explanation_id=explanation_id))
        db.session.commit()
    return success({"message": "Saved to your learning list."}, 201)


@api_bp.get("/dashboard")
@jwt_required()
def dashboard():
    user = current_user()
    if user.role == "teacher":
        profile = user.teacher_profile
        explanations = profile.explanations if profile else []
        return success({"role": "teacher", "metrics": {"content_count": len(explanations), "total_views": sum(item.view_count for item in explanations), "average_rating": round(sum(item.rating for item in explanations) / len(explanations), 1) if explanations else 0, "average_completion": round(sum(item.completion_rate for item in explanations) / len(explanations)) if explanations else 0}, "content": [item.to_dict() for item in explanations]})
    if user.role == "admin":
        return success({"role": "admin", "metrics": {"students": User.query.filter_by(role="student").count(), "teachers": User.query.filter_by(role="teacher").count(), "approved_teachers": TeacherProfile.query.filter_by(is_approved=True).count(), "explanations": TeacherExplanation.query.count(), "documents": Document.query.count()}})
    profiles = LearningProfile.query.filter_by(user_id=user.id).all()
    answers = StudentAnswer.query.filter_by(user_id=user.id).all()
    documents = Document.query.filter_by(user_id=user.id).order_by(Document.created_at.desc()).all()
    videos = VideoUpload.query.filter_by(user_id=user.id).order_by(VideoUpload.created_at.desc()).all()
    questions = StudyQuestion.query.join(Document).filter(Document.user_id == user.id).all()
    question_counts = {}
    question_names = {}
    for question in questions:
        question_counts[question.document_id] = question_counts.get(question.document_id, 0) + 1
        question_names[question.id] = question.document.filename
    saved_quizzes = [{"document_id": document.id, "filename": document.filename, "question_count": question_counts[document.id], "created_at": document.created_at.isoformat()} for document in documents if document.id in question_counts]
    activity = ([{"type": "document", "label": document.filename, "created_at": document.created_at.isoformat()} for document in documents]
                + [{"type": "video", "label": video.original_filename, "created_at": video.created_at.isoformat()} for video in videos]
                + [{"type": "quiz", "label": question_names.get(answer.question_id, "Quiz question"), "created_at": answer.created_at.isoformat(), "is_correct": answer.is_correct} for answer in answers]
                + [{"type": "learning", "label": record.explanation.title if record.explanation else "Learning activity", "created_at": record.viewed_at.isoformat()} for record in LearningHistory.query.filter_by(user_id=user.id).all()])
    activity.sort(key=lambda item: item["created_at"], reverse=True)
    return success({"role": "student", "metrics": {"documents_analyzed": len(documents), "videos_uploaded": len(videos), "saved_quizzes": len(saved_quizzes), "questions_answered": len(answers), "average_quiz_score": round(100 * sum(item.is_correct for item in answers) / len(answers)) if answers else 0, "weakest_subject": max(profiles, key=lambda item: item.weakness_score).subject.name if profiles else None, "strongest_subject": min(profiles, key=lambda item: item.weakness_score).subject.name if profiles else None}, "documents": [item.to_dict() for item in documents[:5]], "videos": [item.to_dict() for item in videos[:5]], "saved_quizzes": saved_quizzes[:5], "recent_activity": activity[:8]})


@api_bp.post("/teacher/explanations")
@roles_required("teacher")
def create_teacher_explanation():
    user = current_user()
    profile = user.teacher_profile
    if not profile:
        return jsonify({"success": False, "error": {"message": "Teacher profile was not found."}}), 403
    payload = input_data()
    required = ["title", "subject_id", "difficulty_level", "content_type"]
    if any(not payload.get(field) for field in required):
        raise ValueError("Title, subject, difficulty level, and content type are required.")
    video_id = payload.get("video_id")
    if payload["content_type"] == "video" and not request.files.get("media") and not video_id:
        raise ValueError("Upload an MP4, MOV, or WebM video before publishing video content.")
    media_url = None
    if payload["content_type"] == "video" and video_id:
        video = VideoUpload.query.get_or_404(int(video_id))
        if video.user_id != user.id:
            return jsonify({"success": False, "error": {"message": "You can only publish your own uploaded video."}}), 403
        media_url = f"/api/videos/{video.id}/download"
    elif request.files.get("media"):
        allowed_media = ALLOWED_VIDEOS if payload["content_type"] == "video" else ALLOWED_MEDIA
        media_url, _, _ = save_upload(request.files["media"], current_app.config["UPLOAD_FOLDER"], "teacher-content", allowed_media)
    material_url = None
    if request.files.get("material"):
        material_url, _, _ = save_upload(request.files["material"], current_app.config["UPLOAD_FOLDER"], "teacher-materials", {".pdf"})
    explanation = TeacherExplanation(
        teacher_id=profile.id, subject_id=int(payload["subject_id"]), topic_id=int(payload["topic_id"]) if payload.get("topic_id") else None,
        title=payload["title"].strip(), description=payload.get("description", ""), difficulty_level=payload["difficulty_level"],
        target_student_level=payload.get("target_student_level", "Undergraduate"), content_type=payload["content_type"],
        media_url=media_url, material_url=material_url, keywords=payload.get("keywords", ""), duration_minutes=max(0, int(payload.get("duration_minutes") or 0)), is_published=payload.get("is_published", "true") != "false",
    )
    db.session.add(explanation)
    db.session.commit()
    return success({"explanation": explanation.to_dict()}, 201)


@api_bp.put("/teacher/explanations/<int:explanation_id>")
@roles_required("teacher")
def update_teacher_explanation(explanation_id):
    explanation = TeacherExplanation.query.get_or_404(explanation_id)
    if explanation.teacher_id != current_user().teacher_profile.id:
        raise ValueError("You can only edit your own content.")
    payload = input_data()
    for field in ("title", "description", "difficulty_level", "target_student_level", "content_type", "keywords"):
        if field in payload:
            setattr(explanation, field, payload[field])
    if "duration_minutes" in payload:
        explanation.duration_minutes = int(payload["duration_minutes"])
    db.session.commit()
    return success({"explanation": explanation.to_dict()})


@api_bp.delete("/teacher/explanations/<int:explanation_id>")
@roles_required("teacher", "admin")
def delete_teacher_explanation(explanation_id):
    explanation = TeacherExplanation.query.get_or_404(explanation_id)
    user = current_user()
    if user.role != "admin" and explanation.teacher_id != user.teacher_profile.id:
        raise ValueError("You can only delete your own content.")
    db.session.delete(explanation)
    db.session.commit()
    return success({"message": "Explanation deleted."})


@api_bp.get("/teacher/dashboard")
@roles_required("teacher")
def teacher_dashboard():
    return dashboard()


@api_bp.get("/admin/dashboard")
@roles_required("admin")
def admin_dashboard():
    return dashboard()


@api_bp.get("/admin/users")
@roles_required("admin")
def admin_users():
    return success({"users": [user.to_dict() for user in User.query.order_by(User.created_at.desc()).all()]})


@api_bp.get("/admin/teachers")
@roles_required("admin")
def admin_teachers():
    return success({"teachers": [profile.to_dict() for profile in TeacherProfile.query.order_by(TeacherProfile.created_at.desc()).all()]})


@api_bp.put("/admin/teachers/<int:teacher_id>/approval")
@roles_required("admin")
def set_teacher_approval(teacher_id):
    profile = TeacherProfile.query.get_or_404(teacher_id)
    approved = as_bool(input_data().get("approved"))
    profile.is_approved = approved
    db.session.commit()
    return success({"teacher": profile.to_dict(), "message": "Teacher approved." if approved else "Teacher approval removed."})


@api_bp.delete("/admin/content/<int:explanation_id>")
@roles_required("admin")
def admin_delete_content(explanation_id):
    explanation = TeacherExplanation.query.get_or_404(explanation_id)
    db.session.delete(explanation)
    db.session.commit()
    return success({"message": "Educational content removed."})
