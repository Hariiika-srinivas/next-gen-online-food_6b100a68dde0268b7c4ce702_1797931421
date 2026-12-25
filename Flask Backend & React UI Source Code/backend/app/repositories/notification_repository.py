from app.models import Notification
from app.repositories.base import BaseRepository


class NotificationRepository(BaseRepository):
    def save(self, notification: Notification) -> Notification:
        saved = self.store.put_notification(notification.to_item())
        return Notification.from_item(saved)

    def list_by_order(self, order_id: str) -> list[Notification]:
        rows = self.store.list_notifications_by_order(str(order_id))
        notes = [Notification.from_item(row) for row in rows]
        notes.sort(key=lambda n: n.created_at or "", reverse=True)
        return notes

    def list_by_role(self, recipient_role: str, limit: int = 50) -> list[Notification]:
        rows = self.store.list_notifications_by_role(recipient_role.strip().upper())
        notes = [Notification.from_item(row) for row in rows]
        notes.sort(key=lambda n: n.created_at or "", reverse=True)
        return notes[:limit]
