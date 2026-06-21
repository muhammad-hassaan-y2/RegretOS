from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, field_validator


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    email: EmailStr
    created_at: datetime

    @field_validator("created_at", mode="before")
    @classmethod
    def parse_legacy_timestamp(cls, value: object) -> object:
        if isinstance(value, str):
            normalized = value.replace(" ", "T")
            if normalized.endswith("+00"):
                normalized = f"{normalized}:00"
            return normalized
        return value
