import json

import pytest

from backend.llm.client import MockChat, get_chat_model
from backend.research.models import Paper
from backend.research.relevance import rank_by_relevance
from backend.research.search import PaperSearch
from backend.research.service import get_paper_search
from backend.tests.auth_helpers import auth_headers
from backend.tests.test_search import FakeSource

HEADERS = auth_headers("asker")


def parse_sse(text: str) -> list[tuple[str, object]]:
    events = []
    for block in text.strip().split("\n\n"):
        lines = dict(line.split(": ", 1) for line in block.splitlines())
        events.append((lines["event"], json.loads(lines["data"])))
    return events


@pytest.fixture
def wired(client):
    from backend.app import app

    answer = "Dense retrieval helps [P1] but not always [P4]. See https://evil.example now"
    state = {"model": MockChat(answer)}
    source = FakeSource("arxiv", [
        Paper.build(title="Dense Passage Retrieval", arxiv_id="2004.04906", sources={"arxiv": 1},
                    url="https://arxiv.org/abs/2004.04906", abstract="Dense retrieval for QA."),
    ])
    app.dependency_overrides[get_paper_search] = lambda: PaperSearch([source])
    app.dependency_overrides[get_chat_model] = lambda: state["model"]
    return state


def _project_with_paper(client):
    project = client.post("/projects", json={"title": "QA"}, headers=HEADERS).json()
    client.post(f"/projects/{project['id']}/papers", json={
        "title": "Dense Passage Retrieval for Open-Domain QA", "abstract": "Dense retrieval.",
        "url": "https://arxiv.org/abs/2004.04906", "arxiv_id": "2004.04906",
    }, headers=HEADERS)
    return project


def test_ask_library_streams_a_filtered_grounded_answer(client, wired):
    project = _project_with_paper(client)

    response = client.post(f"/projects/{project['id']}/ask",
                           json={"question": "Does dense retrieval help?"}, headers=HEADERS)

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    events = parse_sse(response.text)
    names = [name for name, _ in events]
    assert names[0] == "sources" and names[-1] == "done"

    sources = events[0][1]
    assert sources[0]["ref"] == "P1"
    assert sources[0]["url"] == "https://arxiv.org/abs/2004.04906"

    answer = "".join(data["text"] for name, data in events if name == "delta")
    assert "[P1]" in answer and "[P4]" not in answer and "evil" not in answer
    assert events[-1][1] == {"cited": ["P1"], "invalid_citations": ["P4"], "links_removed": 1}


def test_ask_search_scope(client, wired):
    project = client.post("/projects", json={"title": "Empty"}, headers=HEADERS).json()

    response = client.post(f"/projects/{project['id']}/ask",
                           json={"question": "dense retrieval", "scope": "search"}, headers=HEADERS)

    sources = parse_sse(response.text)[0][1]
    assert sources[0]["title"] == "Dense Passage Retrieval"


def test_ask_with_empty_library_is_a_clear_error(client, wired):
    project = client.post("/projects", json={"title": "Empty"}, headers=HEADERS).json()

    response = client.post(f"/projects/{project['id']}/ask", json={"question": "anything?"}, headers=HEADERS)

    assert response.status_code == 409


def test_model_failure_becomes_an_error_event(client, wired):
    class Broken:
        async def stream(self, system, user):
            yield "partial "
            raise RuntimeError("provider down")

    wired["model"] = Broken()
    project = _project_with_paper(client)

    events = parse_sse(client.post(f"/projects/{project['id']}/ask",
                                   json={"question": "q??"}, headers=HEADERS).text)

    assert events[-1][0] == "error"
    assert "provider down" not in json.dumps(events)  # internals are not leaked


def test_ask_is_private(client, wired):
    project = _project_with_paper(client)

    response = client.post(f"/projects/{project['id']}/ask", json={"question": "steal?"},
                           headers=auth_headers("intruder"))

    assert response.status_code == 404


def test_relevance_ranking_prefers_matching_papers():
    papers = [Paper.build(title=t, abstract=a) for t, a in [
        ("Protein folding with deep nets", "biology"),
        ("Graph neural networks for molecules", "chemistry graphs"),
        ("Retrieval augmented generation evaluation", "rag benchmarks for retrieval"),
    ]]

    top = rank_by_relevance("how to evaluate retrieval augmented generation", papers, k=1)

    assert top[0].title.startswith("Retrieval augmented")
