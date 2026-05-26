from pathlib import Path
import logging

from config import settings
from services.vector_store import VectorStore

logger = logging.getLogger(__name__)


def _load_prompt(name: str) -> str:
    path = Path(__file__).parent.parent / "prompts" / f"{name}.txt"
    return path.read_text(encoding="utf-8")


def _build_context(chunks: list[dict]) -> str:
    parts = []
    for i, chunk in enumerate(chunks, 1):
        label = chunk["source"]
        if chunk.get("page"):
            label += f" (page {chunk['page']})"
        parts.append(f"[{i}] {label}\n{chunk['text']}")
    return "\n\n---\n\n".join(parts)


class RAGService:
    def __init__(self, vector_store: VectorStore):
        self.vs = vector_store
        self._init_client()

    def _init_client(self):
        if settings.llm_provider == "anthropic":
            import anthropic
            self._anthropic = anthropic.Anthropic(api_key=settings.anthropic_api_key)
            self._openai = None
        else:
            from openai import OpenAI
            self._openai = OpenAI(api_key=settings.openai_api_key)
            self._anthropic = None

    def _call_llm(self, system_prompt: str, user_prompt: str) -> str:
        if settings.llm_provider == "anthropic":
            response = self._anthropic.messages.create(
                model=settings.claude_model,
                max_tokens=2048,
                system=system_prompt,
                messages=[{"role": "user", "content": user_prompt}],
            )
            return response.content[0].text.strip()
        else:
            response = self._openai.chat.completions.create(
                model=settings.openai_model,
                max_tokens=2048,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            )
            return response.choices[0].message.content.strip()

    def answer(self, kb_id: str, question: str, top_k: int = 6) -> dict:
        chunks = self.vs.query(kb_id, question, top_k=top_k)
        if not chunks:
            return {
                "answer": "No relevant information found in the knowledge base.",
                "sources": [],
            }

        context = _build_context(chunks)
        system_prompt = _load_prompt("rag_system")
        user_prompt = _load_prompt("rag_query").format(
            context=context,
            question=question,
        )

        answer_text = self._call_llm(system_prompt, user_prompt)
        return {"answer": answer_text, "sources": chunks}
