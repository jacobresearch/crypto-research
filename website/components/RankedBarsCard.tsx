"use client";

import { useState } from "react";
import CardFrame, { type CardText } from "./CardFrame";

export type RankedRow = {
  name: string;
  value: number;
  /** The value as shown at the end of the bar. */
  label: string;
  /** A remainder row, such as "All others", drawn in grey. */
  muted?: boolean;
  /** Extra figures for the tooltip, already formatted. */
  details?: [string, string][];
  /** The bar's colour, when rows belong to groups. */
  color?: string;
};

// One bar per item, in the order given, scaled to the largest. Built in HTML so
// names and values stay crisp at any width.
export default function RankedBarsCard({
  rows,
  legend = null,
  ...text
}: CardText & { rows: RankedRow[]; legend?: React.ReactNode }) {
  const [hovered, setHovered] = useState<string | null>(null);
  const top = Math.max(...rows.map((r) => r.value));
  const at = (v: number) => `${(v / top) * 100}%`;

  return (
    <CardFrame
      table={rows.map((r) => ({ name: r.name, value: r.value, shown_as: r.label }))} {...text} legend={legend}>
      <div className="grid grid-cols-[minmax(6rem,10rem)_1fr_4.5rem] gap-x-2 text-xs">
        {rows.map((r) => {
          const isHovered = hovered === r.name;
          const show = () => setHovered(r.name);
          const hide = () => setHovered(null);
          return (
            <div key={r.name} className="contents">
              <div
                className={`py-[3px] truncate ${r.muted ? "text-ink-3" : isHovered ? "text-ink" : "text-ink-2"}`}
                title={r.name}
                onMouseEnter={show}
                onMouseLeave={hide}
              >
                {r.name}
              </div>
              <div
                className={`relative my-[3px] rounded-sm ${isHovered ? "bg-surface-2" : ""}`}
                tabIndex={0}
                onMouseEnter={show}
                onMouseLeave={hide}
                onFocus={show}
                onBlur={hide}
                aria-label={`${r.name}: ${r.label}${(r.details ?? []).map(([k, v]) => `, ${k} ${v}`).join("")}`}
              >
                <span
                  className="absolute inset-y-0 left-0 rounded-r-sm"
                  style={{ width: at(r.value), backgroundColor: r.muted ? "var(--ink-3)" : (r.color ?? "var(--chart-1)") }}
                />
                {isHovered && r.details && (
                  <div className="absolute z-10 top-full mt-1 left-0 rounded border border-line bg-surface px-3 py-2 text-xs shadow-sm pointer-events-none">
                    <p className="font-medium text-ink mb-1">{r.name}</p>
                    <dl className="grid grid-cols-[auto_auto] gap-x-3 gap-y-0.5">
                      {r.details.map(([k, v]) => (
                        <div key={k} className="contents">
                          <dt className="text-ink-3">{k}</dt>
                          <dd className="text-ink text-right tabular-nums">{v}</dd>
                        </div>
                      ))}
                    </dl>
                  </div>
                )}
              </div>
              <div className="py-[3px] text-right tabular-nums text-ink">{r.label}</div>
            </div>
          );
        })}
      </div>
    </CardFrame>
  );
}
