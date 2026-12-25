__all__ = [
    "ApiError",
    "current_user",
    "roles_required",
    "require_fields",
    "validate_email",
    "validate_password",
    "validate_positive_int",
    "validate_non_negative_number",
    "validate_entity_id",
]


def __getattr__(name):
    if name in {"current_user", "roles_required"}:
        from app.utils import auth_decorators
        return getattr(auth_decorators, name)

    if name == "ApiError":
        from app.utils.errors import ApiError
        return ApiError

    if name in {
        "require_fields",
        "validate_email",
        "validate_password",
        "validate_positive_int",
        "validate_non_negative_number",
        "validate_entity_id",
    }:
        from app.utils import validators
        return getattr(validators, name)

    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
