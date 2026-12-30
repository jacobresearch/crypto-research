import EffortStripCard from "@/components/EffortStripCard";
import { gain, median, tested, type Band, type EffortData, type EffortModel } from "@/lib/aiReasoning";
import { fetchSignalMetadata } from "@/lib/market";
import { chartNotes } from "@/lib/notes";

const BENCHMARKS = [
  {
    key: "aime",
    label: "Maths (AIME)",
    unitLabel: "Share of AIME-style maths problems solved, by effort setting",
  },
  {
    key: "gpqa",
    label: "Science (GPQA Diamond)",
    unitLabel: "Share of GPQA Diamond science questions right, by effort setting",
  },
];
/** A drop of at least this much at the highest setting counts as reasoning backfiring. */
const BACKFIRE = 0.02;

const points = (share: number) => Math.round(share * 100);
const scoresOn = (models: EffortModel[], key: string) =>
  models.flatMap((m) => (m.scores[key] ? [{ model: m, scores: m.scores[key] }] : []));

/** Median points gained between two bands, over models tested at both. */
function stepGain(rows: ReturnType<typeof scoresOn>, from: Band, to: Band): number | undefined {
  const gains = rows.flatMap(({ scores }) =>
    scores[from] && scores[to] ? [scores[to]![1] - scores[from]![1]] : [],
  );
  return gains.length >= 5 ? median(gains) : undefined;
}

export default async function ReasoningEffort() {
  const data = await fetchSignalMetadata<EffortData>("ai_reasoning_effort");
  const models = data?.models ?? [];
  const aime = scoresOn(models, "aime");
  const gpqa = scoresOn(models, "gpqa");
  if (aime.length < 5 || gpqa.length < 5) {
    return (
      <p className="card p-6 text-sm text-ink-3 lg:last:odd:col-span-2">
        Unable to load the AI reasoning data right now. Please check back shortly.
      </p>
    );
  }

  const aimeGain = median(aime.map((r) => gain(r.scores)));
  const gpqaGain = median(gpqa.map((r) => gain(r.scores)));
  const biggest = aime.reduce((a, b) => (gain(b.scores) > gain(a.scores) ? b : a));
  const [biggestLow, biggestHigh] = [tested(biggest.scores)[0], tested(biggest.scores).slice(-1)[0]];
  const backfired = [...aime, ...gpqa]
    .filter(({ scores }) => {
      const t = tested(scores);
      const top = t[t.length - 1].score;
      return t.slice(0, -1).some((p) => p.score - top >= BACKFIRE);
    })
    .map((r) => r.model.name);
  const backfiredNames = [...new Set(backfired)];
  const firstStep = stepGain(aime, "off", "low");
  const lastStep = stepGain(aime, "medium", "highest");
  const nearFull = aime.filter(({ scores }) => (scores.highest?.[1] ?? 0) >= 0.98).length;

  return (
    <EffortStripCard
      title="Allocating additional compute to reasoning"
      what={`Letting a model reason for longer before it answers raises its score on AIME-style maths problems by a median of ${points(aimeGain)} points, from its lowest effort setting to its highest, across the ${aime.length} models Epoch AI has tested at several settings. ${biggest.model.name} goes from ${points(biggestLow.score)}% to ${points(biggestHigh.score)}%.`}
      models={models}
      benchmarks={BENCHMARKS}
      notes={chartNotes(
        [
          "This is test-time compute scaling: a second way to make models better, alongside training larger ones. The same model gets more capable by spending more computation on each answer.",
          `Gains are largest where answers can be worked out step by step. On GPQA Diamond's science questions, which lean more on knowledge, the median gain is ${points(gpqaGain)} points against ${points(aimeGain)} on maths.`,
          "It moves spending from training to use. Every answer at a high setting costs more and takes longer, so demand for chips and power (see Semiconductors and Energy) grows with how much AI is used, not only with training runs.",
          ...(backfiredNames.length
            ? [
                `More is not always better: ${backfiredNames.join(", ")} scored lower at the highest setting tested than at a lower one.`,
              ]
            : []),
        ],
        [
          firstStep !== undefined && lastStep !== undefined
            ? `Watch the gains at the top settings. On maths, the median model gains ${points(firstStep)} points from off to low but ${points(lastStep)} from medium to the highest setting, so each extra step buys less.`
            : "Watch the gains at the top settings: if each extra step buys less, there is a limit to how far longer reasoning can go.",
          `Watch for harder tests. ${nearFull} of the ${aime.length} models solve 98% or more of the maths problems at their highest setting, so ${nearFull * 3 >= aime.length ? "this test is nearly used up" : "the best models are close to its ceiling"}.`,
          "The narrative weakens if longer reasoning stops lifting scores on new, harder tests, or if its cost per answer stays too high for wide use.",
        ],
        [
          "Effort settings are each lab's own (OpenAI's none, minimal, low, medium, high and xhigh; others' max), so they are grouped into four bands: off or minimal, low, medium, and the highest setting tested. A band's dot is missing where the model was not tested at it.",
          "Scores are from Epoch AI's own runs, on OTIS Mock AIME 2024–2025 (problems in the style of the American Invitational Mathematics Examination) and GPQA Diamond (198 hard science questions, four answers each). Only models tested at three or more bands appear.",
          "This chart shows what extra reasoning buys, not what it costs. The tokens and time each setting uses are not in openly licensed data yet.",
        ],
      )}
      source={{
        label: "Epoch AI, Benchmarking Hub (CC BY)",
        href: "https://epoch.ai/benchmarks",
      }}
    />
  );
}
