from typing import Any, Optional

from pydantic import BaseModel, Field


class GuestJoinIn(BaseModel):
    pin_code: str = Field(pattern="^[0-9]{6}$")
    display_name: str = Field(min_length=2, max_length=32)
    avatar_configuration: Optional[dict[str, Any]] = None


class GuestReconnectIn(BaseModel):
    guest_token: str = Field(min_length=16, max_length=256)


class GuestAnswerIn(BaseModel):
    option_code: str = Field(pattern="^[A-Fa-f]$")
    idempotency_key: Optional[str] = Field(default=None, max_length=128)


class GuestActionIn(BaseModel):
    action: str = Field(min_length=2, max_length=64)
    payload: dict[str, Any] = Field(default_factory=dict)
