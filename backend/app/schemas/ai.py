from typing import Literal
import uuid
from pydantic import BaseModel, Field

from app.models.backlog import Priority, TaskStatus


class GenerateBacklogRequest(BaseModel):
    description: str = Field(..., min_length=10, max_length=10000)


class GeneratedSubtask(BaseModel):
    title: str = Field(..., min_length=2, max_length=200)
    priority: Priority = Priority.MEDIUM


class GeneratedStory(BaseModel):
    title: str = Field(..., min_length=2, max_length=200)
    description: str = ""
    user_story: str = ""
    acceptance_criteria: list[str] = Field(default_factory=list)
    priority: Priority = Priority.MEDIUM
    story_points: int | None = Field(default=None, ge=1, le=100)
    subtasks: list[GeneratedSubtask] = Field(default_factory=list)


class GeneratedEpic(BaseModel):
    title: str = Field(..., min_length=2, max_length=200)
    description: str = ""
    stories: list[GeneratedStory] = Field(default_factory=list)


class GeneratedBacklogResponse(BaseModel):
    requirement_summary: str
    unclear_points: list[str] = Field(default_factory=list)
    epics: list[GeneratedEpic] = Field(default_factory=list)


class SaveBacklogRequest(BaseModel):
    epics: list[GeneratedEpic] = Field(..., min_length=1)


class SaveBacklogResponse(BaseModel):
    epics_created: int
    stories_created: int
    subtasks_created: int


class ChatMessageInput(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(..., min_length=1, max_length=4000)


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)
    history: list[ChatMessageInput] = Field(default_factory=list, max_length=20)


class StatusChangeProposal(BaseModel):
    task_id: uuid.UUID
    task_type: Literal["story", "subtask"]
    title: str
    current_status: TaskStatus
    proposed_status: TaskStatus


class ConfirmStatusRequest(BaseModel):
    task_id: uuid.UUID
    task_type: Literal["story", "subtask"]
    new_status: TaskStatus


class ConfirmStatusResponse(BaseModel):
    task_id: uuid.UUID
    task_type: Literal["story", "subtask"]
    title: str
    status: TaskStatus


class ChatResponse(BaseModel):
    reply: str
    tools_used: list[str] = Field(default_factory=list)
    proposed_backlog: GeneratedBacklogResponse | None = None
    proposed_status_changes: list[StatusChangeProposal] = Field(default_factory=list)
    steps_used: int = 0


class TaskSearchResult(BaseModel):
    task_id: uuid.UUID
    task_type: Literal["story", "subtask"]
    title: str
    description: str = ""
    status: TaskStatus
    priority: Priority
    assignee_id: uuid.UUID | None = None
    epic_title: str
    story_title: str | None = None
    similarity_score: float | None = None


class DuplicateCheckRequest(BaseModel):
    title: str = Field(..., min_length=2, max_length=200)
    description: str = Field(default="", max_length=2000)


class DuplicateCheckResponse(BaseModel):
    query: str
    matches: list[TaskSearchResult] = Field(default_factory=list)
