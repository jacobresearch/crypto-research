"use client";

import { performancePerWatt, type AiChip } from "@/lib/aiChips";
import { type CardText } from "./CardFrame";
import ScatterCard, { OTHER, type Metric } from "./ScatterCard";

// Google and Meta match their colours on the model training chart.
const COLORS = {
  NVIDIA: "var(--chart-1)",
  AMD: "var(--chart-8)",
  Google: "var(--chart-2)",
  Amazon: "var(--chart-4)",
  Huawei: "var(--chart-7)",
  Meta: "var(--chart-3)",
  [OTHER]: "var(--ink-4)",
};

const scaled = (value: number | undefined, unit: number) =>
  value === undefined ? undefined : value / unit;

const METRICS: Metric<AiChip>[] = [
  {
    label: "Performance",
    unitLabel: "Peak 16-bit performance in TFLOP/s (trillion operations a second), log scale",
    value: (c) => c.performance / 1e12,
    logStep: 1,
  },
  {
    label: "Performance per watt",
    unitLabel: "Peak 16-bit TFLOP/s per watt of rated power",
    value: performancePerWatt,
  },
  {
    label: "Memory",
    unitLabel: "Memory capacity in GB, log scale",
    value: (c) => scaled(c.memory, 1e9),
    logStep: 1,
  },
  {
    label: "Memory bandwidth",
    unitLabel: "Memory bandwidth in TB/s, log scale",
    value: (c) => scaled(c.bandwidth, 1e12),
    logStep: 1,
  },
  { label: "Power", unitLabel: "Rated power in watts", value: (c) => c.power },
];

const short = (value: number) => Number(value.toPrecision(3)).toLocaleString("en-US");

function rows(chip: AiChip): [string, React.ReactNode][] {
  const { memory, bandwidth, power } = chip;
  const efficiency = performancePerWatt(chip);
  const estimate = chip.power_estimated ? " (estimate)" : "";
  return [
    ["Performance", `${short(chip.performance / 1e12)} TFLOP/s`],
    ["Per watt", efficiency && `${efficiency.toFixed(2)} TFLOP/s${estimate}`],
    ["Memory", memory && `${short(memory / 1e9)} GB`],
    ["Bandwidth", bandwidth && `${short(bandwidth / 1e12)} TB/s`],
    ["Power", power && `${short(power)} W${estimate}`],
  ];
}

export default function ChipScatterCard({
  chips,
  ...rest
}: Omit<CardText, "unitLabel"> & { chips: AiChip[]; labels: Record<string, string> }) {
  return (
    <ScatterCard
      {...rest}
      items={chips}
      group={(c) => c.maker}
      colors={COLORS}
      metrics={METRICS}
      rows={rows}
    />
  );
}
