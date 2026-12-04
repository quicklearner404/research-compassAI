import re

from fastapi import APIRouter, Depends, HTTPException, Path, Response, status
from sqlalchemy.orm import Session

from backend.api.deps import get_owned_project
from backend.core.auth import get_current_user
from backend.dependencies import get_db
from backend.models.library_paper import LibraryPaper
from backend.models.project import Project
from backend.repositories.library_repository import (
    MAX_PAPERS_PER_PROJECT,
    LibraryFullError,
    LibraryRepository,
)
from backend.research.bibtex import to_bibtex
from backend.schemas.library import LibraryPaperResponse, NotesUpdate, PaperIn

router = APIRouter(
    prefix="/projects/{project_id}/papers",
    tags=["Library"],
    dependencies=[Depends(get_current_user)],
)

library = LibraryRepository()


def get_library_paper(
    paper_id: int = Path(ge=1),
    project: Project = Depends(get_owned_project),
    db: Session = Depends(get_db),
) -> LibraryPaper:
    row = library.get(db, project, paper_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Paper not found")
    return row


@router.get("", response_model=list[LibraryPaperResponse])
def list_papers(project: Project = Depends(get_owned_project), db: Session = Depends(get_db)):
    return library.list(db, project)


@router.post("", response_model=LibraryPaperResponse)
def save_paper(
    body: PaperIn,
    response: Response,
    project: Project = Depends(get_owned_project),
    db: Session = Depends(get_db),
):
    paper = body.to_paper()
    if paper is None:
        raise HTTPException(status_code=422, detail="Paper needs a title")
    try:
        row, created = library.add(db, project, paper)
    except LibraryFullError:
        raise HTTPException(
            status_code=409,
            detail=f"A project can hold at most {MAX_PAPERS_PER_PROJECT} papers",
        ) from None
    response.status_code = status.HTTP_201_CREATED if created else status.HTTP_200_OK
    return row


@router.patch("/{paper_id}", response_model=LibraryPaperResponse)
def update_notes(
    body: NotesUpdate,
    row: LibraryPaper = Depends(get_library_paper),
    db: Session = Depends(get_db),
):
    return library.update_notes(db, row, body.notes)


@router.delete("/{paper_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_paper(row: LibraryPaper = Depends(get_library_paper), db: Session = Depends(get_db)):
    library.remove(db, row)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


export_router = APIRouter(
    prefix="/projects/{project_id}/export",
    tags=["Library"],
    dependencies=[Depends(get_current_user)],
)


@export_router.get("/bibtex", response_class=Response)
def export_bibtex(project: Project = Depends(get_owned_project), db: Session = Depends(get_db)):
    papers = sorted(library.list(db, project), key=lambda p: (p.year or 0, p.title))
    filename = re.sub(r"[^A-Za-z0-9_-]+", "-", project.title).strip("-")[:60] or "references"
    return Response(
        content=to_bibtex(papers),
        media_type="application/x-bibtex; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}.bib"'},
    )
