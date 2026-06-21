from __future__ import annotations

import json
from typing import Any

from sqlalchemy.types import UserDefinedType


class Vector(UserDefinedType):
    """Minimal pgvector SQLAlchemy type with SQLite-safe fallback behavior."""

    cache_ok = True

    def __init__(self, dimensions: int) -> None:
        self.dimensions = dimensions

    def get_col_spec(self, **_: Any) -> str:
        return f"vector({self.dimensions})"

    def bind_processor(self, dialect: Any):
        def process(value: list[float] | None) -> str | None:
            if value is None:
                return None
            if dialect.name != "postgresql":
                return json.dumps([float(item) for item in value])
            return "[" + ",".join(f"{float(item):.8f}" for item in value) + "]"

        return process

    def result_processor(self, dialect: Any, coltype: Any):
        def process(value: object) -> list[float] | None:
            if value is None:
                return None
            if isinstance(value, list):
                return [float(item) for item in value]
            if dialect.name != "postgresql":
                return [float(item) for item in json.loads(str(value))]
            text = str(value).strip().strip("[]")
            if not text:
                return []
            return [float(item) for item in text.split(",")]

        return process
