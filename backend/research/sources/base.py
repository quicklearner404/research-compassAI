"""Shared HTTP plumbing for the scholarly search sources."""

from typing import Protocol
from urllib.parse import urlsplit

import httpx

from backend.research.models import Paper
from config import VERSION

USER_AGENT = f"ResearchCompass/{VERSION} (literature review assistant)"
DEFAULT_TIMEOUT = httpx.Timeout(8.0, connect=4.0)
MAX_RESPONSE_BYTES = 5 * 1024 * 1024


class SourceError(Exception):
    """A source failed; the search continues with the others."""


class PaperSource(Protocol):
    name: str

    async def search(self, query: str, limit: int) -> list[Paper]: ...


def make_client(transport: httpx.AsyncBaseTransport | None = None) -> httpx.AsyncClient:
    return httpx.AsyncClient(
        timeout=DEFAULT_TIMEOUT,
        headers={"User-Agent": USER_AGENT},
        follow_redirects=False,
        transport=transport,
    )


async def get(client: httpx.AsyncClient, url: str, **kwargs) -> httpx.Response:
    """GET with uniform error handling and a response size cap."""
    try:
        response = await client.get(url, **kwargs)
    except httpx.HTTPError as exc:
        raise SourceError(f"{urlsplit(url).netloc}: {type(exc).__name__}") from exc

    if response.status_code == 429:
        raise SourceError(f"{urlsplit(url).netloc}: rate limited")
    if response.status_code != 200:
        raise SourceError(f"{urlsplit(url).netloc}: HTTP {response.status_code}")
    if len(response.content) > MAX_RESPONSE_BYTES:
        raise SourceError(f"{urlsplit(url).netloc}: response too large")
    return response


def safe_url(url: str | None) -> str | None:
    """Keep only http(s) links; drops javascript:, data: and the like."""
    if not url or not isinstance(url, str):
        return None
    url = url.strip()
    return url if urlsplit(url).scheme in {"http", "https"} else None
