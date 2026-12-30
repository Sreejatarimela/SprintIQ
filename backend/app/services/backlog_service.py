import uuid
from fastapi import HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.models.backlog import Epic, Story, Subtask
from app.models.project import ProjectMember
from app.schemas.backlog import (
    EpicCreate,
    EpicUpdate,
    StoryCreate,
    StoryUpdate,
    SubtaskCreate,
    SubtaskUpdate,
)


def _ensure_assignee_is_member(
    db: Session, project_id: uuid.UUID, assignee_id: uuid.UUID | None
) -> None:
    if assignee_id is None:
        return
    member = (
        db.query(ProjectMember)
        .filter(
            ProjectMember.project_id == project_id,
            ProjectMember.user_id == assignee_id,
        )
        .first()
    )
    if not member:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Assignee must be a member of this project",
        )


def _get_epic_in_project(db: Session, project_id: uuid.UUID, epic_id: uuid.UUID) -> Epic:
    epic = (
        db.query(Epic)
        .filter(Epic.id == epic_id, Epic.project_id == project_id)
        .first()
    )
    if not epic:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Epic not found in this project",
        )
    return epic


def _get_story_in_project(db: Session, project_id: uuid.UUID, story_id: uuid.UUID) -> Story:
    story = (
        db.query(Story)
        .join(Epic, Story.epic_id == Epic.id)
        .filter(Story.id == story_id, Epic.project_id == project_id)
        .first()
    )
    if not story:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Story not found in this project",
        )
    return story


def _get_subtask_in_project(
    db: Session, project_id: uuid.UUID, subtask_id: uuid.UUID
) -> Subtask:
    subtask = (
        db.query(Subtask)
        .join(Story, Subtask.story_id == Story.id)
        .join(Epic, Story.epic_id == Epic.id)
        .filter(Subtask.id == subtask_id, Epic.project_id == project_id)
        .first()
    )
    if not subtask:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Subtask not found in this project",
        )
    return subtask


def list_backlog(db: Session, project_id: uuid.UUID) -> list[Epic]:
    return (
        db.query(Epic)
        .filter(Epic.project_id == project_id)
        .options(joinedload(Epic.stories).joinedload(Story.subtasks))
        .order_by(Epic.created_at.asc())
        .all()
    )


def create_epic(db: Session, project_id: uuid.UUID, data: EpicCreate) -> Epic:
    epic = Epic(
        project_id=project_id,
        title=data.title.strip(),
        description=data.description.strip(),
    )
    try:
        db.add(epic)
        db.commit()
        db.refresh(epic)
    except Exception:
        db.rollback()
        raise
    return epic


def update_epic(
    db: Session, project_id: uuid.UUID, epic_id: uuid.UUID, data: EpicUpdate
) -> Epic:
    epic = _get_epic_in_project(db, project_id, epic_id)
    if data.title is not None:
        epic.title = data.title.strip()
    if data.description is not None:
        epic.description = data.description.strip()
    try:
        db.commit()
        db.refresh(epic)
    except Exception:
        db.rollback()
        raise
    return epic


def delete_epic(db: Session, project_id: uuid.UUID, epic_id: uuid.UUID) -> None:
    epic = _get_epic_in_project(db, project_id, epic_id)
    try:
        db.delete(epic)
        db.commit()
    except Exception:
        db.rollback()
        raise


def create_story(
    db: Session, project_id: uuid.UUID, epic_id: uuid.UUID, data: StoryCreate
) -> Story:
    _get_epic_in_project(db, project_id, epic_id)
    _ensure_assignee_is_member(db, project_id, data.assignee_id)

    story = Story(
        epic_id=epic_id,
        title=data.title.strip(),
        description=data.description.strip(),
        user_story=data.user_story.strip(),
        acceptance_criteria=data.acceptance_criteria,
        status=data.status,
        priority=data.priority,
        story_points=data.story_points,
        assignee_id=data.assignee_id,
    )
    try:
        db.add(story)
        db.commit()
        db.refresh(story)
    except Exception:
        db.rollback()
        raise
    return story


def update_story(
    db: Session, project_id: uuid.UUID, story_id: uuid.UUID, data: StoryUpdate
) -> Story:
    story = _get_story_in_project(db, project_id, story_id)
    if data.assignee_id is not None:
        _ensure_assignee_is_member(db, project_id, data.assignee_id)

    for field in (
        "title",
        "description",
        "user_story",
        "acceptance_criteria",
        "status",
        "priority",
        "story_points",
        "assignee_id",
    ):
        value = getattr(data, field)
        if value is not None:
            setattr(story, field, value.strip() if isinstance(value, str) else value)

    try:
        db.commit()
        db.refresh(story)
    except Exception:
        db.rollback()
        raise
    return story


def delete_story(db: Session, project_id: uuid.UUID, story_id: uuid.UUID) -> None:
    story = _get_story_in_project(db, project_id, story_id)
    try:
        db.delete(story)
        db.commit()
    except Exception:
        db.rollback()
        raise


def create_subtask(
    db: Session, project_id: uuid.UUID, story_id: uuid.UUID, data: SubtaskCreate
) -> Subtask:
    _get_story_in_project(db, project_id, story_id)
    _ensure_assignee_is_member(db, project_id, data.assignee_id)

    subtask = Subtask(
        story_id=story_id,
        title=data.title.strip(),
        status=data.status,
        priority=data.priority,
        assignee_id=data.assignee_id,
    )
    try:
        db.add(subtask)
        db.commit()
        db.refresh(subtask)
    except Exception:
        db.rollback()
        raise
    return subtask


def update_subtask(
    db: Session, project_id: uuid.UUID, subtask_id: uuid.UUID, data: SubtaskUpdate
) -> Subtask:
    subtask = _get_subtask_in_project(db, project_id, subtask_id)
    if data.assignee_id is not None:
        _ensure_assignee_is_member(db, project_id, data.assignee_id)

    for field in ("title", "status", "priority", "assignee_id"):
        value = getattr(data, field)
        if value is not None:
            setattr(subtask, field, value.strip() if isinstance(value, str) else value)

    try:
        db.commit()
        db.refresh(subtask)
    except Exception:
        db.rollback()
        raise
    return subtask


def delete_subtask(db: Session, project_id: uuid.UUID, subtask_id: uuid.UUID) -> None:
    subtask = _get_subtask_in_project(db, project_id, subtask_id)
    try:
        db.delete(subtask)
        db.commit()
    except Exception:
        db.rollback()
        raise
