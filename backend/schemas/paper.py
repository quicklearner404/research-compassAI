from pydantic import BaseModel, Field

from backend.research.models import Paper


class PaperOut(BaseModel):
    key: str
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
    sources: list[str]

    @classmethod
    def from_paper(cls, paper: Paper) -> "PaperOut":
        return cls(
            key=paper.key,
            sources=sorted(paper.sources),
            **paper.model_dump(exclude={"sources"}),
        )


class SearchResponse(BaseModel):
    query: str
    papers: list[PaperOut]
    failed_sources: list[str] = Field(default_factory=list)
    took_ms: int
    cached: bool
