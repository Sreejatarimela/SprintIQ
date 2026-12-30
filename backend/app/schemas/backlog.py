import uuid
from datetime import datetime
from pydantic import BaseModel, Field

from app.models.backlog import TaskStatus, Priority


class EpicCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=200)
    description: str = Field(default="", max_length=5000)


class EpicUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=200)
    description: str | None = Field(default=None, max_length=5000)


class SubtaskCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=200)
    status: TaskStatus = TaskStatus.TODO
    priority: Priority = Priority.MEDIUM
    assignee_id: uuid.UUID | None = None


class SubtaskUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=200)
    status: TaskStatus | None = None
    priority: Priority | None = None
    assignee_id: uuid.UUID | None = None


class SubtaskResponse(BaseModel):
    id: uuid.UUID
    story_id: uuid.UUID
    title: str
    status: TaskStatus
    priority: Priority
    assignee_id: uuid.UUID | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class StoryCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=200)
    description: str = Field(default="", max_length=5000)
    user_story: str = Field(default="", max_length=1000)
    acceptance_criteria: list[str] = Field(default_factory=list)
    status: TaskStatus = TaskStatus.TODO
    priority: Priority = Priority.MEDIUM
    story_points: int | None = Field(default=None, ge=1, le=100)
    assignee_id: uuid.UUID | None = None


class StoryUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=200)
    description: str | None = Field(default=None, max_length=5000)
    user_story: str | None = Field(default=None, max_length=1000)
    acceptance_criteria: list[str] | None = None
    status: TaskStatus | None = None
    priority: Priority | None = None
    story_points: int | None = Field(default=None, ge=1, le=100)
    assignee_id: uuid.UUID | None = None


class StoryResponse(BaseModel):
    id: uuid.UUID
    epic_id: uuid.UUID
    title: str
    description: str
    user_story: str
    acceptance_criteria: list[str]
    status: TaskStatus
    priority: Priority
    story_points: int | None
    assignee_id: uuid.UUID | None
    created_at: datetime
    updated_at: datetime
    subtasks: list[SubtaskResponse] = []

    model_config = {"from_attributes": True}


class EpicResponse(BaseModel):
    id: uuid.UUID
    project_id: uuid.UUID
    title: str
    description: str
    created_at: datetime
    stories: list[StoryResponse] = []

    model_config = {"from_attributes": True}
