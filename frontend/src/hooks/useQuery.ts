import { useState, useCallback } from "react";
import { queryKB } from "../api/client";
import type { QueryResult } from "../types";

export function useQuery() {
  const [result, setResult] = useState<QueryResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const ask = useCallback(async (kbId: string, question: string, topK = 6) => {
    setLoading(true);
    setError(null);
    try {
      const data = await queryKB(kbId, question, topK);
      setResult(data);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Query failed");
    } finally {
      setLoading(false);
    }
  }, []);

  const clear = useCallback(() => {
    setResult(null);
    setError(null);
  }, []);

  return { result, loading, error, ask, clear };
}
