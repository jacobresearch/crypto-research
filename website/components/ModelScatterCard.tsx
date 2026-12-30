"use client";

import {
  LabelList,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { formatCount, formatMonth, type AiModel } from "@/lib/aiModels";
import CardFrame, { type CardText } from "./CardFrame";
import Flop from "./Flop";
import SeriesLegend, { useSeriesFocus } from "./SeriesLegend";

const OTHER = "Other";
const COLORS: Record<string, string> = {
  OpenAI: "var(--chart-1)",
  Google: "var(--chart-2)",
  Meta: "var(--chart-3)",
  Anthropic: "var(--chart-4)",
  xAI: "var(--chart-5)",
  Alibaba: "var(--chart-6)",
  DeepSeek: "var(--chart-7)",
  [OTHER]: "var(--ink-4)",
};

type Dot = AiModel & { time: number; label?: string };

function ModelTooltip({ active, payload }: { active?: boolean; payload?: { payload: Dot }[] }) {
  const model = payload?.[0]?.payload;
  if (!active || !model) return null;

  const { parameters, cost, dataset, tokens, hours } = model;
  const rows: [string, React.ReactNode][] = [
    ["Training compute", <Flop key="flop" value={model.compute} />],
    ["Parameters", parameters && formatCount(parameters)],
    ["Training cost", cost && `$${formatCount(cost)}`],
    ["Training data", dataset && `${formatCount(dataset)} ${tokens ? "tokens" : "data points"}`],
    ["Training time", hours && `${formatCount(Math.max(1, hours / 24))} days`],
    ["Compute estimate", model.confidence],
  ];

  return (
    <div className="rounded border border-line bg-surface px-3 py-2 text-xs max-w-64">
      <p className="font-medium text-ink">{model.name}</p>
      <p className="text-ink-3 mb-1.5">
        {model.org}, {formatMonth(model.date)}
      </p>
      <dl className="grid grid-cols-[auto_auto] gap-x-3 gap-y-0.5">
        {rows.map(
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

// Every model as a dot: release date across, training compute up on a log scale,
// coloured by developer.
export default function ModelScatterCard({
  models,
  labels,
  ...text
}: CardText & {
  models: AiModel[];
  /** Models to name on the chart, by model name. */
  labels: Record<string, string>;
}) {
  const focus = useSeriesFocus();
  const dots: Dot[] = models.map((m) => ({
    ...m,
    time: Date.parse(m.date),
    label: labels[m.name],
  }));

  const years = dots.map((d) => new Date(d.time).getUTCFullYear());
  const firstYear = Math.min(...years);
  const lastYear = Math.max(...years);
  const yearTicks = Array.from({ length: lastYear - firstYear + 1 }, (_, i) =>
    Date.UTC(firstYear + i, 0, 1),
  );
  const exponents = dots.map((d) => Math.log10(d.compute));
  const low = Math.floor(Math.min(...exponents) / 2) * 2;
  const high = Math.ceil(Math.max(...exponents) / 2) * 2;
  const computeTicks = Array.from({ length: (high - low) / 2 + 1 }, (_, i) => 10 ** (low + i * 2));

  // Later is on top: "Other" at the back, the picked-out developer at the front.
  const layer = (d: string) => (d === focus.name ? 2 : d === OTHER ? 0 : 1);
  const drawOrder = Object.keys(COLORS).sort((a, b) => layer(a) - layer(b));

  return (
    <CardFrame
      {...text}
      legend={
        <SeriesLegend
          focus={focus}
          items={Object.entries(COLORS).map(([name, color]) => ({ name, color }))}
        />
      }
    >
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
              dataKey="compute"
              type="number"
              scale="log"
              domain={[10 ** low, 10 ** high]}
              ticks={computeTicks}
              width={34}
              tick={<PowerTick />}
              axisLine={false}
              tickLine={false}
            />
            <Tooltip cursor={false} content={<ModelTooltip />} />
            {drawOrder.map((developer) => {
              const faded = focus.name !== null && focus.name !== developer;
              return (
                <Scatter
                  key={developer}
                  name={developer}
                  data={dots.filter((d) => d.developer === developer)}
                  fill={COLORS[developer]}
                  fillOpacity={faded ? 0.1 : developer === OTHER ? 0.45 : 0.9}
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
