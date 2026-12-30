import json
import uuid
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeoutError
from typing import Any
from fastapi import HTTPException, status
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import tool
from sqlalchemy.orm import Session

from app.models.backlog import Epic, Priority, Story, Subtask, TaskStatus
from app.models.user import User
from app.schemas.ai import (
    ChatRequest,
    ChatResponse,
    ConfirmStatusRequest,
    ConfirmStatusResponse,
    StatusChangeProposal,
)
from app.schemas.backlog import StoryUpdate, SubtaskUpdate
from app.services import ai_service, backlog_service, search_service

MAX_TOOL_STEPS = 5

AGENT_SYSTEM_PROMPT = """You are an AI Scrum Assistant for a software development project.
You have access to tools that operate strictly on the user's current authenticated project.
Rules:
1. Never invent task IDs, titles, statuses, or database results. Always use search_backlog or check_duplicates to inspect real project data.
2. When the user asks to generate tasks, stories, or a backlog, call generate_backlog_items. Tell the user the proposal is ready to review and save in the review screen (it is NOT saved automatically).
3. When the user asks to change a task's status, first find the task with search_backlog if you do not already have its exact task_id, then call update_task_status. Clearly tell the user that the status change is a proposal awaiting their confirmation.
4. Keep responses concise, accurate, and grounded in tool results."""


def _invoke_with_timeout(callable_fn, *args, timeout_seconds: int = 30):
    try:
        with ThreadPoolExecutor(max_workers=1) as executor:
            future = executor.submit(callable_fn, *args)
            return future.result(timeout=timeout_seconds)
    except FuturesTimeoutError:
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail="AI request timed out. Please try again.",
        )
    except HTTPException:
        raise
    except Exception as exc:
        err_str = str(exc).lower()
        if "429" in err_str or "rate limit" in err_str or "quota" in err_str:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="AI rate limit exceeded. Please try again shortly.",
            )
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"AI service error: {exc}",
        )


def _parse_optional_status(value: str) -> TaskStatus | None:
    if not value or not value.strip():
        return None
    normalized = value.strip().upper().replace(" ", "_")
    try:
        return TaskStatus(normalized)
    except ValueError:
        return None


def _parse_optional_priority(value: str) -> Priority | None:
    if not value or not value.strip():
        return None
    normalized = value.strip().upper()
    try:
        return Priority(normalized)
    except ValueError:
        return None


def build_project_tools(
    db: Session,
    project_id: uuid.UUID,
    current_user: User,
    state: dict[str, Any],
):
    """Build LangChain tools bound to the authenticated project_id and current_user."""

    @tool
    def search_backlog(
        query: str = "",
        status: str = "",
        priority: str = "",
        assigned_to_me: bool = False,
    ) -> str:
        """Search stories and subtasks in the current project.
        Args:
            query: Optional keyword or phrase to match against task title/description.
            status: Optional status filter: TODO, IN_PROGRESS, or DONE.
            priority: Optional priority filter: LOW, MEDIUM, or HIGH.
            assigned_to_me: Set true to filter tasks assigned to the current authenticated user.
        """
        status_enum = _parse_optional_status(status)
        if status.strip() and status_enum is None:
            return json.dumps({"error": f"Invalid status '{status}'. Use TODO, IN_PROGRESS, or DONE."})

        priority_enum = _parse_optional_priority(priority)
        if priority.strip() and priority_enum is None:
            return json.dumps({"error": f"Invalid priority '{priority}'. Use LOW, MEDIUM, or HIGH."})

        assignee_id = current_user.id if assigned_to_me else None
        results = search_service.search_project_tasks(
            db=db,
            project_id=project_id,
            query=query or None,
            status_filter=status_enum,
            priority_filter=priority_enum,
            assignee_id=assignee_id,
        )
        return json.dumps([r.model_dump(mode="json") for r in results])

    @tool
    def check_duplicates(title: str, description: str = "") -> str:
        """Check if a proposed task title or description overlaps with existing tasks in the project."""
        matches = search_service.find_duplicate_tasks(
            db=db,
            project_id=project_id,
            title=title,
            description=description,
        )
        return json.dumps([m.model_dump(mode="json") for m in matches])

    @tool
    def generate_backlog_items(description: str) -> str:
        """Propose Epics, User Stories, and Subtasks from a feature or project description.
        Does NOT save to the database; returns a proposal for the user to review and save.
        """
        if len(description.strip()) < 10:
            return json.dumps({"error": "Description must be at least 10 characters."})
        proposal = ai_service.generate_backlog(description.strip())
        state["proposed_backlog"] = proposal
        return json.dumps(
            {
                "status": "proposed_for_review",
                "saved": False,
                "requirement_summary": proposal.requirement_summary,
                "epics_count": len(proposal.epics),
                "stories_count": sum(len(e.stories) for e in proposal.epics),
                "message": "Proposal generated. User can review and save it using the review screen.",
            }
        )

    @tool
    def update_task_status(task_id: str, new_status: str, task_type: str = "") -> str:
        """Propose a status change for a story or subtask in the current project.
        This tool ONLY proposes the change and does NOT write to the database.
        Args:
            task_id: UUID of the story or subtask.
            new_status: Target status: TODO, IN_PROGRESS, or DONE.
            task_type: Optional 'story' or 'subtask'.
        """
        try:
            parsed_id = uuid.UUID(task_id.strip())
        except ValueError:
            return json.dumps({"error": f"Invalid task_id UUID: '{task_id}'"})

        target_status = _parse_optional_status(new_status)
        if target_status is None:
            return json.dumps({"error": f"Invalid status '{new_status}'. Use TODO, IN_PROGRESS, or DONE."})

        normalized_type = task_type.strip().lower()
        found_type: str | None = None
        found_title: str = ""
        current_status: TaskStatus | None = None

        if normalized_type in ("", "story"):
            story = (
                db.query(Story)
                .join(Epic, Story.epic_id == Epic.id)
                .filter(Story.id == parsed_id, Epic.project_id == project_id)
                .first()
            )
            if story:
                found_type = "story"
                found_title = story.title
                current_status = story.status

        if found_type is None and normalized_type in ("", "subtask"):
            subtask = (
                db.query(Subtask)
                .join(Story, Subtask.story_id == Story.id)
                .join(Epic, Story.epic_id == Epic.id)
                .filter(Subtask.id == parsed_id, Epic.project_id == project_id)
                .first()
            )
            if subtask:
                found_type = "subtask"
                found_title = subtask.title
                current_status = subtask.status

        if found_type is None or current_status is None:
            return json.dumps({"error": "Task not found in this project."})

        proposal = StatusChangeProposal(
            task_id=parsed_id,
            task_type=found_type,  # type: ignore[arg-type]
            title=found_title,
            current_status=current_status,
            proposed_status=target_status,
        )
        state["proposed_status_changes"].append(proposal)
        return json.dumps(
            {
                "status": "proposed_pending_confirmation",
                "saved": False,
                "proposal": proposal.model_dump(mode="json"),
            }
        )

    return [search_backlog, check_duplicates, generate_backlog_items, update_task_status]


def run_scrum_agent(
    db: Session,
    project_id: uuid.UUID,
    current_user: User,
    payload: ChatRequest,
    max_steps: int = MAX_TOOL_STEPS,
    timeout_seconds: int = 30,
) -> ChatResponse:
    """Run the single Scrum AI agent with a strict cap on tool-call steps."""
    state: dict[str, Any] = {
        "proposed_backlog": None,
        "proposed_status_changes": [],
        "tools_used": [],
    }

    tools = build_project_tools(db, project_id, current_user, state)
    tool_map = {t.name: t for t in tools}

    base_llm = ai_service._get_llm()
    llm_with_tools = base_llm.bind_tools(tools)

    messages: list[Any] = [SystemMessage(content=AGENT_SYSTEM_PROMPT)]
    for item in payload.history:
        if item.role == "user":
            messages.append(HumanMessage(content=item.content))
        else:
            messages.append(AIMessage(content=item.content))
    messages.append(HumanMessage(content=payload.message))

    steps_used = 0
    reply_text = ""

    for _ in range(max_steps):
        ai_msg = _invoke_with_timeout(
            llm_with_tools.invoke, messages, timeout_seconds=timeout_seconds
        )
        messages.append(ai_msg)

        tool_calls = getattr(ai_msg, "tool_calls", None) or []
        if not tool_calls:
            reply_text = ai_service._extract_text_content(ai_msg.content).strip()
            break

        steps_used += 1
        for tc in tool_calls:
            tool_name = tc.get("name", "")
            tool_args = tc.get("args") or {}
            tool_call_id = tc.get("id") or str(uuid.uuid4())

            tool_fn = tool_map.get(tool_name)
            if tool_fn is None:
                tool_output = json.dumps({"error": f"Unknown tool '{tool_name}'"})
            else:
                if tool_name not in state["tools_used"]:
                    state["tools_used"].append(tool_name)
                try:
                    tool_output = tool_fn.invoke(tool_args)
                except Exception as exc:
                    tool_output = json.dumps({"error": f"Tool execution error: {exc}"})

            messages.append(
                ToolMessage(content=str(tool_output), tool_call_id=tool_call_id)
            )
    else:
        # Step limit reached while model kept requesting tools; ask for a final summary without tools.
        messages.append(
            HumanMessage(
                content=(
                    f"Tool step limit ({max_steps}) reached. "
                    "Summarize what you found or proposed so far without calling more tools."
                )
            )
        )
        final_msg = _invoke_with_timeout(
            base_llm.invoke, messages, timeout_seconds=timeout_seconds
        )
        reply_text = ai_service._extract_text_content(final_msg.content).strip()
        if not reply_text:
            reply_text = "Reached the maximum number of tool steps for this request."

    return ChatResponse(
        reply=reply_text or "Done.",
        tools_used=state["tools_used"],
        proposed_backlog=state["proposed_backlog"],
        proposed_status_changes=state["proposed_status_changes"],
        steps_used=steps_used,
    )


def confirm_status_change(
    db: Session, project_id: uuid.UUID, payload: ConfirmStatusRequest
) -> ConfirmStatusResponse:
    """Persist a user-confirmed status change for a story or subtask in the project."""
    if payload.task_type == "story":
        story = backlog_service.update_story(
            db, project_id, payload.task_id, StoryUpdate(status=payload.new_status)
        )
        return ConfirmStatusResponse(
            task_id=story.id,
            task_type="story",
            title=story.title,
            status=story.status,
        )

    subtask = backlog_service.update_subtask(
        db, project_id, payload.task_id, SubtaskUpdate(status=payload.new_status)
    )
    return ConfirmStatusResponse(
        task_id=subtask.id,
        task_type="subtask",
        title=subtask.title,
        status=subtask.status,
    )
