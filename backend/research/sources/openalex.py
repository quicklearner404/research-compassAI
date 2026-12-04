"""OpenAlex works search (api.openalex.org): broad coverage across all fields."""

import httpx

from backend.research.models import Paper
from backend.research.sources.base import SourceError, get, safe_url

SEARCH_URL = "https://api.openalex.org/works"
SELECT = ",".join([
    "id", "doi", "title", "publication_year", "authorships", "cited_by_count",
    "abstract_inverted_index", "primary_location", "best_oa_location",
])


def rebuild_abstract(inverted_index: dict | None) -> str:
    """OpenAlex ships abstracts as {word: [positions]}; put the words back in order."""
    if not isinstance(inverted_index, dict):
        return ""
    positions: dict[int, str] = {}
    for word, indexes in inverted_index.items():
        for index in indexes if isinstance(indexes, list) else []:
            if isinstance(index, int) and 0 <= index < 10_000:
                positions[index] = word
    return " ".join(positions[i] for i in sorted(positions))


class OpenAlexSource:
    name = "openalex"

    def __init__(self, client: httpx.AsyncClient, mailto: str | None = None):
        self.client = client
        self.mailto = mailto

    async def search(self, query: str, limit: int) -> list[Paper]:
        params = {"search": query, "per-page": min(limit, 50), "select": SELECT}
        if self.mailto:
            params["mailto"] = self.mailto
        response = await get(self.client, SEARCH_URL, params=params)
        try:
            items = response.json().get("results") or []
        except ValueError as exc:
            raise SourceError("openalex: invalid JSON") from exc

        papers = []
        for rank, item in enumerate(items, start=1):
            paper = _parse(item, rank)
            if paper is not None:
                papers.append(paper)
        return papers


def _parse(item: dict, rank: int) -> Paper | None:
    if not isinstance(item, dict):
        return None
    location = item.get("primary_location") or {}
    source = location.get("source") or {}
    open_access = item.get("best_oa_location") or {}
    year = item.get("publication_year")
    citations = item.get("cited_by_count")
    return Paper.build(
        title=item.get("title"),
        abstract=rebuild_abstract(item.get("abstract_inverted_index")),
        authors=[
            (a.get("author") or {}).get("display_name", "")
            for a in item.get("authorships") or []
            if isinstance(a, dict)
        ],
        venue=source.get("display_name"),
        doi=item.get("doi"),
        year=year if isinstance(year, int) else None,
        url=safe_url(location.get("landing_page_url")) or safe_url(item.get("id")),
        pdf_url=safe_url(open_access.get("pdf_url")),
        citation_count=citations if isinstance(citations, int) else None,
        sources={"openalex": rank},
    )
