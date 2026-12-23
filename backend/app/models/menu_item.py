from app.extensions import db
from app.models.user import utcnow
from app.utils.availability import evaluate_dish_availability, parse_availability_schedule


class MenuItem(db.Model):
    __tablename__ = "menu_items"

    id = db.Column(db.Integer, primary_key=True)
    restaurant_id = db.Column(
        db.Integer,
        db.ForeignKey("restaurants.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name = db.Column(db.String(140), nullable=False)
    category = db.Column(db.String(64), nullable=False, index=True)
    cuisine = db.Column(db.String(80), nullable=False, default="Indian")
    cuisine_origin = db.Column(db.String(24), nullable=False, default="INDIAN", index=True)
    region = db.Column(db.String(64), nullable=False, default="North Indian", index=True)
    spice_level = db.Column(db.String(24), nullable=False, default="Medium")
    portion_info = db.Column(db.String(100), nullable=False, default="Serves 1")
    tags = db.Column(db.String(200), nullable=False, default="")
    is_trending = db.Column(db.Boolean, nullable=False, default=False)
    description = db.Column(db.Text, nullable=False, default="")
    ingredients = db.Column(db.Text, nullable=False, default="")
    price = db.Column(db.Numeric(10, 2), nullable=False)
    image_url = db.Column(db.String(400), nullable=False, default="")
    is_veg = db.Column(db.Boolean, nullable=False, default=False)
    is_available = db.Column(db.Boolean, nullable=False, default=True)
    availability_schedule = db.Column(db.Text, nullable=False, default="")
    prep_minutes = db.Column(db.Integer, nullable=False, default=20)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = db.Column(
        db.DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )

    __table_args__ = (
        db.UniqueConstraint("restaurant_id", "name", name="uq_restaurant_menu_item_name"),
    )

    restaurant = db.relationship("Restaurant", back_populates="menu_items")

    def to_dict(self) -> dict:
        schedule_windows = parse_availability_schedule(self.availability_schedule)
        availability = evaluate_dish_availability(
            item_is_available=bool(self.is_available),
            item_schedule=schedule_windows,
            restaurant_is_open=bool(self.restaurant.is_open) if self.restaurant else True,
            restaurant_timezone=(self.restaurant.timezone if self.restaurant else "Asia/Kolkata"),
            restaurant_open_time=(self.restaurant.open_time if self.restaurant else "07:00"),
            restaurant_close_time=(self.restaurant.close_time if self.restaurant else "23:00"),
            restaurant_operating_days=(
                self.restaurant.operating_days if self.restaurant else "mon,tue,wed,thu,fri,sat,sun"
            ),
        )
        return {
            "id": self.id,
            "restaurantId": self.restaurant_id,
            "restaurantName": self.restaurant.name if self.restaurant else None,
            "restaurantRating": round(float(self.restaurant.rating), 1) if self.restaurant else 4.5,
            "name": self.name,
            "category": self.category,
            "cuisine": self.cuisine,
            "cuisineOrigin": self.cuisine_origin,
            "region": self.region,
            "spiceLevel": self.spice_level,
            "portionInfo": self.portion_info,
            "tags": [t.strip() for t in (self.tags or "").split(",") if t.strip()],
            "isTrending": bool(self.is_trending),
            "description": self.description,
            "ingredients": self.ingredients or "",
            "price": float(self.price),
            "imageUrl": self.image_url,
            "isVeg": self.is_veg,
            "isAvailable": self.is_available,
            "availabilitySchedule": schedule_windows,
            "availability": availability,
            "prepMinutes": self.prep_minutes,
        }
