from flask_cors import CORS
from flask_jwt_extended import JWTManager

jwt = JWTManager()
cors = CORS()


@jwt.token_in_blocklist_loader
def check_if_token_revoked(_jwt_header, jwt_payload) -> bool:
    from app.services.dynamodb_bridge import get_nosql_store

    jti = jwt_payload.get("jti")
    if not jti:
        return True
    # Checked directly against nextgen_food_revoked_tokens (DynamoDB in production,
    # DynamoDBLocalMockStore in isolated test/dev mock mode). Exceptions propagate
    # so requests fail closed with HTTP 503 rather than bypassing revocation checks.
    return get_nosql_store().is_token_revoked(str(jti))
