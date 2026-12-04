from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from backend.research.models import MAX_ABSTRACT_CHARS, MAX_AUTHORS, Paper
from backend.research.sources.base import safe_url

MAX_NOTES_CHARS = 10_000


class PaperIn(BaseModel):
    """A paper the client wants to save, usually straight from /search."""

    title: str = Field(min_length=1, max_length=500)
    authors: list[str] = Field(default_factory=list, max_length=MAX_AUTHORS)
    year: int | None = Field(default=None, ge=1000, le=2100)
    venue: str | None = Field(default=None, max_length=200)
    abstract: str = Field(default="", max_length=MAX_ABSTRACT_CHARS)
    doi: str | None = Field(default=None, max_length=255)
    arxiv_id: str | None = Field(default=None, max_length=64)
    url: str | None = Field(default=None, max_length=2048)
    pdf_url: str | None = Field(default=None, max_length=2048)
    citation_count: int | None = Field(default=None, ge=0)

    def to_paper(self) -> Paper | None:
        """
        Re-clean everything server-side. The client is not trusted: the
        library key is recomputed, text is normalized, and only http(s)
        links are kept.
        """
        return Paper.build(
            title=self.title,
            abstract=self.abstract,
            authors=self.authors,
            venue=self.venue,
            doi=self.doi,
            arxiv_id=self.arxiv_id,
            year=self.year,
            url=safe_url(self.url),
            pdf_url=safe_url(self.pdf_url),
            citation_count=self.citation_count,
        )


class NotesUpdate(BaseModel):
    notes: str = Field(max_length=MAX_NOTES_CHARS)


class LibraryPaperResponse(BaseModel):
    id: int
    paper_key: str
    title: str
    authors: list[str]
    year: int | None
    venue: str | None
    abstract: str
    doi: str | None
    arxiv_id: str | None
    url: str | None
    pdf_url: str | None
    citation_count: int | None
    notes: str
    added_at: datetime

    model_config = ConfigDict(from_attributes=True)
