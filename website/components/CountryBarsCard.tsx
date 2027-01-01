"use client";

import { useState } from "react";
import CardFrame, { type CardText } from "./CardFrame";

export type CountryRow = {
  code: string;
  name: string;
  /** The year the bars show. */
  value: number;
  /** An earlier year, shown as a tick on the bar. */
  earlier?: number;
  /** The average row, drawn apart from the countries. */
  average?: boolean;
  /** Eurostat flags the latest value, such as a break in the series. */
  flagged?: boolean;
  /** Every year, for the tooltip. */
  history: [string, number][];
};

// One bar per country for the latest year, longest first, with a tick at an
// earlier year. Built in HTML so names and values stay crisp at any width.
export default function CountryBarsCard({
  rows,
  latestYear,
  earlierYear,
  ...text
}: Omit<CardText, "unitLabel"> & { rows: CountryRow[]; latestYear: string; earlierYear: string }) {
  const [hovered, setHovered] = useState<string | null>(null);
  const top = Math.ceil(Math.max(...rows.map((r) => Math.max(r.value, r.earlier ?? 0))) / 10) * 10;
  const at = (v: number) => `${(v / top) * 100}%`;

  return (
    <CardFrame
      table={rows.map((r) => ({ country: r.name, [latestYear]: r.value, [earlierYear]: r.earlier }))}
      {...text}
      unitLabel={`Share of enterprises using AI in ${latestYear}, with a tick at ${earlierYear}`}
      legend={
        <ul className="flex flex-wrap gap-x-4 gap-y-1 mt-3 text-xs text-ink-2">
          <li className="flex items-center gap-1.5">
            <span className="w-3 h-2 rounded-sm bg-[var(--chart-1)]" /> {latestYear}
          </li>
          <li className="flex items-center gap-1.5">
            <span className="w-0.5 h-3 bg-ink" /> {earlierYear}
          </li>
          <li className="flex items-center gap-1.5">
            <span className="w-3 h-2 rounded-sm bg-ink-3" /> EU average
          </li>
        </ul>
      }
    >
      <div className="grid grid-cols-[minmax(5.5rem,8rem)_1fr_2.75rem] gap-x-2 text-xs">
        {rows.map((r) => {
          const isHovered = hovered === r.code;
          const show = () => setHovered(r.code);
          const hide = () => setHovered(null);
          return (
            <div key={r.code} className="contents">
              <div
                className={`py-[3px] truncate ${r.average ? "font-medium text-ink" : isHovered ? "text-ink" : "text-ink-2"}`}
                onMouseEnter={show}
                onMouseLeave={hide}
              >
                {r.name}
                {r.flagged && <span className="text-ink-3"> †</span>}
              </div>
              <div
                className={`relative my-[3px] rounded-sm ${isHovered ? "bg-surface-2" : ""}`}
                tabIndex={0}
                onMouseEnter={show}
                onMouseLeave={hide}
                onFocus={show}
                onBlur={hide}
                aria-label={`${r.name}: ${r.history.map(([y, v]) => `${y} ${v.toFixed(1)}%`).join(", ")}`}
              >
                <span
                  className="absolute inset-y-0 left-0 rounded-r-sm"
                  style={{ width: at(r.value), backgroundColor: r.average ? "var(--ink-3)" : "var(--chart-1)" }}
                />
                {r.earlier !== undefined && (
                  <span
                    className="absolute -inset-y-px w-0.5 -translate-x-1/2 bg-ink ring-1 ring-surface"
                    style={{ left: at(r.earlier) }}
                  />
                )}
                {isHovered && (
                  <div className="absolute z-10 top-full mt-1 left-0 rounded border border-line bg-surface px-3 py-2 text-xs shadow-sm pointer-events-none">
                    <p className="font-medium text-ink mb-1">{r.name}</p>
                    <dl className="grid grid-cols-[auto_auto] gap-x-3 gap-y-0.5">
                      {r.history.map(([y, v]) => (
                        <div key={y} className="contents">
                          <dt className="text-ink-3">{y}</dt>
                          <dd className="text-ink text-right tabular-nums">{v.toFixed(1)}%</dd>
                        </div>
                      ))}
                    </dl>
                  </div>
                )}
              </div>
              <div className="py-[3px] text-right tabular-nums text-ink">{Math.round(r.value)}%</div>
            </div>
          );
        })}
      </div>
    </CardFrame>
  );
}
