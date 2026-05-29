"""HTTP client to a Cloud Run instance of the Docling worker.

Same shape as local_runner.run_docling_local — the dispatcher swaps them
based on settings.ingest_backend.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Literal

import httpx

from config import settings

logger = logging.getLogger(__name__)


async def run_docling_cloud(
    path: str | Path,
    ocr_mode: Literal["auto", "on", "off"] = "auto",
) -> dict:
    if not settings.cloud_ingest_url:
        raise RuntimeError(
            "INGEST_BACKEND=cloud requires CLOUD_INGEST_URL to be set"
        )

    path = Path(path)
    logger.info(f"[cloud-runner] POST {settings.cloud_ingest_url} ({path.name})")

    async with httpx.AsyncClient(timeout=settings.ingest_timeout_sec) as client:
        with open(path, "rb") as f:
            files = {"file": (path.name, f, "application/octet-stream")}
            data = {"ocr_mode": ocr_mode, "chunk_size": str(settings.chunk_size)}
            resp = await client.post(
                settings.cloud_ingest_url, files=files, data=data
            )

    if resp.status_code != 200:
        raise RuntimeError(
            f"Cloud worker returned {resp.status_code}: {resp.text[:1000]}"
        )
    return resp.json()
