"use client";

import { type AiModel } from "@/lib/aiModels";
import { formatCount } from "@/lib/format";
import { type CardText } from "./CardFrame";
import Flop from "./Flop";
import ScatterCard, { OTHER, type Metric } from "./ScatterCard";

/** Developer colours, shared with other charts of these models. */
export const COLORS = {
  OpenAI: "var(--chart-1)",
  Google: "var(--chart-2)",
  Meta: "var(--chart-3)",
  Anthropic: "var(--chart-4)",
  xAI: "var(--chart-5)",
  Alibaba: "var(--chart-6)",
  DeepSeek: "var(--chart-7)",
  [OTHER]: "var(--ink-4)",
};

const METRICS: Metric<AiModel>[] = [
  {
    label: "Training compute",
    unitLabel: "Training compute in FLOP, log scale. Each dot is a notable model.",
    value: (m) => m.compute,
    logStep: 2,
    powers: true,
  },
];

function rows(model: AiModel): [string, React.ReactNode][] {
  const { parameters, cost, dataset, tokens, hours } = model;
  return [
    ["Training compute", <Flop key="flop" value={model.compute} />],
    ["Parameters", parameters && formatCount(parameters)],
    ["Training cost", cost && `$${formatCount(cost)}`],
    ["Training data", dataset && `${formatCount(dataset)} ${tokens ? "tokens" : "data points"}`],
    ["Training time", hours && `${formatCount(Math.max(1, hours / 24))} days`],
    ["Compute estimate", model.confidence],
  ];
}

export default function ModelScatterCard({
  models,
  ...rest
}: Omit<CardText, "unitLabel"> & { models: AiModel[]; labels: Record<string, string> }) {
  return (
    <ScatterCard
      {...rest}
      items={models}
      group={(m) => m.developer}
      colors={COLORS}
      metrics={METRICS}
      rows={rows}
    />
  );
}
