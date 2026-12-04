from backend.tests.auth_helpers import auth_headers

ALICE = auth_headers("proj-alice")
BOB = auth_headers("proj-bob")


def _create(client, title="Hallucination detection in RAG", headers=ALICE, **extra):
    response = client.post("/projects", json={"title": title, **extra}, headers=headers)
    assert response.status_code == 201
    return response.json()


def test_create_list_get(client):
    project = _create(client, description="  FYP on grounding  ")

    assert project["description"] == "FYP on grounding"
    assert project["id"] in [p["id"] for p in client.get("/projects", headers=ALICE).json()]
    assert client.get(f"/projects/{project['id']}", headers=ALICE).json()["title"] == project["title"]


def test_update_only_changes_given_fields(client):
    project = _create(client, description="keep")

    updated = client.patch(f"/projects/{project['id']}", json={"title": "New"}, headers=ALICE).json()

    assert updated["title"] == "New"
    assert updated["description"] == "keep"


def test_delete(client):
    project = _create(client)

    assert client.delete(f"/projects/{project['id']}", headers=ALICE).status_code == 204
    assert client.get(f"/projects/{project['id']}", headers=ALICE).status_code == 404


def test_projects_are_private(client):
    project = _create(client)
    url = f"/projects/{project['id']}"

    assert client.get(url, headers=BOB).status_code == 404
    assert client.patch(url, json={"title": "pwned"}, headers=BOB).status_code == 404
    assert client.delete(url, headers=BOB).status_code == 404
    assert project["id"] not in [p["id"] for p in client.get("/projects", headers=BOB).json()]
    assert client.get(url, headers=ALICE).json()["title"] == project["title"]


def test_validation(client):
    assert client.post("/projects", json={"title": ""}, headers=ALICE).status_code == 422
    too_long = {"title": "x", "description": "d" * 2001}
    assert client.post("/projects", json=too_long, headers=ALICE).status_code == 422
    assert client.get("/projects/0", headers=ALICE).status_code == 422


def test_requires_auth(client):
    assert client.get("/projects").status_code == 401
    assert client.post("/projects", json={"title": "x"}).status_code == 401
