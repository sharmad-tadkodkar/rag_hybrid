from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import logging

from config import settings
from services.vector_store import VectorStore
from services.docling_service import DoclingService
from services.rag_service import RAGService
from routers import knowledge_base, ingest, query

logging.basicConfig(level=logging.INFO)

app = FastAPI(title="RAG API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

vector_store: VectorStore = None
docling_service: DoclingService = None
rag_service: RAGService = None


@app.on_event("startup")
async def startup():
    global vector_store, docling_service, rag_service
    vector_store = VectorStore()
    docling_service = DoclingService(
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
    )
    rag_service = RAGService(vector_store)


app.include_router(knowledge_base.router)
app.include_router(ingest.router)
app.include_router(query.router)


@app.get("/health")
def health():
    return {"status": "ok"}
