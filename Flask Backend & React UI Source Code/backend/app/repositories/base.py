from app.services.dynamodb_bridge import FoodDeliveryStore, get_nosql_store


class BaseRepository:
    """Base DynamoDB repository delegating all persistence to FoodDeliveryStore."""

    @property
    def store(self) -> FoodDeliveryStore:
        return get_nosql_store()
