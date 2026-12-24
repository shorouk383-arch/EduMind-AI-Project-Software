from functools import wraps

from flask import jsonify
from flask_jwt_extended import get_jwt_identity, verify_jwt_in_request

from app.extensions import db
from app.models import User


def api_error(message, status=400):
    return jsonify({"success": False, "error": {"message": message}}), status


def current_user():
    identity = get_jwt_identity()
    return db.session.get(User, int(identity)) if identity else None


def roles_required(*roles):
    """JWT protection plus a database-backed role boundary for protected routes."""

    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            verify_jwt_in_request()
            user = current_user()
            if user is None:
                return api_error("Your account no longer exists.", 401)
            # JWT claims are client-carried session data. Authorization always uses
            # the current persisted role so stale or forged role claims cannot grant access.
            if user.role not in roles:
                return api_error("You do not have permission to access this resource.", 403)
            return view(*args, **kwargs)

        return wrapped

    return decorator
