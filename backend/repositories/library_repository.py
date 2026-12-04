from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.models.library_paper import LibraryPaper
from backend.models.project import Project
from backend.models.utils import utcnow
from backend.research.models import Paper

MAX_PAPERS_PER_PROJECT = 500


class LibraryFullError(Exception):
    pass


class LibraryRepository:
    """Callers pass a project already checked for ownership."""

    def list(self, db: Session, project: Project) -> list[LibraryPaper]:
        stmt = (
            select(LibraryPaper)
            .where(LibraryPaper.project_id == project.id)
            .order_by(LibraryPaper.added_at.desc(), LibraryPaper.id.desc())
        )
        return list(db.scalars(stmt))

    def get(self, db: Session, project: Project, paper_id: int) -> LibraryPaper | None:
        stmt = select(LibraryPaper).where(
            LibraryPaper.id == paper_id, LibraryPaper.project_id == project.id
        )
        return db.scalars(stmt).first()

    def find_by_key(self, db: Session, project: Project, key: str) -> LibraryPaper | None:
        stmt = select(LibraryPaper).where(
            LibraryPaper.project_id == project.id, LibraryPaper.paper_key == key
        )
        return db.scalars(stmt).first()

    def add(self, db: Session, project: Project, paper: Paper) -> tuple[LibraryPaper, bool]:
        """Save a paper; returns (row, created). Saving twice is a no-op."""
        existing = self.find_by_key(db, project, paper.key)
        if existing is not None:
            return existing, False
        if len(project.papers) >= MAX_PAPERS_PER_PROJECT:
            raise LibraryFullError

        row = LibraryPaper(
            project_id=project.id,
            paper_key=paper.key,
            **paper.model_dump(exclude={"sources"}),
        )
        db.add(row)
        project.updated_at = utcnow()
        db.commit()
        db.refresh(row)
        return row, True

    def update_notes(self, db: Session, row: LibraryPaper, notes: str) -> LibraryPaper:
        row.notes = notes
        db.commit()
        db.refresh(row)
        return row

    def remove(self, db: Session, row: LibraryPaper) -> None:
        db.delete(row)
        db.commit()
