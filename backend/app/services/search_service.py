import uuid
from sqlalchemy import func, or_, literal
from sqlalchemy.orm import Session

from app.models.backlog import Epic, Priority, Story, Subtask, TaskStatus
from app.schemas.ai import TaskSearchResult


def _normalize_text(text: str) -> str:
    return " ".join(text.strip().lower().split())


def search_project_tasks(
    db: Session,
    project_id: uuid.UUID,
    query: str | None = None,
    status_filter: TaskStatus | None = None,
    priority_filter: Priority | None = None,
    assignee_id: uuid.UUID | None = None,
    limit: int = 20,
) -> list[TaskSearchResult]:
    """Search stories and subtasks within a single project using pg_trgm similarity and filters."""
    cleaned_query = _normalize_text(query) if query else ""
    results: list[TaskSearchResult] = []

    story_stmt = (
        db.query(Story, Epic.title.label("epic_title"))
        .join(Epic, Story.epic_id == Epic.id)
        .filter(Epic.project_id == project_id)
    )
    if status_filter is not None:
        story_stmt = story_stmt.filter(Story.status == status_filter)
    if priority_filter is not None:
        story_stmt = story_stmt.filter(Story.priority == priority_filter)
    if assignee_id is not None:
        story_stmt = story_stmt.filter(Story.assignee_id == assignee_id)

    if cleaned_query:
        story_sim = func.greatest(
            func.similarity(func.lower(Story.title), cleaned_query),
            func.similarity(func.lower(Story.description), cleaned_query),
        )
        pattern = f"%{cleaned_query}%"
        story_stmt = (
            story_stmt.add_columns(story_sim.label("sim_score"))
            .filter(
                or_(
                    story_sim >= 0.15,
                    Story.title.ilike(pattern),
                    Story.description.ilike(pattern),
                )
            )
            .order_by(story_sim.desc(), Story.updated_at.desc())
        )
    else:
        story_stmt = story_stmt.add_columns(literal(None).label("sim_score")).order_by(
            Story.updated_at.desc()
        )

    for story, epic_title, sim_score in story_stmt.limit(limit).all():
        results.append(
            TaskSearchResult(
                task_id=story.id,
                task_type="story",
                title=story.title,
                description=story.description,
                status=story.status,
                priority=story.priority,
                assignee_id=story.assignee_id,
                epic_title=epic_title,
                story_title=None,
                similarity_score=round(float(sim_score), 3) if sim_score is not None else None,
            )
        )

    subtask_stmt = (
        db.query(
            Subtask,
            Epic.title.label("epic_title"),
            Story.title.label("story_title"),
        )
        .join(Story, Subtask.story_id == Story.id)
        .join(Epic, Story.epic_id == Epic.id)
        .filter(Epic.project_id == project_id)
    )
    if status_filter is not None:
        subtask_stmt = subtask_stmt.filter(Subtask.status == status_filter)
    if priority_filter is not None:
        subtask_stmt = subtask_stmt.filter(Subtask.priority == priority_filter)
    if assignee_id is not None:
        subtask_stmt = subtask_stmt.filter(Subtask.assignee_id == assignee_id)

    if cleaned_query:
        subtask_sim = func.similarity(func.lower(Subtask.title), cleaned_query)
        pattern = f"%{cleaned_query}%"
        subtask_stmt = (
            subtask_stmt.add_columns(subtask_sim.label("sim_score"))
            .filter(
                or_(
                    subtask_sim >= 0.15,
                    Subtask.title.ilike(pattern),
                )
            )
            .order_by(subtask_sim.desc(), Subtask.updated_at.desc())
        )
    else:
        subtask_stmt = subtask_stmt.add_columns(literal(None).label("sim_score")).order_by(
            Subtask.updated_at.desc()
        )

    for subtask, epic_title, story_title, sim_score in subtask_stmt.limit(limit).all():
        results.append(
            TaskSearchResult(
                task_id=subtask.id,
                task_type="subtask",
                title=subtask.title,
                description="",
                status=subtask.status,
                priority=subtask.priority,
                assignee_id=subtask.assignee_id,
                epic_title=epic_title,
                story_title=story_title,
                similarity_score=round(float(sim_score), 3) if sim_score is not None else None,
            )
        )

    if cleaned_query:
        results.sort(key=lambda r: r.similarity_score or 0.0, reverse=True)

    return results[:limit]


def find_duplicate_tasks(
    db: Session,
    project_id: uuid.UUID,
    title: str,
    description: str = "",
    threshold: float = 0.2,
    limit: int = 5,
) -> list[TaskSearchResult]:
    """Find potentially overlapping or duplicate tasks in the same project using pg_trgm."""
    normalized_title = _normalize_text(title)
    combined_query = _normalize_text(f"{title} {description}")
    if not normalized_title:
        return []

    matches: list[TaskSearchResult] = []

    story_sim = func.greatest(
        func.similarity(func.lower(Story.title), normalized_title),
        func.similarity(
            func.lower(func.concat(Story.title, " ", Story.description)),
            combined_query,
        ),
    )
    story_rows = (
        db.query(Story, Epic.title.label("epic_title"), story_sim.label("sim_score"))
        .join(Epic, Story.epic_id == Epic.id)
        .filter(
            Epic.project_id == project_id,
            or_(
                story_sim >= threshold,
                Story.title.ilike(f"%{normalized_title}%"),
            ),
        )
        .order_by(story_sim.desc())
        .limit(limit)
        .all()
    )
    for story, epic_title, sim_score in story_rows:
        matches.append(
            TaskSearchResult(
                task_id=story.id,
                task_type="story",
                title=story.title,
                description=story.description,
                status=story.status,
                priority=story.priority,
                assignee_id=story.assignee_id,
                epic_title=epic_title,
                story_title=None,
                similarity_score=round(float(sim_score), 3),
            )
        )

    subtask_sim = func.similarity(func.lower(Subtask.title), normalized_title)
    subtask_rows = (
        db.query(
            Subtask,
            Epic.title.label("epic_title"),
            Story.title.label("story_title"),
            subtask_sim.label("sim_score"),
        )
        .join(Story, Subtask.story_id == Story.id)
        .join(Epic, Story.epic_id == Epic.id)
        .filter(
            Epic.project_id == project_id,
            or_(
                subtask_sim >= threshold,
                Subtask.title.ilike(f"%{normalized_title}%"),
            ),
        )
        .order_by(subtask_sim.desc())
        .limit(limit)
        .all()
    )
    for subtask, epic_title, story_title, sim_score in subtask_rows:
        matches.append(
            TaskSearchResult(
                task_id=subtask.id,
                task_type="subtask",
                title=subtask.title,
                description="",
                status=subtask.status,
                priority=subtask.priority,
                assignee_id=subtask.assignee_id,
                epic_title=epic_title,
                story_title=story_title,
                similarity_score=round(float(sim_score), 3),
            )
        )

    matches.sort(key=lambda m: m.similarity_score or 0.0, reverse=True)
    return matches[:limit]
