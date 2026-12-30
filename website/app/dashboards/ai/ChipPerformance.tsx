import ChipScatterCard from "@/components/ChipScatterCard";
import { performancePerWatt, type AiChip, type AiChipData } from "@/lib/aiChips";
import { formatMonth } from "@/lib/format";
import { fetchSignalMetadata } from "@/lib/market";
import { chartNotes } from "@/lib/notes";

const BASE_YEAR = 2017;
/** Efficiency gains are measured from the best chip released by the end of this year. */
const COMPARE_YEAR = 2022;

const LANDMARKS: Record<string, string> = {
  "NVIDIA Tesla V100 SXM2": "V100",
  "NVIDIA A100": "A100",
  "NVIDIA H100 SXM5 80GB": "H100",
};

function best(chips: AiChip[], score: (c: AiChip) => number | undefined): AiChip | undefined {
  return chips
    .filter((c) => score(c) !== undefined)
    .sort((a, b) => (score(b) ?? 0) - (score(a) ?? 0))[0];
}

export default async function ChipPerformance() {
  const chips = (await fetchSignalMetadata<AiChipData>("ai_chip_performance"))?.chips ?? [];
  const releasedBy = (year: number) => chips.filter((c) => Number(c.date.slice(0, 4)) <= year);

  const fastest = best(chips, (c) => c.performance);
  const firstFastest = best(releasedBy(BASE_YEAR), (c) => c.performance);
  const efficient = best(chips, performancePerWatt);
  const compareEfficient = best(releasedBy(COMPARE_YEAR), performancePerWatt);
  const hungriest = best(chips, (c) => c.power);
  const firstHungriest = best(releasedBy(BASE_YEAR), (c) => c.power);

  if (
    !fastest ||
    !firstFastest ||
    !efficient ||
    !compareEfficient ||
    !hungriest?.power ||
    !firstHungriest?.power
  ) {
    return (
      <p className="card p-6 text-sm text-ink-3 lg:last:odd:col-span-2">
        Unable to load the AI chip data right now. Please check back shortly.
      </p>
    );
  }

  const tflops = (c: AiChip) => Math.round(c.performance / 1e12).toLocaleString("en-US");
  const perWatt = (c: AiChip) => (performancePerWatt(c) ?? 0).toFixed(1);
  const speedup = Math.round(fastest.performance / firstFastest.performance);
  const efficiencyGain =
    ((performancePerWatt(efficient) ?? 0) / (performancePerWatt(compareEfficient) ?? 1) - 1) * 100;
  const slow = efficiencyGain < 50;

  return (
    <ChipScatterCard
      title="Developing better semiconductor architectures"
      what={`The most powerful AI chip now reaches ${tflops(fastest)} TFLOP/s at 16-bit precision (${fastest.name}, ${formatMonth(fastest.date)}), about ${speedup} times the best of ${BASE_YEAR}. Performance per watt has ${slow ? "barely moved" : "also improved"} since ${COMPARE_YEAR}: the best chip then managed ${perWatt(compareEfficient)} TFLOP/s per watt, and the best now manages ${perWatt(efficient)}.`}
      chips={chips}
      labels={{ ...LANDMARKS, [fastest.name]: fastest.name.replace(/^(AMD Instinct|NVIDIA|Google) /, "") }}
      notes={chartNotes(
        [
          `More performance is coming with more power. The highest-rated chip draws ${hungriest.power.toLocaleString("en-US")} W (${hungriest.name}), against ${firstHungriest.power.toLocaleString("en-US")} W in ${BASE_YEAR}. That raises the need for electricity, cooling and new data centres.`,
          ...(slow
            ? [
                "With 16-bit efficiency nearly flat, chip makers are finding gains elsewhere: lower-precision formats such as 8-bit and 4-bit, faster memory, and linking more chips together.",
              ]
            : []),
          "NVIDIA has real competition on specifications from AMD and from chips Google and Amazon design for themselves. Software and supply still decide much of what gets bought.",
        ],
        [
          "Watch performance per watt at the same precision. Headline claims often compare a new chip at 4-bit with an old one at 16-bit.",
          "Watch memory bandwidth. Running large models is often limited by how fast data reaches the chip, not by peak performance.",
          "The narrative weakens if efficiency stays flat, because growth would then depend on more chips and more power, not on better designs.",
        ],
        [
          "Performance per watt: peak 16-bit performance (FP16 or BF16) ÷ rated power. Every chip is measured at the same precision, so chips that only publish other formats are left out.",
          "These are peak specifications, and real workloads reach less. Google does not publish power figures for several of its chips, so those are estimates and are marked in the tooltip.",
        ],
      )}
      source={{
        label: "Epoch AI, Data on machine learning hardware (CC BY)",
        href: "https://epoch.ai/data/machine-learning-hardware",
      }}
    />
  );
}
