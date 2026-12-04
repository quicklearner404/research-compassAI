"""Process-wide PaperSearch wired to the real sources over one HTTP client."""

from backend.research.search import PaperSearch
from backend.research.sources.arxiv import ArxivSource
from backend.research.sources.base import make_client
from backend.research.sources.openalex import OpenAlexSource
from backend.research.sources.semantic_scholar import SemanticScholarSource
from config import OPENALEX_MAILTO, SEMANTIC_SCHOLAR_API_KEY

_client = None
_search: PaperSearch | None = None


def get_paper_search() -> PaperSearch:
    global _client, _search
    if _search is None:
        _client = make_client()
        _search = PaperSearch([
            SemanticScholarSource(_client, api_key=SEMANTIC_SCHOLAR_API_KEY),
            OpenAlexSource(_client, mailto=OPENALEX_MAILTO),
            ArxivSource(_client),
        ])
    return _search


async def close_paper_search() -> None:
    global _client, _search
    if _client is not None:
        await _client.aclose()
    _client = None
    _search = None
