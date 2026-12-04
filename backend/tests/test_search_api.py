import pytest

from backend.research.models import Paper
from backend.research.search import PaperSearch
from backend.research.service import get_paper_search
from backend.tests.auth_helpers import auth_headers
from backend.tests.test_search import FakeSource

HEADERS = auth_headers("searcher")


@pytest.fixture
def fake_search(client):
    from backend.app import app

    source = FakeSource("arxiv", [
        Paper.build(title="Attention Is All You Need", arxiv_id="1706.03762",
                    sources={"arxiv": 1}, year=2017),
    ])
    app.dependency_overrides[get_paper_search] = lambda: PaperSearch([source])
    yield source


def test_search_returns_papers(client, fake_search):
    response = client.get("/search", params={"q": "transformers"}, headers=HEADERS)

    assert response.status_code == 200
    body = response.json()
    assert body["query"] == "transformers"
    assert body["papers"][0]["key"] == "arxiv:1706.03762"
    assert body["papers"][0]["sources"] == ["arxiv"]


def test_search_requires_auth(client, fake_search):
    assert client.get("/search", params={"q": "transformers"}).status_code == 401


@pytest.mark.parametrize("params", [{"q": "x"}, {"q": "x" * 301}, {"q": "ok query", "limit": 500}])
def test_search_validates_input(client, fake_search, params):
    assert client.get("/search", params=params, headers=HEADERS).status_code == 422


def test_search_is_rate_limited(client, fake_search):
    from backend.core.limits import search_limiter

    codes = [client.get("/search", params={"q": "abc"}, headers=HEADERS).status_code
             for _ in range(search_limiter.limit + 1)]

    assert codes[-1] == 429
