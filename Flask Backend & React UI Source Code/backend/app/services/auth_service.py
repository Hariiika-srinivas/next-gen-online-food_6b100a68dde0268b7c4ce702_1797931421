from flask_jwt_extended import create_access_token

from app.models import Restaurant, User, UserRole
from app.repositories import RestaurantRepository, UserRepository
from app.utils import ApiError, require_fields, validate_email, validate_password


class AuthService:
    def __init__(self):
        self.users = UserRepository()
        self.restaurants = RestaurantRepository()

    def register(self, data: dict) -> dict:
        require_fields(data, ["fullName", "email", "password", "role"])
        full_name = str(data["fullName"]).strip()
        email = validate_email(data["email"])
        password = validate_password(data["password"])
        role_raw = str(data["role"]).strip().upper()
        phone = str(data.get("phone", "")).strip()
        address = str(data.get("address", "")).strip()

        valid_roles = {role.value for role in UserRole}
        if role_raw not in valid_roles:
            raise ApiError(
                f"Invalid role. Choose one of: {', '.join(sorted(valid_roles))}", 400
            )

        if self.users.get_by_email(email):
            raise ApiError("An account with this email already exists", 409)

        user = self.users.create(
            full_name=full_name,
            email=email,
            phone=phone,
            address=address,
            password=password,
            role=role_raw,
        )

        # Automatically provision an initial restaurant profile for new restaurant accounts
        if role_raw == UserRole.RESTAURANT.value:
            restaurant_name = str(data.get("restaurantName") or f"{full_name}'s Kitchen").strip()
            cuisine = str(data.get("cuisine") or "Multi-Cuisine").strip()
            rest_address = address or "Main Street, Downtown"
            restaurant = Restaurant(
                owner_id=user.id,
                name=restaurant_name,
                cuisine=cuisine,
                description="Freshly prepared dishes delivered straight to your door.",
                address=rest_address,
                phone=phone,
                rating=4.6,
                delivery_time_mins=30,
                is_open=True,
            )
            self.restaurants.save(restaurant)

        token = create_access_token(
            identity=str(user.id), additional_claims={"role": user.role, "email": user.email}
        )
        return {"token": token, "user": user.to_dict()}

    def login(self, data: dict) -> dict:
        require_fields(data, ["email", "password"])
        email = validate_email(data["email"])
        password = str(data["password"])

        user = self.users.get_by_email(email)
        if not user or not user.check_password(password):
            raise ApiError("Invalid email or password", 401)

        token = create_access_token(
            identity=str(user.id), additional_claims={"role": user.role, "email": user.email}
        )
        return {"token": token, "user": user.to_dict()}

    def logout(self, jti: str) -> None:
        self.users.revoke_token(jti)

    def update_profile(self, user: User, data: dict) -> User:
        if "fullName" in data and str(data["fullName"]).strip():
            user.full_name = str(data["fullName"]).strip()
        if "phone" in data:
            user.phone = str(data["phone"]).strip()
        if "address" in data:
            user.address = str(data["address"]).strip()
        return self.users.save(user)
