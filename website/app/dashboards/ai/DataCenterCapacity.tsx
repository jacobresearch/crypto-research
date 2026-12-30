import CapacityAreaCard from "@/components/CapacityAreaCard";
import {
  capacityRows,
  formatMw,
  OTHER,
  totalOn,
  type AiDataCenterData,
} from "@/lib/aiDataCenters";
import { formatMonth } from "@/lib/format";
import { fetchSignalMetadata } from "@/lib/market";
import { chartNotes } from "@/lib/notes";

const START = "2022-01-01";
/** Sites at least this size count as gigawatt-scale. */
const GIGAWATT = 1000;

// Bottom of the stack first. Google, Meta and xAI match the model training chart,
// Amazon the chip chart.
const COLORS = {
  Google: "var(--chart-2)",
  Meta: "var(--chart-3)",
  Amazon: "var(--chart-4)",
  Microsoft: "var(--chart-1)",
  xAI: "var(--chart-5)",
  Oracle: "var(--chart-8)",
  CoreWeave: "var(--chart-6)",
  [OTHER]: "var(--ink-4)",
};

const yearBefore = (day: string) => `${Number(day.slice(0, 4)) - 1}${day.slice(4)}`;

export default async function DataCenterCapacity() {
  const data = await fetchSignalMetadata<AiDataCenterData>("ai_data_center_capacity");
  const centres = data?.centres ?? [];
  if (!data || centres.length === 0) {
    return (
      <p className="card p-6 text-sm text-ink-3 lg:last:odd:col-span-2">
        Unable to load the AI data centre data right now. Please check back shortly.
      </p>
    );
  }

  const asOf = data.as_of;
  const thisYear = Number(asOf.slice(0, 4));
  const now = totalOn(centres, asOf);
  const yearAgo = totalOn(centres, yearBefore(asOf));
  const nextYearEnd = `${thisYear + 1}-12-31`;
  const nextYear = totalOn(centres, nextYearEnd);
  const growth = yearAgo > 0 ? now / yearAgo : 0;

  const largest = centres.reduce((a, b) => (b.power > a.power ? b : a));
  const gigawattNow = centres.filter((c) => c.power >= GIGAWATT).length;
  const gigawattNext = centres.filter(
    (c) => c.points.some(([d, mw]) => d <= nextYearEnd && mw >= GIGAWATT),
  ).length;
  const usShare = Math.round(
    (centres.filter((c) => c.country === "United States").reduce((s, c) => s + c.power, 0) / now) * 100,
  );
  const running = centres.filter((c) => c.power > 0).length;
  const namedOwners = Object.keys(COLORS).length - 1;
  const namedShare = Math.round(
    (centres.filter((c) => c.group !== OTHER).reduce((s, c) => s + c.power, 0) / now) * 100,
  );

  return (
    <CapacityAreaCard
      title="Increasing data-centre capacity"
      what={`The frontier AI data centres Epoch tracks now run ${formatMw(now)} of IT power, ${growth.toFixed(1)} times the ${formatMw(yearAgo)} of a year ago. Sites already under construction would take that to ${formatMw(nextYear)} by the end of ${thisYear + 1}.`}
      unitLabel="Operational IT power in MW, stacked by site owner"
      rows={capacityRows(centres, Object.keys(COLORS), START)}
      colors={COLORS}
      asOf={asOf}
      notes={chartNotes(
        [
          `Single sites have reached gigawatt scale, each drawing about as much as a large power station produces. The largest is ${largest.name}, owned by ${largest.org}, at ${formatMw(largest.power)}. ${gigawattNow} ${gigawattNow === 1 ? "site is" : "sites are"} at ${formatMw(GIGAWATT)} or more today, and ${gigawattNext} would be by the end of ${thisYear + 1}.`,
          `The build-out is concentrated: ${usShare}% of today's capacity is in the United States, and the ${namedOwners} owners named in the legend hold ${namedShare}% of it.`,
          "Electricity, not chips, is becoming the constraint. Faster chips draw more power each (see Semiconductors above), so every new generation needs more grid capacity, cooling and land.",
        ],
        [
          "Watch whether projected sites open on schedule. Each update shows whether the shaded projection is being met or pushed back.",
          "Watch power deals: grid connections, on-site gas turbines and nuclear agreements decide how fast new sites can switch on.",
          "The narrative weakens if projections slip or hyperscaler capex (below) slows, because capacity follows spending with a lag of one to two years.",
        ],
        [
          `IT power: what the chips, servers and networking draw. The whole facility uses more, because cooling and power conversion come on top. Coverage: the ${centres.length} largest AI data centres Epoch tracks (${running} running today), not every data centre in the world.`,
          `After ${formatMonth(asOf)} the chart shows Epoch's projections from construction progress and company plans. It flattens later on because few sites that far out are announced yet, not because building slows. Owner is who owns the site, which may not be the AI lab that uses it.`,
        ],
      )}
      source={{
        label: "Epoch AI, Data on AI data centers (CC BY)",
        href: "https://epoch.ai/data/ai-data-centers",
      }}
    />
  );
}
