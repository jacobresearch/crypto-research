"use client";

import { tokensPerParameter, type AiModel } from "@/lib/aiModels";
import { formatCount } from "@/lib/format";
import { type CardText } from "./CardFrame";
import Flop from "./Flop";
import { COLORS } from "./ModelScatterCard";
import ScatterCard, { type Metric } from "./ScatterCard";

const METRICS: Metric<AiModel>[] = [
  {
    label: "Tokens per parameter",
    unitLabel: "Training tokens per parameter, log scale. Each dot is a language model.",
    value: tokensPerParameter,
    logStep: 1,
  },
];

function rows(model: AiModel): [string, React.ReactNode][] {
  const ratio = tokensPerParameter(model);
  return [
    ["Tokens per parameter", ratio && Number(ratio.toPrecision(3)).toLocaleString("en-US")],
    ["Training tokens", model.dataset && formatCount(model.dataset)],
    ["Parameters", model.parameters && formatCount(model.parameters)],
    ["Training compute", <Flop key="flop" value={model.compute} />],
  ];
}

export default function TokensScatterCard({
  models,
  ...rest
}: Omit<CardText, "unitLabel"> & {
  models: AiModel[];
  labels: Record<string, string>;
  reference?: { y: number; label: string };
}) {
  return (
    <ScatterCard
      {...rest}
      items={models.filter((m) => tokensPerParameter(m) !== undefined)}
      group={(m) => m.developer}
      colors={COLORS}
      metrics={METRICS}
      rows={rows}
    />
  );
}
