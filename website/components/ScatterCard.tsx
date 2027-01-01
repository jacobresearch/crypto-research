"use client";

import { useState } from "react";
import {
  LabelList,
  ReferenceLine,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { formatMonth } from "@/lib/format";
import CardFrame, { type CardText } from "./CardFrame";
import SeriesLegend, { useSeriesFocus } from "./SeriesLegend";

/** The group drawn at the back in grey, for makers without their own colour. */
export const OTHER = "Other";

type Item = { name: string; org: string; date: string };

export type Metric<T> = {
  /** Button text, used when there is more than one metric to choose from. */
  label: string;
  /** What the vertical axis measures. */
  unitLabel: string;
  value: (item: T) => number | undefined;
  /** On a log axis, how many powers of ten between labels. Leave out for a linear axis. */
  logStep?: number;
  /** Write log axis labels as powers of ten instead of plain numbers. */
  powers?: boolean;
};

type Dot<T> = { item: T; time: number; y: number; label?: string };

function AxisTick({
  x,
  y,
  payload,
  powers,
}: {
  x?: number;
  y?: number;
  payload?: { value: number };
  powers?: boolean;
}) {
  const value = payload?.value ?? 0;
  return (
    <text x={x} y={y} dy={4} textAnchor="end" fontSize={11} fill="var(--ink-3)">
      {powers
        ? "10"
        : value >= 10_000
          ? `${Number((value / 1000).toPrecision(3)).toLocaleString("en-US")}k`
          : value < 1
            ? String(Number(value.toPrecision(1)))
            : Number(value.toPrecision(3)).toLocaleString("en-US")}
      {powers && (
        <tspan dy={-4} fontSize={9}>
          {Math.round(Math.log10(value))}
        </tspan>
      )}
    </text>
  );
}

function ItemTooltip<T extends Item>({
  active,
  payload,
  rows,
}: {
  active?: boolean;
  payload?: { payload: Dot<T> }[];
  rows: (item: T) => [string, React.ReactNode][];
}) {
  const item = payload?.[0]?.payload.item;
  if (!active || !item) return null;
  return (
    <div className="rounded border border-line bg-surface px-3 py-2 text-xs max-w-64">
      <p className="font-medium text-ink">{item.name}</p>
      <p className="text-ink-3 mb-1.5">
        {item.org}, {formatMonth(item.date)}
      </p>
      <dl className="grid grid-cols-[auto_auto] gap-x-3 gap-y-0.5">
        {rows(item).map(
          ([label, value]) =>
            value && (
              <div key={label} className="contents">
                <dt className="text-ink-3">{label}</dt>
                <dd className="text-ink text-right tabular-nums">{value}</dd>
              </div>
            ),
        )}
      </dl>
    </div>
  );
}

// Things released over time, one dot each: release date across, a metric up,
// coloured by maker. With several metrics, buttons switch between them.
export default function ScatterCard<T extends Item>({
  items,
  group,
  colors,
  metrics,
  rows,
  labels,
  reference,
  ...text
}: Omit<CardText, "unitLabel"> & {
  items: T[];
  group: (item: T) => string;
  /** Colour per group, in legend order. */
  colors: Record<string, string>;
  metrics: Metric<T>[];
  /** Tooltip lines. Blank values are left out. */
  rows: (item: T) => [string, React.ReactNode][];
  /** Items to name on the chart: full name to short label. */
  labels: Record<string, string>;
  /** A dashed level across the chart, such as a rule of thumb. */
  reference?: { y: number; label: string };
}) {
  const focus = useSeriesFocus();
  const [selected, setSelected] = useState(0);
  const metric = metrics[selected];

  const dots: Dot<T>[] = items.flatMap((item) => {
    const y = metric.value(item);
    return y === undefined
      ? []
      : [{ item, time: Date.parse(item.date), y, label: labels[item.name] }];
  });

  // Dates come from every item, so the time axis stays put between metrics.
  const years = items.map((item) => Number(item.date.slice(0, 4)));
  const firstYear = Math.min(...years);
  const lastYear = Math.max(...years);
  const yearTicks = Array.from({ length: lastYear - firstYear + 1 }, (_, i) =>
    Date.UTC(firstYear + i, 0, 1),
  );

  const step = metric.logStep;
  const exponents = dots.map((d) => Math.log10(d.y));
  const low = step ? Math.floor(Math.min(...exponents) / step) * step : 0;
  const high = step ? Math.ceil(Math.max(...exponents) / step) * step : 0;
  const logTicks = step
    ? Array.from({ length: (high - low) / step + 1 }, (_, i) => 10 ** (low + i * step))
    : undefined;

  // Later is on top: "Other" at the back, the picked-out group at the front.
  const layer = (g: string) => (g === focus.name ? 2 : g === OTHER ? 0 : 1);
  const drawOrder = Object.keys(colors).sort((a, b) => layer(a) - layer(b));

  return (
    <CardFrame
      table={items.map((item) => ({ name: item.name, developer: item.org, date: item.date, ...Object.fromEntries(metrics.map((m) => [m.label, m.value(item)])) }))}
      {...text}
      unitLabel={metric.unitLabel}
      legend={
        <SeriesLegend
          focus={focus}
          items={Object.entries(colors).map(([name, color]) => ({ name, color }))}
        />
      }
    >
      {metrics.length > 1 && (
        <div className="flex flex-wrap gap-x-4 gap-y-2 mb-3 text-xs">
          {metrics.map((m, i) => (
            <button
              key={m.label}
              type="button"
              aria-pressed={i === selected}
              onClick={() => setSelected(i)}
              className={`cursor-pointer border-b ${
                i === selected
                  ? "text-ink font-medium border-accent"
                  : "text-ink-3 border-transparent hover:text-ink-2 transition-colors"
              }`}
            >
              {m.label}
            </button>
          ))}
        </div>
      )}
      <div className="h-80 sm:h-96">
        <ResponsiveContainer width="100%" height="100%">
          <ScatterChart margin={{ top: 8, right: 12, bottom: 0, left: 0 }}>
            <XAxis
              dataKey="time"
              type="number"
              domain={[Date.UTC(firstYear, 0, 1), Date.UTC(lastYear + 1, 0, 1)]}
              ticks={yearTicks}
              tickFormatter={(t: number) => String(new Date(t).getUTCFullYear())}
              tick={{ fontSize: 10, fill: "var(--ink-3)" }}
              axisLine={{ stroke: "var(--line)" }}
              tickLine={false}
            />
            <YAxis
              dataKey="y"
              type="number"
              scale={step ? "log" : "linear"}
              domain={step ? [10 ** low, 10 ** high] : [0, "auto"]}
              ticks={logTicks}
              width={38}
              tick={<AxisTick powers={metric.powers} />}
              axisLine={false}
              tickLine={false}
            />
            <Tooltip cursor={false} content={<ItemTooltip<T> rows={rows} />} />
            {reference && (
              <ReferenceLine
                y={reference.y}
                stroke="var(--ink-3)"
                strokeDasharray="3 3"
                label={{
                  value: reference.label,
                  position: "insideTopLeft",
                  fontSize: 11,
                  fill: "var(--ink-2)",
                }}
              />
            )}
            {drawOrder.map((name) => {
              const faded = focus.name !== null && focus.name !== name;
              return (
                <Scatter
                  key={name}
                  name={name}
                  data={dots.filter((d) => group(d.item) === name)}
                  fill={colors[name]}
                  fillOpacity={faded ? 0.1 : name === OTHER ? 0.45 : 0.9}
                  stroke={faded ? "none" : "var(--surface)"}
                  strokeWidth={1}
                  isAnimationActive={false}
                >
                  <LabelList
                    dataKey="label"
                    position="left"
                    fontSize={11}
                    fill="var(--ink-2)"
                    stroke="none"
                  />
                </Scatter>
              );
            })}
          </ScatterChart>
        </ResponsiveContainer>
      </div>
    </CardFrame>
  );
}
