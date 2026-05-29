"""Standalone subprocess entry point for Docling ingestion.

Invoked as:
    python -m services.ingest_worker <path> --ocr <auto|on|off> --out <json>

The subprocess loads Docling, parses the document, writes chunks as JSON,
and exits. All model weights and tensor caches die with the process.
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path


def _detect_needs_ocr(path: Path, threshold_chars_per_page: int = 30) -> bool:
    """Heuristic: a PDF whose extractable text is below the threshold is
    likely scanned and needs OCR. Returns False for non-PDFs."""
    if path.suffix.lower() != ".pdf":
        return False
    try:
        from pypdf import PdfReader
        reader = PdfReader(str(path))
        pages = reader.pages
        if not pages:
            return False
        sample = pages[: min(5, len(pages))]
        total = sum(len((p.extract_text() or "").strip()) for p in sample)
        return (total / len(sample)) < threshold_chars_per_page
    except Exception:
        return False


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("path", help="Path to the document to ingest")
    parser.add_argument(
        "--ocr",
        choices=["auto", "on", "off"],
        default="auto",
        help="OCR mode (default: auto-detect for scanned PDFs)",
    )
    parser.add_argument("--chunk-size", type=int, default=512)
    parser.add_argument(
        "--out",
        default="-",
        help="Output path for JSON chunks; '-' writes to stdout",
    )
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    path = Path(args.path)
    if not path.exists():
        print(f"ERROR: path does not exist: {path}", file=sys.stderr)
        return 2

    if args.ocr == "on":
        do_ocr = True
    elif args.ocr == "off":
        do_ocr = False
    else:
        do_ocr = _detect_needs_ocr(path)

    # Import inside main so the parent doesn't pay model-load cost if it
    # imports this module for any reason.
    from services.docling_service import parse_and_chunk

    chunks = parse_and_chunk(path, chunk_size=args.chunk_size, do_ocr=do_ocr)

    payload = json.dumps({"chunks": chunks, "ocr_used": do_ocr})
    if args.out == "-":
        sys.stdout.write(payload)
    else:
        Path(args.out).write_text(payload, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
