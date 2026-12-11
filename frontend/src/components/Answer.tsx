"use client";
import ReactMarkdown from "react-markdown";
import clsx from "clsx";

type Props = {
  text: string;
  streaming: boolean;
  active: number | null;
  onCite: (n: number | null) => void;
};

export function Answer({ text, streaming, active, onCite }: Props) {
  // turn "[1]" into a markdown link "#src-1" so we can render it as a chip
  const md = text.replace(/\[(\d+)\](?!\()/g, "[$1](#src-$1)");

  return (
    <div className="font-display text-xl leading-relaxed">
      <ReactMarkdown
        components={{
          a: ({ href, children }) => {
            if (href?.startsWith("#src-")) {
              const n = Number(href.slice(5));
              return (
                <button
                  type="button"
                  onMouseEnter={() => onCite(n)}
                  onMouseLeave={() => onCite(null)}
                  onClick={() =>
                    document.getElementById(`src-${n}`)?.scrollIntoView({ behavior: "smooth", block: "center" })
                  }
                  className={clsx(
                    "mx-0.5 -translate-y-1 rounded-sm px-1.5 py-0.5 align-middle font-mono text-[11px] transition-colors",
                    active === n ? "bg-ink text-paper" : "bg-rule text-ink hover:bg-ink hover:text-paper",
                  )}
                  aria-label={`Show source ${n}`}
                >
                  {n}
                </button>
              );
            }
            return (
              <a href={href} target="_blank" rel="noreferrer" className="underline underline-offset-4">
                {children}
              </a>
            );
          },
          p: ({ children }) => <p className="mb-3">{children}</p>,
          ul: ({ children }) => <ul className="my-3 list-disc space-y-2 pl-6 font-body text-base">{children}</ul>,
          strong: ({ children }) => <strong className="font-semibold">{children}</strong>,
        }}
      >
        {md}
      </ReactMarkdown>
      {streaming && <span className="cursor ml-1 inline-block h-5 w-[2px] translate-y-1 bg-ink" />}
    </div>
  );
}
