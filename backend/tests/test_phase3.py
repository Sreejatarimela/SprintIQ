import json
import uuid
from unittest.mock import MagicMock, patch
from sqlalchemy import text

from app.core.config import settings
from app.core.rate_limit import ai_rate_limiter
from app.services.agent_service import MAX_TOOL_STEPS


def _register(client, name: str):
    email = f"{name.lower()}_{uuid.uuid4().hex[:6]}@example.com"
    res = client.post(
        "/api/auth/register",
        json={"name": name, "email": email, "password": "password123"},
    )
    assert res.status_code == 201
    data = res.json()
    return data["access_token"], data["user"]["id"]


def _create_project(client, token: str, name: str = "Phase 3 Project"):
    res = client.post(
        "/api/projects",
        json={"name": name, "description": "Testing Phase 3 agent and search"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 201
    return res.json()["id"]


def _seed_story(client, token: str, project_id: str, title: str, **kwargs):
    ep_res = client.post(
        f"/api/projects/{project_id}/epics",
        json={"title": "Core Epic"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert ep_res.status_code == 201
    epic_id = ep_res.json()["id"]

    st_res = client.post(
        f"/api/projects/{project_id}/epics/{epic_id}/stories",
        json={"title": title, **kwargs},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert st_res.status_code == 201
    return st_res.json()


def test_pg_trgm_extension_enabled_in_test_db(db_session):
    row = db_session.execute(
        text("SELECT extname FROM pg_extension WHERE extname = 'pg_trgm'")
    ).first()
    assert row is not None
    assert row[0] == "pg_trgm"


def test_search_and_duplicate_detection_scoped_to_project(client):
    token_a, user_a_id = _register(client, "SearchUserA")
    token_b, _ = _register(client, "SearchUserB")

    proj_a = _create_project(client, token_a, "Project A")
    proj_b = _create_project(client, token_b, "Project B")

    story_a1 = _seed_story(
        client,
        token_a,
        proj_a,
        "Implement user authentication",
        description="JWT login and registration",
        priority="HIGH",
        assignee_id=user_a_id,
    )
    _seed_story(
        client,
        token_b,
        proj_b,
        "Implement user authentication",
        description="Should never leak to project A",
        priority="HIGH",
    )

    # Non-member blocked
    assert (
        client.get(
            f"/api/projects/{proj_a}/backlog/search?q=authentication",
            headers={"Authorization": f"Bearer {token_b}"},
        ).status_code
        == 403
    )

    # Search with fuzzy query + assigned_to_me + priority
    res = client.get(
        f"/api/projects/{proj_a}/backlog/search",
        params={"q": "authentcation", "priority": "HIGH", "assigned_to_me": True},
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert res.status_code == 200
    results = res.json()
    assert len(results) == 1
    assert results[0]["task_id"] == story_a1["id"]

    # Duplicate check finds similar task only in project A
    dup_res = client.post(
        f"/api/projects/{proj_a}/ai/check-duplicates",
        json={"title": "User authentication login"},
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert dup_res.status_code == 200
    matches = dup_res.json()["matches"]
    assert len(matches) == 1
    assert matches[0]["task_id"] == story_a1["id"]


def test_agent_update_status_only_proposes_and_confirm_endpoint_writes(client):
    token, _ = _register(client, "StatusOwner")
    other_token, _ = _register(client, "OtherOwner")
    proj_id = _create_project(client, token)
    other_proj_id = _create_project(client, other_token, "Other Project")

    story = _seed_story(client, token, proj_id, "Build login page")
    other_story = _seed_story(client, other_token, other_proj_id, "Secret other story")
    assert story["status"] == "TODO"

    # Mock LLM: step 1 calls update_task_status for story AND attempts cross-project story;
    # step 2 returns final text.
    step1_msg = MagicMock()
    step1_msg.tool_calls = [
        {
            "id": "call_1",
            "name": "update_task_status",
            "args": {
                "task_id": story["id"],
                "new_status": "IN_PROGRESS",
                "task_type": "story",
                # Even if model tries to inject project_id/user_id, tool ignores them
                "project_id": other_proj_id,
            },
        },
        {
            "id": "call_2",
            "name": "update_task_status",
            "args": {
                "task_id": other_story["id"],
                "new_status": "DONE",
                "task_type": "story",
            },
        },
    ]
    step2_msg = MagicMock()
    step2_msg.tool_calls = []
    step2_msg.content = "I have proposed moving 'Build login page' to IN_PROGRESS."

    mock_llm_with_tools = MagicMock()
    mock_llm_with_tools.invoke.side_effect = [step1_msg, step2_msg]
    mock_base_llm = MagicMock()
    mock_base_llm.bind_tools.return_value = mock_llm_with_tools

    with patch("app.services.ai_service._get_llm", return_value=mock_base_llm):
        chat_res = client.post(
            f"/api/projects/{proj_id}/ai/chat",
            json={"message": "Move Build login page to In Progress"},
            headers={"Authorization": f"Bearer {token}"},
        )

    assert chat_res.status_code == 200
    body = chat_res.json()
    assert body["steps_used"] == 1
    assert len(body["proposed_status_changes"]) == 1
    proposal = body["proposed_status_changes"][0]
    assert proposal["task_id"] == story["id"]
    assert proposal["current_status"] == "TODO"
    assert proposal["proposed_status"] == "IN_PROGRESS"

    # DB must NOT be modified yet
    backlog_before = client.get(
        f"/api/projects/{proj_id}/backlog",
        headers={"Authorization": f"Bearer {token}"},
    ).json()
    assert backlog_before[0]["stories"][0]["status"] == "TODO"

    # Confirm endpoint writes the status change
    confirm_res = client.post(
        f"/api/projects/{proj_id}/ai/confirm-status",
        json={
            "task_id": story["id"],
            "task_type": "story",
            "new_status": "IN_PROGRESS",
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert confirm_res.status_code == 200
    assert confirm_res.json()["status"] == "IN_PROGRESS"

    backlog_after = client.get(
        f"/api/projects/{proj_id}/backlog",
        headers={"Authorization": f"Bearer {token}"},
    ).json()
    assert backlog_after[0]["stories"][0]["status"] == "IN_PROGRESS"


def test_agent_generate_backlog_only_proposes_and_can_be_saved(client):
    token, _ = _register(client, "GenOwner")
    proj_id = _create_project(client, token)

    generated_payload = {
        "requirement_summary": "Payment integration",
        "unclear_points": [],
        "epics": [
            {
                "title": "Payments",
                "description": "Handle checkout",
                "stories": [
                    {
                        "title": "Stripe Checkout",
                        "description": "Pay with card",
                        "user_story": "As a buyer, I want to pay by card.",
                        "acceptance_criteria": ["Receipt generated"],
                        "priority": "HIGH",
                        "story_points": 5,
                        "subtasks": [{"title": "Integrate Stripe SDK", "priority": "HIGH"}],
                    }
                ],
            }
        ],
    }

    step1_msg = MagicMock()
    step1_msg.tool_calls = [
        {
            "id": "call_gen",
            "name": "generate_backlog_items",
            "args": {"description": "Add Stripe payment integration for checkout"},
        }
    ]
    step2_msg = MagicMock()
    step2_msg.tool_calls = []
    step2_msg.content = "Here is a proposed backlog for payment integration."

    mock_llm_with_tools = MagicMock()
    mock_llm_with_tools.invoke.side_effect = [step1_msg, step2_msg]
    mock_base_llm = MagicMock()
    mock_base_llm.bind_tools.return_value = mock_llm_with_tools
    mock_base_llm.invoke.return_value = MagicMock(content=json.dumps(generated_payload))

    with patch("app.services.ai_service._get_llm", return_value=mock_base_llm):
        chat_res = client.post(
            f"/api/projects/{proj_id}/ai/chat",
            json={"message": "Generate user stories for payment integration"},
            headers={"Authorization": f"Bearer {token}"},
        )

    assert chat_res.status_code == 200
    data = chat_res.json()
    assert data["proposed_backlog"] is not None
    assert data["proposed_backlog"]["epics"][0]["title"] == "Payments"

    # Nothing saved yet
    assert (
        client.get(
            f"/api/projects/{proj_id}/backlog",
            headers={"Authorization": f"Bearer {token}"},
        ).json()
        == []
    )

    # Save via existing save-backlog endpoint (used by BacklogReviewModal)
    save_res = client.post(
        f"/api/projects/{proj_id}/ai/save-backlog",
        json={"epics": data["proposed_backlog"]["epics"]},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert save_res.status_code == 201
    assert save_res.json()["stories_created"] == 1


def test_agent_limits_tool_call_steps(client):
    token, _ = _register(client, "StepLimitUser")
    proj_id = _create_project(client, token)

    # Model endlessly requests search_backlog tool calls
    looping_msg = MagicMock()
    looping_msg.tool_calls = [
        {"id": "loop_call", "name": "search_backlog", "args": {"query": "anything"}}
    ]

    mock_llm_with_tools = MagicMock()
    mock_llm_with_tools.invoke.return_value = looping_msg

    mock_base_llm = MagicMock()
    mock_base_llm.bind_tools.return_value = mock_llm_with_tools
    mock_base_llm.invoke.return_value = MagicMock(content="Stopped after tool step limit.")

    with patch("app.services.ai_service._get_llm", return_value=mock_base_llm):
        res = client.post(
            f"/api/projects/{proj_id}/ai/chat",
            json={"message": "Keep searching"},
            headers={"Authorization": f"Bearer {token}"},
        )

    assert res.status_code == 200
    body = res.json()
    assert body["steps_used"] == MAX_TOOL_STEPS
    assert mock_llm_with_tools.invoke.call_count == MAX_TOOL_STEPS
    assert body["reply"] == "Stopped after tool step limit."


def test_ai_rate_limit_is_per_user(client):
    ai_rate_limiter.reset()
    token_a, _ = _register(client, "RateUserA")
    token_b, _ = _register(client, "RateUserB")
    proj_a = _create_project(client, token_a, "Rate Proj A")
    proj_b = _create_project(client, token_b, "Rate Proj B")

    reply_msg = MagicMock()
    reply_msg.tool_calls = []
    reply_msg.content = "OK"

    mock_llm_with_tools = MagicMock()
    mock_llm_with_tools.invoke.return_value = reply_msg
    mock_base_llm = MagicMock()
    mock_base_llm.bind_tools.return_value = mock_llm_with_tools

    with patch.object(settings, "AI_RATE_LIMIT_REQUESTS", 2), patch.object(
        settings, "AI_RATE_LIMIT_WINDOW_SECONDS", 60
    ), patch("app.services.ai_service._get_llm", return_value=mock_base_llm):
        for _ in range(2):
            r = client.post(
                f"/api/projects/{proj_a}/ai/chat",
                json={"message": "Hello"},
                headers={"Authorization": f"Bearer {token_a}"},
            )
            assert r.status_code == 200

        # 3rd request from User A is rate-limited
        blocked = client.post(
            f"/api/projects/{proj_a}/ai/chat",
            json={"message": "Hello again"},
            headers={"Authorization": f"Bearer {token_a}"},
        )
        assert blocked.status_code == 429
        assert "Retry-After" in blocked.headers

        # User B has an independent quota and succeeds
        other_user_res = client.post(
            f"/api/projects/{proj_b}/ai/chat",
            json={"message": "Hello from B"},
            headers={"Authorization": f"Bearer {token_b}"},
        )
        assert other_user_res.status_code == 200

    ai_rate_limiter.reset()
