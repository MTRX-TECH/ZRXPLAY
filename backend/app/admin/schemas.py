from typing import Any, Optional

from pydantic import BaseModel, Field


class UserStatusUpdateRequest(BaseModel):
    status: str = Field(pattern="^(active|suspended)$")


class ReportCreateRequest(BaseModel):
    quiz_id: Optional[str] = None
    room_id: Optional[str] = None
    reason: str = Field(min_length=3, max_length=120)
    details: Optional[str] = Field(default=None, max_length=2000)


class ReportResolveRequest(BaseModel):
    status: str = Field(pattern="^(reviewed|resolved|dismissed)$")
    resolution_notes: Optional[str] = Field(default=None, max_length=1000)


class SettingUpdateRequest(BaseModel):
    value_json: dict[str, Any]
    description: Optional[str] = None
