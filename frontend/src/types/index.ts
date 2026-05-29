export interface KnowledgeBase {
  id: string;
  name: string;
  description?: string;
  doc_count: number;
  chunk_count: number;
  created_at: string;
}

export type IngestBackend = "light" | "docling-local" | "docling-cloud";

export interface IngestResult {
  kb_id: string;
  filename: string;
  chunks_added: number;
  status: "success" | "error";
  message: string;
  backend?: IngestBackend | null;
}

export interface SourceChunk {
  text: string;
  source: string;
  page?: number;
  score: number;
}

export interface QueryResult {
  answer: string;
  sources: SourceChunk[];
  kb_id: string;
  question: string;
}
