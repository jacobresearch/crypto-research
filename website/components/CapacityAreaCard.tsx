"use client";

import {
  Area,
  AreaChart,
  ReferenceArea,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { formatMw, type CapacityRow } from "@/lib/aiDataCenters";
import { formatMonth, niceTicks } from "@/lib/format";
import CardFrame, { type CardText } from "./CardFrame";
import SeriesLegend, { useSeriesFocus } from "./SeriesLegend";

const isoDay = (time: number) => new Date(time).toISOString().slice(0, 10);

function CapacityTooltip({
  active,
  payload,
  colors,
  asOf,
}: {
  active?: boolean;
  payload?: { payload: CapacityRow }[];
  colors: Record<string, string>;
  asOf?: number;
}) {
  const row = payload?.[0]?.payload;
  if (!active || !row) return null;
  // Biggest first, as the stack reads top to bottom.
  const groups = Object.keys(colors)
    .filter((g) => row[g] > 0)
    .sort((a, b) => row[b] - row[a]);
  return (
    <div className="rounded border border-line bg-surface px-3 py-2 text-xs min-w-44">
      <p className="font-medium text-ink">
        {formatMonth(isoDay(row.time))}
        {asOf !== undefined && row.time > asOf && <span className="text-ink-3 font-normal"> · projected</span>}
      </p>
      <p className="text-ink-2 mb-1.5 tabular-nums">{formatMw(row.total)} in all</p>
      <dl className="grid grid-cols-[auto_auto] gap-x-3 gap-y-0.5">
        {groups.map((g) => (
          <div key={g} className="contents">
            <dt className="flex items-center gap-1.5 text-ink-3">
              <span className="w-2 h-2 rounded-full" style={{ backgroundColor: colors[g] }} />
              {g}
            </dt>
            <dd className="text-ink text-right tabular-nums">{formatMw(row[g])}</dd>
          </div>
        ))}
      </dl>
    </div>
  );
}

// MW over time, stacked by group. In steps by default, for capacity that changes
// as each site or building comes online. With `asOf`, everything after it is
// faded as projected.
export default function CapacityAreaCard({
  rows,
  colors,
  asOf,
  curve = "stepAfter",
  ...text
}: CardText & {
  rows: CapacityRow[];
  /** Colour per group, bottom of the stack first. */
  colors: Record<string, string>;
  /** The import date, as YYYY-MM-DD, where projections begin. Leave out if there are none. */
  asOf?: string;
  /** "linear" joins the points with straight lines, for running totals. */
  curve?: "stepAfter" | "linear";
}) {
  const focus = useSeriesFocus();
  const today = asOf === undefined ? undefined : Date.parse(asOf);
  const first = rows[0].time;
  const last = rows[rows.length - 1].time;
  const firstYear = new Date(first).getUTCFullYear();
  const lastYear = new Date(last).getUTCFullYear();
  const yearTicks = Array.from({ length: lastYear - firstYear + 1 }, (_, i) =>
    Date.UTC(firstYear + i, 0, 1),
  );
  const mwTicks = niceTicks(Math.max(...rows.map((r) => r.total)));

  return (
    <CardFrame
      table={rows}
      {...text}
      legend={
        <SeriesLegend
          focus={focus}
          items={Object.entries(colors).map(([name, color]) => ({ name, color }))}
        />
      }
    >
      <div className="h-80 sm:h-96">
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={rows} margin={{ top: 20, right: 12, bottom: 0, left: 0 }}>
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
              domain={[0, mwTicks[mwTicks.length - 1]]}
              ticks={mwTicks}
              width={48}
              tickFormatter={(v: number) => v.toLocaleString("en-US")}
              tick={{ fontSize: 11, fill: "var(--ink-3)" }}
              axisLine={false}
              tickLine={false}
            />
            <Tooltip
              cursor={{ stroke: "var(--line)" }}
              content={<CapacityTooltip colors={colors} asOf={today} />}
            />
            {Object.entries(colors).map(([group, color]) => {
              const faded = focus.name !== null && focus.name !== group;
              return (
                <Area
                  key={group}
                  dataKey={group}
                  name={group}
                  stackId="capacity"
                  type={curve}
                  stroke={faded ? "none" : color}
                  strokeWidth={1}
                  fill={color}
                  fillOpacity={faded ? 0.12 : 0.75}
                  activeDot={false}
                  isAnimationActive={false}
                />
              );
            })}
            {/* A veil over the projection, drawn above the areas. */}
            {today !== undefined && (
              <>
                <ReferenceArea
                  x1={today}
                  x2={last}
                  fill="var(--surface)"
                  fillOpacity={0.5}
                  stroke="none"
                  label={{ value: "Projected", position: "insideTop", fontSize: 11, fill: "var(--ink-3)", dy: -18 }}
                />
                <ReferenceLine
                  x={today}
                  stroke="var(--ink-3)"
                  strokeDasharray="3 3"
                  label={{ value: "Today", position: "insideTopRight", fontSize: 11, fill: "var(--ink-2)", dy: -18 }}
                />
              </>
            )}
          </AreaChart>
        </ResponsiveContainer>
      </div>
    </CardFrame>
  );
}
