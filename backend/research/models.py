"""The normalized paper record every search source produces."""

import re
import unicodedata

from pydantic import BaseModel, Field

MAX_TITLE_CHARS = 500
MAX_ABSTRACT_CHARS = 4000
MAX_AUTHORS = 25

_DOI_PREFIX_RE = re.compile(r"^(?:https?://(?:dx\.)?doi\.org/|doi:)", re.IGNORECASE)
_ARXIV_VERSION_RE = re.compile(r"v\d+$")
_WS_RE = re.compile(r"\s+")
# arXiv registers DOIs for its papers: 10.48550/arXiv.2005.11401
_ARXIV_DOI_RE = re.compile(r"^10\.48550/arxiv\.(.+)$")


def clean_text(value: str | None, max_chars: int) -> str:
    """
    Normalize untrusted text from an external API: drop control and
    format characters (which can hide text from people while models still
    read it), collapse whitespace and cap the length.
    """
    if not value:
        return ""
    kept = "".join(
        ch for ch in unicodedata.normalize("NFKC", value)
        if ch in "\n\t " or unicodedata.category(ch)[0] != "C"
    )
    text = _WS_RE.sub(" ", kept).strip()
    if len(text) > max_chars:
        text = text[: max_chars - 1].rstrip() + "…"
    return text


def normalize_doi(doi: str | None) -> str | None:
    if not doi:
        return None
    doi = _DOI_PREFIX_RE.sub("", doi.strip()).lower()
    return doi if doi.startswith("10.") else None


def normalize_arxiv_id(arxiv_id: str | None) -> str | None:
    if not arxiv_id:
        return None
    arxiv_id = arxiv_id.strip().lower().removeprefix("arxiv:")
    return _ARXIV_VERSION_RE.sub("", arxiv_id) or None


def title_key(title: str) -> str:
    """Loose key for matching the same paper across sources by title."""
    return " ".join(re.findall(r"[a-z0-9]+", title.lower()))


class Paper(BaseModel):
    title: str
    authors: list[str] = Field(default_factory=list)
    year: int | None = None
    venue: str | None = None
    abstract: str = ""
    doi: str | None = None
    arxiv_id: str | None = None
    url: str | None = None
    pdf_url: str | None = None
    citation_count: int | None = None
    # Which sources returned this paper, and its rank (1 = best) in each.
    sources: dict[str, int] = Field(default_factory=dict)

    @property
    def key(self) -> str:
        """Stable identity: DOI, else arXiv id, else normalized title."""
        if self.doi:
            return f"doi:{self.doi}"
        if self.arxiv_id:
            return f"arxiv:{self.arxiv_id}"
        return f"title:{title_key(self.title)}"

    @classmethod
    def build(cls, *, title: str | None, abstract: str | None = None,
              authors: list[str] | None = None, venue: str | None = None,
              doi: str | None = None, arxiv_id: str | None = None,
              **fields) -> "Paper | None":
        """Construct from raw API values, cleaning them. None if no usable title."""
        title = clean_text(title, MAX_TITLE_CHARS)
        if not title:
            return None
        names = [clean_text(a, 120) for a in (authors or [])]
        doi = normalize_doi(doi)
        if doi and not arxiv_id and (match := _ARXIV_DOI_RE.match(doi)):
            arxiv_id = match.group(1)
        return cls(
            title=title,
            abstract=clean_text(abstract, MAX_ABSTRACT_CHARS),
            authors=[n for n in names if n][:MAX_AUTHORS],
            venue=clean_text(venue, 200) or None,
            doi=doi,
            arxiv_id=normalize_arxiv_id(arxiv_id),
            **fields,
        )
