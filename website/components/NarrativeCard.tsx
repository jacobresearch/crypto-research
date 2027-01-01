"use client";

import { Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import CardFrame, { type CardText } from "./CardFrame";
import SeriesLegend, { useSeriesFocus } from "./SeriesLegend";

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
}: CardText & {
  /** Added to values in the legend and tooltip, such as "%". */
  valueSuffix?: string;
  lines: NarrativeLine[];
}) {
  const focus = useSeriesFocus();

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

  const legend = (
    <SeriesLegend
      focus={focus}
      items={lines.map((line) => ({
        name: line.name,
        color: line.color,
        value: `${line.data.at(-1)?.value.toFixed(1)}${valueSuffix}`,
      }))}
    />
  );

  return (
    <CardFrame
      table={data}
      title={title}
      what={what}
      unitLabel={unitLabel}
      notes={notes}
      legend={legend}
      source={source}
    >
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
                strokeWidth={line.strong || focus.name === line.name ? 3 : 2}
                strokeOpacity={focus.name && focus.name !== line.name ? 0.15 : 1}
                dot={false}
                isAnimationActive={false}
              />
            ))}
          </LineChart>
        </ResponsiveContainer>
      </div>
    </CardFrame>
  );
}
