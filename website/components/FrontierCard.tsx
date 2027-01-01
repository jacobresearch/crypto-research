"use client";

import { Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { type FrontierRow } from "@/lib/aiBenchmarks";
import { formatMonth } from "@/lib/format";
import CardFrame, { type CardText } from "./CardFrame";
import Flop from "./Flop";
import SeriesLegend, { useSeriesFocus } from "./SeriesLegend";

const isoDay = (time: number) => new Date(time).toISOString().slice(0, 10);

function PowerTick({ x, y, payload }: { x?: number; y?: number; payload?: { value: number } }) {
  return (
    <text x={x} y={y} dy={4} textAnchor="end" fontSize={11} fill="var(--ink-3)">
      10
      <tspan dy={-4} fontSize={9}>
        {Math.round(Math.log10(payload?.value ?? 1))}
      </tspan>
    </text>
  );
}

function FrontierTooltip({
  active,
  payload,
  colors,
}: {
  active?: boolean;
  payload?: { payload: FrontierRow }[];
  colors: Record<string, string>;
}) {
  const row = payload?.[0]?.payload;
  if (!active || !row) return null;
  // Highest score first, as the lines stack top to bottom.
  const labels = Object.keys(colors)
    .filter((l) => typeof row[l] === "number")
    .reverse();
  return (
    <div className="rounded border border-line bg-surface px-3 py-2 text-xs max-w-72">
      <p className="font-medium text-ink mb-1.5">{formatMonth(isoDay(row.time))}</p>
      <dl className="grid grid-cols-[auto_auto] gap-x-3 gap-y-1">
        {labels.map((l) => (
          <div key={l} className="contents">
            <dt className="flex items-start gap-1.5 text-ink-3">
              <span className="mt-1 w-2 h-2 rounded-full shrink-0" style={{ backgroundColor: colors[l] }} />
              <span>
                {l}
                <span className="block text-ink-2">{String(row[`${l}:name`])}</span>
              </span>
            </dt>
            <dd className="text-ink text-right tabular-nums">
              <Flop value={row[l] as number} />
            </dd>
          </div>
        ))}
      </dl>
    </div>
  );
}

// The least training compute any model has needed to reach each score, over time.
// A step down is a new model reaching the score with less. Each line is named
// where it starts, so colour is never the only key: the lines' starts are spread
// out, while their ends tend to bunch together.
export default function FrontierCard({
  rows,
  colors,
  ...text
}: CardText & {
  rows: FrontierRow[];
  /** Colour per line, by label, lowest score first. */
  colors: Record<string, string>;
}) {
  const focus = useSeriesFocus();
  const first = rows[0].time;
  const last = rows[rows.length - 1].time;
  const firstYear = new Date(first).getUTCFullYear();
  const lastYear = new Date(last).getUTCFullYear();
  const yearTicks = Array.from({ length: lastYear - firstYear + 1 }, (_, i) =>
    Date.UTC(firstYear + i, 0, 1),
  ).filter((t) => t >= first);

  const values = rows.flatMap((r) =>
    Object.keys(colors).flatMap((l) => (typeof r[l] === "number" ? [r[l] as number] : [])),
  );
  const low = Math.floor(Math.log10(Math.min(...values)));
  const high = Math.ceil(Math.log10(Math.max(...values)));
  const ticks = Array.from({ length: high - low + 1 }, (_, i) => 10 ** (low + i));
  const startIndex = (label: string) => rows.findIndex((r) => typeof r[label] === "number");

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
          <LineChart data={rows} margin={{ top: 8, right: 12, bottom: 0, left: 0 }}>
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
              scale="log"
              domain={[10 ** low, 10 ** high]}
              ticks={ticks}
              width={34}
              tick={<PowerTick />}
              axisLine={false}
              tickLine={false}
            />
            <Tooltip cursor={{ stroke: "var(--line)" }} content={<FrontierTooltip colors={colors} />} />
            {Object.entries(colors).map(([label, color]) => {
              const faded = focus.name !== null && focus.name !== label;
              return (
                <Line
                  key={label}
                  dataKey={label}
                  name={label}
                  type="stepAfter"
                  stroke={color}
                  strokeOpacity={faded ? 0.15 : 1}
                  strokeWidth={2}
                  connectNulls={false}
                  isAnimationActive={false}
                  // A dot where a new model set the low, ringed in the surface colour.
                  dot={(props: { cx?: number; cy?: number; index?: number; payload?: FrontierRow }) =>
                    props.payload?.[`${label}:new`] ? (
                      <circle
                        key={`${label}-${props.index}`}
                        cx={props.cx}
                        cy={props.cy}
                        r={4}
                        fill={color}
                        fillOpacity={faded ? 0.15 : 1}
                        stroke="var(--surface)"
                        strokeWidth={2}
                      />
                    ) : (
                      <g key={`${label}-${props.index}`} />
                    )
                  }
                  activeDot={false}
                  label={(props: { x?: number | string; y?: number | string; index?: number }) =>
                    props.index === startIndex(label) ? (
                      <text
                        key={`${label}-start`}
                        x={Number(props.x ?? 0) - 8}
                        y={props.y}
                        dy={4}
                        textAnchor="end"
                        fontSize={11}
                        fill="var(--ink-2)"
                        opacity={faded ? 0.3 : 1}
                      >
                        {label}
                      </text>
                    ) : (
                      <g key={`${label}-${props.index}`} />
                    )
                  }
                />
              );
            })}
          </LineChart>
        </ResponsiveContainer>
      </div>
    </CardFrame>
  );
}
