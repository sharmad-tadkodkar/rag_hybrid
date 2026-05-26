import asyncio
import uuid
import logging
from pathlib import Path

import aiofiles
from fastapi import APIRouter, UploadFile, File, Form, HTTPException, Depends

from config import settings
from models.schemas import IngestResponse
from services.vector_store import VectorStore
from services.docling_service import DoclingService

router = APIRouter(prefix="/api/ingest", tags=["ingest"])
logger = logging.getLogger(__name__)

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".pptx", ".xlsx", ".html", ".md", ".txt", ".csv"}


def get_vs() -> VectorStore:
    from main import vector_store
    return vector_store


def get_docling() -> DoclingService:
    from main import docling_service
    return docling_service


@router.post("/upload", response_model=IngestResponse)
async def ingest_upload(
    kb_id: str = Form(...),
    file: UploadFile = File(...),
    vs: VectorStore = Depends(get_vs),
    ds: DoclingService = Depends(get_docling),
):
    if not vs.get_kb(kb_id):
        raise HTTPException(status_code=404, detail="Knowledge base not found")

    ext = Path(file.filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail=f"Unsupported file type: {ext}")

    save_path = Path(settings.upload_dir) / f"{uuid.uuid4().hex}{ext}"
    async with aiofiles.open(save_path, "wb") as f:
        content = await file.read()
        await f.write(content)

    try:
        # Docling is CPU-heavy; run off the event loop
        chunks = await asyncio.to_thread(ds.parse_and_chunk, save_path)
        if not chunks:
            raise HTTPException(status_code=422, detail="No content could be extracted")
        added = vs.add_chunks(kb_id, chunks)
        return IngestResponse(
            kb_id=kb_id,
            filename=file.filename,
            chunks_added=added,
            status="success",
            message=f"Successfully ingested {added} chunks from '{file.filename}'",
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Ingestion error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        save_path.unlink(missing_ok=True)


@router.post("/path", response_model=list[IngestResponse])
async def ingest_path(
    kb_id: str = Form(...),
    source_path: str = Form(...),
    vs: VectorStore = Depends(get_vs),
    ds: DoclingService = Depends(get_docling),
):
    if not vs.get_kb(kb_id):
        raise HTTPException(status_code=404, detail="Knowledge base not found")

    root = Path(source_path)
    if not root.exists():
        raise HTTPException(status_code=400, detail=f"Path does not exist: {source_path}")

    files = (
        [root]
        if root.is_file()
        else [p for p in root.rglob("*") if p.suffix.lower() in ALLOWED_EXTENSIONS]
    )
    if not files:
        raise HTTPException(status_code=400, detail="No supported files found at path")

    results = []
    for fp in files:
        try:
            chunks = await asyncio.to_thread(ds.parse_and_chunk, fp)
            added = vs.add_chunks(kb_id, chunks)
            results.append(IngestResponse(
                kb_id=kb_id,
                filename=fp.name,
                chunks_added=added,
                status="success",
                message=f"Ingested {added} chunks",
            ))
        except Exception as e:
            results.append(IngestResponse(
                kb_id=kb_id,
                filename=fp.name,
                chunks_added=0,
                status="error",
                message=str(e),
            ))
    return results
