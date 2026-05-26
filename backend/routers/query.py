from fastapi import APIRouter, HTTPException, Depends
from models.schemas import QueryRequest, QueryResponse, SourceChunk
from services.vector_store import VectorStore
from services.rag_service import RAGService

router = APIRouter(prefix="/api/query", tags=["query"])


def get_rag() -> RAGService:
    from main import rag_service
    return rag_service


def get_vs() -> VectorStore:
    from main import vector_store
    return vector_store


@router.post("/", response_model=QueryResponse)
def query_knowledge_base(
    payload: QueryRequest,
    vs: VectorStore = Depends(get_vs),
    rag: RAGService = Depends(get_rag),
):
    if not vs.get_kb(payload.kb_id):
        raise HTTPException(status_code=404, detail="Knowledge base not found")
    result = rag.answer(payload.kb_id, payload.question, top_k=payload.top_k or 6)
    sources = [SourceChunk(**s) for s in result["sources"]]
    return QueryResponse(
        answer=result["answer"],
        sources=sources,
        kb_id=payload.kb_id,
        question=payload.question,
    )
