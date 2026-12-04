"""Shared route dependencies."""

from fastapi import Depends, HTTPException, Path
from sqlalchemy.orm import Session

from backend.core.auth import CurrentUser, get_current_user
from backend.dependencies import get_db
from backend.models.project import Project
from backend.repositories.project_repository import ProjectRepository

projects = ProjectRepository()


def get_owned_project(
    project_id: int = Path(ge=1),
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
) -> Project:
    """The project, if it belongs to the caller. Otherwise 404, never 403."""
    project = projects.get(db, project_id, user.uid)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return project
