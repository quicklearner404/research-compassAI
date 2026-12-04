"""Semantic Scholar Academic Graph search (api.semanticscholar.org)."""

import httpx

from backend.research.models import Paper
from backend.research.sources.base import SourceError, get, safe_url

SEARCH_URL = "https://api.semanticscholar.org/graph/v1/paper/search"
FIELDS = "title,abstract,year,venue,authors,citationCount,externalIds,url,openAccessPdf"


class SemanticScholarSource:
    name = "semantic_scholar"

    def __init__(self, client: httpx.AsyncClient, api_key: str | None = None):
        self.client = client
        self.api_key = api_key

    async def search(self, query: str, limit: int) -> list[Paper]:
        headers = {"x-api-key": self.api_key} if self.api_key else {}
        response = await get(
            self.client,
            SEARCH_URL,
            params={"query": query, "limit": min(limit, 100), "fields": FIELDS},
            headers=headers,
        )
        try:
            items = response.json().get("data") or []
        except ValueError as exc:
            raise SourceError("semantic_scholar: invalid JSON") from exc

        papers = []
        for rank, item in enumerate(items, start=1):
            paper = _parse(item, rank)
            if paper is not None:
                papers.append(paper)
        return papers


def _parse(item: dict, rank: int) -> Paper | None:
    if not isinstance(item, dict):
        return None
    ids = item.get("externalIds") or {}
    pdf = item.get("openAccessPdf") or {}
    citations = item.get("citationCount")
    year = item.get("year")
    return Paper.build(
        title=item.get("title"),
        abstract=item.get("abstract"),
        authors=[a.get("name", "") for a in item.get("authors") or [] if isinstance(a, dict)],
        venue=item.get("venue"),
        doi=ids.get("DOI"),
        arxiv_id=ids.get("ArXiv"),
        year=year if isinstance(year, int) else None,
        url=safe_url(item.get("url")),
        pdf_url=safe_url(pdf.get("url")),
        citation_count=citations if isinstance(citations, int) else None,
        sources={"semantic_scholar": rank},
    )
