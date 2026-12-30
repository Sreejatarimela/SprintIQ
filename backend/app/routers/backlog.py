import uuid
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.dependencies.auth import require_project_member
from app.models.project import ProjectMember
from app.schemas.backlog import (
    EpicCreate,
    EpicUpdate,
    EpicResponse,
    StoryCreate,
    StoryUpdate,
    StoryResponse,
    SubtaskCreate,
    SubtaskUpdate,
    SubtaskResponse,
)
from app.services import backlog_service

router = APIRouter(prefix="/api/projects/{project_id}", tags=["Backlog"])


@router.get("/backlog", response_model=list[EpicResponse])
def get_backlog(
    project_id: uuid.UUID,
    _: ProjectMember = Depends(require_project_member),
    db: Session = Depends(get_db),
):
    return backlog_service.list_backlog(db, project_id)


@router.post("/epics", response_model=EpicResponse, status_code=status.HTTP_201_CREATED)
def create_epic(
    project_id: uuid.UUID,
    payload: EpicCreate,
    _: ProjectMember = Depends(require_project_member),
    db: Session = Depends(get_db),
):
    return backlog_service.create_epic(db, project_id, payload)


@router.patch("/epics/{epic_id}", response_model=EpicResponse)
def update_epic(
    project_id: uuid.UUID,
    epic_id: uuid.UUID,
    payload: EpicUpdate,
    _: ProjectMember = Depends(require_project_member),
    db: Session = Depends(get_db),
):
    return backlog_service.update_epic(db, project_id, epic_id, payload)


@router.delete("/epics/{epic_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_epic(
    project_id: uuid.UUID,
    epic_id: uuid.UUID,
    _: ProjectMember = Depends(require_project_member),
    db: Session = Depends(get_db),
):
    backlog_service.delete_epic(db, project_id, epic_id)


@router.post(
    "/epics/{epic_id}/stories",
    response_model=StoryResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_story(
    project_id: uuid.UUID,
    epic_id: uuid.UUID,
    payload: StoryCreate,
    _: ProjectMember = Depends(require_project_member),
    db: Session = Depends(get_db),
):
    return backlog_service.create_story(db, project_id, epic_id, payload)


@router.patch("/stories/{story_id}", response_model=StoryResponse)
def update_story(
    project_id: uuid.UUID,
    story_id: uuid.UUID,
    payload: StoryUpdate,
    _: ProjectMember = Depends(require_project_member),
    db: Session = Depends(get_db),
):
    return backlog_service.update_story(db, project_id, story_id, payload)


@router.delete("/stories/{story_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_story(
    project_id: uuid.UUID,
    story_id: uuid.UUID,
    _: ProjectMember = Depends(require_project_member),
    db: Session = Depends(get_db),
):
    backlog_service.delete_story(db, project_id, story_id)


@router.post(
    "/stories/{story_id}/subtasks",
    response_model=SubtaskResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_subtask(
    project_id: uuid.UUID,
    story_id: uuid.UUID,
    payload: SubtaskCreate,
    _: ProjectMember = Depends(require_project_member),
    db: Session = Depends(get_db),
):
    return backlog_service.create_subtask(db, project_id, story_id, payload)


@router.patch("/subtasks/{subtask_id}", response_model=SubtaskResponse)
def update_subtask(
    project_id: uuid.UUID,
    subtask_id: uuid.UUID,
    payload: SubtaskUpdate,
    _: ProjectMember = Depends(require_project_member),
    db: Session = Depends(get_db),
):
    return backlog_service.update_subtask(db, project_id, subtask_id, payload)


@router.delete("/subtasks/{subtask_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_subtask(
    project_id: uuid.UUID,
    subtask_id: uuid.UUID,
    _: ProjectMember = Depends(require_project_member),
    db: Session = Depends(get_db),
):
    backlog_service.delete_subtask(db, project_id, subtask_id)
