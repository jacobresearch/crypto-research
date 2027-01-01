"use client";

import { Bar, BarChart, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { formatH100e } from "@/lib/aiChipSales";
import { niceTicks } from "@/lib/format";
import CardFrame, { type CardText } from "./CardFrame";
import SeriesLegend, { useSeriesFocus } from "./SeriesLegend";

/** One bar: H100e per maker, stacked. */
export type QuarterRow = { name: string; total: number; partial?: boolean } & Record<
  string,
  number | string | boolean | undefined
>;

function QuarterTooltip({
  active,
  payload,
  colors,
}: {
  active?: boolean;
  payload?: { payload: QuarterRow }[];
  colors: Record<string, string>;
}) {
  const row = payload?.[0]?.payload;
  if (!active || !row) return null;
  const value = (g: string) => (typeof row[g] === "number" ? (row[g] as number) : 0);
  const groups = Object.keys(colors)
    .filter((g) => value(g) > 0)
    .sort((a, b) => value(b) - value(a));
  return (
    <div className="rounded border border-line bg-surface px-3 py-2 text-xs min-w-44 max-w-64">
      <p className="font-medium text-ink">{row.name}</p>
      <p className="text-ink-2 tabular-nums">{formatH100e(row.total)} H100e in all</p>
      {row.partial && (
        <p className="text-ink-3 mt-0.5">Partial: some figures are not in yet.</p>
      )}
      <dl className="grid grid-cols-[auto_auto] gap-x-3 gap-y-0.5 mt-1.5">
        {groups.map((g) => (
          <div key={g} className="contents">
            <dt className="flex items-center gap-1.5 text-ink-3">
              <span className="w-2 h-2 rounded-full" style={{ backgroundColor: colors[g] }} />
              {g}
            </dt>
            <dd className="text-ink text-right tabular-nums">{formatH100e(value(g))}</dd>
          </div>
        ))}
      </dl>
    </div>
  );
}

// New computing capacity a quarter, stacked by chip maker. Partial quarters are
// faded, so a figure still coming in does not read as a fall.
export default function ChipShipmentsCard({
  rows,
  colors,
  ...text
}: CardText & {
  rows: QuarterRow[];
  /** Colour per maker, bottom of the stack first. */
  colors: Record<string, string>;
}) {
  const focus = useSeriesFocus();
  const ticks = niceTicks(Math.max(...rows.map((r) => r.total)));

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
          <BarChart data={rows} margin={{ top: 8, right: 12, bottom: 0, left: 0 }} barCategoryGap="18%">
            <XAxis
              dataKey="name"
              interval={0}
              // A year under each first quarter.
              tickFormatter={(name: string) => (name.startsWith("Q1 ") ? name.slice(3) : "")}
              tick={{ fontSize: 10, fill: "var(--ink-3)" }}
              axisLine={{ stroke: "var(--line)" }}
              tickLine={false}
            />
            <YAxis
              type="number"
              domain={[0, ticks[ticks.length - 1]]}
              ticks={ticks}
              width={38}
              tickFormatter={(v: number) => (v ? `${Number((v / 1e6).toPrecision(3))}M` : "0")}
              tick={{ fontSize: 11, fill: "var(--ink-3)" }}
              axisLine={false}
              tickLine={false}
            />
            <Tooltip
              cursor={{ fill: "var(--line)", fillOpacity: 0.4 }}
              content={<QuarterTooltip colors={colors} />}
            />
            {Object.entries(colors).map(([group, color]) => {
              const faded = focus.name !== null && focus.name !== group;
              return (
                <Bar
                  key={group}
                  dataKey={group}
                  name={group}
                  stackId="quarter"
                  fill={color}
                  isAnimationActive={false}
                >
                  {rows.map((row) => (
                    <Cell
                      key={row.name}
                      fillOpacity={(faded ? 0.15 : 0.9) * (row.partial ? 0.35 : 1)}
                    />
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
