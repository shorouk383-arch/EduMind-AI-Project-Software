import os
import tempfile
import unittest
from io import BytesIO
from unittest.mock import patch

from flask_jwt_extended import create_access_token

from app import activate_teacher_profiles, create_app
from app.extensions import db
from app.models import Document, StudentAnswer, StudyQuestion, Subject, TeacherExplanation, TeacherProfile, User, VideoUpload
from app.routes.auth_routes import reset_serializer
from app.seed import seed_demo_data
from app.services.storage import LimitedStream, VideoStorage


class TestConfig:
    TESTING = True
    SECRET_KEY = "test-secret"
    JWT_SECRET_KEY = "test-jwt-secret-that-is-long-enough-for-sha256"
    SQLALCHEMY_DATABASE_URI = "sqlite://"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    AUTO_CREATE_SCHEMA = True
    UPLOAD_FOLDER = tempfile.gettempdir()
    STORAGE_PROVIDER = "local"
    CORS_ORIGINS = ["http://localhost:5173"]
    CORS_RESOURCES = {r"/api/.*": {"origins": CORS_ORIGINS}}
    CORS_METHODS = ["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"]
    CORS_ALLOW_HEADERS = ["Content-Type", "Authorization"]
    CORS_SUPPORTS_CREDENTIALS = True
    MAX_CONTENT_LENGTH = 1024 * 1024
    MAX_VIDEO_BYTES = 200 * 1024 * 1024
    FRONTEND_URL = "http://localhost:5173"
    RESET_TOKEN_MAX_AGE = 3600
    MAIL_HOST = ""
    MAIL_PORT = 587
    MAIL_USE_TLS = True
    MAIL_USERNAME = ""
    MAIL_PASSWORD = ""
    MAIL_FROM = ""
    ADMIN_NAME = ""
    ADMIN_EMAIL = ""
    ADMIN_PASSWORD = ""


class OversizedChunk:
    def __len__(self):
        return 200 * 1024 * 1024 + 1


class OversizedStream:
    def read(self, size=-1):
        return OversizedChunk()


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.upload_directory = tempfile.TemporaryDirectory()
        test_config = type("IsolatedTestConfig", (TestConfig,), {"UPLOAD_FOLDER": self.upload_directory.name})
        self.app = create_app(test_config)
        self.client = self.app.test_client()
        with self.app.app_context():
            db.drop_all()
            db.create_all()
            seed_demo_data()

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()
            db.engine.dispose()
        self.upload_directory.cleanup()

    def register_and_token(self, email="student@example.com", role="student"):
        response = self.client.post("/api/auth/register", json={
            "name": "Test Learner", "email": email, "password": "SecurePass123!", "role": role,
        })
        self.assertEqual(response.status_code, 201)
        login = self.client.post("/api/auth/login", json={"email": email, "password": "SecurePass123!"})
        return {"Authorization": f"Bearer {login.json['data']['access_token']}"}

    def video_data(self, file_data, filename, mimetype="video/mp4", subject_name="Programming Fundamentals", topic_name="Variables and Data Types"):
        catalogue = self.client.get("/api/subjects").json["data"]["subjects"]
        subject = next(item for item in catalogue if item["name"] == subject_name)
        topic = next(item for item in subject["topics"] if item["name"] == topic_name)
        return {"video": (BytesIO(file_data), filename, mimetype), "subject_id": str(subject["id"]), "topic_id": str(topic["id"])}

    def test_roles_persist_login_reports_database_role_and_profile_cannot_change_role(self):
        teacher_headers = self.register_and_token("teacher@example.com", "teacher")
        with self.app.app_context():
            teacher = User.query.filter_by(email="teacher@example.com").first()
            self.assertEqual(teacher.role, "teacher")
            self.assertIsNotNone(teacher.teacher_profile)

        updated = self.client.put("/api/auth/me", headers=teacher_headers, json={"name": "Updated Teacher", "role": "admin"})
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.json["data"]["user"]["role"], "teacher")
        login = self.client.post("/api/auth/login", json={"email": "teacher@example.com", "password": "SecurePass123!"})
        self.assertEqual(login.status_code, 200)
        self.assertEqual(login.json["data"]["user"]["role"], "teacher")

    def test_existing_student_account_remains_compatible(self):
        with self.app.app_context():
            user = User(name="Existing Learner", email="existing@example.com", role="student")
            user.set_password("SecurePass123!")
            db.session.add(user)
            db.session.commit()

        login = self.client.post("/api/auth/login", json={"email": "existing@example.com", "password": "SecurePass123!"})
        self.assertEqual(login.status_code, 200)
        self.assertEqual(login.json["data"]["user"]["role"], "student")

    def test_new_and_pending_teachers_are_active_without_admin_approval(self):
        new_teacher = self.register_and_token("new-teacher@example.com", "teacher")
        with self.app.app_context():
            teacher = User.query.filter_by(email="new-teacher@example.com").first()
            self.assertTrue(teacher.teacher_profile.is_approved)
            pending = User(name="Pending Teacher", email="pending-teacher@example.com", role="teacher")
            pending.set_password("SecurePass123!")
            db.session.add(pending); db.session.flush()
            db.session.add(TeacherProfile(user_id=pending.id, is_approved=False))
            db.session.commit()
        self.assertEqual(self.client.get("/api/teacher/dashboard", headers=new_teacher).status_code, 200)
        with self.app.app_context():
            activate_teacher_profiles()
            self.assertTrue(User.query.filter_by(email="pending-teacher@example.com").first().teacher_profile.is_approved)
        pending_login = self.client.post("/api/auth/login", json={"email": "pending-teacher@example.com", "password": "SecurePass123!"})
        self.assertEqual(pending_login.status_code, 200)
        self.assertEqual(self.client.get("/api/teacher/dashboard", headers={"Authorization": f"Bearer {pending_login.json['data']['access_token']}"}).status_code, 200)

    def test_teacher_authorization_uses_database_role_not_jwt_claim(self):
        student_headers = self.register_and_token("student-role@example.com")
        rejected = self.client.get("/api/teacher/explanations", headers=student_headers)
        self.assertEqual(rejected.status_code, 403)

        with self.app.app_context():
            student = User.query.filter_by(email="student-role@example.com").first()
            forged_claim_token = create_access_token(identity=str(student.id), additional_claims={"role": "teacher"})
        forged_claim_headers = {"Authorization": f"Bearer {forged_claim_token}"}
        self.assertEqual(self.client.get("/api/teacher/explanations", headers=forged_claim_headers).status_code, 403)

        teacher_headers = self.register_and_token("authorized-teacher@example.com", "teacher")
        self.assertEqual(self.client.get("/api/teacher/explanations", headers=teacher_headers).status_code, 200)

    def test_admin_permissions_continue_to_use_database_role(self):
        with self.app.app_context():
            admin = User(name="Administrator", email="admin@example.com", role="admin")
            admin.set_password("SecurePass123!")
            db.session.add(admin)
            db.session.commit()
        login = self.client.post("/api/auth/login", json={"email": "admin@example.com", "password": "SecurePass123!"})
        headers = {"Authorization": f"Bearer {login.json['data']['access_token']}"}
        response = self.client.get("/api/admin/dashboard", headers=headers)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["data"]["role"], "admin")

    def test_registration_login_and_protected_document_analysis(self):
        headers = self.register_and_token()
        response = self.client.post("/api/analyze", headers=headers, json={
            "name": "notes.txt",
            "text": "Database normalization reduces redundancy. Functional dependencies define relationships between attributes.",
            "level": "beginner",
        })
        self.assertEqual(response.status_code, 200)
        payload = response.json["data"]
        self.assertEqual(payload["document"]["filename"], "notes.txt")
        self.assertTrue(payload["analysis"]["summary"])
        self.assertIn("ai_probability", payload["detection"])

    def test_paraphrase_requires_authentication(self):
        response = self.client.post("/api/paraphrase", json={"text": "This is important."})
        self.assertEqual(response.status_code, 401)

    def test_teacher_video_upload_persists_mp4_mov_and_webm(self):
        unauthenticated = self.client.post("/api/videos/upload", data={"video": (BytesIO(b"\x00\x00\x00\x18ftypisom"), "lesson.mp4")})
        self.assertEqual(unauthenticated.status_code, 401)
        headers = self.register_and_token("video@example.com", "teacher")
        for body, filename, mimetype in ((b"\x00\x00\x00\x18ftypisom", "lesson.mp4", "video/mp4"), (b"\x00\x00\x00\x14ftypqt  ", "lesson.mov", "video/quicktime"), (b"\x1a\x45\xdf\xa3webm", "lesson.webm", "video/webm")):
            uploaded = self.client.post("/api/videos/upload", headers=headers, data=self.video_data(body, filename, mimetype))
            self.assertEqual(uploaded.status_code, 201)
            self.assertEqual(uploaded.json["data"]["video"]["filename"], filename)
            self.assertEqual(uploaded.json["data"]["video"]["subject"], "Programming Fundamentals")
            self.assertEqual(uploaded.json["data"]["video"]["topic"], "Variables and Data Types")
        listed = self.client.get("/api/videos", headers=headers)
        self.assertEqual(len(listed.json["data"]["videos"]), 3)

    def test_video_upload_rejects_invalid_container(self):
        headers = self.register_and_token("invalid-video@example.com", "teacher")
        response = self.client.post("/api/videos/upload", headers=headers, data=self.video_data(b"not a movie", "lesson.mp4"))
        self.assertEqual(response.status_code, 400)

    def test_video_upload_limit_rejects_content_larger_than_200_mib(self):
        limited = LimitedStream(OversizedStream(), 200 * 1024 * 1024)
        with self.assertRaisesRegex(ValueError, "200 MiB"):
            limited.read()

    def test_published_teacher_videos_are_visible_and_playable_by_students(self):
        teacher = self.register_and_token("video-teacher@example.com", "teacher")
        student = self.register_and_token("video-student@example.com")
        preflight = self.client.options("/api/videos/5/publication", headers={
            "Origin": "http://localhost:5173", "Access-Control-Request-Method": "PUT",
            "Access-Control-Request-Headers": "Authorization, Content-Type",
        })
        self.assertEqual(preflight.status_code, 200)
        self.assertEqual(preflight.headers.get("Access-Control-Allow-Origin"), "http://localhost:5173")
        self.assertIn("PUT", preflight.headers.get("Access-Control-Allow-Methods", ""))
        self.assertEqual(self.client.post("/api/videos/upload", headers=student, data=self.video_data(b"\x00\x00\x00\x18ftypisom", "student.mp4")).status_code, 403)
        uploaded = self.client.post("/api/videos/upload", headers=teacher, data=self.video_data(b"\x00\x00\x00\x18ftypisom", "teacher.mp4"))
        video_id = uploaded.json["data"]["video"]["id"]
        self.assertEqual(uploaded.json["data"]["video"]["status"], "draft")
        with self.app.app_context():
            video = db.session.get(VideoUpload, video_id)
            self.assertEqual(self.client.get(f"/uploads/{video.storage_key}").status_code, 404)
        other_teacher = self.register_and_token("other-video-teacher@example.com", "teacher")
        self.assertEqual(self.client.delete(f"/api/videos/{video_id}", headers=other_teacher).status_code, 403)
        self.assertEqual(self.client.put(f"/api/videos/{video_id}/publication", headers=other_teacher, json={"published": True}).status_code, 403)
        self.assertEqual(self.client.get(f"/api/videos/{video_id}/download", headers=student).status_code, 403)
        self.assertEqual(self.client.get("/api/teacher-videos", headers=student).json["data"]["videos"], [])
        published = self.client.put(f"/api/videos/{video_id}/publication", headers=teacher, json={"published": True})
        self.assertEqual(published.status_code, 200)
        self.assertEqual(published.json["data"]["video"]["status"], "published")
        listed = self.client.get("/api/teacher-videos", headers=student)
        self.assertEqual(listed.status_code, 200)
        self.assertEqual([item["id"] for item in listed.json["data"]["videos"]], [video_id])
        playback = self.client.get(f"/api/videos/{video_id}/download", headers=student)
        self.assertEqual(playback.status_code, 200)
        self.assertEqual(playback.mimetype, "video/mp4")
        playback.close()
        unpublished = self.client.put(f"/api/videos/{video_id}/publication", headers=teacher, json={"published": False})
        self.assertEqual(unpublished.status_code, 200)
        self.assertEqual(unpublished.json["data"]["video"]["status"], "unpublished")
        self.assertEqual(self.client.get("/api/teacher-videos", headers=student).json["data"]["videos"], [])
        self.assertEqual(self.client.get(f"/api/videos/{video_id}/download", headers=student).status_code, 403)

    def test_paraphrase_rewrites_english_for_every_style(self):
        headers = self.register_and_token("rewrite-en@example.com")
        source = "The research team used a reliable method to evaluate the database performance."
        for style in ("academic", "professional", "simple", "natural", "formal"):
            rewritten = f"{style.title()} rewrite: the researchers evaluated database performance using a dependable method."
            with patch("app.routes.api.paraphrase_with_ollama", return_value=rewritten) as provider:
                response = self.client.post("/api/paraphrase", headers=headers, json={"text": source, "style": style})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json["data"]["paraphrased_text"], rewritten)
            self.assertEqual(response.json["data"]["language"], "en")
            provider.assert_called_once_with(source, style, "en")

    def test_paraphrase_detects_arabic_and_returns_provider_result(self):
        headers = self.register_and_token("rewrite-ar@example.com")
        source = "استخدم فريق البحث منهجية موثوقة لتقييم أداء قاعدة البيانات."
        rewritten = "اعتمد فريق الدراسة أسلوبًا موثوقًا في تقويم أداء قاعدة البيانات."
        with patch("app.routes.api.paraphrase_with_ollama", return_value=rewritten) as provider:
            response = self.client.post("/api/paraphrase", headers=headers, json={"text": source, "style": "academic"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["data"]["paraphrased_text"], rewritten)
        self.assertEqual(response.json["data"]["language"], "ar")
        provider.assert_called_once_with(source, "academic", "ar")

    def test_paraphrase_rejects_invalid_or_empty_input(self):
        headers = self.register_and_token("rewrite-invalid@example.com")
        empty = self.client.post("/api/paraphrase", headers=headers, json={"text": "  "})
        invalid_style = self.client.post("/api/paraphrase", headers=headers, json={"text": "A valid source sentence.", "style": "concise"})
        self.assertEqual(empty.status_code, 400)
        self.assertEqual(invalid_style.status_code, 400)

    def test_paraphrase_surfaces_provider_unavailability(self):
        headers = self.register_and_token("rewrite-unavailable@example.com")
        from app.services.llm_provider import ParaphraseProviderError
        with patch("app.routes.api.paraphrase_with_ollama", side_effect=ParaphraseProviderError("AI paraphrasing is unavailable.", 503)):
            response = self.client.post("/api/paraphrase", headers=headers, json={"text": "A valid source sentence."})
        self.assertEqual(response.status_code, 503)
        self.assertFalse(response.json["success"])

    def test_document_comparison_returns_similarity(self):
        headers = self.register_and_token("compare@example.com")
        response = self.client.post("/api/documents/compare", headers=headers, json={"documents": [
            {"name": "A", "text": "Machine learning uses data to train models."},
            {"name": "B", "text": "Machine learning models learn from data."},
        ]})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["data"]["comparison"]["document_count"], 2)

    def test_generated_questions_are_diverse_and_persisted(self):
        headers = self.register_and_token("questions@example.com")
        source = (
            "Database normalization organizes data to reduce redundancy. "
            "Functional dependencies describe how one attribute determines another attribute. "
            "A normalized design can improve consistency and make updates safer. "
            "Students should compare alternative table designs before selecting an implementation."
        )
        analysis = self.client.post("/api/analyze", headers=headers, json={"name": "database-notes.txt", "text": source})
        self.assertEqual(analysis.status_code, 200)
        questions = analysis.json["data"]["analysis"]["study_questions"]
        self.assertEqual(len(questions), 5)
        self.assertEqual(len({item["question"] for item in questions}), 5)
        self.assertTrue(any(item["question"].startswith("Define") for item in questions))
        self.assertTrue(any(item["question"].startswith("Apply") for item in questions))
        document_id = analysis.json["data"]["document"]["id"]
        generated = self.client.post("/api/questions/generate", headers=headers, json={"document_id": document_id})
        self.assertEqual(generated.status_code, 200)
        self.assertEqual([item["id"] for item in generated.json["data"]["questions"]], [item["id"] for item in questions])

    def test_generated_questions_support_arabic_document_text(self):
        headers = self.register_and_token("questions-ar@example.com")
        source = "تنظم عملية تطبيع قواعد البيانات المعلومات لتقليل التكرار. توضح الاعتماديات الوظيفية العلاقة بين السمات داخل الجدول. يساعد التصميم المنظم على تحسين اتساق البيانات عند تحديثها."
        response = self.client.post("/api/analyze", headers=headers, json={"name": "arabic-notes.txt", "text": source})
        self.assertEqual(response.status_code, 200)
        questions = response.json["data"]["analysis"]["study_questions"]
        self.assertEqual(len(questions), 5)
        self.assertTrue(all(item["question"] for item in questions))
        self.assertTrue(any("عرّف" in item["question"] for item in questions))

    def test_question_submission_creates_a_learning_profile_for_a_new_topic(self):
        headers = self.register_and_token("learning-profile@example.com")
        catalogue = self.client.get("/api/subjects").json["data"]["subjects"]
        subject = next(item for item in catalogue if item["name"] == "Programming Fundamentals")
        topic = next(item for item in subject["topics"] if item["name"] == "Variables and Data Types")
        analysis = self.client.post("/api/analyze", headers=headers, json={
            "name": "variables.txt",
            "text": "Variables and Data Types are core programming concepts. Variables store values for later use.",
            "subject_id": subject["id"],
            "topic_id": topic["id"],
        })
        self.assertEqual(analysis.status_code, 200)
        question = analysis.json["data"]["analysis"]["study_questions"][0]
        submitted = self.client.post("/api/questions/submit", headers=headers, json={
            "answers": [{"question_id": question["id"], "answer": "incorrect response"}],
        })
        self.assertEqual(submitted.status_code, 200)
        profile = self.client.get("/api/learning-profile", headers=headers)
        self.assertEqual(profile.status_code, 200)
        self.assertEqual(profile.json["data"]["statistics"]["total_answers"], 1)
        self.assertEqual(profile.json["data"]["profiles"][0]["attempts"], 1)
        self.assertEqual(profile.json["data"]["profiles"][0]["performance_score"], 0)
        self.assertEqual(profile.json["data"]["profiles"][0]["weakness_score"], 100)

    def test_document_owner_can_view_extracted_text(self):
        headers = self.register_and_token("viewer@example.com")
        created = self.client.post("/api/analyze", headers=headers, json={
            "name": "viewable.txt", "text": "A stored document can be viewed securely by its owner.",
        })
        document_id = created.json["data"]["document"]["id"]
        response = self.client.get(f"/api/documents/{document_id}", headers=headers)
        self.assertEqual(response.status_code, 200)
        self.assertIn("viewed securely", response.json["data"]["document"]["extracted_text"])

    def test_document_delete_removes_local_file_and_blocks_other_users(self):
        owner = self.register_and_token("document-owner@example.com")
        uploaded = self.client.post("/api/documents/upload", headers=owner, data={"file": (BytesIO(b"A document that can be deleted."), "delete-me.txt")})
        self.assertEqual(uploaded.status_code, 201)
        document = uploaded.json["data"]["document"]
        stored_path = os.path.join(self.app.config["UPLOAD_FOLDER"], document["storage_url"].removeprefix("/uploads/"))
        self.assertTrue(os.path.isfile(stored_path))
        other = self.register_and_token("document-other@example.com")
        self.assertEqual(self.client.delete(f"/api/documents/{document['id']}", headers=other).status_code, 403)
        deleted = self.client.delete(f"/api/documents/{document['id']}", headers=owner)
        self.assertEqual(deleted.status_code, 200)
        self.assertFalse(os.path.exists(stored_path))
        with self.app.app_context():
            self.assertIsNone(db.session.get(Document, document["id"]))

    def test_video_delete_handles_missing_local_file_and_storage_failure(self):
        headers = self.register_and_token("video-delete@example.com", "teacher")
        uploaded = self.client.post("/api/videos/upload", headers=headers, data=self.video_data(b"\x00\x00\x00\x18ftypisom", "delete-me.mp4"))
        video_id = uploaded.json["data"]["video"]["id"]
        with self.app.app_context():
            video = db.session.get(VideoUpload, video_id)
            os.unlink(os.path.join(self.app.config["UPLOAD_FOLDER"], video.storage_key))
        self.assertEqual(self.client.delete(f"/api/videos/{video_id}", headers=headers).status_code, 200)
        uploaded = self.client.post("/api/videos/upload", headers=headers, data=self.video_data(b"\x00\x00\x00\x18ftypisom", "storage-error.mp4"))
        failing_id = uploaded.json["data"]["video"]["id"]
        with patch("app.routes.api.VideoStorage.delete", side_effect=RuntimeError("Storage is unavailable.")):
            failed = self.client.delete(f"/api/videos/{failing_id}", headers=headers)
        self.assertEqual(failed.status_code, 503)
        with self.app.app_context():
            self.assertIsNotNone(db.session.get(VideoUpload, failing_id))

    def test_s3_video_delete_uses_object_storage(self):
        storage = VideoStorage({"STORAGE_PROVIDER": "s3", "S3_BUCKET": "videos"})
        with patch.object(storage, "_s3") as client:
            storage.delete("videos/1/delete-me.mp4")
        client.return_value.delete_object.assert_called_once_with(Bucket="videos", Key="videos/1/delete-me.mp4")

    def test_dashboard_returns_only_the_authenticated_users_real_records(self):
        owner = self.register_and_token("dashboard-owner@example.com")
        other = self.register_and_token("dashboard-other@example.com")
        with self.app.app_context():
            document = Document(user_id=1, filename="private-notes.txt", file_type="txt", extracted_text="Private dashboard document.")
            video = VideoUpload(user_id=1, original_filename="private-video.mp4", storage_key="videos/1/private.mp4", file_size=42, mime_type="video/mp4")
            db.session.add_all([document, video])
            db.session.flush()
            question = StudyQuestion(document_id=document.id, question="What is private?", correct_answer="The dashboard document", explanation="Stored quiz question.")
            db.session.add(question)
            db.session.flush()
            db.session.add(StudentAnswer(user_id=1, question_id=question.id, answer="The dashboard document", is_correct=True))
            db.session.commit()
        response = self.client.get("/api/dashboard", headers=owner)
        self.assertEqual(response.status_code, 200)
        data = response.json["data"]
        self.assertEqual(data["metrics"]["documents_analyzed"], 1)
        self.assertEqual(data["metrics"]["videos_uploaded"], 1)
        self.assertEqual(data["metrics"]["saved_quizzes"], 1)
        self.assertEqual(data["metrics"]["average_quiz_score"], 100)
        self.assertEqual(data["documents"][0]["filename"], "private-notes.txt")
        self.assertEqual(data["videos"][0]["filename"], "private-video.mp4")
        self.assertEqual(data["saved_quizzes"][0]["question_count"], 1)
        self.assertTrue(data["recent_activity"])
        learning = self.client.get("/api/learning-profile", headers=owner)
        self.assertEqual(learning.status_code, 200)
        self.assertEqual(learning.json["data"]["statistics"], {"total_answers": 1, "correct_answers": 1, "average_score": 100.0, "quizzes_completed": 1})
        other_data = self.client.get("/api/dashboard", headers=other).json["data"]
        self.assertEqual(other_data["metrics"]["documents_analyzed"], 0)
        self.assertEqual(other_data["documents"], [])
        self.assertEqual(other_data["videos"], [])

    def test_password_reset_changes_password_without_exposing_account_status(self):
        self.register_and_token("reset@example.com")
        response = self.client.post("/api/auth/forgot-password", json={"email": "reset@example.com"})
        self.assertEqual(response.status_code, 200)
        self.assertIn("If this email", response.json["data"]["message"])
        with self.app.app_context():
            token = reset_serializer().dumps({"user_id": 1})
        response = self.client.post("/api/auth/reset-password", json={"token": token, "password": "NewSecurePass123!"})
        self.assertEqual(response.status_code, 200)
        login = self.client.post("/api/auth/login", json={"email": "reset@example.com", "password": "NewSecurePass123!"})
        self.assertEqual(login.status_code, 200)


if __name__ == "__main__":
    unittest.main()
