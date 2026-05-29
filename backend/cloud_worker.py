"""Cloud Run wrapper around the Docling worker.

Single endpoint: POST /ingest (multipart). Returns the same JSON shape as
services.ingest_worker: {"chunks": [...], "ocr_used": bool}.
"""

from __future__ import annotations

import logging
import os
import tempfile
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, File, Form, HTTPException, UploadFile

from services.docling_service import parse_and_chunk
from services.ingest_worker import _detect_needs_ocr

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="RAG Docling Worker", version="1.0.0")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/ingest")
async def ingest(
    file: UploadFile = File(...),
    ocr_mode: Literal["auto", "on", "off"] = Form("auto"),
    chunk_size: int = Form(512),
):
    suffix = Path(file.filename or "doc").suffix.lower() or ".bin"
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
        tmp.write(await file.read())
        tmp_path = Path(tmp.name)

    try:
        if ocr_mode == "on":
            do_ocr = True
        elif ocr_mode == "off":
            do_ocr = False
        else:
            do_ocr = _detect_needs_ocr(tmp_path)

        try:
            chunks = parse_and_chunk(tmp_path, chunk_size=chunk_size, do_ocr=do_ocr)
        except Exception as e:
            logger.exception("Docling failed")
            raise HTTPException(status_code=500, detail=str(e))

        return {"chunks": chunks, "ocr_used": do_ocr}
    finally:
        tmp_path.unlink(missing_ok=True)


if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", "8080"))
    uvicorn.run(app, host="0.0.0.0", port=port)
