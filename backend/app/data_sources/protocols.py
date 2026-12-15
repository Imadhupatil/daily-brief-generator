from typing import Protocol


class DataSource(Protocol):
    def fetch(self, **kwargs) -> dict: ...
