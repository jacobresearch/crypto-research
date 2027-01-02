"use client";
import Link from "next/link";
import { useMemo, useState } from "react";

export type Row = { slug: string; name: string; ticker?: string; sectors: string[]; sectorSlugs: string[]; hasAnalysis: boolean; hasDeck: boolean };

const norm = (s: string) => s.toLowerCase().normalize("NFKD").replace(/[^a-z0-9 ]/g, "");

export default function Directory({ rows, sectors }: { rows: Row[]; sectors: { slug: string; name: string }[] }) {
  const [q, setQ] = useState("");
  const [sector, setSector] = useState("");
  const [onlyAnalysis, setOnlyAnalysis] = useState(false);
  const shown = useMemo(() => {
    const words = norm(q).split(/\s+/).filter(Boolean);
    return rows.filter((r) => {
      if (sector && !r.sectorSlugs.includes(sector)) return false;
      if (onlyAnalysis && !r.hasAnalysis) return false;
      const text = norm(`${r.name} ${r.ticker ?? ""} ${r.sectors.join(" ")}`);
      return words.every((w) => text.includes(w));
    });
  }, [rows, q, sector, onlyAnalysis]);
  return (
    <div>
      <div className="flex flex-wrap gap-3 mb-4">
        <input
          value={q}
          onChange={(e) => setQ(e.target.value)}
          placeholder="Search a company or ticker"
          className="flex-1 min-w-[12rem] rounded-lg border border-line bg-surface px-3 py-2 text-sm"
          aria-label="Search companies"
        />
        <select value={sector} onChange={(e) => setSector(e.target.value)} className="rounded-lg border border-line bg-surface px-3 py-2 text-sm" aria-label="Industry">
          <option value="">All industries</option>
          {sectors.map((s) => (
            <option key={s.slug} value={s.slug}>
              {s.name}
            </option>
          ))}
        </select>
        <label className="flex items-center gap-2 text-sm text-ink-2">
          <input type="checkbox" checked={onlyAnalysis} onChange={(e) => setOnlyAnalysis(e.target.checked)} /> With business analysis
        </label>
      </div>
      <p className="text-xs text-ink-3 mb-2">{shown.length} of {rows.length} companies</p>
      <ul className="divide-y divide-line border-y border-line">
        {shown.map((r) => (
          <li key={r.slug} className="py-2.5 flex items-baseline justify-between gap-4">
            <Link href={`/company/${r.slug}`} className="text-sm text-ink hover:text-accent">
              {r.name} {r.ticker && <span className="text-ink-3">{r.ticker}</span>}
            </Link>
            <span className="text-xs text-ink-3 text-right">
              {[r.hasAnalysis && "Analysis", r.hasDeck && "Deck figures", r.sectors.join(", ")].filter(Boolean).join(" · ")}
            </span>
          </li>
        ))}
      </ul>
    </div>
  );
}
