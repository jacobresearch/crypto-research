"use client";

import { useState } from "react";
import { Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import ChartNotes, { type ChartNote } from "./ChartNotes";

const serif = { fontFamily: "var(--font-dm-serif), Georgia, serif" };

export type NarrativeLine = {
  name: string;
  color: string;
  /** Draw heavier than the rest, for the reference line such as World. */
  strong?: boolean;
  data: { year: number; value: number }[];
};

// One narrative in one card: a headline, every region on a single chart, and
// the commentary (So what, Now what, Framework) closed until asked for.
export default function NarrativeCard({
  title,
  what,
  unitLabel,
  valueSuffix = "",
  lines,
  notes,
  source,
}: {
  title: string;
  what: string;
  unitLabel: string;
  /** Added to values in the legend and tooltip, such as "%". */
  valueSuffix?: string;
  lines: NarrativeLine[];
  notes: ChartNote[];
  source: { label: string; href: string };
}) {
  const [hovered, setHovered] = useState<string | null>(null);
  const [pinned, setPinned] = useState<string | null>(null);
  const focus = hovered ?? pinned;

  const byYear = new Map<number, Record<string, number>>();
  for (const line of lines) {
    for (const { year, value } of line.data) {
      const row = byYear.get(year) ?? { year };
      row[line.name] = value;
      byYear.set(year, row);
    }
  }
  const data = [...byYear.values()].sort((a, b) => a.year - b.year);
  const step = data.length > 30 ? 10 : 5;
  const ticks = data.map((d) => d.year).filter((y) => y % step === 0);

  // Legend with latest values; point at a region to pick out its line, click to keep it.
  const legend = (
    <ul className="flex flex-wrap gap-x-4 gap-y-1 mt-3 text-xs">
      {lines.map((line) => (
        <li key={line.name}>
          <button
            type="button"
            aria-pressed={pinned === line.name}
            onClick={() => setPinned((p) => (p === line.name ? null : line.name))}
            onMouseEnter={() => setHovered(line.name)}
            onMouseLeave={() => setHovered(null)}
            className={`flex items-center gap-1.5 py-1 cursor-pointer ${
              focus && focus !== line.name ? "text-ink-3" : "text-ink-2"
            } ${pinned === line.name ? "underline underline-offset-4" : ""}`}
          >
            <span className="w-3 h-[3px] rounded-full" style={{ backgroundColor: line.color }} />
            {line.name}
            <span className="font-medium text-ink tabular-nums">
              {line.data.at(-1)?.value.toFixed(1)}
              {valueSuffix}
            </span>
          </button>
        </li>
      ))}
    </ul>
  );

  return (
    <article className="card p-5 sm:p-6 lg:last:odd:col-span-2">
      <h3 className="text-lg mb-1" style={serif}>
        {title}
      </h3>
      <p className="text-sm text-ink-2 leading-relaxed mb-4">{what}</p>

      <p className="text-xs text-ink-3 mb-2">{unitLabel}</p>
      <ChartNotes notes={notes} legend={legend}>
        <div className="h-64">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={data} margin={{ top: 4, right: 8, bottom: 0, left: 0 }}>
              <XAxis
                dataKey="year"
                type="number"
                domain={["dataMin", "dataMax"]}
                ticks={ticks}
                tick={{ fontSize: 10, fill: "var(--ink-3)" }}
                axisLine={{ stroke: "var(--line)" }}
                tickLine={false}
              />
              <YAxis
                width={26}
                tick={{ fontSize: 10, fill: "var(--ink-3)" }}
                axisLine={false}
                tickLine={false}
              />
              <Tooltip
                contentStyle={{
                  fontSize: 12,
                  borderColor: "var(--line)",
                  borderRadius: 4,
                  backgroundColor: "var(--surface)",
                }}
                labelStyle={{ color: "var(--ink)" }}
                itemStyle={{ color: "var(--ink-2)", padding: 0 }}
                itemSorter={(item) => -Number(item.value)}
                formatter={(value, name) => [
                `${Number(value).toFixed(1)}${valueSuffix}`,
                String(name),
              ]}
              />
              {lines.map((line) => (
                <Line
                  key={line.name}
                  dataKey={line.name}
                  stroke={line.color}
                  strokeWidth={line.strong || focus === line.name ? 3 : 2}
                  strokeOpacity={focus && focus !== line.name ? 0.15 : 1}
                  dot={false}
                  isAnimationActive={false}
                />
              ))}
            </LineChart>
          </ResponsiveContainer>
        </div>
      </ChartNotes>

      <p className="text-xs text-ink-3 mt-5">
        Source:{" "}
        <a className="underline" href={source.href}>
          {source.label}
        </a>
      </p>
    </article>
  );
}
