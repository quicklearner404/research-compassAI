from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.models.project import Project


class ProjectRepository:
    """All access is scoped to the owning user."""

    def list(self, db: Session, user_id: str) -> list[Project]:
        stmt = (
            select(Project)
            .where(Project.user_id == user_id)
            .order_by(Project.updated_at.desc(), Project.id.desc())
        )
        return list(db.scalars(stmt))

    def get(self, db: Session, project_id: int, user_id: str) -> Project | None:
        stmt = select(Project).where(Project.id == project_id, Project.user_id == user_id)
        return db.scalars(stmt).first()

    def create(self, db: Session, user_id: str, title: str, description: str) -> Project:
        project = Project(user_id=user_id, title=title.strip(), description=description.strip())
        db.add(project)
        db.commit()
        db.refresh(project)
        return project

    def update(self, db: Session, project: Project, **changes) -> Project:
        for name, value in changes.items():
            setattr(project, name, value.strip() if isinstance(value, str) else value)
        db.commit()
        db.refresh(project)
        return project

    def delete(self, db: Session, project: Project) -> None:
        db.delete(project)
        db.commit()
