from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
import uuid

from werkzeug.security import check_password_hash, generate_password_hash


class UserRole(str, Enum):
    CUSTOMER = "CUSTOMER"
    RESTAURANT = "RESTAURANT"
    DELIVERY_PARTNER = "DELIVERY_PARTNER"


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def utcnow_iso() -> str:
    return utcnow().isoformat()


def new_entity_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:12]}"


@dataclass
class User:
    id: str = field(default_factory=lambda: new_entity_id("usr"))
    full_name: str = ""
    email: str = ""
    phone: str = ""
    address: str = ""
    password_hash: str = ""
    role: str = UserRole.CUSTOMER.value
    is_demo: bool = False
    account_status: str = "ACTIVE"
    created_at: str = field(default_factory=utcnow_iso)
    updated_at: str = field(default_factory=utcnow_iso)

    def set_password(self, raw_password: str) -> None:
        self.password_hash = generate_password_hash(raw_password, method="pbkdf2:sha256")

    def check_password(self, raw_password: str) -> bool:
        return bool(self.password_hash) and check_password_hash(self.password_hash, raw_password)

    def to_item(self) -> dict:
        return {
            "user_id": str(self.id),
            "name": self.full_name,
            "full_name": self.full_name,
            "email": self.email.strip().lower(),
            "phone": self.phone,
            "address": self.address,
            "password_hash": self.password_hash,
            "role": self.role.strip().upper(),
            "is_demo": bool(self.is_demo),
            "account_status": self.account_status or "ACTIVE",
            "created_at": self.created_at or utcnow_iso(),
            "updated_at": utcnow_iso(),
        }

    @classmethod
    def from_item(cls, item: dict) -> "User":
        return cls(
            id=str(item.get("user_id") or item.get("id") or ""),
            full_name=str(item.get("full_name") or item.get("name") or ""),
            email=str(item.get("email") or "").strip().lower(),
            phone=str(item.get("phone") or ""),
            address=str(item.get("address") or ""),
            password_hash=str(item.get("password_hash") or ""),
            role=str(item.get("role") or UserRole.CUSTOMER.value).upper(),
            is_demo=bool(item.get("is_demo", False)),
            account_status=str(item.get("account_status") or "ACTIVE"),
            created_at=str(item.get("created_at") or ""),
            updated_at=str(item.get("updated_at") or ""),
        )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "fullName": self.full_name,
            "email": self.email,
            "phone": self.phone,
            "address": self.address,
            "role": self.role,
            "isDemo": self.is_demo,
            "createdAt": self.created_at or None,
        }
