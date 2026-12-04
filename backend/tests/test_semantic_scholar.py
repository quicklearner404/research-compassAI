import asyncio

import httpx
import pytest

from backend.research.sources.base import SourceError, make_client
from backend.research.sources.semantic_scholar import SemanticScholarSource

RESPONSE = {
    "total": 2,
    "data": [
        {
            "paperId": "abc",
            "title": "Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks",
            "abstract": "Large pre-trained language models ...",
            "year": 2020,
            "venue": "NeurIPS",
            "authors": [{"name": "Patrick Lewis"}, {"name": "Ethan Perez"}],
            "citationCount": 5000,
            "externalIds": {"DOI": "10.5555/3495724.3496517", "ArXiv": "2005.11401"},
            "url": "https://www.semanticscholar.org/paper/abc",
            "openAccessPdf": {"url": "javascript:alert(1)"},
        },
        {"paperId": "no-title", "title": None},
    ],
}


def _source(handler, api_key=None):
    return SemanticScholarSource(make_client(httpx.MockTransport(handler)), api_key=api_key)


def test_parses_and_ranks_results():
    seen = {}

    def handler(request):
        seen["params"] = dict(request.url.params)
        seen["key"] = request.headers.get("x-api-key")
        return httpx.Response(200, json=RESPONSE)

    papers = asyncio.run(_source(handler, api_key="k").search("rag", 5))

    assert len(papers) == 1
    paper = papers[0]
    assert paper.title.startswith("Retrieval-Augmented Generation")
    assert paper.authors == ["Patrick Lewis", "Ethan Perez"]
    assert paper.arxiv_id == "2005.11401"
    assert paper.citation_count == 5000
    assert paper.sources == {"semantic_scholar": 1}
    assert paper.pdf_url is None  # non-http link dropped
    assert seen["params"]["query"] == "rag"
    assert seen["key"] == "k"


@pytest.mark.parametrize("status", [429, 500, 403])
def test_http_errors_become_source_errors(status):
    with pytest.raises(SourceError):
        asyncio.run(_source(lambda r: httpx.Response(status)).search("rag", 5))


def test_network_failure_becomes_source_error():
    def handler(request):
        raise httpx.ConnectTimeout("timeout")

    with pytest.raises(SourceError):
        asyncio.run(_source(handler).search("rag", 5))
