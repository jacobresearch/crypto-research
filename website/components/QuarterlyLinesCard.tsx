"use client";

import { useState } from "react";
import { Line, LineChart, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { niceTicks } from "@/lib/format";
import { quarterLabel } from "@/lib/quarters";
import CardFrame, { type CardText } from "./CardFrame";
import SeriesLegend, { useSeriesFocus } from "./SeriesLegend";

export type QuarterSeries = {
  name: string;
  color: string;
  /** Drawn heavier, for a combined or reference line. */
  strong?: boolean;
  /** Drawn dashed, to tell it from a line of similar colour. */
  dashed?: boolean;
  /** Quarter ends (YYYY-MM-DD) and values in the selected unit. */
  data: { quarter: string; value: number }[];
};

export type QuarterView = {
  /** Button label for the measure, such as "Operating margin". */
  metric: string;
  /** Button label for the set of companies, if there is more than one. */
  group?: string;
  unitLabel: string;
  series: QuarterSeries[];
  /** A dashed level across the chart, such as 100% of revenue. */
  reference?: { y: number; label: string };
  /** What the values are: percent (the default), US dollars, power or energy. */
  unit?: Unit;
  /** Label short histories by quarter and preserve gaps between observations. */
  quarterlyDetail?: boolean;
  /** Preserve the selected view and its reporting unit in CSV exports. */
  exportUnit?: string;
  /** Optional scale for tightly clustered measures such as capacity factor. */
  ticks?: number[];
};

type Unit = "percent" | "usdBillions" | "usdMillions" | "GW" | "GWh" | "TWh" | "M lb" | "days" | "M" | "k" | "usd";
const formatValue = (v: number, unit: Unit = "percent") => {
  const rounded = Number(v.toFixed(3));
  switch (unit) {
    case "usd": return `$${v.toFixed(2)}`;
    case "usdMillions": return `$${rounded}M`;
    case "usdBillions": return `${v < 0 ? "-" : ""}$${Math.abs(v).toFixed(1)}B`;
    case "percent": return `${v.toFixed(1)}%`;
    case "M": case "k": return `${rounded}${unit}`;
    default: return `${rounded} ${unit}`;
  }
};
const formatAxis = (v: number, unit: Unit = "percent") =>
  unit === "usdBillions" ? `${v < 0 ? "-" : ""}$${Math.abs(v)}B` :
  unit === "percent" ? `${v}%` : unit === "usd" ? `$${v}` : formatValue(v, unit);

// Use the actual closing month for fiscal periods that end off the calendar cycle.
function periodLabel(time: number, short = false) {
  const date = new Date(time);
  const month = date.getUTCMonth() + 1;
  if (month % 3) return date.toLocaleDateString("en-GB", {
    month: "short", year: short ? "2-digit" : "numeric", day: short ? undefined : "numeric", timeZone: "UTC",
  });
  return short ? "Q" + month / 3 + " ’" + String(date.getUTCFullYear()).slice(-2) : quarterLabel(date.toISOString().slice(0,10));
}

type Row = { time: number; quarter: string } & Record<string, number | string>;

function rowsFor(series: QuarterSeries[]): Row[] {
  const byQuarter = new Map<string, Row>();
  for (const s of series) {
    for (const { quarter, value } of s.data) {
      const row = byQuarter.get(quarter) ?? ({ time: Date.parse(`${quarter}T00:00:00Z`), quarter } as Row);
      row[s.name] = value;
      byQuarter.set(quarter, row);
    }
  }
  return [...byQuarter.values()].sort((a, b) => a.time - b.time);
}

function QuarterTooltip({
  active,
  payload,
  series,
  unit,
}: {
  active?: boolean;
  payload?: { payload: Row }[];
  series: QuarterSeries[];
  unit?: Unit;
}) {
  const row = payload?.[0]?.payload;
  if (!active || !row) return null;
  const present = series
    .filter((s) => typeof row[s.name] === "number")
    .sort((a, b) => (row[b.name] as number) - (row[a.name] as number));
  return (
    <div className="rounded border border-line bg-surface px-3 py-2 text-xs min-w-44">
      <p className="font-medium text-ink mb-1.5">{periodLabel(row.time)}</p>
      <dl className="grid grid-cols-[auto_auto] gap-x-3 gap-y-0.5">
        {present.map((s) => (
          <div key={s.name} className="contents">
            <dt className="flex items-center gap-1.5 text-ink-3">
              <span className="w-2 h-2 rounded-full" style={{ backgroundColor: s.color }} />
              {s.name}
            </dt>
            <dd className="text-ink text-right tabular-nums">{formatValue(row[s.name] as number, unit)}</dd>
          </div>
        ))}
      </dl>
    </div>
  );
}

function Buttons({
  options,
  selected,
  onSelect,
}: {
  options: string[];
  selected: string;
  onSelect: (option: string) => void;
}) {
  return (
    <div className="flex flex-wrap gap-x-4 gap-y-2 text-xs">
      {options.map((o) => (
        <button
          key={o}
          type="button"
          aria-pressed={o === selected}
          onClick={() => onSelect(o)}
          className={`cursor-pointer border-b ${
            o === selected
              ? "text-ink font-medium border-accent"
              : "text-ink-3 border-transparent hover:text-ink-2 transition-colors"
          }`}
        >
          {o}
        </button>
      ))}
    </div>
  );
}

// Percentages by quarter, one line per company. Buttons switch the measure and,
// where there is more than one, the set of companies.
export default function QuarterlyLinesCard({
  views,
  ...text
}: Omit<CardText, "unitLabel"> & { views: QuarterView[] }) {
  const focus = useSeriesFocus();
  const metrics = [...new Set(views.map((v) => v.metric))];
  const groups = [...new Set(views.flatMap((v) => (v.group ? [v.group] : [])))];
  const [metric, setMetric] = useState(metrics[0]);
  const [group, setGroup] = useState(groups[0]);
  const view =
    views.find((v) => v.metric === metric && (v.group ?? undefined) === group) ??
    views.find((v) => v.metric === metric) ??
    views[0];

  const rows = rowsFor(view.series);
  const values = rows.flatMap((r) => view.series.flatMap((s) => (typeof r[s.name] === "number" ? [r[s.name] as number] : [])));
  const low = Math.min(0, ...values);
  const ticks = niceTicks(Math.max(...values, view.reference?.y ?? 0));
  // Below zero in the same steps as above it.
  const step = ticks[1] - ticks[0];
  const negativeTicks =
    low < 0 ? Array.from({ length: Math.ceil(-low / step) }, (_, i) => -(i + 1) * step).reverse() : [];
  const allTicks = view.ticks ?? [...negativeTicks, ...ticks];
  const firstYear = new Date(rows[0].time).getUTCFullYear();
  const lastYear = new Date(rows[rows.length - 1].time).getUTCFullYear();
  const yearTicks = Array.from({ length: lastYear - firstYear + 1 }, (_, i) => Date.UTC(firstYear + i, 0, 1)).filter(
    (t) => t >= rows[0].time,
  );

  const byQuarter = view.quarterlyDetail;
  const tickStep = Math.max(1, Math.ceil((rows.length - 1) / 3));
  const quarterTicks = rows.filter((_, i) => i % tickStep === 0 || i === rows.length - 1).map(r => r.time);
  return (
    <CardFrame
      table={view.exportUnit ? rows.map(row => ({
        quarter: row.quarter, measure: view.metric, group: view.group, unit: view.exportUnit,
        ...Object.fromEntries(view.series.map(s => [s.name, row[s.name]])),
      })) : rows}
      {...text}
      unitLabel={view.unitLabel}
      legend={
        <SeriesLegend focus={focus} items={view.series.map((s) => ({ name: s.name, color: s.color }))} />
      }
    >
      <div className="flex flex-wrap gap-x-8 gap-y-2 mb-3">
        {metrics.length > 1 && <Buttons options={metrics} selected={metric} onSelect={setMetric} />}
        {groups.length > 1 && <Buttons options={groups} selected={group} onSelect={setGroup} />}
      </div>
      <div className="h-80 sm:h-96">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={rows} margin={{ top: 8, right: 12, bottom: 0, left: 0 }}>
            <XAxis
              dataKey="time"
              type="number"
              domain={[rows[0].time, rows[rows.length - 1].time]}
              ticks={byQuarter ? quarterTicks : yearTicks}
              tickFormatter={(t: number) => {
                const date = new Date(t);
                return byQuarter ? periodLabel(t, true) : String(date.getUTCFullYear());
              }}
              tick={{ fontSize: 10, fill: "var(--ink-3)" }}
              axisLine={{ stroke: "var(--line)" }}
              tickLine={false}
            />
            <YAxis
              type="number"
              domain={[allTicks[0], allTicks[allTicks.length - 1]]}
              ticks={allTicks}
              width={!view.unit || view.unit === "percent" ? 40 : view.unit === "usdBillions" ? 52 : 64}
              tickFormatter={(v: number) => formatAxis(v, view.unit)}
              tick={{ fontSize: 11, fill: "var(--ink-3)" }}
              axisLine={false}
              tickLine={false}
            />
            <Tooltip cursor={{ stroke: "var(--line)" }} content={<QuarterTooltip series={view.series} unit={view.unit} />} />
            {low < 0 && <ReferenceLine y={0} stroke="var(--line)" />}
            {view.reference && (
              <ReferenceLine
                y={view.reference.y}
                stroke="var(--ink-3)"
                strokeDasharray="3 3"
                label={{ value: view.reference.label, position: "insideTopLeft", fontSize: 11, fill: "var(--ink-2)" }}
              />
            )}
            {view.series.map((s) => {
              const faded = focus.name !== null && focus.name !== s.name && view.series.some(item => item.name === focus.name);
              return (
                <Line
                  key={s.name}
                  dataKey={s.name}
                  name={s.name}
                  type="linear"
                  stroke={s.color}
                  strokeWidth={s.strong ? 3 : 2}
                  strokeDasharray={s.dashed ? "5 3" : undefined}
                  strokeOpacity={faded ? 0.15 : 1}
                  dot={byQuarter && rows.length <= 8 && !faded ? { r: 2.5, fill: s.color } : false}
                  activeDot={faded ? false : { r: 4, stroke: "var(--surface)", strokeWidth: 2 }}
                  connectNulls={!byQuarter}
                  isAnimationActive={false}
                />
              );
            })}
          </LineChart>
        </ResponsiveContainer>
      </div>
    </CardFrame>
  );
}
