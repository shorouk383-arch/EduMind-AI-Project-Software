from pathlib import Path

from flask import Flask, abort, jsonify, redirect, send_from_directory
from flask_cors import CORS
from flask_jwt_extended import get_jwt_identity

from app.config import Config
from app.extensions import db, jwt, migrate
from app.models import TeacherProfile, User
from app.seed import seed_demo_data


def activate_teacher_profiles():
    """Idempotently activate every account whose persisted role is teacher."""
    updated = False
    for teacher in User.query.filter_by(role="teacher").all():
        if teacher.teacher_profile is None:
            db.session.add(TeacherProfile(user_id=teacher.id, is_approved=True))
            updated = True
        elif not teacher.teacher_profile.is_approved:
            teacher.teacher_profile.is_approved = True
            updated = True
    if updated:
        db.session.commit()


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    Path(app.config["UPLOAD_FOLDER"]).mkdir(parents=True, exist_ok=True)

    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    CORS(
        app,
        resources=app.config["CORS_RESOURCES"],
        methods=app.config["CORS_METHODS"],
        allow_headers=app.config["CORS_ALLOW_HEADERS"],
        supports_credentials=app.config["CORS_SUPPORTS_CREDENTIALS"],
        intercept_exceptions=True,
    )

    from app.routes.api import api_bp
    from app.routes.auth_routes import auth_bp

    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(api_bp, url_prefix="/api")

    @app.get("/")
    def frontend_home():
        """Make the local API address lead developers to the running web app."""
        return redirect(app.config["FRONTEND_URL"])

    @app.get("/uploads/<path:filename>")
    def uploads(filename):
        if filename.replace("\\", "/").startswith("videos/"):
            abort(404)
        return send_from_directory(app.config["UPLOAD_FOLDER"], filename)

    @app.get("/api/health")
    def health():
        return jsonify({"success": True, "data": {"status": "ok", "service": "EduMind AI API", "ai_provider": app.config["AI_PROVIDER"]}})

    @jwt.unauthorized_loader
    def missing_token(reason):
        return jsonify({"success": False, "error": {"message": "Authentication is required.", "details": reason}}), 401

    @jwt.invalid_token_loader
    def invalid_token(reason):
        return jsonify({"success": False, "error": {"message": "Your session is invalid.", "details": reason}}), 401

    @app.errorhandler(ValueError)
    def input_error(error):
        return jsonify({"success": False, "error": {"message": str(error)}}), 400

    @app.errorhandler(413)
    def file_size_error(error):
        return jsonify({"success": False, "error": {"message": "The uploaded file exceeds the configured size limit."}}), 413

    @app.errorhandler(404)
    def not_found(error):
        return jsonify({"success": False, "error": {"message": "Endpoint not found."}}), 404

    with app.app_context():
        if app.config["AUTO_CREATE_SCHEMA"]:
            db.create_all()
            seed_demo_data()
        activate_teacher_profiles()
    return app
