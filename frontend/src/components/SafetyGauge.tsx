"use client";
import { motion, useSpring, useTransform } from "framer-motion";
import { useEffect } from "react";
import type { Safety } from "@/lib/api";

const STYLE = {
  recalled: { color: "var(--danger)", stamp: "RECALLED", caption: "CONFIRMED RECALL" },
  no_match: { color: "var(--caution)", stamp: "NO MATCH", caption: "ONLY RELATED PRODUCTS" },
  unknown: { color: "var(--muted)", stamp: "NO DATA", caption: "NOTHING IN RECALL DATA" },
} as const;

// tick marks every 10 points around the dial
const TICKS = Array.from({ length: 11 }, (_, i) => {
  const a = Math.PI - (i / 10) * Math.PI;
  const r1 = i % 5 === 0 ? 66 : 70;
  return {
    x1: 100 + r1 * Math.cos(a), y1: 100 - r1 * Math.sin(a),
    x2: 100 + 76 * Math.cos(a), y2: 100 - 76 * Math.sin(a),
  };
});

export function SafetyGauge({ safety }: { safety: Safety }) {
  const s = STYLE[safety.level];
  const spring = useSpring(0, { stiffness: 55, damping: 14 });
  const ARC = Math.PI * 86; // length of the semicircle
  const dash = useTransform(spring, (v) => `${Math.max(0.001, (v / 100) * ARC)} ${ARC + 10}`);
  const label = useTransform(spring, (v) => Math.round(v).toString());

  useEffect(() => {
    spring.set(safety.score ?? 0);
  }, [safety.score, spring]);

  return (
    <div className="relative mx-auto flex w-64 flex-col items-center md:mx-0">
      <svg viewBox="0 0 200 125" className="w-full overflow-visible">
        <path d="M14 100 A86 86 0 0 1 186 100" fill="none" stroke="var(--rule)" strokeWidth="12" strokeLinecap="round" />
        {safety.score !== null && (
          <motion.path
            d="M14 100 A86 86 0 0 1 186 100"
            fill="none"
            stroke={s.color}
            strokeWidth="12"
            strokeLinecap="round"
            style={{ strokeDasharray: dash }}
          />
        )}
        {TICKS.map((t, i) => (
          <line key={i} {...t} stroke="var(--muted)" strokeWidth={i % 5 === 0 ? 1.5 : 0.8} />
        ))}
        {safety.score !== null ? (
          <motion.text x="100" y="96" textAnchor="middle" className="fill-ink font-display" fontSize="44">
            {label}
          </motion.text>
        ) : (
          <text x="100" y="96" textAnchor="middle" className="fill-muted font-display" fontSize="44">—</text>
        )}
        <text x="100" y="118" textAnchor="middle" className="fill-muted font-mono" fontSize="7" letterSpacing="2">
          SAFETY SCORE / 100
        </text>
      </svg>

      <p className="mt-3 font-mono text-[10px] tracking-[0.25em] text-muted">
        {s.caption}
        {safety.recall_count > 1 ? ` · ${safety.recall_count}` : ""}
      </p>

      <motion.div
        key={safety.level}
        initial={{ scale: 2.6, opacity: 0, rotate: -24 }}
        animate={{ scale: 1, opacity: 1, rotate: -9 }}
        transition={{ delay: 0.55, type: "spring", stiffness: 320, damping: 13 }}
        className="absolute -right-4 -top-2 border-[3px] bg-card/60 px-2.5 py-0.5 font-mono text-sm font-bold tracking-[0.2em]"
        style={{ color: s.color, borderColor: s.color }}
      >
        {s.stamp}
      </motion.div>
    </div>
  );
}
