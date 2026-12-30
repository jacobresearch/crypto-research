import CapacityAreaCard from "@/components/CapacityAreaCard";
import {
  cumulativePowerRows,
  MAKER_COLORS,
  type ChipQuarter,
  type ChipSalesData,
} from "@/lib/aiChipSales";
import { formatMw, type AiDataCenterData } from "@/lib/aiDataCenters";
import { OTHER } from "@/lib/format";
import { fetchSignalMetadata } from "@/lib/market";
import { chartNotes } from "@/lib/notes";

const HOURS_A_YEAR = 8760;

const sum = (values: Record<string, number> = {}) =>
  Object.values(values).reduce((a, b) => a + b, 0);

/** Computing capacity per MW of rated power, for one quarter's shipments. */
const h100ePerMw = (q: ChipQuarter) => q.total / sum(q.power);

export default async function AiEnergy() {
  const [sales, centres] = await Promise.all([
    fetchSignalMetadata<ChipSalesData>("ai_chip_shipments"),
    fetchSignalMetadata<AiDataCenterData>("ai_data_center_capacity"),
  ]);
  const quarters = sales?.quarters ?? [];
  const full = quarters.filter((q) => !q.partial && sum(q.power) > 0);
  const latest = full[full.length - 1];
  const before =
    latest &&
    full.find((q) => q.start === `${Number(latest.start.slice(0, 4)) - 1}${latest.start.slice(4)}`);
  if (!latest || !before) {
    return (
      <p className="card p-6 text-sm text-ink-3 lg:last:odd:col-span-2">
        Unable to load the AI chip power data right now. Please check back shortly.
      </p>
    );
  }

  const hasOther = quarters.some((q) => Object.keys(q.power ?? {}).some((m) => !(m in MAKER_COLORS)));
  const colors = hasOther ? { ...MAKER_COLORS, [OTHER]: "var(--ink-4)" } : MAKER_COLORS;
  const rows = cumulativePowerRows(quarters, Object.keys(colors), OTHER, latest);

  const shippedTo = (q: ChipQuarter) =>
    quarters.filter((p) => p.start <= q.start).reduce((s, p) => s + sum(p.power), 0);
  const now = shippedTo(latest);
  const yearAgo = shippedTo(before);
  const twh = (now * HOURS_A_YEAR) / 1e6;
  const firstYear = quarters[0].start.slice(0, 4);
  const efficiencyGain = Math.round((h100ePerMw(latest) / h100ePerMw(before) - 1) * 100);
  const shipmentGrowth = latest.total / before.total;
  const counted = quarters.filter((q) => q.start <= latest.start);
  const nvidiaPower = Math.round(
    (counted.reduce((s, q) => s + (q.power?.NVIDIA ?? 0), 0) / now) * 100,
  );
  const nvidiaCompute = Math.round(
    (counted.reduce((s, q) => s + (q.makers.NVIDIA ?? 0), 0) /
      counted.reduce((s, q) => s + q.total, 0)) *
      100,
  );
  // Slow: efficiency gains under half the growth in shipments.
  const slow = efficiencyGain < ((shipmentGrowth - 1) * 100) / 2;

  // Cooling and other overheads, from the data centres Epoch tracks.
  const sites = (centres?.centres ?? []).filter((c) => c.power > 0 && c.facility);
  const itPower = sites.reduce((s, c) => s + c.power, 0);
  const facilityPower = sites.reduce((s, c) => s + (c.facility ?? 0), 0);
  const overhead = itPower > 0 ? Math.round((facilityPower / itPower - 1) * 100) : undefined;

  return (
    <CapacityAreaCard
      title="Energy needed for AI"
      what={`The AI chips shipped since ${firstYear} are rated to draw ${formatMw(now)}, up from ${formatMw(yearAgo)} a year earlier. Run at full power all year, that is about ${Math.round(twh).toLocaleString("en-US")} TWh of electricity, before the servers, networking and cooling around them.`}
      unitLabel={`Combined rated power of AI chips shipped since ${firstYear}, in MW, to ${latest.name}`}
      rows={rows}
      colors={colors}
      curve="linear"
      notes={chartNotes(
        [
          overhead === undefined
            ? "The chips are only part of the load. Servers, memory and networking add to it, and cooling and power conversion add more on top."
            : `The chips are only part of the load. Servers, memory and networking add to it, and cooling and power conversion add more: the data centres Epoch tracks draw ${formatMw(facilityPower)} in all, ${overhead}% more than their IT equipment.`,
          `${slow ? "Efficiency is not keeping up with volume" : "Efficiency is helping"}. Chips shipped in ${latest.name} deliver ${efficiencyGain}% more computing per watt than those shipped a year earlier, while shipments grew ${shipmentGrowth.toFixed(1)} times${slow ? ", so power demand rises almost as fast as computing" : ""}.`,
          `NVIDIA chips account for ${nvidiaPower}% of the power drawn and ${nvidiaCompute}% of the computing capacity shipped since ${firstYear}.`,
        ],
        [
          "Watch grid connections and power deals. Utilities' queues for new connections, on-site gas turbines and nuclear agreements decide where chips can be switched on.",
          "Watch computing per watt. A jump in chip efficiency would slow the growth in power demand; the Semiconductors charts above show whether one is coming.",
          "The narrative weakens if chips arrive faster than power does: they would sit idle waiting for a connection, and orders would slow.",
        ],
        [
          "Rated power (TDP): the most a chip is designed to draw. Average use is lower, so the TWh figure (MW × 8,760 hours) is a ceiling for the chips alone.",
          `The running total assumes every chip shipped since ${firstYear} is still in use. Older chips are retired after a few years, so the real figure for chips in service is somewhat lower. Quarters still being counted are left out.`,
          "Chip figures cover AI chips sold worldwide. The overhead figure comes from the largest AI data centres Epoch tracks, and smaller or older sites may run less efficiently.",
        ],
      )}
      source={{
        label: "Epoch AI, Data on AI chip sales and Data on AI data centers (CC BY)",
        href: "https://epoch.ai/data/ai-chip-sales",
      }}
    />
  );
}
