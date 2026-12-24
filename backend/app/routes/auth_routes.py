import smtplib

from flask import Blueprint, current_app, jsonify, request
from flask_jwt_extended import create_access_token, jwt_required
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from app.auth import current_user
from app.extensions import db
from app.models import LearningHistory, LearningProfile, SavedContent, StudentAnswer, TeacherProfile, TeacherRecommendation, User
from app.services.email_service import send_password_reset_email


auth_bp = Blueprint("auth", __name__)


def success(data, status=200):
    return jsonify({"success": True, "data": data}), status


def reset_serializer():
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt="edumind-password-reset")


@auth_bp.post("/register")
def register():
    payload = request.get_json(silent=True) or {}
    name = (payload.get("name") or "").strip()
    email = (payload.get("email") or "").strip().lower()
    password = payload.get("password") or ""
    role = payload.get("role", "student").lower()
    if not name or not email or "@" not in email:
        raise ValueError("Enter a valid name and email address.")
    if len(password) < 8:
        raise ValueError("Password must contain at least 8 characters.")
    if role not in {"student", "teacher"}:
        raise ValueError("Only student or teacher registration is allowed.")
    if User.query.filter_by(email=email).first():
        raise ValueError("An account already exists for this email address.")
    user = User(name=name, email=email, role=role, academic_level=payload.get("academic_level") or "Undergraduate")
    user.set_password(password)
    db.session.add(user)
    db.session.flush()
    if role == "teacher":
        db.session.add(TeacherProfile(user_id=user.id, biography=payload.get("biography") or "", qualifications=payload.get("qualifications") or "", is_approved=True))
    db.session.commit()
    return success({"user": user.to_dict(), "message": "Account created."}, 201)


@auth_bp.post("/login")
def login():
    payload = request.get_json(silent=True) or {}
    email = (payload.get("email") or "").strip().lower()
    user = User.query.filter_by(email=email).first()
    if user is None or not user.verify_password(payload.get("password") or ""):
        return jsonify({"success": False, "error": {"message": "Incorrect email or password."}}), 401
    if user.role == "teacher" and user.teacher_profile and not user.teacher_profile.is_approved:
        user.teacher_profile.is_approved = True
        db.session.commit()
    # Keep the role claim for clients that already read it, but server-side
    # authorization always resolves the role from the database.
    token = create_access_token(identity=str(user.id), additional_claims={"role": user.role})
    return success({"access_token": token, "user": user.to_dict()})


@auth_bp.post("/forgot-password")
def forgot_password():
    email = (request.get_json(silent=True) or {}).get("email", "").strip().lower()
    if not email or "@" not in email:
        raise ValueError("Enter a valid email address.")
    user = User.query.filter_by(email=email).first()
    if user:
        token = reset_serializer().dumps({"user_id": user.id})
        reset_url = f"{current_app.config['FRONTEND_URL']}/reset-password?token={token}"
        try:
            send_password_reset_email(user.email, reset_url)
        except (OSError, smtplib.SMTPException):
            current_app.logger.exception("Could not send password reset email")
    # Keep this response identical for all addresses so accounts cannot be enumerated.
    return success({"message": "If this email has an EduMind account, a password reset link has been sent."})


@auth_bp.post("/reset-password")
def reset_password():
    payload = request.get_json(silent=True) or {}
    password = payload.get("password") or ""
    if len(password) < 8:
        raise ValueError("Password must contain at least 8 characters.")
    try:
        data = reset_serializer().loads(payload.get("token") or "", max_age=current_app.config["RESET_TOKEN_MAX_AGE"])
    except (BadSignature, SignatureExpired):
        return jsonify({"success": False, "error": {"message": "This password reset link is invalid or has expired."}}), 400
    user = db.session.get(User, data.get("user_id"))
    if user is None:
        return jsonify({"success": False, "error": {"message": "This password reset link is invalid or has expired."}}), 400
    user.set_password(password)
    db.session.commit()
    return success({"message": "Your password has been reset. You can now sign in."})


@auth_bp.get("/me")
@jwt_required()
def me():
    return success({"user": current_user().to_dict()})


@auth_bp.put("/me")
@jwt_required()
def update_me():
    user = current_user()
    payload = request.get_json(silent=True) or {}
    if "name" in payload:
        name = (payload.get("name") or "").strip()
        if not name or len(name) > 120:
            raise ValueError("Enter a name with no more than 120 characters.")
        user.name = name
    if "academic_level" in payload:
        academic_level = (payload.get("academic_level") or "").strip()
        if not academic_level or len(academic_level) > 80:
            raise ValueError("Enter a valid academic level.")
        user.academic_level = academic_level
    if "recovery_email" in payload:
        recovery_email = (payload.get("recovery_email") or "").strip().lower()
        if recovery_email and ("@" not in recovery_email or len(recovery_email) > 255):
            raise ValueError("Enter a valid recovery email address.")
        user.recovery_email = recovery_email or None
    if "email_preferences" in payload:
        preferences = payload.get("email_preferences")
        if not isinstance(preferences, dict):
            raise ValueError("Email preferences must be valid settings.")
        allowed = {"product_updates", "learning_reminders", "teacher_activity"}
        user.email_preferences = {key: bool(preferences[key]) for key in allowed if key in preferences}
    if "profile_preferences" in payload:
        preferences = payload.get("profile_preferences")
        if not isinstance(preferences, dict):
            raise ValueError("Profile preferences must be valid settings.")
        primary_goal = (preferences.get("primary_goal") or "").strip()
        graduation_year = (preferences.get("graduation_year") or "").strip()
        if primary_goal and len(primary_goal) > 100:
            raise ValueError("Your primary goal is too long.")
        if graduation_year and (not graduation_year.isdigit() or not 2000 <= int(graduation_year) <= 2100):
            raise ValueError("Enter a graduation year between 2000 and 2100.")
        user.profile_preferences = {"primary_goal": primary_goal, "graduation_year": graduation_year}
    db.session.commit()
    return success({"user": user.to_dict()})


@auth_bp.put("/me/password")
@jwt_required()
def change_password():
    user = current_user()
    payload = request.get_json(silent=True) or {}
    current_password = payload.get("current_password") or ""
    new_password = payload.get("new_password") or ""
    if not user.verify_password(current_password):
        return jsonify({"success": False, "error": {"message": "Your current password is incorrect."}}), 400
    if len(new_password) < 8:
        raise ValueError("Password must contain at least 8 characters.")
    if user.verify_password(new_password):
        raise ValueError("Choose a password you have not used for this account.")
    user.set_password(new_password)
    db.session.commit()
    return success({"message": "Your password has been changed."})


@auth_bp.delete("/me")
@jwt_required()
def delete_me():
    user = current_user()
    payload = request.get_json(silent=True) or {}
    if payload.get("confirmation") != "DELETE":
        raise ValueError('Type DELETE to confirm account deletion.')
    if not user.verify_password(payload.get("current_password") or ""):
        return jsonify({"success": False, "error": {"message": "Your current password is incorrect."}}), 400
    # Not every user-owned model has an ORM relationship on User. Delete those
    # rows explicitly so SQLite and production databases both remove learning
    # data before the user record is removed.
    for model in (StudentAnswer, LearningProfile, TeacherRecommendation, LearningHistory, SavedContent):
        model.query.filter_by(user_id=user.id).delete(synchronize_session=False)
    db.session.delete(user)
    db.session.commit()
    return success({"message": "Your account has been deleted."})
