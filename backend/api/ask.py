"""
POST /projects/{id}/ask: a grounded answer, streamed as Server-Sent Events.

    event: sources  data: [{"ref": "P1", "title": ..., "url": ...}, ...]
    event: delta    data: {"text": "..."}             (repeated)
    event: done     data: {"cited": [...], "invalid_citations": [...], "links_removed": 0}
    event: error    data: {"message": "..."}

Everything the stream needs is loaded before it starts, so no database
session is held open while the model writes.
"""

import json
import logging
from dataclasses import asdict

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from backend.api.deps import get_owned_project
from backend.api.library import library
from backend.api.sessions import chat_limiter
from backend.core.auth import get_current_user
from backend.core.security import rate_limit
from backend.dependencies import get_db
from backend.llm.client import ChatModel, get_chat_model
from backend.models.project import Project
from backend.research.grounding import (
    MAX_PAPERS,
    OutputFilter,
    assign_refs,
    build_prompt,
    filtered,
)
from backend.research.relevance import rank_by_relevance
from backend.research.search import PaperSearch
from backend.research.service import get_paper_search
from backend.schemas.ask import AskRequest

logger = logging.getLogger(__name__)

SEARCH_PAPERS_FOR_ANSWER = 8

router = APIRouter(
    prefix="/projects/{project_id}",
    tags=["Ask"],
    dependencies=[Depends(get_current_user), Depends(rate_limit(chat_limiter, "chat"))],
)


def sse(event: str, data) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


@router.post("/ask")
async def ask(
    body: AskRequest,
    project: Project = Depends(get_owned_project),
    db: Session = Depends(get_db),
    search: PaperSearch = Depends(get_paper_search),
    model: ChatModel = Depends(get_chat_model),
):
    if body.scope == "library":
        papers = library.list(db, project)
        if not papers:
            raise HTTPException(status_code=409, detail="This project's library is empty")
        papers = rank_by_relevance(body.question, papers, MAX_PAPERS)
    else:
        result = await search.search(body.question, 20)
        papers = result.papers[:SEARCH_PAPERS_FOR_ANSWER]
        if not papers:
            raise HTTPException(status_code=404, detail="No papers found for this question")

    sources = assign_refs(papers)
    system, user = build_prompt(body.question, sources)
    output = OutputFilter({s.ref for s in sources})

    async def events():
        yield sse("sources", [
            {k: v for k, v in asdict(s).items() if k != "abstract"} for s in sources
        ])
        try:
            async for text in filtered(model.stream(system, user), output):
                yield sse("delta", {"text": text})
        except Exception:
            logger.exception("Answer generation failed for project %s", project.id)
            yield sse("error", {"message": "The language model failed. Please try again."})
            return
        yield sse("done", asdict(output.report))

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
