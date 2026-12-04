"""
Literature search across every source at once.

1. Query all sources in parallel, each with its own deadline. A slow or
   failing source is reported, never fatal.
2. Merge records of the same paper (shared DOI, arXiv id or title).
3. Rank by reciprocal rank fusion (each source's own relevance order),
   with a small boost for well-cited work.
4. Cache results briefly: students re-run the same searches constantly.
"""

import asyncio
import math
import time
from collections import OrderedDict
from dataclasses import dataclass, field

from backend.research.models import Paper, title_key
from backend.research.sources.base import PaperSource

RRF_K = 60
CITATION_WEIGHT = 0.002
SOURCE_PRIORITY = ("semantic_scholar", "openalex", "arxiv")


@dataclass
class SearchResult:
    query: str
    papers: list[Paper]
    failed_sources: list[str] = field(default_factory=list)
    took_ms: int = 0
    cached: bool = False


class TTLCache:
    """Small in-process LRU cache whose entries expire after ttl seconds."""

    def __init__(self, ttl: float, max_entries: int = 256, clock=time.monotonic):
        self.ttl = ttl
        self.max_entries = max_entries
        self._clock = clock
        self._data: OrderedDict[str, tuple[float, object]] = OrderedDict()

    def get(self, key: str):
        item = self._data.get(key)
        if item is None:
            return None
        expires, value = item
        if expires < self._clock():
            del self._data[key]
            return None
        self._data.move_to_end(key)
        return value

    def set(self, key: str, value) -> None:
        self._data[key] = (self._clock() + self.ttl, value)
        self._data.move_to_end(key)
        while len(self._data) > self.max_entries:
            self._data.popitem(last=False)


def _identifiers(paper: Paper) -> list[str]:
    ids = [f"title:{title_key(paper.title)}"]
    if paper.doi:
        ids.append(f"doi:{paper.doi}")
    if paper.arxiv_id:
        ids.append(f"arxiv:{paper.arxiv_id}")
    return ids


def _priority(paper: Paper) -> int:
    ranks = [SOURCE_PRIORITY.index(s) for s in paper.sources if s in SOURCE_PRIORITY]
    return min(ranks, default=len(SOURCE_PRIORITY))


def _combine(records: list[Paper]) -> Paper:
    """Merge records of one paper, preferring the most trusted source per field."""
    records = sorted(records, key=_priority)
    first = lambda attr: next((getattr(r, attr) for r in records if getattr(r, attr)), None)  # noqa: E731
    citations = [r.citation_count for r in records if r.citation_count is not None]
    sources: dict[str, int] = {}
    for record in records:
        for name, rank in record.sources.items():
            sources[name] = min(rank, sources.get(name, rank))

    doi = first("doi")
    arxiv_id = first("arxiv_id")
    # An arXiv DOI and a journal DOI can both exist; keep the publisher's.
    publisher_dois = [r.doi for r in records if r.doi and not r.doi.startswith("10.48550/")]
    if publisher_dois:
        doi = publisher_dois[0]

    return Paper(
        title=records[0].title,
        authors=max((r.authors for r in records), key=len),
        year=first("year"),
        venue=next((r.venue for r in records if r.venue and r.venue != "arXiv"), None) or first("venue"),
        abstract=max((r.abstract for r in records), key=len),
        doi=doi,
        arxiv_id=arxiv_id,
        url=first("url"),
        pdf_url=first("pdf_url"),
        citation_count=max(citations) if citations else None,
        sources=sources,
    )


def merge_papers(papers: list[Paper]) -> list[Paper]:
    """Group records that share any identifier (union-find), then combine each group."""
    parent = list(range(len(papers)))

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    owner: dict[str, int] = {}
    for i, paper in enumerate(papers):
        for ident in _identifiers(paper):
            if ident in owner:
                parent[find(i)] = find(owner[ident])
            else:
                owner[ident] = i

    groups: dict[int, list[Paper]] = {}
    for i, paper in enumerate(papers):
        groups.setdefault(find(i), []).append(paper)
    return [_combine(group) for group in groups.values()]


def score(paper: Paper) -> float:
    fused = sum(1 / (RRF_K + rank) for rank in paper.sources.values())
    return fused + CITATION_WEIGHT * math.log10(1 + (paper.citation_count or 0))


def normalize_query(query: str) -> str:
    return " ".join(query.lower().split())


class PaperSearch:

    def __init__(self, sources: list[PaperSource], per_source_timeout: float = 10.0,
                 cache: TTLCache | None = None):
        self.sources = sources
        self.per_source_timeout = per_source_timeout
        self.cache = cache if cache is not None else TTLCache(ttl=15 * 60)

    async def search(self, query: str, limit: int = 20) -> SearchResult:
        query = normalize_query(query)
        cache_key = f"{limit}:{query}"
        if (hit := self.cache.get(cache_key)) is not None:
            return SearchResult(query, hit.papers, hit.failed_sources, 0, cached=True)

        started = time.perf_counter()
        outcomes = await asyncio.gather(
            *(asyncio.wait_for(s.search(query, limit), self.per_source_timeout) for s in self.sources),
            return_exceptions=True,
        )

        found: list[Paper] = []
        failed: list[str] = []
        for source, outcome in zip(self.sources, outcomes, strict=True):
            if isinstance(outcome, BaseException):
                if not isinstance(outcome, Exception):
                    raise outcome  # never swallow cancellation
                failed.append(source.name)
            else:
                found.extend(outcome)

        papers = sorted(merge_papers(found), key=score, reverse=True)[:limit]
        result = SearchResult(
            query=query,
            papers=papers,
            failed_sources=failed,
            took_ms=int((time.perf_counter() - started) * 1000),
        )
        # Don't cache a search where every source failed.
        if len(failed) < len(self.sources):
            self.cache.set(cache_key, result)
        return result
