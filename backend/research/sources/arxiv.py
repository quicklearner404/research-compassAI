"""arXiv search via its Atom API (export.arxiv.org): the freshest preprints."""

import re

import httpx
from defusedxml import ElementTree
from defusedxml.common import DefusedXmlException

from backend.research.models import Paper
from backend.research.sources.base import SourceError, get, safe_url

SEARCH_URL = "https://export.arxiv.org/api/query"
NS = {"atom": "http://www.w3.org/2005/Atom", "arxiv": "http://arxiv.org/schemas/atom"}
MAX_TERMS = 8
_ABS_ID_RE = re.compile(r"arxiv\.org/abs/(.+)$")


def build_query(text: str) -> str:
    """
    Turn free text into an arXiv query that ANDs the words together.
    Only letters, digits and hyphens survive, so user input cannot inject
    arXiv query syntax (field prefixes, boolean operators, parentheses).
    """
    terms = re.findall(r"[\w-]+", text.lower())
    terms = [t for t in terms if t not in {"and", "or", "andnot"}][:MAX_TERMS]
    return " AND ".join(f"all:{t}" for t in terms)


class ArxivSource:
    name = "arxiv"

    def __init__(self, client: httpx.AsyncClient):
        self.client = client

    async def search(self, query: str, limit: int) -> list[Paper]:
        search_query = build_query(query)
        if not search_query:
            return []
        response = await get(
            self.client,
            SEARCH_URL,
            params={
                "search_query": search_query,
                "max_results": min(limit, 50),
                "sortBy": "relevance",
            },
        )
        try:
            root = ElementTree.fromstring(response.content)
        except (ElementTree.ParseError, DefusedXmlException) as exc:
            raise SourceError("arxiv: invalid XML") from exc

        papers = []
        for rank, entry in enumerate(root.findall("atom:entry", NS), start=1):
            paper = _parse(entry, rank)
            if paper is not None:
                papers.append(paper)
        return papers


def _text(entry, path: str) -> str | None:
    node = entry.find(path, NS)
    return node.text if node is not None else None


def _parse(entry, rank: int) -> Paper | None:
    abs_url = _text(entry, "atom:id") or ""
    match = _ABS_ID_RE.search(abs_url)
    if not match:
        return None  # error entries and the like

    published = _text(entry, "atom:published") or ""
    pdf_url = None
    for link in entry.findall("atom:link", NS):
        if link.get("title") == "pdf":
            pdf_url = safe_url(link.get("href"))

    return Paper.build(
        title=_text(entry, "atom:title"),
        abstract=_text(entry, "atom:summary"),
        authors=[_text(a, "atom:name") or "" for a in entry.findall("atom:author", NS)],
        venue="arXiv",
        doi=_text(entry, "arxiv:doi"),
        arxiv_id=match.group(1),
        year=int(published[:4]) if published[:4].isdigit() else None,
        url=safe_url(abs_url.replace("http://", "https://", 1)),
        pdf_url=pdf_url,
        sources={"arxiv": rank},
    )
