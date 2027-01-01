"use client";

import { useState } from "react";
import { BAND_LABELS, BANDS, tested, type Band, type EffortModel } from "@/lib/aiReasoning";
import { formatMonth } from "@/lib/format";
import CardFrame, { type CardText } from "./CardFrame";
import SeriesLegend, { useSeriesFocus } from "./SeriesLegend";

/** Validated blue steps, least reasoning lightest. */
const BAND_COLORS: Record<Band, string> = {
  off: "var(--ord-1)",
  low: "var(--ord-2)",
  medium: "var(--ord-3)",
  highest: "var(--ord-4)",
};
const GRID = [0, 0.25, 0.5, 0.75, 1];
const pct = (score: number) => `${Math.round(score * 100)}%`;

// One row per model: a dot for each effort band at its score, joined from the
// lowest score to the highest. Rows are named, so colour only marks the band.
// Built in HTML rather than SVG so names stay crisp at any width.
export default function EffortStripCard({
  models,
  benchmarks,
  ...text
}: Omit<CardText, "unitLabel"> & {
  models: EffortModel[];
  /** Benchmark key to button label and axis caption, in button order. */
  benchmarks: { key: string; label: string; unitLabel: string }[];
}) {
  const focus = useSeriesFocus();
  const [selected, setSelected] = useState(0);
  const [hovered, setHovered] = useState<string | null>(null);
  const benchmark = benchmarks[selected];
  const rows = models.filter((m) => m.scores[benchmark.key]);
  const bandName = (b: Band) => BAND_LABELS[b];

  return (
    <CardFrame
      table={rows.flatMap((m) => BANDS.flatMap((b) => { const s = m.scores[benchmark.key]?.[b]; return s ? [{ model: m.name, developer: m.org, released: m.date, band: bandName(b), setting: s[0], score: s[1] }] : []; }))}
      {...text}
      unitLabel={benchmark.unitLabel}
      legend={
        <SeriesLegend
          focus={focus}
          items={BANDS.map((b) => ({ name: bandName(b), color: BAND_COLORS[b] }))}
        />
      }
    >
      <div className="flex flex-wrap gap-x-4 gap-y-2 mb-3 text-xs">
        {benchmarks.map((b, i) => (
          <button
            key={b.key}
            type="button"
            aria-pressed={i === selected}
            onClick={() => setSelected(i)}
            className={`cursor-pointer border-b ${
              i === selected
                ? "text-ink font-medium border-accent"
                : "text-ink-3 border-transparent hover:text-ink-2 transition-colors"
            }`}
          >
            {b.label}
          </button>
        ))}
      </div>

      <div className="grid grid-cols-[minmax(7rem,11rem)_1fr] gap-x-3 text-xs">
        <div />
        <div className="relative h-5 mx-1.5">
          {GRID.map((g) => (
            <span
              key={g}
              className="absolute -translate-x-1/2 text-[10px] text-ink-3 tabular-nums"
              style={{ left: `${g * 100}%` }}
            >
              {pct(g)}
            </span>
          ))}
        </div>

        {rows.map((m) => {
          const points = tested(m.scores[benchmark.key]);
          const scores = points.map((p) => p.score);
          const [low, high] = [Math.min(...scores), Math.max(...scores)];
          const isHovered = hovered === m.name;
          return (
            <div key={m.name} className="contents">
              <div
                className={`py-1.5 pr-1 truncate ${isHovered ? "text-ink" : "text-ink-2"}`}
                title={m.name}
                onMouseEnter={() => setHovered(m.name)}
                onMouseLeave={() => setHovered(null)}
              >
                {m.name}
              </div>
              <div
                className={`relative mx-1.5 rounded ${isHovered ? "bg-surface-2" : ""}`}
                tabIndex={0}
                onMouseEnter={() => setHovered(m.name)}
                onMouseLeave={() => setHovered(null)}
                onFocus={() => setHovered(m.name)}
                onBlur={() => setHovered(null)}
                aria-label={`${m.name}: ${points.map((p) => `${p.setting} ${pct(p.score)}`).join(", ")}`}
              >
                {GRID.map((g) => (
                  <span
                    key={g}
                    className="absolute inset-y-0 w-px bg-line"
                    style={{ left: `${g * 100}%` }}
                  />
                ))}
                <span
                  className="absolute top-1/2 h-0.5 -translate-y-1/2 bg-ink-4 rounded-full"
                  style={{ left: `${low * 100}%`, width: `${(high - low) * 100}%` }}
                />
                {points.map((p) => {
                  const faded = focus.name !== null && focus.name !== bandName(p.band);
                  return (
                    <span
                      key={p.band}
                      className="absolute top-1/2 w-2.5 h-2.5 -translate-x-1/2 -translate-y-1/2 rounded-full ring-2 ring-surface"
                      style={{
                        left: `${p.score * 100}%`,
                        backgroundColor: BAND_COLORS[p.band],
                        opacity: faded ? 0.15 : 1,
                      }}
                    />
                  );
                })}
                {isHovered && (
                  <div
                    className="absolute z-10 top-full mt-1 rounded border border-line bg-surface px-3 py-2 text-xs shadow-sm pointer-events-none"
                    style={{ left: `min(${low * 100}%, calc(100% - 12rem))` }}
                  >
                    <p className="font-medium text-ink">{m.name}</p>
                    <p className="text-ink-3 mb-1.5">
                      {m.org}, {formatMonth(m.date)}
                    </p>
                    <dl className="grid grid-cols-[auto_auto] gap-x-3 gap-y-0.5">
                      {points.map((p) => (
                        <div key={p.band} className="contents">
                          <dt className="flex items-center gap-1.5 text-ink-3">
                            <span
                              className="w-2 h-2 rounded-full"
                              style={{ backgroundColor: BAND_COLORS[p.band] }}
                            />
                            {p.setting}
                          </dt>
                          <dd className="text-ink text-right tabular-nums">{pct(p.score)}</dd>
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
