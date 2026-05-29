"""Lightweight, in-process document parser.

Per-format text extraction with small pure-Python libraries (no ML models),
followed by a token-aware chunker that uses the same HuggingFace tokenizer
as Docling so embeddings stay consistent across modes.
"""

from pathlib import Path
from typing import Iterable
import csv
import logging

logger = logging.getLogger(__name__)


def _tokenizer():
    # Lazy import — keeps module import cheap; tokenizer cached by HF after first load.
    from transformers import AutoTokenizer
    return AutoTokenizer.from_pretrained("sentence-transformers/all-MiniLM-L6-v2")


def _chunk_text(
    text: str,
    source: str,
    chunk_size: int,
    overlap: int,
    page: int | None = None,
) -> list[dict]:
    """Split text into ~chunk_size-token windows with overlap."""
    text = text.strip()
    if not text:
        return []

    tok = _tokenizer()
    ids = tok.encode(text, add_special_tokens=False)
    if not ids:
        return []

    chunks: list[dict] = []
    step = max(1, chunk_size - overlap)
    for start in range(0, len(ids), step):
        window = ids[start : start + chunk_size]
        if not window:
            break
        piece = tok.decode(window, skip_special_tokens=True).strip()
        if piece:
            chunks.append({
                "text": piece,
                "source": source,
                "page": page,
                "heading": None,
            })
        if start + chunk_size >= len(ids):
            break
    return chunks


# ── Per-format extractors ────────────────────────────────────────────────────

def _extract_pdf(path: Path) -> Iterable[tuple[int, str]]:
    from pypdf import PdfReader
    reader = PdfReader(str(path))
    for i, page in enumerate(reader.pages, start=1):
        try:
            yield i, page.extract_text() or ""
        except Exception as e:
            logger.warning(f"pypdf failed on page {i} of {path.name}: {e}")
            yield i, ""


def _extract_docx(path: Path) -> str:
    from docx import Document
    doc = Document(str(path))
    parts = [p.text for p in doc.paragraphs if p.text and p.text.strip()]
    for table in doc.tables:
        for row in table.rows:
            cells = [c.text.strip() for c in row.cells if c.text and c.text.strip()]
            if cells:
                parts.append(" | ".join(cells))
    return "\n".join(parts)


def _extract_pptx(path: Path) -> Iterable[tuple[int, str]]:
    from pptx import Presentation
    prs = Presentation(str(path))
    for i, slide in enumerate(prs.slides, start=1):
        bits: list[str] = []
        for shape in slide.shapes:
            if shape.has_text_frame:
                for para in shape.text_frame.paragraphs:
                    line = "".join(run.text for run in para.runs).strip()
                    if line:
                        bits.append(line)
        yield i, "\n".join(bits)


def _extract_xlsx(path: Path) -> str:
    from openpyxl import load_workbook
    wb = load_workbook(str(path), data_only=True, read_only=True)
    parts: list[str] = []
    for ws in wb.worksheets:
        parts.append(f"[Sheet: {ws.title}]")
        for row in ws.iter_rows(values_only=True):
            cells = [str(c) for c in row if c is not None]
            if cells:
                parts.append(" | ".join(cells))
    wb.close()
    return "\n".join(parts)


def _extract_html(path: Path) -> str:
    from bs4 import BeautifulSoup
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        soup = BeautifulSoup(f, "html.parser")
    for s in soup(["script", "style"]):
        s.decompose()
    return soup.get_text("\n", strip=True)


def _extract_csv(path: Path) -> str:
    parts: list[str] = []
    with open(path, "r", encoding="utf-8", errors="ignore", newline="") as f:
        for row in csv.reader(f):
            if row:
                parts.append(" | ".join(row))
    return "\n".join(parts)


def _extract_plain(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="ignore")


# ── Public entry point ───────────────────────────────────────────────────────

class LightParserService:
    """Lightweight parser — extracts text and produces token-aware chunks."""

    def __init__(self, chunk_size: int = 512, chunk_overlap: int = 64):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def parse_and_chunk(self, file_path: str | Path) -> list[dict]:
        path = Path(file_path)
        ext = path.suffix.lower()
        source = path.name
        chunks: list[dict] = []

        if ext == ".pdf":
            for page_no, text in _extract_pdf(path):
                chunks.extend(
                    _chunk_text(text, source, self.chunk_size, self.chunk_overlap, page=page_no)
                )
        elif ext == ".docx":
            chunks.extend(
                _chunk_text(_extract_docx(path), source, self.chunk_size, self.chunk_overlap)
            )
        elif ext == ".pptx":
            for slide_no, text in _extract_pptx(path):
                chunks.extend(
                    _chunk_text(text, source, self.chunk_size, self.chunk_overlap, page=slide_no)
                )
        elif ext == ".xlsx":
            chunks.extend(
                _chunk_text(_extract_xlsx(path), source, self.chunk_size, self.chunk_overlap)
            )
        elif ext == ".html":
            chunks.extend(
                _chunk_text(_extract_html(path), source, self.chunk_size, self.chunk_overlap)
            )
        elif ext == ".csv":
            chunks.extend(
                _chunk_text(_extract_csv(path), source, self.chunk_size, self.chunk_overlap)
            )
        elif ext in {".md", ".txt"}:
            chunks.extend(
                _chunk_text(_extract_plain(path), source, self.chunk_size, self.chunk_overlap)
            )
        else:
            raise ValueError(f"Unsupported file type for light parser: {ext}")

        logger.info(f"[light] {source}: {len(chunks)} chunks")
        return chunks
