from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ProfileCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    criteria: dict[str, Any] = Field(default_factory=dict)
    active: bool = False


class ProfileUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    criteria: dict[str, Any] | None = None
    active: bool | None = None


class ProfileRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    name: str
    criteria: dict[str, Any]
    active: bool
    created_at: datetime
    updated_at: datetime


class ResumeRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    name: str
    content_type: str
    size_bytes: int
    archived: bool
    created_at: datetime


class JobCreate(BaseModel):
    title: str = Field(min_length=2, max_length=240)
    company: str = Field(min_length=1, max_length=240)
    location: str = Field(default="", max_length=240)
    description: str = Field(min_length=20, max_length=100_000)
    source_url: str = Field(default="", max_length=2048)


class JobReview(BaseModel):
    status: str = Field(pattern="^(approved|rejected|interesting|pending)$")
    notes: str | None = Field(default=None, max_length=10_000)


class JobRead(BaseModel):
    id: str
    title: str
    company: str
    location: str
    description: str
    source_url: str
    status: str
    match_score: int
    score_breakdown: dict[str, Any]
    notes: str
    created_at: datetime
