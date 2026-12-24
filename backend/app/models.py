"""Normalized SQLAlchemy models used by the EduMind API."""

from datetime import datetime, timezone

from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db


def utcnow():
    return datetime.now(timezone.utc)


class User(db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="student", index=True)
    academic_level = db.Column(db.String(80), nullable=False, default="Undergraduate")
    recovery_email = db.Column(db.String(255))
    email_preferences = db.Column(db.JSON, nullable=False, default=dict)
    profile_preferences = db.Column(db.JSON, nullable=False, default=dict)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    teacher_profile = db.relationship("TeacherProfile", back_populates="user", uselist=False, cascade="all, delete-orphan")
    documents = db.relationship("Document", back_populates="user", cascade="all, delete-orphan")
    videos = db.relationship("VideoUpload", back_populates="user", cascade="all, delete-orphan")

    def set_password(self, value):
        self.password_hash = generate_password_hash(value)

    def verify_password(self, value):
        return check_password_hash(self.password_hash, value)

    def to_dict(self):
        return {"id": self.id, "name": self.name, "email": self.email, "role": self.role, "academic_level": self.academic_level, "recovery_email": self.recovery_email, "email_preferences": self.email_preferences or {}, "profile_preferences": self.profile_preferences or {}, "created_at": self.created_at.isoformat()}


class Subject(db.Model):
    __tablename__ = "subjects"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False, unique=True)
    description = db.Column(db.String(500), nullable=False, default="")
    topics = db.relationship("Topic", back_populates="subject", cascade="all, delete-orphan")

    def to_dict(self, include_topics=False):
        data = {"id": self.id, "name": self.name, "description": self.description}
        if include_topics:
            data["topics"] = [topic.to_dict() for topic in self.topics]
        return data


class Topic(db.Model):
    __tablename__ = "topics"
    __table_args__ = (db.UniqueConstraint("subject_id", "name", name="uq_topic_name_subject"),)
    id = db.Column(db.Integer, primary_key=True)
    subject_id = db.Column(db.Integer, db.ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False, index=True)
    name = db.Column(db.String(160), nullable=False)
    description = db.Column(db.String(500), nullable=False, default="")
    subject = db.relationship("Subject", back_populates="topics")

    def to_dict(self):
        return {"id": self.id, "subject_id": self.subject_id, "name": self.name, "description": self.description}


class TeacherProfile(db.Model):
    __tablename__ = "teacher_profiles"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True)
    biography = db.Column(db.Text, nullable=False, default="")
    qualifications = db.Column(db.String(500), nullable=False, default="")
    experience_years = db.Column(db.Integer, nullable=False, default=0)
    profile_image_url = db.Column(db.String(500))
    rating = db.Column(db.Float, nullable=False, default=0)
    rating_count = db.Column(db.Integer, nullable=False, default=0)
    is_approved = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    user = db.relationship("User", back_populates="teacher_profile")
    expertise = db.relationship("TeacherExpertise", back_populates="teacher", cascade="all, delete-orphan")
    explanations = db.relationship("TeacherExplanation", back_populates="teacher", cascade="all, delete-orphan")

    def to_dict(self, include_content=False):
        data = {
            "id": self.id, "name": self.user.name, "biography": self.biography, "qualifications": self.qualifications,
            "experience_years": self.experience_years, "profile_image_url": self.profile_image_url,
            "rating": round(self.rating, 1), "rating_count": self.rating_count, "is_approved": self.is_approved,
            "subjects": sorted({item.subject.name for item in self.expertise}),
            "topics": sorted({item.topic.name for item in self.expertise if item.topic}),
            "explanation_count": len(self.explanations),
        }
        if include_content:
            data["explanations"] = [item.to_dict() for item in self.explanations]
        return data


class TeacherExpertise(db.Model):
    __tablename__ = "teacher_expertise"
    __table_args__ = (db.UniqueConstraint("teacher_id", "subject_id", "topic_id", name="uq_teacher_expertise"),)
    id = db.Column(db.Integer, primary_key=True)
    teacher_id = db.Column(db.Integer, db.ForeignKey("teacher_profiles.id", ondelete="CASCADE"), nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False)
    topic_id = db.Column(db.Integer, db.ForeignKey("topics.id", ondelete="SET NULL"))
    teacher = db.relationship("TeacherProfile", back_populates="expertise")
    subject = db.relationship("Subject")
    topic = db.relationship("Topic")


class TeacherExplanation(db.Model):
    __tablename__ = "teacher_explanations"
    id = db.Column(db.Integer, primary_key=True)
    teacher_id = db.Column(db.Integer, db.ForeignKey("teacher_profiles.id", ondelete="CASCADE"), nullable=False, index=True)
    subject_id = db.Column(db.Integer, db.ForeignKey("subjects.id", ondelete="RESTRICT"), nullable=False, index=True)
    topic_id = db.Column(db.Integer, db.ForeignKey("topics.id", ondelete="SET NULL"), index=True)
    title = db.Column(db.String(250), nullable=False)
    description = db.Column(db.Text, nullable=False, default="")
    difficulty_level = db.Column(db.String(20), nullable=False, default="beginner")
    target_student_level = db.Column(db.String(80), nullable=False, default="Undergraduate")
    content_type = db.Column(db.String(30), nullable=False, default="explanation")
    media_url = db.Column(db.String(500))
    material_url = db.Column(db.String(500))
    thumbnail_url = db.Column(db.String(500))
    keywords = db.Column(db.String(500), nullable=False, default="")
    duration_minutes = db.Column(db.Integer, nullable=False, default=0)
    rating = db.Column(db.Float, nullable=False, default=0)
    view_count = db.Column(db.Integer, nullable=False, default=0)
    completion_rate = db.Column(db.Float, nullable=False, default=0)
    is_published = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    teacher = db.relationship("TeacherProfile", back_populates="explanations")
    subject = db.relationship("Subject")
    topic = db.relationship("Topic")

    def to_dict(self):
        return {
            "id": self.id, "teacher_id": self.teacher_id, "teacher_name": self.teacher.user.name,
            "subject_id": self.subject_id, "subject": self.subject.name, "topic_id": self.topic_id,
            "topic": self.topic.name if self.topic else "", "title": self.title, "description": self.description,
            "difficulty_level": self.difficulty_level, "target_student_level": self.target_student_level,
            "content_type": self.content_type, "media_url": self.media_url, "material_url": self.material_url,
            "thumbnail_url": self.thumbnail_url, "keywords": [term.strip() for term in self.keywords.split(",") if term.strip()],
            "duration_minutes": self.duration_minutes, "rating": round(self.rating, 1), "view_count": self.view_count,
            "completion_rate": round(self.completion_rate, 1), "is_published": self.is_published, "created_at": self.created_at.isoformat(),
        }


class Document(db.Model):
    __tablename__ = "documents"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    filename = db.Column(db.String(255), nullable=False)
    storage_url = db.Column(db.String(500))
    file_type = db.Column(db.String(20), nullable=False, default="text")
    extracted_text = db.Column(db.Text, nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey("subjects.id", ondelete="SET NULL"))
    topic_id = db.Column(db.Integer, db.ForeignKey("topics.id", ondelete="SET NULL"))
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    user = db.relationship("User", back_populates="documents")
    subject = db.relationship("Subject")
    topic = db.relationship("Topic")
    analysis_results = db.relationship("AnalysisResult", back_populates="document", cascade="all, delete-orphan")
    questions = db.relationship("StudyQuestion", back_populates="document", cascade="all, delete-orphan")

    def to_dict(self, include_text=False):
        data = {"id": self.id, "filename": self.filename, "storage_url": self.storage_url, "file_type": self.file_type, "subject": self.subject.name if self.subject else None, "topic": self.topic.name if self.topic else None, "created_at": self.created_at.isoformat()}
        if include_text:
            data["extracted_text"] = self.extracted_text
        return data


class VideoUpload(db.Model):
    __tablename__ = "video_uploads"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    original_filename = db.Column(db.String(255), nullable=False)
    storage_key = db.Column(db.String(500), nullable=False, unique=True)
    file_size = db.Column(db.BigInteger, nullable=False)
    mime_type = db.Column(db.String(100), nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey("subjects.id", ondelete="SET NULL"), index=True)
    topic_id = db.Column(db.Integer, db.ForeignKey("topics.id", ondelete="SET NULL"), index=True)
    status = db.Column(db.String(20), nullable=False, default="draft")
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    user = db.relationship("User", back_populates="videos")
    subject = db.relationship("Subject")
    topic = db.relationship("Topic")
    def to_dict(self):
        return {"id": self.id, "filename": self.original_filename, "file_size": self.file_size, "mime_type": self.mime_type, "subject_id": self.subject_id, "subject": self.subject.name if self.subject else None, "topic_id": self.topic_id, "topic": self.topic.name if self.topic else None, "status": self.status, "uploaded_at": self.created_at.isoformat()}


class AnalysisResult(db.Model):
    __tablename__ = "analysis_results"
    id = db.Column(db.Integer, primary_key=True)
    document_id = db.Column(db.Integer, db.ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    ai_probability = db.Column(db.Float, nullable=False)
    human_probability = db.Column(db.Float, nullable=False)
    summary = db.Column(db.Text, nullable=False)
    key_points_json = db.Column(db.JSON, nullable=False, default=list)
    keywords_json = db.Column(db.JSON, nullable=False, default=list)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    document = db.relationship("Document", back_populates="analysis_results")


class StudyQuestion(db.Model):
    __tablename__ = "study_questions"
    id = db.Column(db.Integer, primary_key=True)
    document_id = db.Column(db.Integer, db.ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    topic_id = db.Column(db.Integer, db.ForeignKey("topics.id", ondelete="SET NULL"))
    question = db.Column(db.Text, nullable=False)
    question_type = db.Column(db.String(30), nullable=False, default="short_answer")
    options_json = db.Column(db.JSON, nullable=False, default=list)
    correct_answer = db.Column(db.Text, nullable=False)
    explanation = db.Column(db.Text, nullable=False, default="")
    document = db.relationship("Document", back_populates="questions")
    topic = db.relationship("Topic")

    def to_dict(self, include_answer=False):
        data = {"id": self.id, "question": self.question, "question_type": self.question_type, "options": self.options_json, "explanation": self.explanation}
        if include_answer:
            data["correct_answer"] = self.correct_answer
        return data


class StudentAnswer(db.Model):
    __tablename__ = "student_answers"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    question_id = db.Column(db.Integer, db.ForeignKey("study_questions.id", ondelete="CASCADE"), nullable=False, index=True)
    answer = db.Column(db.Text, nullable=False)
    is_correct = db.Column(db.Boolean, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)


class LearningProfile(db.Model):
    __tablename__ = "learning_profiles"
    __table_args__ = (db.UniqueConstraint("user_id", "subject_id", "topic_id", name="uq_learning_profile_scope"),)
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    subject_id = db.Column(db.Integer, db.ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False)
    topic_id = db.Column(db.Integer, db.ForeignKey("topics.id", ondelete="CASCADE"), nullable=False)
    performance_score = db.Column(db.Float, nullable=False, default=0)
    weakness_score = db.Column(db.Float, nullable=False, default=100)
    attempts = db.Column(db.Integer, nullable=False, default=0)
    explanation_requests = db.Column(db.Integer, nullable=False, default=0)
    updated_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)
    subject = db.relationship("Subject")
    topic = db.relationship("Topic")

    def to_dict(self):
        return {"id": self.id, "subject_id": self.subject_id, "subject": self.subject.name, "topic_id": self.topic_id, "topic": self.topic.name, "performance_score": round(self.performance_score, 1), "weakness_score": round(self.weakness_score, 1), "attempts": self.attempts, "explanation_requests": self.explanation_requests, "updated_at": self.updated_at.isoformat()}


class TeacherRecommendation(db.Model):
    __tablename__ = "teacher_recommendations"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    teacher_id = db.Column(db.Integer, db.ForeignKey("teacher_profiles.id", ondelete="CASCADE"), nullable=False)
    explanation_id = db.Column(db.Integer, db.ForeignKey("teacher_explanations.id", ondelete="CASCADE"), nullable=False)
    learning_profile_id = db.Column(db.Integer, db.ForeignKey("learning_profiles.id", ondelete="SET NULL"))
    recommendation_score = db.Column(db.Float, nullable=False)
    recommendation_reason = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    teacher = db.relationship("TeacherProfile")
    explanation = db.relationship("TeacherExplanation")
    learning_profile = db.relationship("LearningProfile")


class LearningHistory(db.Model):
    __tablename__ = "learning_history"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    explanation_id = db.Column(db.Integer, db.ForeignKey("teacher_explanations.id", ondelete="CASCADE"))
    content_type = db.Column(db.String(30), nullable=False, default="explanation")
    completion_percentage = db.Column(db.Float, nullable=False, default=0)
    viewed_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    explanation = db.relationship("TeacherExplanation")


class SavedContent(db.Model):
    __tablename__ = "saved_content"
    __table_args__ = (db.UniqueConstraint("user_id", "explanation_id", name="uq_saved_content"),)
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    explanation_id = db.Column(db.Integer, db.ForeignKey("teacher_explanations.id", ondelete="CASCADE"), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
