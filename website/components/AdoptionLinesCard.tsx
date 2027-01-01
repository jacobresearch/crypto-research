"use client";

import { Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { niceTicks } from "@/lib/format";
import CardFrame, { type CardText } from "./CardFrame";
import SeriesLegend, { useSeriesFocus } from "./SeriesLegend";

export type YearSeries = {
  name: string;
  color: string;
  strong?: boolean;
  /** Year to percent. */
  data: Record<string, number>;
};

type Row = { year: number } & Record<string, number>;

const WIDER = " (wider measure)";

function AdoptionTooltip({
  active,
  payload,
  series,
  widened,
}: {
  active?: boolean;
  payload?: { payload: Row }[];
  series: YearSeries[];
  widened: number[];
}) {
  const row = payload?.[0]?.payload;
  if (!active || !row) return null;
  const value = (s: YearSeries) => row[s.name] ?? row[s.name + WIDER];
  return (
    <div className="rounded border border-line bg-surface px-3 py-2 text-xs min-w-44 max-w-64">
      <p className="font-medium text-ink">{row.year}</p>
      {widened.includes(row.year) && <p className="text-ink-3">Wider measure: more technologies counted.</p>}
      <dl className="grid grid-cols-[auto_auto] gap-x-3 gap-y-0.5 mt-1.5">
        {series
          .filter((s) => typeof value(s) === "number")
          .map((s) => (
            <div key={s.name} className="contents">
              <dt className="flex items-center gap-1.5 text-ink-3">
                <span className="w-2 h-2 rounded-full" style={{ backgroundColor: s.color }} />
                {s.name}
              </dt>
              <dd className="text-ink text-right tabular-nums">{value(s).toFixed(1)}%</dd>
            </div>
          ))}
      </dl>
    </div>
  );
}

// Percent by survey year, one line per group. From the last comparable year on,
// a line turns dashed where the measure was widened, so a definition change does
// not read as pure growth.
export default function AdoptionLinesCard({
  series,
  lastComparable,
  ...text
}: CardText & {
  series: YearSeries[];
  /** The last year measured the same way as those before it. */
  lastComparable: number;
}) {
  const focus = useSeriesFocus();
  const years = [...new Set(series.flatMap((s) => Object.keys(s.data).map(Number)))].sort((a, b) => a - b);
  const widened = years.filter((y) => y > lastComparable);
  const rows: Row[] = years.map((year) => {
    const row = { year } as Row;
    for (const s of series) {
      const v = s.data[String(year)];
      if (v === undefined) continue;
      if (year <= lastComparable) row[s.name] = v;
      if (year >= lastComparable && widened.length) row[s.name + WIDER] = v;
    }
    return row;
  });
  const ticks = niceTicks(Math.max(...series.flatMap((s) => Object.values(s.data))));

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
              dataKey="year"
              type="number"
              domain={[years[0], years[years.length - 1]]}
              ticks={years}
              tickFormatter={(y: number) => (widened.includes(y) ? `${y}*` : String(y))}
              tick={{ fontSize: 10, fill: "var(--ink-3)" }}
              axisLine={{ stroke: "var(--line)" }}
              tickLine={false}
            />
            <YAxis
              type="number"
              domain={[0, ticks[ticks.length - 1]]}
              ticks={ticks}
              width={40}
              tickFormatter={(v: number) => `${v}%`}
              tick={{ fontSize: 11, fill: "var(--ink-3)" }}
              axisLine={false}
              tickLine={false}
            />
            <Tooltip
              cursor={{ stroke: "var(--line)" }}
              content={<AdoptionTooltip series={series} widened={widened} />}
            />
            {series.flatMap((s) => {
              const faded = focus.name !== null && focus.name !== s.name;
              const common = {
                stroke: s.color,
                strokeWidth: s.strong ? 3 : 2,
                strokeOpacity: faded ? 0.15 : 1,
                // Marks each survey year: there was none in some years, such as 2022.
                dot: { r: 3, fill: s.color, stroke: "var(--surface)", strokeWidth: 1.5, fillOpacity: faded ? 0.15 : 1 },
                activeDot: false as const,
                connectNulls: true,
                isAnimationActive: false,
                type: "linear" as const,
              };
              return [
                <Line key={s.name} dataKey={s.name} name={s.name} {...common} />,
                ...(widened.length
                  ? [<Line key={s.name + WIDER} dataKey={s.name + WIDER} name={s.name + WIDER} strokeDasharray="4 3" legendType="none" {...common} />]
                  : []),
              ];
            })}
          </LineChart>
        </ResponsiveContainer>
      </div>
    </CardFrame>
  );
}
