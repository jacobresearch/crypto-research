"use client";

import { useState } from "react";
import CardFrame, { type CardText } from "./CardFrame";

export type DivergingRow = {
  name: string;
  value: number;
  /** The value as shown beside the bar. */
  label: string;
  /** An estimate or a period still open: drawn as an outline. */
  estimate?: boolean;
  /** Extra figures for the tooltip, already formatted. */
  details?: [string, string][];
};

// One horizontal bar per row, rightwards for gains and leftwards for losses, around a
// shared zero line. Bars beyond `clip` are cut at it and marked, so one outlier does
// not flatten the rest; their labels still give the full value.
export default function DivergingBarsCard({
  rows,
  clip,
  positive = "var(--chart-3)",
  negative = "var(--chart-8)",
  legend = null,
  ...text
}: CardText & { rows: DivergingRow[]; clip?: number; positive?: string; negative?: string; legend?: React.ReactNode }) {
  const [hovered, setHovered] = useState<string | null>(null);
  const bound = (v: number) => (clip ? Math.max(-clip, Math.min(clip, v)) : v);
  const hi = Math.max(0, ...rows.map((r) => bound(r.value)));
  const lo = Math.min(0, ...rows.map((r) => bound(r.value)));
  const span = hi - lo || 1;
  const zero = (-lo / span) * 100;

  return (
    <CardFrame table={rows.map((r) => ({ name: r.name, value: r.value, shown_as: r.label, estimate: r.estimate ? "yes" : "" }))} {...text} legend={legend}>
      <div className="grid grid-cols-[minmax(5rem,9rem)_1fr] gap-x-2 text-xs">
        {rows.map((r) => {
          const v = bound(r.value);
          const width = (Math.abs(v) / span) * 100;
          const left = v >= 0 ? zero : zero - width;
          const color = r.value >= 0 ? positive : negative;
          const cut = clip !== undefined && Math.abs(r.value) > clip;
          const show = () => setHovered(r.name);
          const hide = () => setHovered(null);
          return (
            <div key={r.name} className="contents">
              <div className={`py-[3px] truncate ${hovered === r.name ? "text-ink" : "text-ink-2"}`} title={r.name} onMouseEnter={show} onMouseLeave={hide}>
                {r.name}
              </div>
              <div
                className={`relative my-[3px] mx-11 h-4 rounded-sm ${hovered === r.name ? "bg-surface-2" : ""}`}
                tabIndex={0}
                onMouseEnter={show}
                onMouseLeave={hide}
                onFocus={show}
                onBlur={hide}
                aria-label={`${r.name}: ${r.label}${r.estimate ? " (estimate)" : ""}${(r.details ?? []).map(([k, val]) => `, ${k} ${val}`).join("")}`}
              >
                <span className="absolute inset-y-[-3px] w-px bg-ink-4" style={{ left: `${zero}%` }} />
                <span
                  className="absolute inset-y-0 rounded-sm"
                  style={{
                    left: `${left}%`,
                    width: `${width}%`,
                    backgroundColor: r.estimate ? "transparent" : color,
                    border: r.estimate ? `1.5px dashed ${color}` : undefined,
                  }}
                />
                {cut && (
                  <span className="absolute inset-y-0 w-1.5 bg-surface" style={{ left: `calc(${v >= 0 ? left + width : left}% - ${v >= 0 ? 10 : -4}px)` }} />
                )}
                <span
                  className="absolute top-1/2 -translate-y-1/2 whitespace-nowrap tabular-nums text-ink"
                  style={v >= 0 ? { left: `calc(${left + width}% + 4px)` } : { right: `calc(${100 - left}% + 4px)` }}
                >
                  {r.label}
                </span>
                {hovered === r.name && r.details && (
                  <div className="absolute z-10 top-full mt-1 left-0 rounded border border-line bg-surface px-3 py-2 text-xs shadow-sm pointer-events-none">
                    <p className="font-medium text-ink mb-1">{r.name}</p>
                    <dl className="grid grid-cols-[auto_auto] gap-x-3 gap-y-0.5">
                      {r.details.map(([k, val]) => (
                        <div key={k} className="contents">
                          <dt className="text-ink-3">{k}</dt>
                          <dd className="text-ink text-right tabular-nums">{val}</dd>
                        </div>
                      ))}
                    </dl>
                  </div>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </CardFrame>
  );
}
