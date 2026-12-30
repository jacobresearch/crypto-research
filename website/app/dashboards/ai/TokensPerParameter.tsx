import TokensScatterCard from "@/components/TokensScatterCard";
import { tokensPerParameter, type AiModelData } from "@/lib/aiModels";
import { formatCount } from "@/lib/format";
import { fetchSignalMetadata } from "@/lib/market";
import { chartNotes } from "@/lib/notes";

/** DeepMind's 2022 Chinchilla study: the best ratio for a fixed training budget. */
const CHINCHILLA = 20;
/** Below this, a dataset was almost certainly not counted in tokens. */
const MIN_PLAUSIBLE_RATIO = 0.01;
/** A year needs this many models for its median to count. */
const MIN_MODELS_A_YEAR = 8;

const LANDMARKS: Record<string, string> = {
  "GPT-3 175B (davinci)": "GPT-3",
  "Llama 3-70B": "Llama 3 70B",
};

function median(values: number[]): number {
  const sorted = [...values].sort((a, b) => a - b);
  const mid = Math.floor(sorted.length / 2);
  return sorted.length % 2 ? sorted[mid] : (sorted[mid - 1] + sorted[mid]) / 2;
}

const ratioText = (value: number) => Number(value.toPrecision(2)).toLocaleString("en-US");

export default async function TokensPerParameter() {
  const data = await fetchSignalMetadata<AiModelData>("ai_model_training_compute");
  const withRatio = (data?.models ?? []).filter((m) => tokensPerParameter(m) !== undefined);
  const models = withRatio.filter((m) => (tokensPerParameter(m) as number) >= MIN_PLAUSIBLE_RATIO);
  const implausible = withRatio.length - models.length;

  const byYear = new Map<number, number[]>();
  for (const m of models) {
    const year = Number(m.date.slice(0, 4));
    byYear.set(year, [...(byYear.get(year) ?? []), tokensPerParameter(m) as number]);
  }
  const years = [...byYear.keys()].filter((y) => byYear.get(y)!.length >= MIN_MODELS_A_YEAR).sort();
  if (years.length < 2) {
    return (
      <p className="card p-6 text-sm text-ink-3 lg:last:odd:col-span-2">
        Unable to load the AI model data right now. Please check back shortly.
      </p>
    );
  }

  const [firstYear, lastYear] = [years[0], years[years.length - 1]];
  const firstMedian = median(byYear.get(firstYear)!);
  const lastMedian = median(byYear.get(lastYear)!);
  const recent = models.filter((m) => Number(m.date.slice(0, 4)) === lastYear);
  const aboveChinchilla = Math.round(
    (recent.filter((m) => (tokensPerParameter(m) ?? 0) > CHINCHILLA).length / recent.length) * 100,
  );
  const largestData = models.reduce((a, b) => ((b.dataset ?? 0) > (a.dataset ?? 0) ? b : a));

  return (
    <TokensScatterCard
      title="Training on more data per parameter"
      what={`The median language model released in ${lastYear} was trained on ${ratioText(lastMedian)} tokens for each parameter, against ${ratioText(firstMedian)} in ${firstYear}. ${aboveChinchilla}% of ${lastYear}'s models go past the ${CHINCHILLA} that DeepMind's Chinchilla study found best for a fixed training budget.`}
      models={models}
      labels={LANDMARKS}
      reference={{ y: CHINCHILLA, label: `Chinchilla ratio (${CHINCHILLA})` }}
      notes={chartNotes(
        [
          "Training past the Chinchilla ratio costs more compute up front but gives a smaller model of the same quality, and a smaller model is cheaper every time it answers a question. As AI use grows, running costs matter more than training costs.",
          `That makes data the scarce input. The largest training set on record is ${formatCount(largestData.dataset ?? 0)} tokens (${largestData.name}).`,
          "Quality is a lever alongside quantity. Studies such as DataComp-LM (2024) found that filtering the same raw web text in different ways changes how good the resulting model is.",
        ],
        [
          "Watch training set sizes against the stock of public human text. Epoch AI has estimated it could be fully used between 2026 and 2032 at current rates.",
          "Watch for synthetic data: text written by models to train other models. It is the main way around the limit, if quality holds.",
          "The narrative weakens if the ratio stops rising, which would suggest labs are running short of good data or that the trade-off has shifted back to larger models.",
        ],
        [
          `Tokens per parameter: training set size in tokens (pieces of words) ÷ the model's parameters. Only language models with both figures and a published training compute count${implausible ? `, and ${implausible} with ratios below ${MIN_PLAUSIBLE_RATIO}, whose datasets were probably not counted in tokens, are left out` : ""}.`,
          "Parameter counts are as Epoch AI records them. For some newer designs (mixture-of-experts), only part of the model is used for each token, so the ratio per active parameter is higher still.",
        ],
      )}
      source={{
        label: "Epoch AI, Data on AI models (CC BY)",
        href: "https://epoch.ai/data/ai-models",
      }}
    />
  );
}
