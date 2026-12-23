from app.extensions import db
from app.models.user import utcnow


class Restaurant(db.Model):
    __tablename__ = "restaurants"

    id = db.Column(db.Integer, primary_key=True)
    owner_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name = db.Column(db.String(140), nullable=False, unique=True)
    cuisine = db.Column(db.String(80), nullable=False, index=True)
    cuisine_origin = db.Column(db.String(24), nullable=False, default="INDIAN", index=True)
    region = db.Column(db.String(64), nullable=False, default="North Indian", index=True)
    country_or_state = db.Column(db.String(80), nullable=False, default="India")
    description = db.Column(db.Text, nullable=False, default="")
    address = db.Column(db.String(300), nullable=False)
    phone = db.Column(db.String(40), nullable=False, default="")
    image_url = db.Column(db.String(400), nullable=False, default="")
    rating = db.Column(db.Float, nullable=False, default=4.5)
    delivery_time_mins = db.Column(db.Integer, nullable=False, default=30)
    is_open = db.Column(db.Boolean, nullable=False, default=True)
    timezone = db.Column(db.String(64), nullable=False, default="Asia/Kolkata")
    open_time = db.Column(db.String(8), nullable=False, default="07:00")
    close_time = db.Column(db.String(8), nullable=False, default="23:00")
    operating_days = db.Column(db.String(40), nullable=False, default="mon,tue,wed,thu,fri,sat,sun")
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = db.Column(
        db.DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )

    owner = db.relationship("User", back_populates="restaurants")
    menu_items = db.relationship(
        "MenuItem", back_populates="restaurant", cascade="all, delete-orphan", lazy="select"
    )
    orders = db.relationship("Order", back_populates="restaurant", lazy="select")

    def to_dict(self, include_menu: bool = False) -> dict:
        payload = {
            "id": self.id,
            "ownerId": self.owner_id,
            "name": self.name,
            "cuisine": self.cuisine,
            "cuisineOrigin": self.cuisine_origin,
            "region": self.region,
            "countryOrState": self.country_or_state,
            "description": self.description,
            "address": self.address,
            "phone": self.phone,
            "imageUrl": self.image_url,
            "rating": round(float(self.rating), 1),
            "deliveryTimeMins": self.delivery_time_mins,
            "isOpen": self.is_open,
            "timezone": self.timezone or "Asia/Kolkata",
            "openTime": self.open_time or "07:00",
            "closeTime": self.close_time or "23:00",
            "operatingDays": [d.strip() for d in (self.operating_days or "mon,tue,wed,thu,fri,sat,sun").split(",") if d.strip()],
            "menuCount": len(self.menu_items) if self.menu_items is not None else 0,
            "createdAt": self.created_at.isoformat() if self.created_at else None,
        }
        if include_menu:
            payload["menuItems"] = [item.to_dict() for item in self.menu_items]
        return payload
