from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt, jwt_required

from app.services import AuthService
from app.utils import current_user

auth_bp = Blueprint("auth", __name__)
auth_service = AuthService()


@auth_bp.post("/register")
def register():
    data = request.get_json(silent=True) or {}
    result = auth_service.register(data)
    return jsonify(result), 201


@auth_bp.post("/login")
def login():
    data = request.get_json(silent=True) or {}
    result = auth_service.login(data)
    return jsonify(result), 200


@auth_bp.post("/logout")
@jwt_required()
def logout():
    jti = get_jwt().get("jti", "")
    auth_service.logout(jti)
    return jsonify({"message": "Logged out successfully"}), 200


@auth_bp.get("/me")
@jwt_required()
def me():
    return jsonify({"user": current_user().to_dict()}), 200


@auth_bp.put("/me")
@jwt_required()
def update_me():
    data = request.get_json(silent=True) or {}
    user = auth_service.update_profile(current_user(), data)
    return jsonify({"user": user.to_dict()}), 200
