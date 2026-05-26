import { useState, useEffect, useCallback } from "react";
import { listKBs, createKB, deleteKB } from "../api/client";
import type { KnowledgeBase } from "../types";

export function useKnowledgeBases() {
  const [kbs, setKbs] = useState<KnowledgeBase[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await listKBs();
      setKbs(data);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Failed to load knowledge bases");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refresh();
  }, [refresh]);

  const create = useCallback(
    async (name: string, description?: string): Promise<KnowledgeBase> => {
      const kb = await createKB(name, description);
      await refresh();
      return kb;
    },
    [refresh]
  );

  const remove = useCallback(
    async (id: string) => {
      await deleteKB(id);
      await refresh();
    },
    [refresh]
  );

  return { kbs, loading, error, refresh, create, remove };
}
