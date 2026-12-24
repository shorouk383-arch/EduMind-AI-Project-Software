"""First-run academic catalogue, with optional sample accounts for development only."""

from flask import current_app

from app.extensions import db
from app.models import Subject, Topic, User


DEMO_COURSES = {
    "Programming Fundamentals": ["Variables and Data Types", "Conditions", "Loops", "Functions"],
    "Database Systems": ["SQL Queries", "Primary and Foreign Keys", "Database Normalization"],
    "Web Development": ["HTML Basics", "CSS Fundamentals", "JavaScript Basics"],
    "Mathematics I": ["Algebra", "Equations", "Functions"],
    "English Language": ["Grammar", "Academic Writing", "Reading Comprehension"],
}


def _user(name, email, role, level="Undergraduate"):
    user = User(name=name, email=email, role=role, academic_level=level)
    user.set_password("DemoPass123!")
    db.session.add(user)
    return user


def seed_demo_data():
    for course_name, topic_names in DEMO_COURSES.items():
        subject = Subject.query.filter_by(name=course_name).first()
        if subject is None:
            subject = Subject(name=course_name, description=f"Sample academic course: {course_name}.")
            db.session.add(subject)
            db.session.flush()
        existing_topics = {topic.name for topic in subject.topics}
        for topic_name in topic_names:
            if topic_name not in existing_topics:
                db.session.add(Topic(subject_id=subject.id, name=topic_name, description=f"Academic lesson topic: {topic_name}."))
    db.session.flush()

    # A real administrator is bootstrapped only from deployment secrets, never hard-coded.
    admin_email = current_app.config["ADMIN_EMAIL"]
    admin_password = current_app.config["ADMIN_PASSWORD"]
    if admin_email and admin_password:
        admin = _user(current_app.config["ADMIN_NAME"] or "EduMind Administrator", admin_email, "admin")
        admin.set_password(admin_password)
        db.session.add(admin)
    db.session.commit()

