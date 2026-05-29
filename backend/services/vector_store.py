import chromadb
from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction
from datetime import datetime
from typing import Optional
import uuid
import logging

from config import settings

logger = logging.getLogger(__name__)


class VectorStore:
    def __init__(self):
        self.client = chromadb.PersistentClient(path=settings.chroma_persist_dir)
        self.embedding_fn = SentenceTransformerEmbeddingFunction(
            model_name=settings.embedding_model
        )
        self._meta_collection = self.client.get_or_create_collection("kb_metadata")

    # ── Knowledge Base Management ─────────────────────────────────────────────

    def create_kb(self, name: str, description: Optional[str] = None) -> str:
        kb_id = f"kb_{uuid.uuid4().hex[:12]}"
        self.client.get_or_create_collection(
            name=kb_id,
            embedding_function=self.embedding_fn,
            metadata={"hnsw:space": "cosine"},
        )
        self._meta_collection.add(
            ids=[kb_id],
            documents=[description or ""],
            metadatas=[{
                "name": name,
                "description": description or "",
                "created_at": datetime.utcnow().isoformat(),
            }],
        )
        logger.info(f"Created KB: {name} ({kb_id})")
        return kb_id

    def list_kbs(self) -> list[dict]:
        results = self._meta_collection.get(include=["documents", "metadatas"])
        kbs = []
        for kb_id, meta in zip(results["ids"], results["metadatas"]):
            try:
                col = self.client.get_collection(kb_id, embedding_function=self.embedding_fn)
                chunk_count = col.count()
            except Exception:
                chunk_count = 0
            try:
                all_meta = col.get(include=["metadatas"])["metadatas"]
                doc_count = len({m.get("source") for m in all_meta if m})
            except Exception:
                doc_count = 0
            kbs.append({
                "id": kb_id,
                "name": meta.get("name", kb_id),
                "description": meta.get("description", ""),
                "created_at": meta.get("created_at", ""),
                "chunk_count": chunk_count,
                "doc_count": doc_count,
            })
        return kbs

    def get_kb(self, kb_id: str) -> Optional[dict]:
        for kb in self.list_kbs():
            if kb["id"] == kb_id:
                return kb
        return None

    def delete_kb(self, kb_id: str):
        self.client.delete_collection(kb_id)
        self._meta_collection.delete(ids=[kb_id])

    # ── Document Ingestion ────────────────────────────────────────────────────

    def add_chunks(self, kb_id: str, chunks: list[dict]) -> int:
        col = self.client.get_collection(kb_id, embedding_function=self.embedding_fn)
        ids, docs, metas = [], [], []
        for chunk in chunks:
            ids.append(uuid.uuid4().hex)
            docs.append(chunk["text"])
            metas.append({
                "source": chunk.get("source", ""),
                "page": str(chunk.get("page") or ""),
                "heading": chunk.get("heading") or "",
            })
        col.add(ids=ids, documents=docs, metadatas=metas)
        return len(ids)

    # ── Retrieval ─────────────────────────────────────────────────────────────

    def query(self, kb_id: str, question: str, top_k: int = 6) -> list[dict]:
        col = self.client.get_collection(kb_id, embedding_function=self.embedding_fn)
        count = col.count()
        if count == 0:
            return []
        results = col.query(
            query_texts=[question],
            n_results=min(top_k, count),
            include=["documents", "metadatas", "distances"],
        )
        chunks = []
        for doc, meta, dist in zip(
            results["documents"][0],
            results["metadatas"][0],
            results["distances"][0],
        ):
            chunks.append({
                "text": doc,
                "source": meta.get("source", ""),
                "page": int(meta["page"]) if meta.get("page") else None,
                "score": round(1 - dist, 4),
            })
        return chunks
