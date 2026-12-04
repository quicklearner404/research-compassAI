import asyncio

import httpx

from backend.research.sources.base import make_client
from backend.research.sources.openalex import OpenAlexSource, rebuild_abstract

RESPONSE = {
    "results": [
        {
            "id": "https://openalex.org/W3027879771",
            "doi": "https://doi.org/10.48550/arxiv.2005.11401",
            "title": "Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks",
            "publication_year": 2020,
            "authorships": [{"author": {"display_name": "Patrick Lewis"}}],
            "cited_by_count": 4200,
            "abstract_inverted_index": {"models": [1], "Large": [0], "struggle": [2]},
            "primary_location": {
                "landing_page_url": "https://arxiv.org/abs/2005.11401",
                "source": {"display_name": "arXiv (Cornell University)"},
            },
            "best_oa_location": {"pdf_url": "https://arxiv.org/pdf/2005.11401"},
        }
    ]
}


def test_rebuild_abstract_orders_words_and_ignores_junk():
    assert rebuild_abstract({"b": [1], "a": [0], "c": [2, -5, "x"]}) == "a b c"
    assert rebuild_abstract(None) == ""


def test_parses_results():
    seen = {}

    def handler(request):
        seen["params"] = dict(request.url.params)
        return httpx.Response(200, json=RESPONSE)

    source = OpenAlexSource(make_client(httpx.MockTransport(handler)), mailto="ops@example.org")
    [paper] = asyncio.run(source.search("rag", 5))

    assert paper.abstract == "Large models struggle"
    assert paper.doi == "10.48550/arxiv.2005.11401"
    assert paper.arxiv_id == "2005.11401"  # derived from arXiv's DOI
    assert paper.venue == "arXiv (Cornell University)"
    assert paper.pdf_url == "https://arxiv.org/pdf/2005.11401"
    assert paper.sources == {"openalex": 1}
    assert seen["params"]["mailto"] == "ops@example.org"
