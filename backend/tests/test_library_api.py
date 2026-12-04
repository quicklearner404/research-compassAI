from backend.tests.auth_helpers import auth_headers

ALICE = auth_headers("lib-alice")
BOB = auth_headers("lib-bob")

PAPER = {
    "title": "Attention Is All You Need",
    "authors": ["Ashish Vaswani", "Noam Shazeer"],
    "year": 2017,
    "venue": "NeurIPS",
    "abstract": "The dominant sequence transduction models...",
    "arxiv_id": "1706.03762v7",
    "url": "https://arxiv.org/abs/1706.03762",
    "citation_count": 100000,
}


def _project(client, headers=ALICE):
    return client.post("/projects", json={"title": "Transformers FYP"}, headers=headers).json()


def _papers_url(project):
    return f"/projects/{project['id']}/papers"


def test_save_list_and_remove(client):
    project = _project(client)

    saved = client.post(_papers_url(project), json=PAPER, headers=ALICE)
    assert saved.status_code == 201
    row = saved.json()
    assert row["paper_key"] == "arxiv:1706.03762"  # computed server-side

    listed = client.get(_papers_url(project), headers=ALICE).json()
    assert [p["id"] for p in listed] == [row["id"]]

    assert client.delete(f"{_papers_url(project)}/{row['id']}", headers=ALICE).status_code == 204
    assert client.get(_papers_url(project), headers=ALICE).json() == []


def test_saving_twice_is_idempotent(client):
    project = _project(client)

    first = client.post(_papers_url(project), json=PAPER, headers=ALICE)
    again = client.post(_papers_url(project), json={**PAPER, "arxiv_id": "1706.03762"}, headers=ALICE)

    assert first.status_code == 201
    assert again.status_code == 200
    assert again.json()["id"] == first.json()["id"]


def test_client_input_is_sanitized(client):
    project = _project(client)
    hostile = {
        **PAPER,
        "title": "Innocent​ title‮",
        "url": "javascript:alert(document.cookie)",
        "pdf_url": "data:text/html,<script>x</script>",
    }

    row = client.post(_papers_url(project), json=hostile, headers=ALICE).json()

    assert row["title"] == "Innocent title"
    assert row["url"] is None
    assert row["pdf_url"] is None


def test_notes(client):
    project = _project(client)
    row = client.post(_papers_url(project), json=PAPER, headers=ALICE).json()

    url = f"{_papers_url(project)}/{row['id']}"
    updated = client.patch(url, json={"notes": "Key baseline"}, headers=ALICE)

    assert updated.json()["notes"] == "Key baseline"


def test_library_is_private(client):
    project = _project(client)
    row = client.post(_papers_url(project), json=PAPER, headers=ALICE).json()
    item = f"{_papers_url(project)}/{row['id']}"

    assert client.get(_papers_url(project), headers=BOB).status_code == 404
    assert client.post(_papers_url(project), json=PAPER, headers=BOB).status_code == 404
    assert client.patch(item, json={"notes": "x"}, headers=BOB).status_code == 404
    assert client.delete(item, headers=BOB).status_code == 404


def test_paper_ids_are_scoped_to_their_project(client):
    first, second = _project(client), _project(client)
    row = client.post(_papers_url(first), json=PAPER, headers=ALICE).json()

    assert client.delete(f"{_papers_url(second)}/{row['id']}", headers=ALICE).status_code == 404


def test_deleting_a_project_deletes_its_library(client):
    from backend.database import SessionLocal
    from backend.models.library_paper import LibraryPaper

    project = _project(client)
    row = client.post(_papers_url(project), json=PAPER, headers=ALICE).json()
    client.delete(f"/projects/{project['id']}", headers=ALICE)

    with SessionLocal() as db:
        assert db.get(LibraryPaper, row["id"]) is None


def test_validation(client):
    project = _project(client)
    url = _papers_url(project)

    assert client.post(url, json={**PAPER, "title": ""}, headers=ALICE).status_code == 422
    assert client.post(url, json={**PAPER, "authors": ["a"] * 26}, headers=ALICE).status_code == 422
    assert client.post(url, json={**PAPER, "title": "​"}, headers=ALICE).status_code == 422
