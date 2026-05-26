import { useState } from "react";
import { Plus, Loader2, Database } from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";
import toast from "react-hot-toast";
import clsx from "clsx";
import type { KnowledgeBase } from "../types";
import Button from "./ui/Button";
import Input from "./ui/Input";

interface Props {
  kbs: KnowledgeBase[];
  selected: KnowledgeBase | null;
  onSelect: (kb: KnowledgeBase) => void;
  onCreate: (name: string, desc?: string) => Promise<KnowledgeBase>;
  onDelete: (id: string) => Promise<void>;
}

export default function KnowledgeBaseSelector({
  kbs,
  selected,
  onSelect,
  onCreate,
  onDelete,
}: Props) {
  const [creating, setCreating] = useState(false);
  const [name, setName] = useState("");
  const [desc, setDesc] = useState("");
  const [busy, setBusy] = useState(false);

  const handleCreate = async () => {
    if (!name.trim()) return;
    setBusy(true);
    try {
      const kb = await onCreate(name.trim(), desc.trim() || undefined);
      onSelect(kb);
      setName("");
      setDesc("");
      setCreating(false);
      toast.success(`Created "${kb.name}"`);
    } catch {
      toast.error("Failed to create knowledge base");
    } finally {
      setBusy(false);
    }
  };

  const handleDelete = async (e: React.MouseEvent, kb: KnowledgeBase) => {
    e.stopPropagation();
    if (!confirm(`Delete "${kb.name}"? This cannot be undone.`)) return;
    try {
      await onDelete(kb.id);
      toast.success(`Deleted "${kb.name}"`);
    } catch {
      toast.error("Failed to delete");
    }
  };

  return (
    <div className="flex flex-col gap-2">
      {kbs.map((kb) => (
        <motion.div
          key={kb.id}
          initial={{ opacity: 0, x: -8 }}
          animate={{ opacity: 1, x: 0 }}
          className={clsx(
            "group flex items-center justify-between px-3 py-2.5 rounded cursor-pointer border-l-2 transition-all",
            selected?.id === kb.id
              ? "border-accent bg-accent/10 text-accent"
              : "border-transparent hover:border-accent/40 hover:bg-bg-3 text-muted hover:text-text"
          )}
          onClick={() => onSelect(kb)}
        >
          <div className="flex items-center gap-2 min-w-0">
            <Database size={13} className="shrink-0" />
            <span className="truncate text-sm">{kb.name}</span>
          </div>
          <div className="flex items-center gap-2 shrink-0">
            <span className="text-xs opacity-60">{kb.chunk_count}c</span>
            <button
              onClick={(e) => handleDelete(e, kb)}
              className="opacity-0 group-hover:opacity-100 text-danger hover:text-danger transition-opacity text-xs px-1"
              title="Delete"
            >
              ×
            </button>
          </div>
        </motion.div>
      ))}

      <AnimatePresence>
        {creating && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: "auto" }}
            exit={{ opacity: 0, height: 0 }}
            className="overflow-hidden"
          >
            <div className="flex flex-col gap-2 p-3 bg-bg-3 rounded border border-border">
              <Input
                placeholder="Knowledge base name"
                value={name}
                onChange={(e) => setName(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && handleCreate()}
                autoFocus
              />
              <Input
                placeholder="Description (optional)"
                value={desc}
                onChange={(e) => setDesc(e.target.value)}
              />
              <div className="flex gap-2">
                <Button size="sm" onClick={handleCreate} disabled={!name.trim() || busy}>
                  {busy ? <Loader2 size={12} className="animate-spin" /> : "Create"}
                </Button>
                <Button
                  size="sm"
                  variant="ghost"
                  onClick={() => {
                    setCreating(false);
                    setName("");
                    setDesc("");
                  }}
                >
                  Cancel
                </Button>
              </div>
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {!creating && (
        <button
          onClick={() => setCreating(true)}
          className="flex items-center gap-2 px-3 py-2 text-xs text-muted hover:text-accent transition-colors rounded hover:bg-bg-3"
        >
          <Plus size={13} />
          New knowledge base
        </button>
      )}
    </div>
  );
}
