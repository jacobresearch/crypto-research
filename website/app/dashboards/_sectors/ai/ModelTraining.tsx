import Flop from "@/components/Flop";
import ModelScatterCard from "@/components/ModelScatterCard";
import { type AiModel, type AiModelData } from "@/lib/aiModels";
import { formatCount, formatMonth } from "@/lib/format";
import { fetchSignalMetadata } from "@/lib/market";
import { chartNotes } from "@/lib/notes";

const BASELINE = "GPT-3 175B (davinci)";
const LANDMARKS: Record<string, string> = {
  [BASELINE]: "GPT-3",
  "GPT-4 (Mar 2023)": "GPT-4",
};

/** Yearly growth multiple in training compute, from a straight-line fit on the log scale. */
function yearlyGrowth(models: AiModel[]): number {
  const points = models.map((m) => [
    Date.parse(m.date) / (365.25 * 24 * 3600 * 1000),
    Math.log10(m.compute),
  ]);
  const mean = (i: number) => points.reduce((sum, p) => sum + p[i], 0) / points.length;
  const [mx, my] = [mean(0), mean(1)];
  const slope =
    points.reduce((sum, [x, y]) => sum + (x - mx) * (y - my), 0) /
    points.reduce((sum, [x]) => sum + (x - mx) ** 2, 0);
  return 10 ** slope;
}

export default async function ModelTraining() {
  const data = await fetchSignalMetadata<AiModelData>("ai_model_training_compute");
  if (!data || data.models.length === 0) {
    return (
      <p className="card p-6 text-sm text-ink-3 lg:last:odd:col-span-2">
        Unable to load the AI model data right now. Please check back shortly.
      </p>
    );
  }

  const { models, recent_total: total, recent_with_compute: known } = data;
  const largest = models.reduce((a, b) => (b.compute > a.compute ? b : a));
  const baseline = models.find((m) => m.name === BASELINE);
  const priced = models.filter((m) => m.cost !== undefined);
  const costliest = priced.length
    ? priced.reduce((a, b) => ((b.cost ?? 0) > (a.cost ?? 0) ? b : a))
    : null;
  const growth = yearlyGrowth(models.filter((m) => m.frontier));
  const firstYear = models[0].date.slice(0, 4);

  const multiple = baseline && Number((largest.compute / baseline.compute).toPrecision(1));
  const comparison =
    baseline && multiple && multiple > 1
      ? `, about ${multiple.toLocaleString("en-US")} times as much as GPT-3 in ${baseline.date.slice(0, 4)}`
      : "";

  return (
    <ModelScatterCard
      title="Training larger and more capable models"
      what={
        <>
          The largest known training run, {largest.name} ({formatMonth(largest.date)}), used an
          estimated <Flop value={largest.compute} />
          {comparison}. Many recent models are missing: Epoch AI has a compute estimate for only{" "}
          {known} of the {total} notable models released in the past year.
        </>
      }
      models={models}
      labels={{ ...LANDMARKS, [largest.name]: largest.name }}
      notes={chartNotes(
        [
          `Compute used by the largest models has grown about ${growth.toFixed(1)} times a year since ${firstYear}. That is what drives demand for chips, data centres and power, and the hyperscaler capex below.`,
          ...(costliest
            ? [
                `Few companies can afford to compete at the top. The most expensive run with an estimate, ${costliest.name}, cost about $${formatCount(costliest.cost ?? 0)} in compute alone.`,
              ]
            : []),
          "Bigger is not the only route. Many models are trained with far less compute than the leaders, and better data and methods let smaller models catch up with older, larger ones.",
        ],
        [
          "Watch whether the next record run keeps to the trend. A long gap would suggest that cost, power or chip supply is starting to bind.",
          "Watch how much labs disclose. The fewer estimates there are for leading models, the less this chart says about the frontier.",
          "The narrative weakens if models keep improving while the largest training runs stop growing, because progress would then be coming from efficiency or from compute used after training.",
        ],
        [
          "Scaling laws: a model's performance improves predictably with more compute, data and parameters, but each further gain takes a multiple of the compute. That is why the axis is logarithmic, with each labelled step 100 times the last.",
          "Compute figures are Epoch AI's estimates, and some are speculative. Cost covers compute for the training run in 2023 dollars, not staff or earlier experiments.",
        ],
      )}
      source={{
        label: "Epoch AI, Data on AI models (CC BY)",
        href: "https://epoch.ai/data/ai-models",
      }}
    />
  );
}
