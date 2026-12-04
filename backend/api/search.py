from fastapi import APIRouter, Depends, Query

from backend.core.auth import get_current_user
from backend.core.security import RateLimiter, rate_limit
from backend.research.search import PaperSearch
from backend.research.service import get_paper_search
from backend.schemas.paper import PaperOut, SearchResponse
from config import SEARCH_RATE_LIMIT_PER_MINUTE

search_limiter = RateLimiter(limit=SEARCH_RATE_LIMIT_PER_MINUTE, window=60)

router = APIRouter(
    prefix="/search",
    tags=["Search"],
    dependencies=[Depends(get_current_user), Depends(rate_limit(search_limiter, "search"))],
)


@router.get("", response_model=SearchResponse)
async def search_papers(
    q: str = Query(min_length=2, max_length=300, description="Topic or research question"),
    limit: int = Query(20, ge=1, le=50),
    search: PaperSearch = Depends(get_paper_search),
):
    result = await search.search(q, limit)
    return SearchResponse(
        query=result.query,
        papers=[PaperOut.from_paper(p) for p in result.papers],
        failed_sources=result.failed_sources,
        took_ms=result.took_ms,
        cached=result.cached,
    )
