"use client";
import { useEffect, useRef, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { ArrowRight } from "lucide-react";
import { toast } from "sonner";
import { askStream, type Safety, type Source } from "@/lib/api";
import { SafetyGauge } from "@/components/SafetyGauge";
import { Answer } from "@/components/Answer";
import { SourceCard } from "@/components/SourceCard";
import { ThemeToggle } from "@/components/ThemeToggle";
import { RecentRecalls } from "@/components/RecentRecalls";

const EXAMPLES = [
  "Is the BlendJet 2 blender safe?",
  "Are there recalls on e-bike batteries?",
  "Have any baby loungers been recalled?",
  "Is my Samsung refrigerator safe?",
];

export default function Home() {
  const [q, setQ] = useState("");
  const [hint, setHint] = useState(0);
  const [asked, setAsked] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [streaming, setStreaming] = useState(false);
  const [answer, setAnswer] = useState("");
  const [sources, setSources] = useState<Source[]>([]);
  const [safety, setSafety] = useState<Safety | null>(null);
  const [latency, setLatency] = useState<number | null>(null);
  const [active, setActive] = useState<number | null>(null);
  const abortRef = useRef<AbortController | null>(null);

  useEffect(() => {
    const t = setInterval(() => setHint((h) => (h + 1) % EXAMPLES.length), 3500);
    return () => clearInterval(t);
  }, []);

  async function ask(question: string) {
    const text = question.trim();
    if (text.length < 3 || loading) return;

    abortRef.current?.abort();
    const ctrl = new AbortController();
    abortRef.current = ctrl;

    setQ(text);
    setAsked(text);
    setLoading(true);
    setStreaming(false);
    setAnswer("");
    setSources([]);
    setSafety(null);
    setLatency(null);

    try {
      await askStream(
        text,
        {
          meta: (m) => {
            setSources(m.sources);
            setSafety(m.safety);
            setLoading(false);
            setStreaming(true);
          },
          token: (t) => setAnswer((a) => a + t),
          done: (d) => setLatency(d.latency_ms),
        },
        ctrl.signal,
      );
    } catch (e) {
      if ((e as Error).name !== "AbortError") {
        toast.error(
          e instanceof TypeError
            ? "Can't reach the SafeFinds API. Is the backend running on port 8000?"
            : (e as Error).message,
        );
      }
    } finally {
      setLoading(false);
      setStreaming(false);
    }
  }

  function reset() {
    abortRef.current?.abort();
    setAsked(null);
    setQ("");
    setAnswer("");
    setSources([]);
    setSafety(null);
    setLatency(null);
  }

  const matches = sources.filter((s) => s.match === "match");
  const related = sources.filter((s) => s.match === "related");
  const started = asked !== null;

  return (
    <main className="mx-auto max-w-6xl px-6 pb-24 pt-8">
      <nav className="flex items-center justify-between">
        <button onClick={reset} className="font-mono text-[11px] tracking-[0.3em] text-muted transition hover:text-ink">
          SAFEFINDS AI · INDEPENDENT SAFETY ANALYSIS
        </button>
        <ThemeToggle />
      </nav>

      <AnimatePresence initial={false}>
        {!started && (
          <motion.section
            key="hero"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0, height: 0, marginTop: 0 }}
            transition={{ duration: 0.4 }}
            className="mt-[12vh] overflow-hidden"
          >
            <h1 className="font-display text-6xl leading-[1.02] md:text-8xl">
              Know before
              <br />
              <em>you buy.</em>
            </h1>
            <p className="mt-6 max-w-xl text-lg text-muted">
              Ask about any product. Answers are grounded in 2,103 official CPSC recalls, verified by an AI
              judge, and every claim is cited.
            </p>
          </motion.section>
        )}
      </AnimatePresence>

      <motion.form
        layout
        onSubmit={(e) => {
          e.preventDefault();
          ask(q);
        }}
        className="relative mt-10 flex overflow-hidden rounded-md border-2 border-ink bg-card shadow-[6px_6px_0_0_var(--ink)]"
      >
        <input
          value={q}
          onChange={(e) => setQ(e.target.value)}
          placeholder={EXAMPLES[hint]}
          aria-label="Ask about a product"
          className="w-full bg-transparent px-5 py-4 font-display text-xl outline-none placeholder:text-muted/60 md:text-2xl"
        />
        <button
          type="submit"
          disabled={loading || q.trim().length < 3}
          className="flex items-center gap-2 border-l-2 border-ink bg-ink px-5 font-mono text-xs tracking-widest text-paper transition disabled:opacity-40"
        >
          ANALYZE <ArrowRight size={14} />
        </button>
        {loading && <div className="scanline absolute bottom-0 left-0 h-[3px] w-2/5 bg-danger" />}
      </motion.form>

      {!started && (
        <div className="mt-6 flex flex-wrap gap-2">
          {EXAMPLES.map((ex) => (
            <button
              key={ex}
              onClick={() => ask(ex)}
              className="rounded-full border border-rule px-3 py-1.5 text-sm text-muted transition hover:border-ink hover:text-ink"
            >
              {ex}
            </button>
          ))}
        </div>
      )}

      {!started && <RecentRecalls onPick={ask} />}

      {loading && (
        <div className="mt-12 grid gap-10 border-t border-rule pt-10 md:grid-cols-[280px_1fr]">
          <div className="mx-auto h-40 w-64 animate-pulse rounded-md bg-rule/60 md:mx-0" />
          <div className="space-y-3">
            <p className="font-mono text-[11px] tracking-[0.25em] text-muted">SEARCHING RECALLS · VERIFYING MATCHES…</p>
            {[90, 75, 82].map((w) => (
              <div key={w} className="h-5 animate-pulse rounded bg-rule/60" style={{ width: `${w}%` }} />
            ))}
          </div>
        </div>
      )}

      {safety && (
        <motion.section
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          className="mt-12 grid gap-10 border-t border-rule pt-10 md:grid-cols-[280px_1fr]"
        >
          <SafetyGauge safety={safety} />
          <div>
            <p className="font-mono text-[11px] tracking-[0.25em] text-muted">FINDINGS · &ldquo;{asked}&rdquo;</p>
            <div className="mt-4">
              <Answer text={answer} streaming={streaming} active={active} onCite={setActive} />
            </div>
            {latency !== null && (
              <p className="mt-6 font-mono text-[10px] tracking-widest text-muted">
                ANSWERED IN {(latency / 1000).toFixed(1)}S · SOURCE: CPSC RECALL DATA · NOT A SAFETY CERTIFICATION
              </p>
            )}
          </div>
        </motion.section>
      )}

      {matches.length > 0 && (
        <section className="mt-14">
          <h2 className="font-mono text-[11px] tracking-[0.25em] text-muted">
            EVIDENCE · {matches.length} CONFIRMED RECALL{matches.length > 1 ? "S" : ""}
          </h2>
          <div className={`mt-4 grid gap-4 ${matches.length > 1 ? "md:grid-cols-2" : ""}`}>
            {matches.map((s, i) => (
              <SourceCard key={s.n} s={s} index={i} active={active === s.n} />
            ))}
          </div>
        </section>
      )}

      {related.length > 0 && (
        <section className="mt-12">
          <h2 className="font-mono text-[11px] tracking-[0.25em] text-muted">RELATED BUT DIFFERENT PRODUCTS</h2>
          <div className="mt-4 grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            {related.map((s, i) => (
              <SourceCard key={s.n} s={s} index={i} active={active === s.n} />
            ))}
          </div>
        </section>
      )}
    </main>
  );
}
