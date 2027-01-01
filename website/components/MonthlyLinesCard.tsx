"use client";

import { Line, LineChart, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { formatCount, formatMonth, niceTicks } from "@/lib/format";
import CardFrame, { type CardText } from "./CardFrame";
import SeriesLegend, { useSeriesFocus } from "./SeriesLegend";

export type MonthSeries = {
  name: string;
  color: string;
  strong?: boolean;
  /** Month (YYYY-MM) to value. */
  data: Record<string, number>;
};

type Unit = "percent" | "count" | "usdBillions";
type Period = "month" | "quarter" | "year";
type Row = { time: number; month: string } & Record<string, number | string>;

const toTime = (month: string) => Date.parse(`${month}-01T00:00:00Z`);
/** "Q3 2026" for a quarter keyed by its first month, "2026" for a year, else "Jul 2026". */
const periodLabel = (month: string, period: Period) =>
  period === "quarter"
    ? `Q${Math.floor((Number(month.slice(5)) - 1) / 3) + 1} ${month.slice(0, 4)}`
    : period === "year"
      ? month.slice(0, 4)
      : formatMonth(`${month}-01`);
const format = (v: number, unit: Unit) =>
  unit === "percent" ? `${v.toFixed(1)}%` : unit === "usdBillions" ? `$${v.toFixed(1)}B` : formatCount(v);
const axis = (v: number, unit: Unit) =>
  unit === "percent"
    ? `${v}%`
    : unit === "usdBillions"
      ? `$${v}B`
      : v >= 1000
        ? `${Number((v / 1000).toPrecision(3))}k`
        : String(v);

function MonthTooltip({
  active,
  payload,
  series,
  unit,
  notes,
  period,
}: {
  active?: boolean;
  payload?: { payload: Row }[];
  series: MonthSeries[];
  unit: Unit;
  notes: Record<string, string[]>;
  period: Period;
}) {
  const row = payload?.[0]?.payload;
  if (!active || !row) return null;
  return (
    <div className="rounded border border-line bg-surface px-3 py-2 text-xs min-w-44 max-w-72">
      <p className="font-medium text-ink">{periodLabel(row.month, period)}</p>
      {(notes[row.month] ?? []).map((n) => (
        <p key={n} className="text-ink-3">
          {n}
        </p>
      ))}
      <dl className="grid grid-cols-[auto_auto] gap-x-3 gap-y-0.5 mt-1.5">
        {series
          .filter((s) => typeof row[s.name] === "number")
          .map((s) => (
            <div key={s.name} className="contents">
              <dt className="flex items-center gap-1.5 text-ink-3">
                <span className="w-2 h-2 rounded-full" style={{ backgroundColor: s.color }} />
                {s.name}
              </dt>
              <dd className="text-ink text-right tabular-nums">{format(row[s.name] as number, unit)}</dd>
            </div>
          ))}
      </dl>
    </div>
  );
}

// Monthly or quarterly values, one line per series. Months with a note, such as a change in
// how the data is sampled, get a faint vertical line and say so in the tooltip.
export default function MonthlyLinesCard({
  series,
  unit,
  monthNotes = {},
  period = "month",
  ...text
}: CardText & {
  series: MonthSeries[];
  unit: Unit;
  /** "quarter" when each key is the first month of a quarter, "year" when each is a year's January. */
  period?: Period;
  /** Month (YYYY-MM) to notes shown in the tooltip and marked on the chart. */
  monthNotes?: Record<string, string[]>;
}) {
  const focus = useSeriesFocus();
  const months = [...new Set(series.flatMap((s) => Object.keys(s.data)))].sort();
  const rows: Row[] = months.map((month) => {
    const row = { time: toTime(month), month } as Row;
    for (const s of series) if (s.data[month] !== undefined) row[s.name] = s.data[month];
    return row;
  });
  const ticks = niceTicks(Math.max(...series.flatMap((s) => Object.values(s.data))));
  const [first, last] = [rows[0].time, rows[rows.length - 1].time];
  const years = [...new Set(months.map((m) => m.slice(0, 4)))];
  // Year ticks, thinned to every 5 or 10 years over long spans, or every month's quarter
  // start when the series is shorter than two years.
  const yearStep = years.length > 40 ? 10 : years.length > 12 ? 5 : 1;
  const xTicks =
    years.length > 2
      ? years
          .filter((y) => Number(y) % yearStep === 0)
          .map((y) => toTime(`${y}-01`))
          .filter((t) => t >= first)
      : months.filter((m) => ["01", "04", "07", "10"].includes(m.slice(5))).map(toTime);
  const xLabel = (t: number) =>
    years.length > 2
      ? String(new Date(t).getUTCFullYear())
      : new Date(t).toLocaleDateString("en-US", { month: "short", year: "2-digit", timeZone: "UTC" });

  return (
    <CardFrame
      table={rows}
      {...text}
      legend={<SeriesLegend focus={focus} items={series.map((s) => ({ name: s.name, color: s.color }))} />}
    >
      <div className="h-72 sm:h-80">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={rows} margin={{ top: 8, right: 16, bottom: 0, left: 0 }}>
            <XAxis
              dataKey="time"
              type="number"
              domain={[first, last]}
              ticks={xTicks}
              tickFormatter={xLabel}
              tick={{ fontSize: 10, fill: "var(--ink-3)" }}
              axisLine={{ stroke: "var(--line)" }}
              tickLine={false}
            />
            <YAxis
              type="number"
              domain={[0, ticks[ticks.length - 1]]}
              ticks={ticks}
              width={44}
              tickFormatter={(v: number) => axis(v, unit)}
              tick={{ fontSize: 11, fill: "var(--ink-3)" }}
              axisLine={false}
              tickLine={false}
            />
            {Object.keys(monthNotes)
              .filter((m) => months.includes(m))
              .map((m) => (
                <ReferenceLine key={m} x={toTime(m)} stroke="var(--line)" strokeDasharray="2 3" />
              ))}
            <Tooltip
              cursor={{ stroke: "var(--line)" }}
              content={<MonthTooltip series={series} unit={unit} notes={monthNotes} period={period} />}
            />
            {series.map((s) => {
              const faded = focus.name !== null && focus.name !== s.name;
              return (
                <Line
                  key={s.name}
                  dataKey={s.name}
                  name={s.name}
                  type="linear"
                  stroke={s.color}
                  strokeWidth={s.strong ? 3 : 2}
                  strokeOpacity={faded ? 0.15 : 1}
                  dot={false}
                  activeDot={faded ? false : { r: 4, stroke: "var(--surface)", strokeWidth: 2 }}
                  connectNulls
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
