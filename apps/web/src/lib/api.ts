import type {
  AppConfig,
  DatasetRow,
  StatsResult,
  TransliterateResult,
} from "./types";

async function fetchJson<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, init);
  if (!res.ok) {
    throw new Error(`Request failed (${res.status})`);
  }
  return (await res.json()) as T;
}

export function getConfig(): Promise<AppConfig> {
  return fetchJson<AppConfig>("/api/config");
}

export function transliterate(text: string): Promise<TransliterateResult> {
  return fetchJson<TransliterateResult>("/api/transliterate", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text }),
  });
}

export function searchDataset(
  query: string,
  limit = 40,
  offset = 0
): Promise<{ total: number; rows: DatasetRow[] }> {
  const params = new URLSearchParams({
    q: query,
    limit: String(limit),
    offset: String(offset),
  });
  return fetchJson<{ total: number; rows: DatasetRow[] }>(
    `/api/dataset?${params.toString()}`
  );
}

export function sendFeedback(payload: {
  user_message: string;
  original_reply: string;
  corrected_chakma: string;
  english_meaning?: string;
}): Promise<{ ok: boolean; total_feedback: number }> {
  return fetchJson<{ ok: boolean; total_feedback: number }>("/api/feedback", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export function getStats(): Promise<StatsResult> {
  return fetchJson<StatsResult>("/api/stats");
}
