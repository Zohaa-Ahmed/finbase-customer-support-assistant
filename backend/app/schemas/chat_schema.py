from typing import List, Optional
from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=1000)
    conversation_id: Optional[str] = "default"


class SourceReference(BaseModel):
    document: str
    page: int
    section: str
    category: str
    similarity: float


class ChatResponse(BaseModel):
    answer: str
    sources: List[SourceReference]
    grounded: bool
    conversation_id: str
    rewritten_query: Optional[str] = None