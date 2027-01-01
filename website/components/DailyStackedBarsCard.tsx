"use client";

import { Bar, BarChart, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { formatTokens, niceTicks } from "@/lib/format";
import CardFrame, { type CardText } from "./CardFrame";
import SeriesLegend, { useSeriesFocus } from "./SeriesLegend";

/** One bar: a day (YYYY-MM-DD) and each series' value that day. */
export type DayRow = { day: string; total: number } & Record<string, number | string>;

type Unit = "tokens" | "usdBillions";
const fmt = (v: number, unit: Unit) => (unit === "usdBillions" ? `$${v.toFixed(v >= 10 ? 0 : 1)}B` : formatTokens(v));
const axisUsd = (v: number) => `$${v}B`;
const axisTokens = (v: number) => (v >= 1e12 ? `${Number((v / 1e12).toPrecision(2))}T` : v ? `${Math.round(v / 1e9)}B` : "0");
const shortDay = (iso: string) =>
  new Date(`${iso}T00:00:00Z`).toLocaleDateString("en-GB", { day: "numeric", month: "short", timeZone: "UTC" });

function DayTooltip({
  active,
  payload,
  series,
  tooltipKeys,
  unit = "tokens",
}: {
  unit?: Unit;
  active?: boolean;
  payload?: { payload: DayRow }[];
  series: { name: string; color: string }[];
  tooltipKeys?: string[];
}) {
  const row = payload?.[0]?.payload;
  if (!active || !row) return null;
  const lines = (tooltipKeys ?? series.map((s) => s.name))
    .map((k) => [k, Number(row[k] ?? 0)] as [string, number])
    .filter(([, v]) => v > 0)
    .sort((a, b) => b[1] - a[1]);
  const color = Object.fromEntries(series.map((s) => [s.name, s.color]));
  return (
    <div className="rounded border border-line bg-surface px-3 py-2 text-xs min-w-52 max-w-72">
      <p className="font-medium text-ink">
        {new Date(`${row.day}T00:00:00Z`).toLocaleDateString("en-GB", { weekday: "short", day: "numeric", month: "short", year: "numeric", timeZone: "UTC" })}
      </p>
      <p className="text-ink-2 tabular-nums">{unit === "usdBillions" ? `${fmt(row.total, unit)} in all` : `${formatTokens(row.total)} tokens in all`}</p>
      <dl className="grid grid-cols-[auto_auto] gap-x-3 gap-y-0.5 mt-1.5">
        {lines.map(([name, v]) => (
          <div key={name} className="contents">
            <dt className="flex items-center gap-1.5 text-ink-3">
              <span className="w-2 h-2 rounded-full" style={{ backgroundColor: color[name] ?? "var(--ink-4)" }} />
              {name}
            </dt>
            <dd className="text-ink text-right tabular-nums">{fmt(v, unit)}</dd>
          </div>
        ))}
      </dl>
    </div>
  );
}

// Daily values stacked by series, bottom of the stack first. `tooltipKeys` can list
// more in the tooltip than the stacks show, such as the providers grouped as "Other".
export default function DailyStackedBarsCard({
  rows,
  series,
  legendValues,
  tooltipKeys,
  unit = "tokens",
  ...text
}: CardText & {
  rows: DayRow[];
  /** Bottom of the stack first. */
  series: { name: string; color: string }[];
  /** Series name to the value shown beside it in the legend. */
  legendValues?: Record<string, string>;
  /** Keys of each row to list in the tooltip, largest first; the stacked series if left out. */
  tooltipKeys?: string[];
  /** What the values are: token counts (the default) or US$ billions. */
  unit?: Unit;
}) {
  const focus = useSeriesFocus();
  const ticks = niceTicks(Math.max(...rows.map((r) => r.total)));
  // A label every fourteenth day, counted back from the latest.
  const labelled = new Set(rows.filter((_, i) => (rows.length - 1 - i) % 14 === 0).map((r) => r.day));

  return (
    <CardFrame
      table={rows}
      {...text}
      legend={<SeriesLegend focus={focus} items={series.map((s) => ({ ...s, value: legendValues?.[s.name] }))} />}
    >
      <div className="h-80 sm:h-96">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={rows} margin={{ top: 8, right: 12, bottom: 0, left: 0 }} barCategoryGap="12%">
            <XAxis
              dataKey="day"
              interval={0}
              tickFormatter={(d: string) => (labelled.has(d) ? shortDay(d) : "")}
              tick={{ fontSize: 10, fill: "var(--ink-3)" }}
              axisLine={{ stroke: "var(--line)" }}
              tickLine={false}
            />
            <YAxis
              type="number"
              domain={[0, ticks[ticks.length - 1]]}
              ticks={ticks}
              width={42}
              tickFormatter={unit === "usdBillions" ? axisUsd : axisTokens}
              tick={{ fontSize: 11, fill: "var(--ink-3)" }}
              axisLine={false}
              tickLine={false}
            />
            <Tooltip
              cursor={{ fill: "var(--line)", fillOpacity: 0.4 }}
              content={<DayTooltip series={series} tooltipKeys={tooltipKeys} unit={unit} />}
            />
            {series.map((s) => {
              const faded = focus.name !== null && focus.name !== s.name;
              return (
                <Bar key={s.name} dataKey={s.name} name={s.name} stackId="day" fill={s.color} isAnimationActive={false}>
                  {rows.map((r) => (
                    <Cell key={r.day} fillOpacity={faded ? 0.15 : 0.9} />
                  ))}
                </Bar>
              );
            })}
          </BarChart>
        </ResponsiveContainer>
      </div>
    </CardFrame>
  );
}
