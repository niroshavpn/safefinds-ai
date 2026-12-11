"use client";
import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import { getRecentRecalls, type RecentRecall } from "@/lib/api";
import { ProductArt } from "@/components/ProductArt";

export function RecentRecalls({ onPick }: { onPick: (q: string) => void }) {
  const [items, setItems] = useState<RecentRecall[] | null>(null);

  useEffect(() => {
    getRecentRecalls(8).then(setItems).catch(() => setItems([]));
  }, []);

  if (items && items.length === 0) return null;

  const cells: (RecentRecall | null)[] = items ?? Array(8).fill(null);

  return (
    <section className="mt-20">
      <div className="flex items-baseline justify-between border-b border-rule pb-3">
        <h2 className="font-mono text-[11px] tracking-[0.25em] text-muted">LATEST CPSC RECALLS</h2>
        <span className="flex items-center gap-2 font-mono text-[10px] tracking-widest text-muted">
          <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-danger" /> FROM YOUR INDEX
        </span>
      </div>

      <div className="mt-6 grid grid-cols-2 gap-5 md:grid-cols-4">
        {cells.map((r, i) =>
          r ? (
            <motion.button
              key={r.recall_number}
              initial={{ opacity: 0, y: 18 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: i * 0.06 }}
              whileHover={{ y: -4 }}
              onClick={() => onPick(`Tell me about the ${r.products} recall`)}
              className="group rounded-md border border-rule bg-card p-3 text-left transition-shadow hover:border-ink hover:shadow-[5px_5px_0_0_var(--ink)]"
            >
              <ProductArt text={`${r.products} ${r.title}`} tone="danger" size="lg" code={r.recall_number} />
              <p className="mt-3 line-clamp-2 font-display text-[15px] leading-snug">{r.products}</p>
              <p className="mt-1.5 font-mono text-[10px] tracking-widest text-muted">
                {r.date} · {r.units.replace(/^About /i, "").split(" ")[0] || "—"} UNITS
              </p>
            </motion.button>
          ) : (
            <div key={i} className="aspect-[3/4] animate-pulse rounded-md bg-rule/50" />
          ),
        )}
      </div>
    </section>
  );
}
