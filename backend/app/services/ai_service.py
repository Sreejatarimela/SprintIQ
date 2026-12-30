import json
import uuid
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeoutError
from fastapi import HTTPException, status
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import SystemMessage, HumanMessage
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.backlog import Epic, Story, Subtask
from app.schemas.ai import (
    GeneratedBacklogResponse,
    SaveBacklogRequest,
    SaveBacklogResponse,
)

SYSTEM_PROMPT = """You are an Agile Scrum assistant. Analyze the project description and return ONLY valid JSON matching this exact schema:
{
  "requirement_summary": "string",
  "unclear_points": ["string"],
  "epics": [
    {
      "title": "string",
      "description": "string",
      "stories": [
        {
          "title": "string",
          "description": "string",
          "user_story": "As a <role>, I want <goal> so that <benefit>.",
          "acceptance_criteria": ["string"],
          "priority": "LOW" | "MEDIUM" | "HIGH",
          "story_points": 1 | 2 | 3 | 5 | 8 | 13,
          "subtasks": [
            {
              "title": "string",
              "priority": "LOW" | "MEDIUM" | "HIGH"
            }
          ]
        }
      ]
    }
  ]
}
Highlight any ambiguities in unclear_points instead of inventing requirements. Output ONLY raw JSON, no markdown fences."""


def _get_llm() -> ChatGoogleGenerativeAI:
    if not settings.GEMINI_API_KEY:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="GEMINI_API_KEY is not configured",
        )
    return ChatGoogleGenerativeAI(
        model=settings.GEMINI_MODEL,
        google_api_key=settings.GEMINI_API_KEY,
        temperature=0.2,
    )


def _extract_text_content(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for block in content:
            if isinstance(block, str):
                parts.append(block)
            elif isinstance(block, dict) and "text" in block:
                parts.append(str(block["text"]))
        return "\n".join(parts)
    return str(content)


def _strip_markdown_fences(text: str) -> str:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        lines = cleaned.splitlines()
        if lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        cleaned = "\n".join(lines).strip()
    return cleaned


def generate_backlog(description: str, timeout_seconds: int = 30) -> GeneratedBacklogResponse:
    llm = _get_llm()
    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=f"Project description:\n{description}"),
    ]

    try:
        with ThreadPoolExecutor(max_workers=1) as executor:
            future = executor.submit(llm.invoke, messages)
            ai_msg = future.result(timeout=timeout_seconds)
    except FuturesTimeoutError:
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail="AI request timed out. Please try again.",
        )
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

    raw_text = _extract_text_content(ai_msg.content)
    cleaned = _strip_markdown_fences(raw_text)

    try:
        parsed = json.loads(cleaned)
        return GeneratedBacklogResponse.model_validate(parsed)
    except (json.JSONDecodeError, ValidationError) as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"AI returned invalid backlog format: {exc}",
        )


def save_approved_backlog(
    db: Session, project_id: uuid.UUID, payload: SaveBacklogRequest
) -> SaveBacklogResponse:
    epics_created = 0
    stories_created = 0
    subtasks_created = 0

    try:
        for epic_data in payload.epics:
            epic = Epic(
                project_id=project_id,
                title=epic_data.title.strip(),
                description=epic_data.description.strip(),
            )
            db.add(epic)
            db.flush()
            epics_created += 1

            for story_data in epic_data.stories:
                story = Story(
                    epic_id=epic.id,
                    title=story_data.title.strip(),
                    description=story_data.description.strip(),
                    user_story=story_data.user_story.strip(),
                    acceptance_criteria=story_data.acceptance_criteria,
                    priority=story_data.priority,
                    story_points=story_data.story_points,
                )
                db.add(story)
                db.flush()
                stories_created += 1

                for sub_data in story_data.subtasks:
                    subtask = Subtask(
                        story_id=story.id,
                        title=sub_data.title.strip(),
                        priority=sub_data.priority,
                    )
                    db.add(subtask)
                    subtasks_created += 1

        db.commit()
    except Exception:
        db.rollback()
        raise

    return SaveBacklogResponse(
        epics_created=epics_created,
        stories_created=stories_created,
        subtasks_created=subtasks_created,
    )
