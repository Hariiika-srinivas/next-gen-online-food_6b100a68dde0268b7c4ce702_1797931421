from dataclasses import dataclass, field

from app.models.user import utcnow_iso


@dataclass
class RevokedToken:
    jti: str = ""
    revoked_at: str = field(default_factory=utcnow_iso)

    def to_item(self) -> dict:
        return {"jti": str(self.jti), "revoked_at": self.revoked_at or utcnow_iso()}

    @classmethod
    def from_item(cls, item: dict) -> "RevokedToken":
        return cls(jti=str(item.get("jti") or ""), revoked_at=str(item.get("revoked_at") or ""))
