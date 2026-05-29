import axios from "axios";
import type { KnowledgeBase, IngestResult, QueryResult } from "../types";

const api = axios.create({ baseURL: "http://localhost:8000" });

// ── Knowledge Bases ──────────────────────────────────────────────────────────
export const listKBs = (): Promise<KnowledgeBase[]> =>
  api.get("/api/knowledge-bases/").then((r) => r.data);

export const createKB = (name: string, description?: string): Promise<KnowledgeBase> =>
  api.post("/api/knowledge-bases/", { name, description }).then((r) => r.data);

export const deleteKB = (id: string): Promise<void> =>
  api.delete(`/api/knowledge-bases/${id}`).then(() => undefined);

// ── Ingest ───────────────────────────────────────────────────────────────────
export interface IngestOptions {
  mode?: "light" | "heavy";
  forceOcr?: boolean;
}

export const ingestFile = (
  kbId: string,
  file: File,
  opts: IngestOptions = {}
): Promise<IngestResult> => {
  const form = new FormData();
  form.append("kb_id", kbId);
  form.append("file", file);
  form.append("mode", opts.mode ?? "light");
  form.append("force_ocr", String(opts.forceOcr ?? false));
  return api.post("/api/ingest/upload", form).then((r) => r.data);
};

export const ingestPath = (
  kbId: string,
  sourcePath: string,
  opts: IngestOptions = {}
): Promise<IngestResult[]> => {
  const form = new FormData();
  form.append("kb_id", kbId);
  form.append("source_path", sourcePath);
  form.append("mode", opts.mode ?? "light");
  form.append("force_ocr", String(opts.forceOcr ?? false));
  return api.post("/api/ingest/path", form).then((r) => r.data);
};

// ── Query ────────────────────────────────────────────────────────────────────
export const queryKB = (kbId: string, question: string, topK = 6): Promise<QueryResult> =>
  api.post("/api/query/", { kb_id: kbId, question, top_k: topK }).then((r) => r.data);
