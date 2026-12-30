import json
import uuid
from concurrent.futures import TimeoutError as FuturesTimeoutError
from unittest.mock import MagicMock, patch


def _register(client, name: str):
    email = f"{name.lower()}_{uuid.uuid4().hex[:6]}@example.com"
    res = client.post(
        "/api/auth/register",
        json={"name": name, "email": email, "password": "password123"},
    )
    assert res.status_code == 201
    return res.json()["access_token"]


def _create_project(client, token: str):
    res = client.post(
        "/api/projects",
        json={"name": "AI Test Project", "description": "Testing AI backlog"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 201
    return res.json()["id"]


VALID_AI_PAYLOAD = {
    "requirement_summary": "Build a food delivery app with auth and ordering.",
    "unclear_points": ["Which payment gateway should be used?"],
    "epics": [
        {
            "title": "User Authentication",
            "description": "Register and login",
            "stories": [
                {
                    "title": "Customer Registration",
                    "description": "Allow customers to sign up",
                    "user_story": "As a customer, I want to register so that I can order food.",
                    "acceptance_criteria": ["Email must be unique", "Password hashed"],
                    "priority": "HIGH",
                    "story_points": 3,
                    "subtasks": [
                        {"title": "Create registration API", "priority": "HIGH"},
                        {"title": "Build signup form", "priority": "MEDIUM"},
                    ],
                }
            ],
        }
    ],
}


def test_generate_backlog_does_not_save_and_requires_member(client):
    owner_token = _register(client, "AIOwner")
    outsider_token = _register(client, "AIOutsider")
    project_id = _create_project(client, owner_token)

    # Outsider blocked
    assert (
        client.post(
            f"/api/projects/{project_id}/ai/generate-backlog",
            json={"description": "Build a food delivery app with auth."},
            headers={"Authorization": f"Bearer {outsider_token}"},
        ).status_code
        == 403
    )

    mock_llm = MagicMock()
    mock_llm.invoke.return_value = MagicMock(content=json.dumps(VALID_AI_PAYLOAD))

    with patch("app.services.ai_service._get_llm", return_value=mock_llm):
        res = client.post(
            f"/api/projects/{project_id}/ai/generate-backlog",
            json={"description": "Build a food delivery app with auth."},
            headers={"Authorization": f"Bearer {owner_token}"},
        )

    assert res.status_code == 200
    data = res.json()
    assert data["requirement_summary"] == VALID_AI_PAYLOAD["requirement_summary"]
    assert len(data["epics"]) == 1

    # Nothing saved to DB yet
    backlog_res = client.get(
        f"/api/projects/{project_id}/backlog",
        headers={"Authorization": f"Bearer {owner_token}"},
    )
    assert backlog_res.status_code == 200
    assert backlog_res.json() == []


def test_generate_backlog_invalid_json_timeout_and_rate_limit(client):
    owner_token = _register(client, "AIOwner2")
    project_id = _create_project(client, owner_token)

    # Invalid JSON -> 422
    mock_llm_bad = MagicMock()
    mock_llm_bad.invoke.return_value = MagicMock(content="not valid json")
    with patch("app.services.ai_service._get_llm", return_value=mock_llm_bad):
        res = client.post(
            f"/api/projects/{project_id}/ai/generate-backlog",
            json={"description": "Build a food delivery app with auth."},
            headers={"Authorization": f"Bearer {owner_token}"},
        )
    assert res.status_code == 422

    # Rate limit -> 429
    mock_llm_rate = MagicMock()
    mock_llm_rate.invoke.side_effect = Exception("429 ResourceExhausted: rate limit")
    with patch("app.services.ai_service._get_llm", return_value=mock_llm_rate):
        res = client.post(
            f"/api/projects/{project_id}/ai/generate-backlog",
            json={"description": "Build a food delivery app with auth."},
            headers={"Authorization": f"Bearer {owner_token}"},
        )
    assert res.status_code == 429

    # Timeout -> 504
    mock_llm_timeout = MagicMock()
    mock_llm_timeout.invoke.side_effect = FuturesTimeoutError()
    with patch("app.services.ai_service._get_llm", return_value=mock_llm_timeout):
        res = client.post(
            f"/api/projects/{project_id}/ai/generate-backlog",
            json={"description": "Build a food delivery app with auth."},
            headers={"Authorization": f"Bearer {owner_token}"},
        )
    assert res.status_code == 504


def test_save_approved_backlog_transaction(client):
    owner_token = _register(client, "AIOwner3")
    outsider_token = _register(client, "AIOutsider3")
    project_id = _create_project(client, owner_token)

    # Outsider blocked
    assert (
        client.post(
            f"/api/projects/{project_id}/ai/save-backlog",
            json={"epics": VALID_AI_PAYLOAD["epics"]},
            headers={"Authorization": f"Bearer {outsider_token}"},
        ).status_code
        == 403
    )

    save_res = client.post(
        f"/api/projects/{project_id}/ai/save-backlog",
        json={"epics": VALID_AI_PAYLOAD["epics"]},
        headers={"Authorization": f"Bearer {owner_token}"},
    )
    assert save_res.status_code == 201
    assert save_res.json() == {
        "epics_created": 1,
        "stories_created": 1,
        "subtasks_created": 2,
    }

    backlog = client.get(
        f"/api/projects/{project_id}/backlog",
        headers={"Authorization": f"Bearer {owner_token}"},
    ).json()
    assert len(backlog) == 1
    assert len(backlog[0]["stories"]) == 1
    assert len(backlog[0]["stories"][0]["subtasks"]) == 2


def test_generate_backlog_handles_list_of_blocks_content(client):
    owner_token = _register(client, "AIOwnerBlocks")
    project_id = _create_project(client, owner_token)

    mock_llm = MagicMock()
    mock_llm.invoke.return_value = MagicMock(
        content=[{"type": "text", "text": json.dumps(VALID_AI_PAYLOAD)}]
    )

    with patch("app.services.ai_service._get_llm", return_value=mock_llm):
        res = client.post(
            f"/api/projects/{project_id}/ai/generate-backlog",
            json={"description": "Build a food delivery app with auth."},
            headers={"Authorization": f"Bearer {owner_token}"},
        )

    assert res.status_code == 200
    assert res.json()["requirement_summary"] == VALID_AI_PAYLOAD["requirement_summary"]
