import uuid


def _register(client, name: str):
    email = f"{name.lower()}_{uuid.uuid4().hex[:6]}@example.com"
    res = client.post(
        "/api/auth/register",
        json={"name": name, "email": email, "password": "password123"},
    )
    assert res.status_code == 201
    data = res.json()
    return data["access_token"], data["user"]


def test_project_permissions_and_roles(client):
    owner_token, _ = _register(client, "Owner")
    member_token, member_user = _register(client, "Member")
    outsider_token, _ = _register(client, "Outsider")

    # Owner creates project
    proj_res = client.post(
        "/api/projects",
        json={"name": "Scrum App", "description": "Phase 1 test"},
        headers={"Authorization": f"Bearer {owner_token}"},
    )
    assert proj_res.status_code == 201
    project_id = proj_res.json()["id"]

    # Outsider cannot view project
    assert (
        client.get(
            f"/api/projects/{project_id}",
            headers={"Authorization": f"Bearer {outsider_token}"},
        ).status_code
        == 403
    )

    # Owner adds member
    add_res = client.post(
        f"/api/projects/{project_id}/members",
        json={"email": member_user["email"]},
        headers={"Authorization": f"Bearer {owner_token}"},
    )
    assert add_res.status_code == 201

    # Member can view project
    assert (
        client.get(
            f"/api/projects/{project_id}",
            headers={"Authorization": f"Bearer {member_token}"},
        ).status_code
        == 200
    )

    # Member cannot delete project
    assert (
        client.delete(
            f"/api/projects/{project_id}",
            headers={"Authorization": f"Bearer {member_token}"},
        ).status_code
        == 403
    )

    # Owner can delete project
    assert (
        client.delete(
            f"/api/projects/{project_id}",
            headers={"Authorization": f"Bearer {owner_token}"},
        ).status_code
        == 204
    )


def test_cross_project_scoping_and_assignee_membership(client):
    owner_token, owner_user = _register(client, "Owner2")
    outsider_token, outsider_user = _register(client, "Outsider2")

    p1 = client.post(
        "/api/projects",
        json={"name": "Project 1"},
        headers={"Authorization": f"Bearer {owner_token}"},
    ).json()["id"]

    p2 = client.post(
        "/api/projects",
        json={"name": "Project 2"},
        headers={"Authorization": f"Bearer {owner_token}"},
    ).json()["id"]

    epic_p1 = client.post(
        f"/api/projects/{p1}/epics",
        json={"title": "Epic in P1"},
        headers={"Authorization": f"Bearer {owner_token}"},
    ).json()["id"]

    story_p1 = client.post(
        f"/api/projects/{p1}/epics/{epic_p1}/stories",
        json={"title": "Story in P1", "assignee_id": owner_user["id"]},
        headers={"Authorization": f"Bearer {owner_token}"},
    ).json()["id"]

    subtask_p1 = client.post(
        f"/api/projects/{p1}/stories/{story_p1}/subtasks",
        json={"title": "Subtask in P1"},
        headers={"Authorization": f"Bearer {owner_token}"},
    ).json()["id"]

    # Cross-project scoping: accessing P1's epic/story/subtask via P2 URL must return 404
    assert (
        client.patch(
            f"/api/projects/{p2}/epics/{epic_p1}",
            json={"title": "Tampered"},
            headers={"Authorization": f"Bearer {owner_token}"},
        ).status_code
        == 404
    )
    assert (
        client.patch(
            f"/api/projects/{p2}/stories/{story_p1}",
            json={"status": "DONE"},
            headers={"Authorization": f"Bearer {owner_token}"},
        ).status_code
        == 404
    )
    assert (
        client.patch(
            f"/api/projects/{p2}/subtasks/{subtask_p1}",
            json={"status": "DONE"},
            headers={"Authorization": f"Bearer {owner_token}"},
        ).status_code
        == 404
    )

    # Assignee membership check: assigning non-member to story or subtask must return 400
    assert (
        client.post(
            f"/api/projects/{p1}/epics/{epic_p1}/stories",
            json={"title": "Bad Assignee Story", "assignee_id": outsider_user["id"]},
            headers={"Authorization": f"Bearer {owner_token}"},
        ).status_code
        == 400
    )
    assert (
        client.post(
            f"/api/projects/{p1}/stories/{story_p1}/subtasks",
            json={"title": "Bad Assignee Subtask", "assignee_id": outsider_user["id"]},
            headers={"Authorization": f"Bearer {owner_token}"},
        ).status_code
        == 400
    )
