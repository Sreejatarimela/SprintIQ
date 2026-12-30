import uuid
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.rate_limit import enforce_ai_rate_limit
from app.dependencies.auth import get_current_user, require_project_member
from app.models.project import ProjectMember
from app.models.user import User
from app.schemas.ai import (
    ChatRequest,
    ChatResponse,
    ConfirmStatusRequest,
    ConfirmStatusResponse,
    DuplicateCheckRequest,
    DuplicateCheckResponse,
    GenerateBacklogRequest,
    GeneratedBacklogResponse,
    SaveBacklogRequest,
    SaveBacklogResponse,
)
from app.services import agent_service, ai_service, search_service

router = APIRouter(prefix="/api/projects/{project_id}/ai", tags=["AI Backlog"])


@router.post("/generate-backlog", response_model=GeneratedBacklogResponse)
def generate_backlog(
    project_id: uuid.UUID,
    payload: GenerateBacklogRequest,
    _: ProjectMember = Depends(require_project_member),
    _rate_limit: None = Depends(enforce_ai_rate_limit),
):
    return ai_service.generate_backlog(payload.description)


@router.post(
    "/save-backlog",
    response_model=SaveBacklogResponse,
    status_code=status.HTTP_201_CREATED,
)
def save_backlog(
    project_id: uuid.UUID,
    payload: SaveBacklogRequest,
    _: ProjectMember = Depends(require_project_member),
    db: Session = Depends(get_db),
):
    return ai_service.save_approved_backlog(db, project_id, payload)


@router.post("/chat", response_model=ChatResponse)
def chat_with_assistant(
    project_id: uuid.UUID,
    payload: ChatRequest,
    _: ProjectMember = Depends(require_project_member),
    _rate_limit: None = Depends(enforce_ai_rate_limit),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return agent_service.run_scrum_agent(db, project_id, current_user, payload)


@router.post("/confirm-status", response_model=ConfirmStatusResponse)
def confirm_task_status(
    project_id: uuid.UUID,
    payload: ConfirmStatusRequest,
    _: ProjectMember = Depends(require_project_member),
    db: Session = Depends(get_db),
):
    return agent_service.confirm_status_change(db, project_id, payload)


@router.post("/check-duplicates", response_model=DuplicateCheckResponse)
def check_duplicates(
    project_id: uuid.UUID,
    payload: DuplicateCheckRequest,
    _: ProjectMember = Depends(require_project_member),
    db: Session = Depends(get_db),
):
    matches = search_service.find_duplicate_tasks(
        db, project_id, payload.title, payload.description
    )
    return DuplicateCheckResponse(query=payload.title, matches=matches)
