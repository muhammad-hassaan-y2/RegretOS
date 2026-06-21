from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class WaitlistCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    school: str = Field(min_length=2, max_length=180)
    biggest_productivity_struggle: str = Field(min_length=10, max_length=800)


class WaitlistOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    email: EmailStr
    school: str
    biggest_productivity_struggle: str
    created_at: datetime
