import uuid
from datetime import datetime
from pydantic import BaseModel, EmailStr, Field

from app.models.project import Role


class ProjectCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=150)
    description: str = Field(default="", max_length=5000)


class ProjectUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=150)
    description: str | None = Field(default=None, max_length=5000)


class AddMemberRequest(BaseModel):
    email: EmailStr
    role: Role = Role.MEMBER


class MemberUserInfo(BaseModel):
    id: uuid.UUID
    name: str
    email: EmailStr

    model_config = {"from_attributes": True}


class ProjectMemberResponse(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    role: Role
    joined_at: datetime
    user: MemberUserInfo

    model_config = {"from_attributes": True}


class ProjectResponse(BaseModel):
    id: uuid.UUID
    name: str
    description: str
    created_at: datetime
    updated_at: datetime
    members: list[ProjectMemberResponse] = []

    model_config = {"from_attributes": True}
