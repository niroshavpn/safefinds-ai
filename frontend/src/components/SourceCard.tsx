"use client";
import { motion } from "framer-motion";
import clsx from "clsx";
import { AlertTriangle, Package, Users, Wrench, Store, type LucideIcon } from "lucide-react";
import type { Source } from "@/lib/api";
import { ProductArt } from "@/components/ProductArt";

const cut = (s: string, n: number) => (s && s.length > n ? s.slice(0, n).trimEnd() + "…" : s);

function Fact({ icon: Icon, label, value }: { icon: LucideIcon; label: string; value: string }) {
  if (!value) return null;
  return (
    <div>
      <dt className="flex items-center gap-1.5 font-mono text-[10px] tracking-widest text-muted">
        <Icon size={12} /> {label.toUpperCase()}
      </dt>
      <dd className="mt-0.5 text-sm">{value}</dd>
    </div>
  );
}

export function SourceCard({ s, index, active }: { s: Source; index: number; active: boolean }) {
  const isMatch = s.match === "match";
  return (
    <motion.article
      id={`src-${s.n}`}
      initial={{ opacity: 0, y: 24 }}
      animate={{ opacity: 1, y: 0, scale: active ? 1.015 : 1 }}
      transition={{ delay: index * 0.08, duration: 0.35 }}
      className={clsx(
        "scroll-mt-24 rounded-md border bg-card p-5 transition-shadow",
        active ? "border-ink shadow-xl" : "border-rule shadow-sm",
        isMatch && "border-l-[6px] border-l-danger",
      )}
    >
      <div className="flex items-center justify-between gap-3 font-mono text-[10px] tracking-widest text-muted">
        <span>
          EXHIBIT {String(s.n).padStart(2, "0")} · {isMatch ? `CPSC RECALL ${s.recall_number}` : "RELATED · DIFFERENT PRODUCT"}
        </span>
        <span className="shrink-0">{s.date}</span>
      </div>

      <div className="mt-3 flex gap-4">
        <ProductArt
          text={`${s.products} ${s.title}`}
          tone={isMatch ? "danger" : "muted"}
          size={isMatch ? "md" : "sm"}
          code={isMatch ? s.recall_number : undefined}
        />
        <div className="min-w-0">
          <h3 className={clsx("font-display leading-snug", isMatch ? "text-xl" : "text-lg")}>{s.products}</h3>
          <p className={clsx("mt-2 flex gap-2 text-sm", isMatch ? "text-danger" : "text-muted")}>
            <AlertTriangle size={16} className="mt-0.5 shrink-0" />
            {cut(s.hazards, isMatch ? 200 : 110)}
          </p>
        </div>
      </div>

      {isMatch && (
        <dl className="mt-4 grid grid-cols-2 gap-4 border-t border-rule pt-4">
          <Fact icon={Package} label="Units" value={s.units} />
          <Fact icon={Wrench} label="Remedy" value={s.remedy_type} />
          <Fact icon={Users} label="Incidents" value={cut(s.incidents, 110)} />
          <Fact icon={Store} label="Sold at" value={cut(s.sold_at, 110)} />
        </dl>
      )}
    </motion.article>
  );
}
