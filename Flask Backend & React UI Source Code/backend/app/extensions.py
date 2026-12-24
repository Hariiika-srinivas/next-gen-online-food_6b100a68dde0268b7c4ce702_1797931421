from flask_cors import CORS
from flask_jwt_extended import JWTManager
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()
jwt = JWTManager()
cors = CORS()


@jwt.token_in_blocklist_loader
def check_if_token_revoked(_jwt_header, jwt_payload) -> bool:
    from app.models.revoked_token import RevokedToken

    jti = jwt_payload.get("jti")
    if not jti:
        return True
    return db.session.query(RevokedToken.id).filter_by(jti=jti).first() is not None
