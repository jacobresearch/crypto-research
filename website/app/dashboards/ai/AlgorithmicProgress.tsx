import Flop from "@/components/Flop";
import FrontierCard from "@/components/FrontierCard";
import {
  frontier,
  frontierRows,
  halvingMonths,
  monthsBetween,
  type BenchmarkData,
} from "@/lib/aiBenchmarks";
import { formatMonth } from "@/lib/format";
import { fetchSignalMetadata } from "@/lib/market";
import { chartNotes } from "@/lib/notes";

/** Score thresholds, lowest first, with their validated blue steps. */
const THRESHOLDS: [string, number, string][] = [
  ["50%", 0.5, "var(--ord-1)"],
  ["60%", 0.6, "var(--ord-2)"],
  ["70%", 0.7, "var(--ord-3)"],
  ["80%", 0.8, "var(--ord-4)"],
];
/** The headline threshold must have been reached at least this long ago. */
const MIN_HISTORY_MONTHS = 12;

/** "Claude 3.5 Sonnet (Jun 2024)" as "Claude 3.5 Sonnet", where the sentence gives the date. */
const undated = (name: string) => name.replace(/ \([A-Z][a-z]{2} \d{4}\)$/, "");

const fallText = (fall: number) =>
  fall >= 10 ? `about ${Math.round(fall)} times` : `${fall.toFixed(1)} times`;

export default async function AlgorithmicProgress() {
  const data = await fetchSignalMetadata<BenchmarkData>("ai_benchmark_gpqa_compute");
  const models = data?.models ?? [];
  const asOf = data?.as_of ?? "";
  const frontiers = Object.fromEntries(
    THRESHOLDS.map(([label, score]) => [label, frontier(models, score)]),
  );
  const reached = THRESHOLDS.filter(([label]) => frontiers[label].length > 0);
  // The highest score with a year or more of history and a fall since.
  const headline = [...reached]
    .reverse()
    .find(
      ([label]) =>
        monthsBetween(frontiers[label][0].date, asOf) >= MIN_HISTORY_MONTHS &&
        halvingMonths(frontiers[label], asOf) !== undefined,
    );
  if (!data || !headline) {
    return (
      <p className="card p-6 text-sm text-ink-3 lg:last:odd:col-span-2">
        Unable to load the AI benchmark data right now. Please check back shortly.
      </p>
    );
  }

  const steps = frontiers[headline[0]];
  const [pioneer, holder] = [steps[0], steps[steps.length - 1]];
  const halving = halvingMonths(steps, asOf) ?? 0;
  // A second example for the notes: the highest line, or the lowest if that is the headline.
  const [exampleLabel] =
    reached[reached.length - 1][0] === headline[0] ? reached[0] : reached[reached.length - 1];
  const exampleSteps = frontiers[exampleLabel];
  const exampleFall = exampleSteps[0].compute / exampleSteps[exampleSteps.length - 1].compute;
  const best = models.reduce((a, b) => (b.score > a.score ? b : a));
  const colors = Object.fromEntries(reached.map(([label, , color]) => [label, color]));

  return (
    <FrontierCard
      title="Improving algorithms and data quality"
      what={
        <>
          The least training compute needed to score {headline[0]} on GPQA Diamond, a test of
          hard science questions, has fallen {fallText(pioneer.compute / holder.compute)} since{" "}
          {undated(pioneer.name)} first reached it in {formatMonth(pioneer.date)}. {holder.name} now does it
          with <Flop value={holder.compute} />: a halving every {Math.round(halving)} months.
        </>
      }
      unitLabel="Least training compute of any model reaching each score, in FLOP, log scale"
      rows={frontierRows(
        Object.fromEntries(reached.map(([label]) => [label, frontiers[label]])),
        asOf,
      )}
      colors={colors}
      notes={chartNotes(
        [
          `That is faster than the eight months a 2024 Epoch AI study found for language models from 2012 to 2023. Not all of it is better algorithms: small models now learn from larger ones (distillation), get far more training after pre-training, and often reason at length before answering. The compute used while answering is not counted here.`,
          `Each new level is reached first by a large model and then matched by much smaller ones: ${undated(exampleSteps[0].name)} first scored ${exampleLabel} in ${formatMonth(exampleSteps[0].date)}${exampleSteps.length > 1 ? `, and ${exampleSteps[exampleSteps.length - 1].name} now does it with ${fallText(exampleFall)} less compute` : ""}.`,
          "Cheaper capability spreads it. Smaller models cost less to run, so scores that needed a frontier model a year ago are within reach of far more users and companies.",
        ],
        [
          "Watch how quickly each new line falls after it first appears. A slower fall would mean the gains from smaller, better-trained models are running out.",
          `Watch for a harder test. The best model now scores ${Math.round(best.score * 100)}% (${best.name}), so GPQA Diamond is nearly used up as a measure of the frontier.`,
          "The narrative weakens if the lines flatten for a year or more: progress would then depend on ever more compute, not on doing more with it.",
        ],
        [
          `Each line is the lowest training compute of any model scoring at least that share on GPQA Diamond, in Epoch AI's own runs. A dot marks a new model setting the low. Guessing scores 25%.`,
          `Only the ${models.length} models with a published training compute figure count, which leaves out most closed models, so the true low may be lower. Some fine-tuned models list only their fine-tuning compute and are left out too.`,
          "The 2024 study, Ho et al., Algorithmic progress in language models, estimated that the compute needed for a fixed performance halved about every 8 months (95% interval roughly 5 to 14), using text prediction accuracy rather than a benchmark.",
        ],
      )}
      source={{
        label: "Epoch AI, Benchmarking Hub (CC BY)",
        href: "https://epoch.ai/benchmarks",
      }}
    />
  );
}
