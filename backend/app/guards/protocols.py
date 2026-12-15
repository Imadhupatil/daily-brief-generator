from typing import Protocol


class SchemaGuard(Protocol):
    def validate(self, prompt: str) -> dict: ...
