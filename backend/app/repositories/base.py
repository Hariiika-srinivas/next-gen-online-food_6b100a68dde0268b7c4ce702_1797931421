from app.extensions import db


class BaseRepository:
    """Base repository abstraction so Milestone 2 can swap SQLAlchemy for DynamoDB."""

    def save(self, entity):
        db.session.add(entity)
        db.session.commit()
        return entity

    def delete(self, entity) -> None:
        db.session.delete(entity)
        db.session.commit()
