from typing import Literal

from pydantic import BaseModel, Field


class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=1000)
    # library: answer from the papers saved in this project.
    # search: run a fresh literature search and answer from the top results.
    scope: Literal["library", "search"] = "library"
