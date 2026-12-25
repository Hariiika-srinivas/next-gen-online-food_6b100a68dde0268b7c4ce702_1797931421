from __future__ import annotations

from app.models import RevokedToken, User
from app.repositories.base import BaseRepository


class UserRepository(BaseRepository):
    def get_by_id(self, user_id: str) -> User | None:
        item = self.store.get_user(str(user_id))
        return User.from_item(item) if item else None

    def get_by_email(self, email: str) -> User | None:
        item = self.store.get_user_by_email(email.strip().lower())
        return User.from_item(item) if item else None

    def create(self, **kwargs) -> User:
        password = kwargs.pop("password")
        user = User(**kwargs)
        user.set_password(password)
        return self.save(user)

    def save(self, user: User) -> User:
        saved = self.store.put_user(user.to_item())
        return User.from_item(saved)

    def revoke_token(self, jti: str) -> RevokedToken:
        saved = self.store.revoke_token(str(jti))
        return RevokedToken.from_item(saved)

    def is_token_revoked(self, jti: str) -> bool:
        return self.store.is_token_revoked(str(jti))
