import { useState, useRef, useCallback } from "react";
import { UploadCloud, FolderOpen, FileText, CheckCircle2, XCircle, Loader2, Zap, Cpu } from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";
import toast from "react-hot-toast";
import clsx from "clsx";
import { ingestFile, ingestPath } from "../api/client";
import type { KnowledgeBase, IngestResult, IngestBackend } from "../types";
import Button from "./ui/Button";
import Input from "./ui/Input";
import Badge from "./ui/Badge";

const ACCEPTED = ".pdf,.docx,.pptx,.xlsx,.html,.md,.txt,.csv";
const ACCEPTED_LABELS = ["PDF", "DOCX", "PPTX", "XLSX", "HTML", "MD", "TXT", "CSV"];

type ParserMode = "light" | "heavy";

interface Props {
  kb: KnowledgeBase;
  onIngested: () => void;
}

function BackendBadge({ backend }: { backend?: IngestBackend | null }) {
  if (!backend) return null;
  const label =
    backend === "light" ? "light" :
    backend === "docling-local" ? "docling · local" :
    "docling · cloud";
  return <Badge variant="accent" className="ml-1">{label}</Badge>;
}

export default function IngestSection({ kb, onIngested }: Props) {
  const [tab, setTab] = useState<"upload" | "path">("upload");
  const [dragging, setDragging] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [results, setResults] = useState<IngestResult[]>([]);
  const [pathValue, setPathValue] = useState("");
  const [mode, setMode] = useState<ParserMode>("light");
  const [forceOcr, setForceOcr] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleFiles = useCallback(
    async (files: FileList | null) => {
      if (!files || files.length === 0) return;
      setUploading(true);
      const newResults: IngestResult[] = [];
      for (const file of Array.from(files)) {
        try {
          const res = await ingestFile(kb.id, file, { mode, forceOcr });
          newResults.push(res);
        } catch (e: unknown) {
          newResults.push({
            kb_id: kb.id,
            filename: file.name,
            chunks_added: 0,
            status: "error",
            message: e instanceof Error ? e.message : "Upload failed",
          });
        }
      }
      setResults((prev) => [...newResults, ...prev]);
      setUploading(false);
      onIngested();
      const ok = newResults.filter((r) => r.status === "success").length;
      if (ok > 0) toast.success(`Ingested ${ok} file${ok > 1 ? "s" : ""}`);
    },
    [kb.id, onIngested, mode, forceOcr]
  );

  const handleDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      setDragging(false);
      handleFiles(e.dataTransfer.files);
    },
    [handleFiles]
  );

  const handlePathIngest = async () => {
    if (!pathValue.trim()) return;
    setUploading(true);
    try {
      const res = await ingestPath(kb.id, pathValue.trim(), { mode, forceOcr });
      const arr = Array.isArray(res) ? res : [res];
      setResults((prev) => [...arr, ...prev]);
      onIngested();
      const ok = arr.filter((r: IngestResult) => r.status === "success").length;
      if (ok > 0) toast.success(`Ingested ${ok} file${ok > 1 ? "s" : ""} from path`);
    } catch (e: unknown) {
      toast.error(e instanceof Error ? e.message : "Path ingest failed");
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="flex flex-col gap-6">
      <div>
        <h2 className="text-sm font-mono text-accent uppercase tracking-widest mb-1">Ingest</h2>
        <p className="text-xs text-muted">
          Add documents to <span className="text-text">{kb.name}</span>
        </p>
      </div>

      {/* Parser mode selector */}
      <div className="flex flex-col gap-3 p-4 bg-bg-2 border border-border rounded">
        <div className="text-xs text-muted uppercase tracking-widest">Parser</div>
        <div className="grid grid-cols-2 gap-2">
          <button
            type="button"
            onClick={() => setMode("light")}
            className={clsx(
              "flex items-start gap-3 p-3 rounded border text-left transition-all",
              mode === "light"
                ? "bg-accent/10 border-accent text-text"
                : "bg-bg-3 border-border text-muted hover:text-text hover:border-accent/40"
            )}
          >
            <Zap size={14} className={clsx("mt-0.5 shrink-0", mode === "light" ? "text-accent" : "")} />
            <div className="flex-1 min-w-0">
              <div className="flex items-center gap-2">
                <span className="text-xs font-mono font-medium">Quick</span>
                {mode === "light" && <Badge variant="accent">default</Badge>}
              </div>
              <p className="text-xs text-muted mt-1 leading-relaxed">
                Lightweight in-process parsing. Best for everyday files (text PDFs, DOCX, MD).
              </p>
            </div>
          </button>
          <button
            type="button"
            onClick={() => setMode("heavy")}
            className={clsx(
              "flex items-start gap-3 p-3 rounded border text-left transition-all",
              mode === "heavy"
                ? "bg-accent/10 border-accent text-text"
                : "bg-bg-3 border-border text-muted hover:text-text hover:border-accent/40"
            )}
          >
            <Cpu size={14} className={clsx("mt-0.5 shrink-0", mode === "heavy" ? "text-accent" : "")} />
            <div className="flex-1 min-w-0">
              <div className="text-xs font-mono font-medium">Large / complex (Docling)</div>
              <p className="text-xs text-muted mt-1 leading-relaxed">
                Structured parsing in an isolated subprocess. Use for scanned PDFs, complex tables, or long books.
              </p>
            </div>
          </button>
        </div>

        <AnimatePresence>
          {mode === "heavy" && (
            <motion.label
              initial={{ opacity: 0, height: 0 }}
              animate={{ opacity: 1, height: "auto" }}
              exit={{ opacity: 0, height: 0 }}
              className="flex items-center gap-2 text-xs text-muted cursor-pointer select-none overflow-hidden"
            >
              <input
                type="checkbox"
                checked={forceOcr}
                onChange={(e) => setForceOcr(e.target.checked)}
                className="accent-accent"
              />
              <span>Force OCR (for scanned documents)</span>
            </motion.label>
          )}
        </AnimatePresence>
      </div>

      {/* Source tab switcher */}
      <div className="flex gap-1 p-1 bg-bg-3 rounded border border-border w-fit">
        {(["upload", "path"] as const).map((t) => (
          <button
            key={t}
            onClick={() => setTab(t)}
            className={clsx(
              "px-4 py-1.5 rounded text-xs font-mono transition-all",
              tab === t ? "bg-accent text-bg font-medium" : "text-muted hover:text-text"
            )}
          >
            {t === "upload" ? "Upload File" : "From Path"}
          </button>
        ))}
      </div>

      <AnimatePresence mode="wait">
        {tab === "upload" ? (
          <motion.div
            key="upload"
            initial={{ opacity: 0, y: 4 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -4 }}
            transition={{ duration: 0.15 }}
          >
            <div
              className={clsx("drop-zone p-10 text-center cursor-pointer", dragging && "drag-over")}
              onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
              onDragLeave={() => setDragging(false)}
              onDrop={handleDrop}
              onClick={() => fileInputRef.current?.click()}
            >
              <input
                ref={fileInputRef}
                type="file"
                accept={ACCEPTED}
                multiple
                className="hidden"
                onChange={(e) => handleFiles(e.target.files)}
              />
              <div className="flex flex-col items-center gap-3">
                {uploading ? (
                  <Loader2 size={32} className="text-accent animate-spin" />
                ) : (
                  <UploadCloud size={32} className={clsx("transition-colors", dragging ? "text-accent" : "text-muted")} />
                )}
                <div>
                  <p className="text-sm text-text">
                    {uploading ? "Processing…" : "Drop files here or click to browse"}
                  </p>
                  <p className="text-xs text-muted mt-1">Accepted: {ACCEPTED_LABELS.join(", ")}</p>
                </div>
              </div>
            </div>
          </motion.div>
        ) : (
          <motion.div
            key="path"
            initial={{ opacity: 0, y: 4 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -4 }}
            transition={{ duration: 0.15 }}
            className="flex flex-col gap-3"
          >
            <p className="text-xs text-muted">Provide an absolute path to a file or directory on the server.</p>
            <div className="flex gap-2">
              <div className="flex-1">
                <Input
                  placeholder="/path/to/documents"
                  value={pathValue}
                  onChange={(e) => setPathValue(e.target.value)}
                  onKeyDown={(e) => e.key === "Enter" && handlePathIngest()}
                />
              </div>
              <Button onClick={handlePathIngest} disabled={!pathValue.trim() || uploading} className="self-end">
                {uploading ? <Loader2 size={14} className="animate-spin" /> : <FolderOpen size={14} />}
                Ingest
              </Button>
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {results.length > 0 && (
        <div className="flex flex-col gap-2">
          <h3 className="text-xs text-muted uppercase tracking-widest">Recent ingestions</h3>
          <div className="flex flex-col gap-1.5 max-h-60 overflow-y-auto">
            {results.map((r, i) => (
              <motion.div
                key={i}
                initial={{ opacity: 0, y: 4 }}
                animate={{ opacity: 1, y: 0 }}
                className="flex items-center gap-3 px-3 py-2.5 bg-bg-3 rounded border border-border"
              >
                {r.status === "success"
                  ? <CheckCircle2 size={14} className="text-green-400 shrink-0" />
                  : <XCircle size={14} className="text-danger shrink-0" />}
                <FileText size={12} className="text-muted shrink-0" />
                <span className="text-sm text-text truncate flex-1">{r.filename}</span>
                {r.status === "success"
                  ? <>
                      <Badge variant="success">{r.chunks_added} chunks</Badge>
                      <BackendBadge backend={r.backend} />
                    </>
                  : <Badge variant="error">error</Badge>}
              </motion.div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
