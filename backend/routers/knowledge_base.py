from fastapi import APIRouter, HTTPException, Depends
from models.schemas import KnowledgeBaseCreate, KnowledgeBaseOut
from services.vector_store import VectorStore

router = APIRouter(prefix="/api/knowledge-bases", tags=["knowledge-bases"])


def get_vs() -> VectorStore:
    from main import vector_store
    return vector_store


@router.get("/", response_model=list[KnowledgeBaseOut])
def list_knowledge_bases(vs: VectorStore = Depends(get_vs)):
    return vs.list_kbs()


@router.post("/", response_model=KnowledgeBaseOut, status_code=201)
def create_knowledge_base(payload: KnowledgeBaseCreate, vs: VectorStore = Depends(get_vs)):
    kb_id = vs.create_kb(payload.name, payload.description)
    return vs.get_kb(kb_id)


@router.get("/{kb_id}", response_model=KnowledgeBaseOut)
def get_knowledge_base(kb_id: str, vs: VectorStore = Depends(get_vs)):
    kb = vs.get_kb(kb_id)
    if not kb:
        raise HTTPException(status_code=404, detail="Knowledge base not found")
    return kb


@router.delete("/{kb_id}", status_code=204)
def delete_knowledge_base(kb_id: str, vs: VectorStore = Depends(get_vs)):
    kb = vs.get_kb(kb_id)
    if not kb:
        raise HTTPException(status_code=404, detail="Knowledge base not found")
    vs.delete_kb(kb_id)
