"""Shared per-user rate limiters."""

from backend.core.security import RateLimiter
from config import CHAT_RATE_LIMIT_PER_MINUTE, SEARCH_RATE_LIMIT_PER_MINUTE

# LLM-backed requests (they cost money per call).
llm_limiter = RateLimiter(limit=CHAT_RATE_LIMIT_PER_MINUTE, window=60)
# Literature searches (they spend our quota with external APIs).
search_limiter = RateLimiter(limit=SEARCH_RATE_LIMIT_PER_MINUTE, window=60)
