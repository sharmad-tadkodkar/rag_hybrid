"""Spawns ingest_worker.py as a subprocess with an optional memory cap.

The whole point: when this subprocess exits, the OS reclaims every byte of
PyTorch / Docling model state. The parent FastAPI worker stays lean.
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import resource
import sys
import tempfile
from pathlib import Path
from typing import Literal

from config import settings

logger = logging.getLogger(__name__)

BACKEND_DIR = Path(__file__).resolve().parent.parent


def _preexec_limit_memory():
    """Cap subprocess address space. POSIX-only; soft no-op on macOS where
    RLIMIT_AS is generally unenforced, but harmless to call."""
    mb = settings.subprocess_memory_limit_mb
    if mb <= 0:
        return
    bytes_cap = mb * 1024 * 1024
    try:
        resource.setrlimit(resource.RLIMIT_AS, (bytes_cap, bytes_cap))
    except (ValueError, OSError):
        pass


async def run_docling_local(
    path: str | Path,
    ocr_mode: Literal["auto", "on", "off"] = "auto",
) -> dict:
    """Run Docling in a subprocess. Returns {chunks, ocr_used}.

    Raises RuntimeError if the worker fails or times out.
    """
    path = Path(path)

    # Worker writes JSON to a temp file rather than stdout so we don't have
    # to worry about logging noise on the pipe.
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".json", delete=False, dir=settings.upload_dir
    ) as tmp:
        out_path = Path(tmp.name)

    cmd = [
        sys.executable,
        "-m",
        "services.ingest_worker",
        str(path),
        "--ocr",
        ocr_mode,
        "--chunk-size",
        str(settings.chunk_size),
        "--out",
        str(out_path),
    ]

    logger.info(f"[local-runner] spawning: {' '.join(cmd)}")
    try:
        # preexec_fn is unavailable on Windows; we skip it there.
        kwargs = {
            "stdout": asyncio.subprocess.PIPE,
            "stderr": asyncio.subprocess.PIPE,
            "cwd": str(BACKEND_DIR),
        }
        if os.name == "posix":
            kwargs["preexec_fn"] = _preexec_limit_memory

        proc = await asyncio.create_subprocess_exec(*cmd, **kwargs)

        try:
            stdout, stderr = await asyncio.wait_for(
                proc.communicate(), timeout=settings.ingest_timeout_sec
            )
        except asyncio.TimeoutError:
            proc.kill()
            await proc.wait()
            raise RuntimeError(
                f"Ingestion timed out after {settings.ingest_timeout_sec}s"
            )

        if proc.returncode != 0:
            err_tail = (stderr or b"").decode("utf-8", errors="ignore")[-2000:]
            # Exit codes from OS-level kill on POSIX:
            #   137 = 128 + 9 (SIGKILL — typically memory pressure)
            #    -9 = SIGKILL via asyncio's signal reporting
            #   143 = 128 + 15 (SIGTERM)
            if proc.returncode in (-9, 137, 143, -15):
                raise RuntimeError(
                    "The Docling worker was killed by the OS, almost certainly "
                    "due to memory pressure. This document is too large to "
                    "process locally. Switch to Quick mode, or deploy the "
                    "cloud worker and set INGEST_BACKEND=cloud."
                )
            raise RuntimeError(
                f"Docling worker exited with code {proc.returncode}: {err_tail}"
            )

        if not out_path.exists() or out_path.stat().st_size == 0:
            raise RuntimeError("Docling worker produced no output")

        payload = json.loads(out_path.read_text(encoding="utf-8"))
        return payload
    finally:
        out_path.unlink(missing_ok=True)
