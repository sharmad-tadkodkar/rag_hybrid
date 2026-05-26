# RAG Knowledge Terminal

A full-stack Retrieval-Augmented Generation (RAG) application with a dark "knowledge terminal" aesthetic.

## Architecture

- **Backend**: FastAPI + Docling (document parsing) + ChromaDB (vector store) + Anthropic Claude / OpenAI
- **Frontend**: React 18 + Vite + Tailwind CSS + Framer Motion

---

## Setup

### Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
# Edit .env and set ANTHROPIC_API_KEY (and optionally OPENAI_API_KEY)

uvicorn main:app --reload --port 8000
```

The API will be available at <http://localhost:8000>. Interactive docs at <http://localhost:8000/docs>.

### Frontend

```bash
cd frontend
npm install
npm run dev    # starts at http://localhost:5173
```

---

## Configuration

All settings live in `backend/.env`:

| Variable | Default | Description |
|---|---|---|
| `ANTHROPIC_API_KEY` | — | Required for Anthropic provider |
| `OPENAI_API_KEY` | — | Required for OpenAI provider |
| `LLM_PROVIDER` | `anthropic` | `anthropic` or `openai` |
| `CLAUDE_MODEL` | `claude-sonnet-4-20250514` | Claude model ID |
| `OPENAI_MODEL` | `gpt-4o` | OpenAI model ID |
| `EMBEDDING_MODEL` | `all-MiniLM-L6-v2` | Local sentence-transformer model |
| `CHROMA_PERSIST_DIR` | `./chroma_data` | ChromaDB storage path |
| `UPLOAD_DIR` | `./uploads` | Temp upload directory |
| `CHUNK_SIZE` | `512` | Max tokens per chunk |
| `CHUNK_OVERLAP` | `64` | Overlap between chunks |
| `TOP_K_RESULTS` | `6` | Chunks retrieved per query |

---

## Usage

1. **Create a knowledge base** — click "New knowledge base" in the sidebar
2. **Ingest documents** — switch to the Ingest tab, then drag-and-drop files or provide a local server path
3. **Query** — switch to the Query tab, type a question and press Enter

Supported file formats: PDF, DOCX, PPTX, XLSX, HTML, Markdown, TXT, CSV

---

## API Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/knowledge-bases/` | List all KBs |
| `POST` | `/api/knowledge-bases/` | Create a KB |
| `DELETE` | `/api/knowledge-bases/{id}` | Delete a KB |
| `POST` | `/api/ingest/upload` | Upload and ingest a file |
| `POST` | `/api/ingest/path` | Ingest from a server-side path |
| `POST` | `/api/query/` | Query a KB |
| `GET` | `/health` | Health check |

---

## Prompts

All LLM prompts are plain text files in `backend/prompts/`. Edit them without touching Python code:

- `rag_system.txt` — system prompt for the RAG assistant
- `rag_query.txt` — user turn template (receives `{context}` and `{question}`)
- `kb_summary.txt` — summarisation prompt for KB overviews
