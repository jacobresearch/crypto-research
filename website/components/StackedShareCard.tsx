"use client";

import { Area, AreaChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import CardFrame, { type CardText } from "./CardFrame";
import SeriesLegend, { useSeriesFocus } from "./SeriesLegend";

type Row = { time: number; quarter: string } & Record<string, number | string>;

const toTime = (month: string) => Date.parse(`${month}-01T00:00:00Z`);
/** "2026-07" as "Q3 2026". */
const quarterLabel = (month: string) =>
  `Q${Math.floor((Number(month.slice(5)) - 1) / 3) + 1} ${month.slice(0, 4)}`;

function ShareTooltip({
  active,
  payload,
  colors,
}: {
  active?: boolean;
  payload?: { payload: Row }[];
  colors: Record<string, string>;
}) {
  const row = payload?.[0]?.payload;
  if (!active || !row) return null;
  // Biggest first, as the stack reads.
  const groups = Object.keys(colors)
    .filter((g) => typeof row[g] === "number")
    .sort((a, b) => (row[b] as number) - (row[a] as number));
  return (
    <div className="rounded border border-line bg-surface px-3 py-2 text-xs min-w-44">
      <p className="font-medium text-ink mb-1.5">{quarterLabel(row.quarter)}</p>
      <dl className="grid grid-cols-[auto_auto] gap-x-3 gap-y-0.5">
        {groups.map((g) => (
          <div key={g} className="contents">
            <dt className="flex items-center gap-1.5 text-ink-3">
              <span className="w-2 h-2 rounded-full" style={{ backgroundColor: colors[g] }} />
              {g}
            </dt>
            <dd className="text-ink text-right tabular-nums">{(row[g] as number).toFixed(1)}%</dd>
          </div>
        ))}
      </dl>
    </div>
  );
}

// Quarterly shares of a whole, stacked to 100%. A group missing from a quarter,
// such as a currency before it was reported, takes no space there.
export default function StackedShareCard({
  quarters,
  colors,
  ...text
}: CardText & {
  /** First month of each quarter (YYYY-MM) to {group: percent}. */
  quarters: Record<string, Record<string, number>>;
  /** Colour per group, bottom of the stack first. */
  colors: Record<string, string>;
}) {
  const focus = useSeriesFocus();
  const rows: Row[] = Object.keys(quarters)
    .sort()
    .map((quarter) => ({ time: toTime(quarter), quarter, ...quarters[quarter] }) as Row);
  const [first, last] = [rows[0].time, rows[rows.length - 1].time];
  const firstYear = new Date(first).getUTCFullYear();
  const lastYear = new Date(last).getUTCFullYear();
  const step = lastYear - firstYear > 12 ? 5 : 1;
  const yearTicks = Array.from({ length: lastYear - firstYear + 1 }, (_, i) => firstYear + i)
    .filter((y) => y % step === 0)
    .map((y) => Date.UTC(y, 0, 1))
    .filter((t) => t >= first);

  return (
    <CardFrame
      table={rows}
      {...text}
      legend={
        <SeriesLegend focus={focus} items={Object.entries(colors).map(([name, color]) => ({ name, color }))} />
      }
    >
      <div className="h-72 sm:h-80">
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={rows} margin={{ top: 8, right: 16, bottom: 0, left: 0 }}>
            <XAxis
              dataKey="time"
              type="number"
              domain={[first, last]}
              ticks={yearTicks}
              tickFormatter={(t: number) => String(new Date(t).getUTCFullYear())}
              tick={{ fontSize: 10, fill: "var(--ink-3)" }}
              axisLine={{ stroke: "var(--line)" }}
              tickLine={false}
            />
            <YAxis
              type="number"
              domain={[0, 100]}
              ticks={[0, 25, 50, 75, 100]}
              width={44}
              tickFormatter={(v: number) => `${v}%`}
              tick={{ fontSize: 11, fill: "var(--ink-3)" }}
              axisLine={false}
              tickLine={false}
            />
            <Tooltip cursor={{ stroke: "var(--line)" }} content={<ShareTooltip colors={colors} />} />
            {Object.entries(colors).map(([group, color]) => {
              const faded = focus.name !== null && focus.name !== group;
              return (
                <Area
                  key={group}
                  dataKey={group}
                  name={group}
                  stackId="share"
                  type="linear"
                  stroke={faded ? "none" : color}
                  strokeWidth={1}
                  fill={color}
                  fillOpacity={faded ? 0.12 : 0.75}
                  activeDot={false}
                  isAnimationActive={false}
                />
              );
            })}
          </AreaChart>
        </ResponsiveContainer>
      </div>
    </CardFrame>
  );
}
