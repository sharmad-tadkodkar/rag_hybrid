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
2. **Pick a parser** — Quick (default) for everyday files, Large/complex (Docling) for scanned PDFs or complex tables
3. **Ingest documents** — switch to the Ingest tab, then drag-and-drop files or provide a local server path
4. **Query** — switch to the Query tab, type a question and press Enter

Supported file formats: PDF, DOCX, PPTX, XLSX, HTML, Markdown, TXT, CSV

---

## Parsing modes

The Ingest tab exposes a **Parser** selector with two options. Pick based on the document, not the file size alone.

| Mode | When to use | Where it runs | Memory |
|---|---|---|---|
| **Quick** (default) | Text-based PDFs, DOCX, PPTX, MD, TXT, CSV | In-process, pure-Python (`pypdf`, `python-docx`, etc.) | ~tens of MB |
| **Large / complex (Docling)** | Scanned PDFs, dense tables, layout-sensitive docs | Isolated subprocess (or Cloud Run if configured) | Capped via `SUBPROCESS_MEMORY_LIMIT_MB` |

The previous default (always-on Docling in-process) could spike to 10+ GB and OOM the host. The new default keeps the parent FastAPI worker lean and only spawns Docling when explicitly requested — and even then, in a child process the OS reclaims completely on exit.

**Force OCR** is exposed under the Docling option for scanned documents where the auto-detect heuristic underestimates. OCR adds a ~2 GB EasyOCR model load per ingest, so leave it off when not needed.

### Guardrails

- One ingestion job at a time (process-wide semaphore).
- Hard file-size cap: `MAX_UPLOAD_MB` (default 200).
- Hard page cap for PDFs: `MAX_PAGES` (default 1000).
- Per-subprocess memory cap (POSIX `RLIMIT_AS`): `SUBPROCESS_MEMORY_LIMIT_MB` (default 5120).
- Subprocess timeout: `INGEST_TIMEOUT_SEC` (default 900s).

---

## Cloud ingestion (optional)

For documents too large to parse locally, deploy the Docling worker to GCP Cloud Run. Scale-to-zero means no idle cost.

### Build & deploy

```bash
cd backend

# Build
gcloud builds submit --tag gcr.io/$PROJECT_ID/rag-ingest -f Dockerfile.ingest .

# Deploy with generous memory and scale-to-zero
gcloud run deploy rag-ingest \
  --image gcr.io/$PROJECT_ID/rag-ingest \
  --region us-central1 \
  --memory 8Gi --cpu 4 \
  --min-instances 0 --max-instances 2 \
  --timeout 900s \
  --allow-unauthenticated   # remove + use IAM for production
```

### Wire the local backend to use it

In `backend/.env`:

```env
INGEST_BACKEND=cloud
CLOUD_INGEST_URL=https://rag-ingest-<hash>-uc.a.run.app/ingest
```

Restart the FastAPI server. Uploads in **Large / complex (Docling)** mode now POST the file to Cloud Run; chunks come back as JSON and are stored in your local Chroma. **Quick** mode still runs locally — the cloud is only for the heavy path.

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
