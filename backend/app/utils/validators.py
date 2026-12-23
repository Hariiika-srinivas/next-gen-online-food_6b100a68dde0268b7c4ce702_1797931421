import re
from decimal import Decimal, InvalidOperation

from app.utils.errors import ApiError

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def require_fields(data: dict, fields: list[str]) -> None:
    if not isinstance(data, dict):
        raise ApiError("Request body must be a valid JSON object", 400)
    missing = [field for field in fields if data.get(field) is None or str(data.get(field)).strip() == ""]
    if missing:
        raise ApiError(f"Missing required fields: {', '.join(missing)}", 400)


def validate_email(email: str) -> str:
    normalized = str(email or "").strip().lower()
    if not EMAIL_REGEX.match(normalized):
        raise ApiError("Please provide a valid email address", 400)
    return normalized


def validate_password(password: str) -> str:
    raw = str(password or "")
    if len(raw) < 8:
        raise ApiError("Password must be at least 8 characters long", 400)
    return raw


def validate_positive_int(value, field_name: str = "value", max_value: int = 100) -> int:
    try:
        num = int(value)
    except (TypeError, ValueError) as exc:
        raise ApiError(f"{field_name} must be a whole number", 400) from exc
    if num < 1 or num > max_value:
        raise ApiError(f"{field_name} must be between 1 and {max_value}", 400)
    return num


def validate_non_negative_number(value, field_name: str = "price") -> Decimal:
    try:
        dec = Decimal(str(value)).quantize(Decimal("0.01"))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise ApiError(f"{field_name} must be a valid number", 400) from exc
    if dec < Decimal("0.00"):
        raise ApiError(f"{field_name} cannot be negative", 400)
    return dec
