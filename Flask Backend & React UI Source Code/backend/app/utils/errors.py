from __future__ import annotations

class ApiError(Exception):
    def __init__(self, message: str, status_code: int = 400, payload: dict | None = None):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.payload = payload or {}

    def to_dict(self) -> dict:
        data = {"error": self.message}
        data.update(self.payload)
        return data
