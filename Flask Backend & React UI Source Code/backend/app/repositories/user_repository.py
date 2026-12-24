from app.extensions import db
from app.models import RevokedToken, User
from app.repositories.base import BaseRepository


class UserRepository(BaseRepository):
    def get_by_id(self, user_id: int) -> User | None:
        return db.session.get(User, user_id)

    def get_by_email(self, email: str) -> User | None:
        return User.query.filter_by(email=email.strip().lower()).first()

    def create(self, **kwargs) -> User:
        password = kwargs.pop("password")
        user = User(**kwargs)
        user.set_password(password)
        return self.save(user)

    def revoke_token(self, jti: str) -> RevokedToken:
        existing = RevokedToken.query.filter_by(jti=jti).first()
        if existing:
            return existing
        token = RevokedToken(jti=jti)
        return self.save(token)
