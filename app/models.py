from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class UserRequest(BaseModel):
    query: str = Field(min_length=3, max_length=1000)
    capabilities_hint: list[str] = Field(default_factory=list)
    session_id: str | None = Field(default=None, max_length=128)


class StructuredResponse(BaseModel):
    status: str
    data: dict[str, Any] = Field(default_factory=dict)
    errors: list[str] = Field(default_factory=list)
