import uuid
from fastapi import HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.models.project import Project, ProjectMember, Role
from app.models.user import User
from app.schemas.project import ProjectCreate, ProjectUpdate, AddMemberRequest


def create_project(db: Session, user: User, data: ProjectCreate) -> Project:
    project = Project(name=data.name.strip(), description=data.description.strip())
    try:
        db.add(project)
        db.flush()

        owner_member = ProjectMember(
            project_id=project.id,
            user_id=user.id,
            role=Role.OWNER,
        )
        db.add(owner_member)
        db.commit()
        db.refresh(project)
    except Exception:
        db.rollback()
        raise

    return get_project_by_id(db, project.id)


def list_user_projects(db: Session, user_id: uuid.UUID) -> list[Project]:
    return (
        db.query(Project)
        .join(ProjectMember, ProjectMember.project_id == Project.id)
        .filter(ProjectMember.user_id == user_id)
        .options(joinedload(Project.members).joinedload(ProjectMember.user))
        .order_by(Project.created_at.desc())
        .all()
    )


def get_project_by_id(db: Session, project_id: uuid.UUID) -> Project:
    project = (
        db.query(Project)
        .options(joinedload(Project.members).joinedload(ProjectMember.user))
        .filter(Project.id == project_id)
        .first()
    )
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found",
        )
    return project


def update_project(db: Session, project_id: uuid.UUID, data: ProjectUpdate) -> Project:
    project = get_project_by_id(db, project_id)
    if data.name is not None:
        project.name = data.name.strip()
    if data.description is not None:
        project.description = data.description.strip()

    try:
        db.commit()
        db.refresh(project)
    except Exception:
        db.rollback()
        raise

    return get_project_by_id(db, project.id)


def delete_project(db: Session, project_id: uuid.UUID) -> None:
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found",
        )
    try:
        db.delete(project)
        db.commit()
    except Exception:
        db.rollback()
        raise


def add_project_member(
    db: Session, project_id: uuid.UUID, data: AddMemberRequest
) -> ProjectMember:
    user = db.query(User).filter(User.email == data.email.lower()).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User with this email not found",
        )

    existing = (
        db.query(ProjectMember)
        .filter(
            ProjectMember.project_id == project_id,
            ProjectMember.user_id == user.id,
        )
        .first()
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User is already a member of this project",
        )

    member = ProjectMember(
        project_id=project_id,
        user_id=user.id,
        role=data.role,
    )
    try:
        db.add(member)
        db.commit()
        db.refresh(member)
    except Exception:
        db.rollback()
        raise

    return (
        db.query(ProjectMember)
        .options(joinedload(ProjectMember.user))
        .filter(ProjectMember.id == member.id)
        .first()
    )
