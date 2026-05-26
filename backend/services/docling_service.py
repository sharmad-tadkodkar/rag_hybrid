from docling.document_converter import DocumentConverter
from docling.chunking import HybridChunker
from docling_core.transforms.chunker.tokenizer.huggingface import HuggingFaceTokenizer
from transformers import AutoTokenizer
from pathlib import Path
import logging

logger = logging.getLogger(__name__)


class DoclingService:
    def __init__(self, chunk_size: int = 512, chunk_overlap: int = 64):
        self.converter = DocumentConverter()
        tokenizer = HuggingFaceTokenizer(
            tokenizer=AutoTokenizer.from_pretrained(
                "sentence-transformers/all-MiniLM-L6-v2"
            )
        )
        self.chunker = HybridChunker(
            tokenizer=tokenizer,
            max_tokens=chunk_size,
            merge_peers=True,
        )

    def parse_and_chunk(self, file_path: str | Path) -> list[dict]:
        file_path = Path(file_path)
        logger.info(f"Converting document: {file_path.name}")

        result = self.converter.convert(str(file_path))
        doc = result.document

        chunks = []
        for chunk in self.chunker.chunk(doc):
            meta = chunk.meta
            headings = getattr(meta, "headings", None)
            chunk_dict = {
                "text": chunk.text.strip(),
                "source": file_path.name,
                "page": getattr(meta, "page_no", None),
                "heading": headings[0] if headings else None,
            }
            if chunk_dict["text"]:
                chunks.append(chunk_dict)

        logger.info(f"Produced {len(chunks)} chunks from {file_path.name}")
        return chunks
