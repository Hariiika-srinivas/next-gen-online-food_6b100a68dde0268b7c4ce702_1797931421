from __future__ import annotations

from functools import wraps
from flask_jwt_extended import get_jwt_identity, verify_jwt_in_request

from app.models import User, UserRole
from app.repositories import UserRepository
from app.utils.errors import ApiError

_user_repo = UserRepository()


def current_user() -> User:
    identity = get_jwt_identity()
    if identity is None:
        raise ApiError("Authentication required", 401)
    user = _user_repo.get_by_id(str(identity))
    if not user:
        raise ApiError("User account not found", 401)
    return user


def roles_required(*allowed_roles: UserRole | str):
    allowed = {r.value if isinstance(r, UserRole) else str(r) for r in allowed_roles}

    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            verify_jwt_in_request()
            user = current_user()
            if user.role not in allowed:
                raise ApiError("You do not have permission to access this resource", 403)
            return fn(*args, **kwargs)

        return wrapper

    return decorator
