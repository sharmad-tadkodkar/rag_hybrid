import { useState, useRef, useEffect } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { Send, ChevronDown, ChevronRight, FileText, Loader2 } from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";
import clsx from "clsx";
import { useQuery } from "../hooks/useQuery";
import type { KnowledgeBase, SourceChunk } from "../types";
import Button from "./ui/Button";

interface Props {
  kb: KnowledgeBase;
}

function SourceCard({ chunk, index }: { chunk: SourceChunk; index: number }) {
  const [open, setOpen] = useState(false);
  return (
    <div className="border border-border rounded overflow-hidden">
      <button
        onClick={() => setOpen((v) => !v)}
        className="w-full flex items-center gap-2 px-3 py-2 bg-bg-3 hover:bg-bg-2 transition-colors text-left"
      >
        <span className="text-accent font-mono text-xs shrink-0">[{index}]</span>
        <FileText size={12} className="text-muted shrink-0" />
        <span className="text-xs text-text truncate flex-1">{chunk.source}</span>
        {chunk.page && (
          <span className="text-xs text-muted shrink-0">p.{chunk.page}</span>
        )}
        {/* Relevance bar */}
        <div className="flex items-center gap-1.5 shrink-0">
          <div className="w-16 h-1 bg-bg rounded-full overflow-hidden">
            <div
              className="h-full bg-accent rounded-full"
              style={{ width: `${Math.round(chunk.score * 100)}%` }}
            />
          </div>
          <span className="text-xs text-muted w-9 text-right">
            {Math.round(chunk.score * 100)}%
          </span>
        </div>
        {open ? (
          <ChevronDown size={12} className="text-muted shrink-0" />
        ) : (
          <ChevronRight size={12} className="text-muted shrink-0" />
        )}
      </button>
      <AnimatePresence>
        {open && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: "auto", opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.15 }}
            className="overflow-hidden"
          >
            <p className="px-3 py-3 text-xs text-muted font-mono leading-relaxed border-t border-border whitespace-pre-wrap">
              {chunk.text}
            </p>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}

export default function QuerySection({ kb }: Props) {
  const [question, setQuestion] = useState("");
  const [showSources, setShowSources] = useState(true);
  const { result, loading, error, ask } = useQuery();
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const answerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (result && answerRef.current) {
      answerRef.current.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  }, [result]);

  const handleSubmit = () => {
    const q = question.trim();
    if (!q || loading) return;
    ask(kb.id, q);
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  };

  return (
    <div className="flex flex-col h-full">
      <div className="mb-4">
        <h2 className="text-sm font-mono text-accent uppercase tracking-widest mb-1">Query</h2>
        <p className="text-xs text-muted">
          Ask questions about <span className="text-text">{kb.name}</span>
        </p>
      </div>

      {/* Answer area */}
      <div className="flex-1 overflow-y-auto min-h-0 pb-4">
        <AnimatePresence>
          {loading && (
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              className="flex items-center gap-3 py-8 text-muted"
            >
              <Loader2 size={16} className="animate-spin text-accent" />
              <span className="text-sm">Thinking…</span>
              <span className="inline-flex gap-0.5">
                {[0, 1, 2].map((i) => (
                  <motion.span
                    key={i}
                    className="w-1 h-1 rounded-full bg-accent"
                    animate={{ opacity: [0.2, 1, 0.2] }}
                    transition={{ duration: 1.2, repeat: Infinity, delay: i * 0.2 }}
                  />
                ))}
              </span>
            </motion.div>
          )}
        </AnimatePresence>

        {error && (
          <div className="p-4 bg-danger/10 border border-danger/30 rounded text-danger text-sm">
            {error}
          </div>
        )}

        {result && !loading && (
          <motion.div
            ref={answerRef}
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            className="flex flex-col gap-6"
          >
            {/* Question echo */}
            <div className="flex gap-2 text-muted text-sm">
              <span className="text-accent font-mono shrink-0">Q.</span>
              <span className="font-mono">{result.question}</span>
            </div>

            {/* Answer */}
            <div>
              <div className="flex gap-2 mb-3">
                <span className="text-cyan font-mono text-sm shrink-0">A.</span>
                <div className="answer-body flex-1">
                  <ReactMarkdown remarkPlugins={[remarkGfm]}>
                    {result.answer}
                  </ReactMarkdown>
                </div>
              </div>
            </div>

            {/* Sources */}
            {result.sources.length > 0 && (
              <div>
                <button
                  onClick={() => setShowSources((v) => !v)}
                  className="flex items-center gap-2 text-xs text-muted hover:text-text transition-colors mb-2"
                >
                  {showSources ? <ChevronDown size={12} /> : <ChevronRight size={12} />}
                  <span className="uppercase tracking-widest">
                    Sources ({result.sources.length})
                  </span>
                </button>
                <AnimatePresence>
                  {showSources && (
                    <motion.div
                      initial={{ opacity: 0, height: 0 }}
                      animate={{ opacity: 1, height: "auto" }}
                      exit={{ opacity: 0, height: 0 }}
                      className="flex flex-col gap-1.5 overflow-hidden"
                    >
                      {result.sources.map((src, i) => (
                        <SourceCard key={i} chunk={src} index={i + 1} />
                      ))}
                    </motion.div>
                  )}
                </AnimatePresence>
              </div>
            )}
          </motion.div>
        )}

        {!result && !loading && !error && (
          <div className="flex flex-col items-center justify-center h-48 text-muted gap-2">
            <p className="text-sm">Ask a question to get started.</p>
            <p className="text-xs">
              {kb.chunk_count > 0
                ? `${kb.chunk_count} chunks indexed across ${kb.doc_count} document${kb.doc_count !== 1 ? "s" : ""}`
                : "No documents ingested yet — add some in the Ingest tab"}
            </p>
          </div>
        )}
      </div>

      {/* Input */}
      <div className="border-t border-border pt-4 shrink-0">
        <div
          className={clsx(
            "flex gap-2 items-end bg-bg-2 border rounded p-2 transition-colors",
            "focus-within:border-accent border-border"
          )}
        >
          <textarea
            ref={textareaRef}
            rows={2}
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Ask a question… (Enter to submit, Shift+Enter for newline)"
            className="flex-1 bg-transparent text-sm text-text font-mono placeholder:text-muted resize-none focus:outline-none min-h-[40px] max-h-40"
          />
          <Button
            size="sm"
            onClick={handleSubmit}
            disabled={!question.trim() || loading}
            className="shrink-0 mb-0.5"
          >
            {loading ? (
              <Loader2 size={13} className="animate-spin" />
            ) : (
              <Send size={13} />
            )}
          </Button>
        </div>
        <p className="text-xs text-muted mt-1.5">
          Enter to submit · Shift+Enter for newline
        </p>
      </div>
    </div>
  );
}
