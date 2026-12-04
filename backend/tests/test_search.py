import asyncio

import pytest

from backend.research.models import Paper
from backend.research.search import PaperSearch, TTLCache, merge_papers, score
from backend.research.sources.base import SourceError


class FakeSource:
    def __init__(self, name, papers=(), error=None, delay=0.0):
        self.name = name
        self.papers = list(papers)
        self.error = error
        self.delay = delay
        self.calls = 0

    async def search(self, query, limit):
        self.calls += 1
        if self.delay:
            await asyncio.sleep(self.delay)
        if self.error:
            raise self.error
        return self.papers[:limit]


def p(title, source, rank, **kw):
    return Paper.build(title=title, sources={source: rank}, **kw)


def test_merges_same_paper_across_sources_by_any_identifier():
    s2 = p("RAG for NLP", "semantic_scholar", 1, doi="10.5555/x", arxiv_id="2005.11401",
           citation_count=5000, abstract="short")
    oa = p("Retrieval-Augmented Generation for NLP", "openalex", 2,
           doi="10.48550/arxiv.2005.11401", citation_count=4200, abstract="a much longer abstract")
    ax = p("rag for nlp", "arxiv", 3, venue="arXiv", pdf_url="https://arxiv.org/pdf/2005.11401")

    [merged] = merge_papers([s2, oa, ax])

    assert merged.title == "RAG for NLP"  # most trusted source wins
    assert merged.doi == "10.5555/x"  # publisher DOI preferred over arXiv's
    assert merged.arxiv_id == "2005.11401"
    assert merged.citation_count == 5000
    assert merged.abstract == "a much longer abstract"
    assert merged.pdf_url == "https://arxiv.org/pdf/2005.11401"
    assert merged.sources == {"semantic_scholar": 1, "openalex": 2, "arxiv": 3}


def test_distinct_papers_stay_separate():
    assert len(merge_papers([p("A", "arxiv", 1), p("B", "arxiv", 2)])) == 2


def test_agreement_between_sources_outranks_a_single_top_hit():
    shared = p("Shared", "semantic_scholar", 3).model_copy(
        update={"sources": {"semantic_scholar": 3, "openalex": 3}}
    )
    lone = p("Lone", "arxiv", 1)

    assert score(shared) > score(lone)


def test_search_survives_failing_and_slow_sources():
    good = FakeSource("semantic_scholar", [p("Good paper", "semantic_scholar", 1)])
    broken = FakeSource("openalex", error=SourceError("down"))
    slow = FakeSource("arxiv", [p("Slow", "arxiv", 1)], delay=1.0)

    result = asyncio.run(PaperSearch([good, broken, slow], per_source_timeout=0.05).search("x"))

    assert [paper.title for paper in result.papers] == ["Good paper"]
    assert sorted(result.failed_sources) == ["arxiv", "openalex"]


def test_results_are_cached_by_normalized_query():
    source = FakeSource("arxiv", [p("A", "arxiv", 1)])
    search = PaperSearch([source])

    first = asyncio.run(search.search("Graph  Neural Nets"))
    second = asyncio.run(search.search("graph neural nets"))

    assert source.calls == 1
    assert not first.cached and second.cached


def test_total_failure_is_not_cached():
    source = FakeSource("arxiv", error=SourceError("down"))
    search = PaperSearch([source])

    asyncio.run(search.search("x"))
    asyncio.run(search.search("x"))

    assert source.calls == 2


def test_ttl_cache_expires_and_evicts():
    now = [0.0]
    cache = TTLCache(ttl=10, max_entries=2, clock=lambda: now[0])
    cache.set("a", 1)
    cache.set("b", 2)
    cache.set("c", 3)

    assert cache.get("a") is None  # evicted (least recently used)
    now[0] = 11
    assert cache.get("b") is None  # expired


def test_cancellation_is_not_swallowed():
    class Cancelling(FakeSource):
        async def search(self, query, limit):
            raise asyncio.CancelledError

    with pytest.raises(asyncio.CancelledError):
        asyncio.run(PaperSearch([Cancelling("arxiv")]).search("x"))
