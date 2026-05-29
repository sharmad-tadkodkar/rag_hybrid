from pydantic import BaseModel, Field
from typing import Optional


class KnowledgeBaseCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = None


class KnowledgeBaseOut(BaseModel):
    id: str
    name: str
    description: Optional[str]
    doc_count: int
    chunk_count: int
    created_at: str


class IngestResponse(BaseModel):
    kb_id: str
    filename: str
    chunks_added: int
    status: str
    message: str
    backend: Optional[str] = None


class QueryRequest(BaseModel):
    kb_id: str
    question: str
    top_k: Optional[int] = 6


class SourceChunk(BaseModel):
    text: str
    source: str
    page: Optional[int] = None
    score: float


class QueryResponse(BaseModel):
    answer: str
    sources: list[SourceChunk]
    kb_id: str
    question: str
