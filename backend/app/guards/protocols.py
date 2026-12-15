from typing import Protocol, Tuple


class SchemaGuard(Protocol):
    def validate(self, prompt: str) -> dict: ...


class ContentGuard(Protocol):
    def check(self, text: str) -> Tuple[bool, str]: ...
