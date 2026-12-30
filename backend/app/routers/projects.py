import uuid
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.dependencies.auth import (
    get_current_user,
    require_project_member,
    require_project_owner,
)
from app.models.project import ProjectMember
from app.models.user import User
from app.schemas.project import (
    ProjectCreate,
    ProjectUpdate,
    ProjectResponse,
    AddMemberRequest,
    ProjectMemberResponse,
)
from app.services import project_service

router = APIRouter(prefix="/api/projects", tags=["Projects"])


@router.post("", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
def create_project(
    payload: ProjectCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return project_service.create_project(db, current_user, payload)


@router.get("", response_model=list[ProjectResponse])
def list_projects(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return project_service.list_user_projects(db, current_user.id)


@router.get("/{project_id}", response_model=ProjectResponse)
def get_project(
    project_id: uuid.UUID,
    _: ProjectMember = Depends(require_project_member),
    db: Session = Depends(get_db),
):
    return project_service.get_project_by_id(db, project_id)


@router.patch("/{project_id}", response_model=ProjectResponse)
def update_project(
    project_id: uuid.UUID,
    payload: ProjectUpdate,
    _: ProjectMember = Depends(require_project_owner),
    db: Session = Depends(get_db),
):
    return project_service.update_project(db, project_id, payload)


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(
    project_id: uuid.UUID,
    _: ProjectMember = Depends(require_project_owner),
    db: Session = Depends(get_db),
):
    project_service.delete_project(db, project_id)


@router.post(
    "/{project_id}/members",
    response_model=ProjectMemberResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_member(
    project_id: uuid.UUID,
    payload: AddMemberRequest,
    _: ProjectMember = Depends(require_project_owner),
    db: Session = Depends(get_db),
):
    return project_service.add_project_member(db, project_id, payload)
