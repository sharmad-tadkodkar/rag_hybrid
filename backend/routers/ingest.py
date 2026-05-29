import logging
import uuid
from pathlib import Path
from typing import Literal

import aiofiles
from fastapi import APIRouter, UploadFile, File, Form, HTTPException, Depends

from config import settings
from models.schemas import IngestResponse
from services.vector_store import VectorStore
from services import ingest_dispatcher

router = APIRouter(prefix="/api/ingest", tags=["ingest"])
logger = logging.getLogger(__name__)

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".pptx", ".xlsx", ".html", ".md", ".txt", ".csv"}


def get_vs() -> VectorStore:
    from main import vector_store
    return vector_store


def _check_pdf_page_count(path: Path) -> int:
    """Return page count for PDFs; 0 for other formats (no cap enforced)."""
    if path.suffix.lower() != ".pdf":
        return 0
    try:
        from pypdf import PdfReader
        return len(PdfReader(str(path)).pages)
    except Exception:
        return 0


@router.post("/upload", response_model=IngestResponse)
async def ingest_upload(
    kb_id: str = Form(...),
    file: UploadFile = File(...),
    mode: Literal["light", "heavy"] = Form("light"),
    force_ocr: bool = Form(False),
    vs: VectorStore = Depends(get_vs),
):
    if not vs.get_kb(kb_id):
        raise HTTPException(status_code=404, detail="Knowledge base not found")

    ext = Path(file.filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail=f"Unsupported file type: {ext}")

    save_path = Path(settings.upload_dir) / f"{uuid.uuid4().hex}{ext}"
    bytes_written = 0
    cap_bytes = settings.max_upload_mb * 1024 * 1024

    async with aiofiles.open(save_path, "wb") as f:
        while True:
            chunk = await file.read(1024 * 1024)
            if not chunk:
                break
            bytes_written += len(chunk)
            if bytes_written > cap_bytes:
                await f.close()
                save_path.unlink(missing_ok=True)
                raise HTTPException(
                    status_code=400,
                    detail=f"File exceeds max size of {settings.max_upload_mb} MB",
                )
            await f.write(chunk)

    try:
        page_count = _check_pdf_page_count(save_path)
        if page_count > settings.max_pages:
            raise HTTPException(
                status_code=400,
                detail=(
                    f"PDF has {page_count} pages, exceeds max of {settings.max_pages}"
                ),
            )
        # Tighter cap for the local Docling path: CPU layout inference on
        # a few hundred pages already pressures a laptop. Cloud worker is
        # the right answer for bigger documents.
        if (
            mode == "heavy"
            and settings.ingest_backend == "local"
            and page_count > settings.max_pages_local_docling
        ):
            raise HTTPException(
                status_code=400,
                detail=(
                    f"PDF has {page_count} pages — local Docling is capped at "
                    f"{settings.max_pages_local_docling} pages to prevent OOM. "
                    "Switch to Quick mode, or deploy the cloud worker and set "
                    "INGEST_BACKEND=cloud."
                ),
            )

        chunks, backend = await ingest_dispatcher.ingest(
            save_path, mode=mode, force_ocr=force_ocr
        )
        if not chunks:
            raise HTTPException(status_code=422, detail="No content could be extracted")

        added = vs.add_chunks(kb_id, chunks)
        return IngestResponse(
            kb_id=kb_id,
            filename=file.filename,
            chunks_added=added,
            status="success",
            backend=backend,
            message=f"Ingested {added} chunks from '{file.filename}' via {backend}",
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Ingestion error")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        save_path.unlink(missing_ok=True)


@router.post("/path", response_model=list[IngestResponse])
async def ingest_path(
    kb_id: str = Form(...),
    source_path: str = Form(...),
    mode: Literal["light", "heavy"] = Form("light"),
    force_ocr: bool = Form(False),
    vs: VectorStore = Depends(get_vs),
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

    results: list[IngestResponse] = []
    for fp in files:
        try:
            chunks, backend = await ingest_dispatcher.ingest(
                fp, mode=mode, force_ocr=force_ocr
            )
            added = vs.add_chunks(kb_id, chunks)
            results.append(IngestResponse(
                kb_id=kb_id,
                filename=fp.name,
                chunks_added=added,
                status="success",
                backend=backend,
                message=f"Ingested {added} chunks via {backend}",
            ))
        except Exception as e:
            results.append(IngestResponse(
                kb_id=kb_id,
                filename=fp.name,
                chunks_added=0,
                status="error",
                backend=None,
                message=str(e),
            ))
    return results
