export type MatchLabel = "match" | "related" | "other";
export type Level = "recalled" | "no_match" | "unknown";

export type Source = {
  n: number;
  type: "recall";
  match: MatchLabel;
  title: string;
  recall_number: string;
  date: string;
  products: string;
  hazards: string;
  remedy_type: string;
  remedies: string;
  units: string;
  incidents: string;
  sold_at: string;
  url: string | null;
  image: string | null;
  relevance: number;
};

export type Safety = {
  score: number | null;
  level: Level;
  recall_count: number;
  related_count?: number;
};

type Handlers = {
  meta: (m: { sources: Source[]; safety: Safety }) => void;
  token: (t: string) => void;
  done: (d: { latency_ms: number }) => void;
};

const API = process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000";

/** POST /ask/stream and parse Server-Sent Events as they arrive. */
export async function askStream(question: string, on: Handlers, signal?: AbortSignal) {
  const res = await fetch(`${API}/ask/stream`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question }),
    signal,
  });
  if (!res.ok || !res.body) {
    if (res.status === 422) throw new Error("Please ask a slightly longer question.");
    throw new Error(`The SafeFinds API returned ${res.status}.`);
  }

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });

    const events = buffer.split("\n\n");
    buffer = events.pop() ?? "";

    for (const raw of events) {
      const type = raw.match(/^event: (.*)$/m)?.[1];
      const data = raw.match(/^data: (.*)$/m)?.[1];
      if (!type || data === undefined) continue;
      const parsed = JSON.parse(data);
      if (type === "meta") on.meta(parsed);
      else if (type === "token") on.token(parsed);
      else if (type === "done") on.done(parsed);
    }
  }
}

export type RecentRecall = {
  recall_number: string;
  date: string;
  title: string;
  products: string;
  hazards: string;
  units: string;
};

export async function getRecentRecalls(limit = 8): Promise<RecentRecall[]> {
  const r = await fetch(`${API}/recalls/recent?limit=${limit}`);
  if (!r.ok) return [];
  return r.json();
}
