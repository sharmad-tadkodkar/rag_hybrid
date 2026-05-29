"""Single ingestion entry point.

Picks the right runner based on the requested mode and configured backend,
and serialises all ingestion through a process-wide semaphore so two heavy
parses can't compound memory usage.
"""

from __future__ import annotations

import asyncio
import logging
from pathlib import Path
from typing import Literal

from config import settings
from services.light_parser_service import LightParserService
from services.local_runner import run_docling_local
from services.cloud_runner import run_docling_cloud

logger = logging.getLogger(__name__)

# Only one ingestion job at a time across the whole API process.
_ingest_lock = asyncio.Semaphore(1)

_light_parser = LightParserService(
    chunk_size=settings.chunk_size,
    chunk_overlap=settings.chunk_overlap,
)

BackendName = Literal["light", "docling-local", "docling-cloud"]


async def ingest(
    path: str | Path,
    mode: Literal["light", "heavy"] = "light",
    force_ocr: bool = False,
) -> tuple[list[dict], BackendName]:
    """Parse a document and return (chunks, backend_used).

    - mode="light" → always uses the in-process light parser
    - mode="heavy" → uses Docling, routed local-or-cloud per settings
    """
    path = Path(path)

    async with _ingest_lock:
        if mode == "light":
            chunks = await asyncio.to_thread(_light_parser.parse_and_chunk, path)
            return chunks, "light"

        ocr_mode: Literal["auto", "on", "off"] = "on" if force_ocr else "auto"

        if settings.ingest_backend == "cloud":
            payload = await run_docling_cloud(path, ocr_mode=ocr_mode)
            backend: BackendName = "docling-cloud"
        else:
            payload = await run_docling_local(path, ocr_mode=ocr_mode)
            backend = "docling-local"

        chunks = payload.get("chunks", [])
        logger.info(
            f"[dispatcher] {path.name} via {backend}: {len(chunks)} chunks "
            f"(ocr_used={payload.get('ocr_used')})"
        )
        return chunks, backend
