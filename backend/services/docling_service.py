"""Docling parsing — converter is built lazily so the parent FastAPI process
never holds the layout/OCR/table-structure model weights. This module is
intended to be imported and called *inside* a subprocess (see ingest_worker).
"""

from pathlib import Path
import logging

logger = logging.getLogger(__name__)


def _build_converter(do_ocr: bool):
    """Construct a DocumentConverter with a deliberately lean pipeline.

    Device is pinned to CPU. On Apple Silicon the AUTO default selects MPS,
    which (a) fails on float64 conversions inside some layout models and
    (b) pins large blocks of the unified memory pool — both invisible to
    standard RSS tracking. CPU is slower but safe and bounded.
    """
    from docling.document_converter import DocumentConverter, PdfFormatOption
    from docling.datamodel.base_models import InputFormat
    from docling.datamodel.pipeline_options import (
        PdfPipelineOptions,
        AcceleratorOptions,
        AcceleratorDevice,
    )

    # do_table_structure is the heaviest single feature in the pipeline —
    # it runs a per-table inference pass that accumulates significant state
    # across pages. Disabled by default; Quick mode covers most cases, and
    # users who genuinely need table structure can deploy the cloud worker.
    pipeline = PdfPipelineOptions(
        do_ocr=do_ocr,
        do_table_structure=False,
        images_scale=1.0,
        generate_page_images=False,
        generate_picture_images=False,
    )
    pipeline.accelerator_options = AcceleratorOptions(
        num_threads=2,
        device=AcceleratorDevice.CPU,
    )

    return DocumentConverter(
        format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=pipeline)}
    )


def _build_chunker(chunk_size: int):
    from docling.chunking import HybridChunker
    from docling_core.transforms.chunker.tokenizer.huggingface import HuggingFaceTokenizer
    from transformers import AutoTokenizer

    tokenizer = HuggingFaceTokenizer(
        tokenizer=AutoTokenizer.from_pretrained("sentence-transformers/all-MiniLM-L6-v2")
    )
    return HybridChunker(tokenizer=tokenizer, max_tokens=chunk_size, merge_peers=True)


def parse_and_chunk(
    file_path: str | Path,
    chunk_size: int = 512,
    do_ocr: bool = False,
) -> list[dict]:
    """Parse a document with Docling and return chunk dicts.

    Designed to be called inside a short-lived subprocess so that all model
    weights and tensor allocator memory are reclaimed by the OS on exit.
    """
    path = Path(file_path)
    logger.info(f"[docling] converting {path.name} (ocr={do_ocr})")

    converter = _build_converter(do_ocr=do_ocr)
    chunker = _build_chunker(chunk_size=chunk_size)

    result = converter.convert(str(path))
    doc = result.document

    chunks: list[dict] = []
    for chunk in chunker.chunk(doc):
        meta = chunk.meta
        headings = getattr(meta, "headings", None)
        chunk_dict = {
            "text": chunk.text.strip(),
            "source": path.name,
            "page": getattr(meta, "page_no", None),
            "heading": headings[0] if headings else None,
        }
        if chunk_dict["text"]:
            chunks.append(chunk_dict)

    logger.info(f"[docling] {path.name}: {len(chunks)} chunks")
    return chunks
