"""Importing this package registers every model on Base.metadata."""

from backend.models.library_paper import LibraryPaper
from backend.models.project import Project

__all__ = ["LibraryPaper", "Project"]
