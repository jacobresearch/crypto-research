"use client";

import { Bar, BarChart, Cell, LabelList, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { formatCount, formatMonth, niceTicks } from "@/lib/format";
import CardFrame, { type CardText } from "./CardFrame";

/** One bar: a month (YYYY-MM) and its count. */
export type MonthBar = {
  month: string;
  value: number;
  /** Still being reported, so shown faded. */
  partial?: boolean;
  /** Extra lines for the tooltip, as [label, value]. */
  details?: [string, string][];
};

const shortMonth = (month: string) =>
  new Date(`${month}-01T00:00:00Z`).toLocaleDateString("en-US", { month: "short", timeZone: "UTC" });

function BarTooltip({ active, payload, valueLabel }: { active?: boolean; payload?: { payload: MonthBar }[]; valueLabel: string }) {
  const row = payload?.[0]?.payload;
  if (!active || !row) return null;
  return (
    <div className="rounded border border-line bg-surface px-3 py-2 text-xs min-w-44 max-w-64">
      <p className="font-medium text-ink">{formatMonth(`${row.month}-01`)}</p>
      <p className="text-ink-2 tabular-nums">
        {formatCount(row.value)} {valueLabel}
      </p>
      {row.partial && <p className="text-ink-3 mt-0.5">So far: late disclosures may still be added.</p>}
      {row.details && row.details.length > 0 && (
        <dl className="grid grid-cols-[auto_auto] gap-x-3 gap-y-0.5 mt-1.5">
          {row.details.map(([label, value]) => (
            <div key={label} className="contents">
              <dt className="text-ink-3">{label}</dt>
              <dd className="text-ink text-right tabular-nums">{value}</dd>
            </div>
          ))}
        </dl>
      )}
    </div>
  );
}

// A count each month, one bar per month with its value on top. A month still
// being reported is faded, so a figure still coming in does not read as a fall.
export default function MonthlyBarsCard({
  rows,
  color,
  valueLabel,
  ...text
}: CardText & { rows: MonthBar[]; color: string; valueLabel: string }) {
  const ticks = niceTicks(Math.max(...rows.map((r) => r.value)) * 1.08);
  // A year under January, and under the first bar if it is not January.
  const years = new Set(rows.filter((r, i) => i === 0 || r.month.endsWith("-01")).map((r) => r.month));
  const labelled = rows.length <= 18;

  return (
    <CardFrame
      table={rows} {...text} legend={null}>
      <div className="h-80 sm:h-96">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={rows} margin={{ top: 20, right: 12, bottom: 0, left: 0 }} barCategoryGap="22%">
            <XAxis
              dataKey="month"
              interval={labelled ? 0 : "preserveStartEnd"}
              height={years.size > 1 ? 40 : 30}
              tick={({ x, y, payload }: { x: string | number; y: string | number; payload: { value: string } }) => (
                <g transform={`translate(${x},${y})`}>
                  <text dy={12} textAnchor="middle" fontSize={11} fill="var(--ink-3)">
                    {shortMonth(payload.value)}
                  </text>
                  {years.size > 1 && years.has(payload.value) && (
                    <text dy={26} textAnchor="middle" fontSize={10} fill="var(--ink-3)">
                      {payload.value.slice(0, 4)}
                    </text>
                  )}
                </g>
              )}
              axisLine={{ stroke: "var(--line)" }}
              tickLine={false}
            />
            <YAxis
              type="number"
              domain={[0, ticks[ticks.length - 1]]}
              ticks={ticks}
              width={38}
              tickFormatter={(v: number) => (v >= 1000 ? `${Number((v / 1000).toPrecision(3))}k` : String(v))}
              tick={{ fontSize: 11, fill: "var(--ink-3)" }}
              axisLine={false}
              tickLine={false}
            />
            <Tooltip cursor={{ fill: "var(--line)", fillOpacity: 0.4 }} content={<BarTooltip valueLabel={valueLabel} />} />
            <Bar dataKey="value" fill={color} isAnimationActive={false} radius={[2, 2, 0, 0]}>
              {rows.map((row) => (
                <Cell key={row.month} fillOpacity={row.partial ? 0.45 : 0.9} />
              ))}
              {labelled && (
                <LabelList
                  dataKey="value"
                  position="top"
                  formatter={(v) => (typeof v === "number" ? formatCount(v) : String(v ?? ""))}
                  style={{ fontSize: 11, fontWeight: 600, fill: "var(--ink-2)" }}
                />
              )}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
    </CardFrame>
  );
}
