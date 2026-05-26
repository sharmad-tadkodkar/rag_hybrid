import { useState } from "react";
import { Upload, MessageSquare, Cpu, Loader2 } from "lucide-react";
import clsx from "clsx";
import { motion, AnimatePresence } from "framer-motion";
import { Toaster } from "react-hot-toast";
import { useKnowledgeBases } from "../hooks/useKnowledgeBases";
import KnowledgeBaseSelector from "./KnowledgeBaseSelector";
import IngestSection from "./IngestSection";
import QuerySection from "./QuerySection";
import type { KnowledgeBase } from "../types";

type View = "ingest" | "query";

export default function Layout() {
  const { kbs, loading, create, remove, refresh } = useKnowledgeBases();
  const [selectedKb, setSelectedKb] = useState<KnowledgeBase | null>(null);
  const [view, setView] = useState<View>("ingest");

  const handleSelect = (kb: KnowledgeBase) => {
    setSelectedKb(kb);
  };

  const handleCreate = async (name: string, desc?: string) => {
    const kb = await create(name, desc);
    return kb;
  };

  return (
    <div className="flex h-screen overflow-hidden">
      <Toaster
        position="top-right"
        toastOptions={{
          style: {
            background: "var(--bg-3)",
            color: "var(--text)",
            border: "1px solid var(--border)",
            fontFamily: "var(--font-mono)",
            fontSize: "13px",
          },
        }}
      />

      {/* Sidebar */}
      <aside className="w-64 shrink-0 flex flex-col border-r border-border bg-bg-2 overflow-hidden">
        {/* Logo */}
        <div className="px-4 py-5 border-b border-border">
          <div className="flex items-center gap-2">
            <Cpu size={16} className="text-accent" />
            <span className="font-mono font-semibold text-sm tracking-wider text-text">
              RAG Terminal
            </span>
          </div>
          <p className="text-xs text-muted mt-1">Knowledge retrieval system</p>
        </div>

        {/* Nav */}
        <nav className="flex flex-col gap-0.5 p-3 border-b border-border">
          {(["ingest", "query"] as View[]).map((v) => (
            <button
              key={v}
              onClick={() => setView(v)}
              className={clsx(
                "flex items-center gap-2 px-3 py-2 rounded text-sm font-mono transition-all",
                view === v
                  ? "bg-accent/15 text-accent"
                  : "text-muted hover:text-text hover:bg-bg-3"
              )}
            >
              {v === "ingest" ? <Upload size={14} /> : <MessageSquare size={14} />}
              {v.charAt(0).toUpperCase() + v.slice(1)}
            </button>
          ))}
        </nav>

        {/* KB list */}
        <div className="flex-1 overflow-y-auto p-3">
          <div className="text-xs text-muted uppercase tracking-widest mb-2 px-1">
            Knowledge Bases
          </div>
          {loading ? (
            <div className="flex items-center gap-2 text-muted px-3 py-2">
              <Loader2 size={12} className="animate-spin" />
              <span className="text-xs">Loading…</span>
            </div>
          ) : (
            <KnowledgeBaseSelector
              kbs={kbs}
              selected={selectedKb}
              onSelect={handleSelect}
              onCreate={handleCreate}
              onDelete={remove}
            />
          )}
        </div>

        {/* Footer */}
        <div className="px-4 py-3 border-t border-border">
          <p className="text-xs text-muted">
            {kbs.length} base{kbs.length !== 1 ? "s" : ""} ·{" "}
            {kbs.reduce((s, k) => s + k.chunk_count, 0)} chunks
          </p>
        </div>
      </aside>

      {/* Main content */}
      <main className="flex-1 overflow-hidden flex flex-col bg-bg">
        {selectedKb ? (
          <div className="flex-1 overflow-hidden p-8">
            <AnimatePresence mode="wait">
              {view === "ingest" ? (
                <motion.div
                  key="ingest"
                  initial={{ opacity: 0, x: 12 }}
                  animate={{ opacity: 1, x: 0 }}
                  exit={{ opacity: 0, x: -12 }}
                  transition={{ duration: 0.18 }}
                  className="h-full"
                >
                  <IngestSection kb={selectedKb} onIngested={refresh} />
                </motion.div>
              ) : (
                <motion.div
                  key="query"
                  initial={{ opacity: 0, x: 12 }}
                  animate={{ opacity: 1, x: 0 }}
                  exit={{ opacity: 0, x: -12 }}
                  transition={{ duration: 0.18 }}
                  className="h-full flex flex-col"
                >
                  <QuerySection kb={selectedKb} />
                </motion.div>
              )}
            </AnimatePresence>
          </div>
        ) : (
          <div className="flex-1 flex flex-col items-center justify-center text-center px-8 gap-4">
            <Cpu size={40} className="text-accent/40" />
            <div>
              <h1 className="text-xl font-mono text-text mb-2">RAG Knowledge Terminal</h1>
              <p className="text-sm text-muted max-w-sm">
                Select a knowledge base from the sidebar, or create a new one to start
                ingesting documents and querying them.
              </p>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
