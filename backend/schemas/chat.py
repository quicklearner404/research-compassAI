from pydantic import BaseModel, Field

MAX_QUERY_CHARS = 2000


class ChatRequest(BaseModel):
    query: str = Field(min_length=1, max_length=MAX_QUERY_CHARS)


class ChatResponse(BaseModel):
    response: str
