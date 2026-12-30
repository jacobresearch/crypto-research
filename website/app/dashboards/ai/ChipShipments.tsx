import ChipShipmentsCard, { type QuarterRow } from "@/components/ChipShipmentsCard";
import { formatH100e, type ChipQuarter, type ChipSalesData } from "@/lib/aiChipSales";
import { OTHER } from "@/lib/format";
import { fetchSignalMetadata } from "@/lib/market";
import { chartNotes } from "@/lib/notes";

// Bottom of the stack first. Colours match the chip performance chart.
const MAKER_COLORS: Record<string, string> = {
  NVIDIA: "var(--chart-1)",
  Google: "var(--chart-2)",
  AMD: "var(--chart-8)",
  Amazon: "var(--chart-4)",
  Huawei: "var(--chart-7)",
  Cambricon: "var(--chart-9)",
};
const CHINESE = ["Huawei", "Cambricon"];

const share = (q: ChipQuarter, makers: string[]) =>
  Math.round((makers.reduce((s, m) => s + (q.makers[m] ?? 0), 0) / q.total) * 100);

const yearEarlier = (quarters: ChipQuarter[], q: ChipQuarter) =>
  quarters.find((p) => p.start === `${Number(q.start.slice(0, 4)) - 1}${q.start.slice(4)}`);

export default async function ChipShipments() {
  const data = await fetchSignalMetadata<ChipSalesData>("ai_chip_shipments");
  const quarters = data?.quarters ?? [];
  const full = quarters.filter((q) => !q.partial);
  const latest = full[full.length - 1];
  const before = latest && yearEarlier(quarters, latest);
  if (!latest || !before) {
    return (
      <p className="card p-6 text-sm text-ink-3 lg:last:odd:col-span-2">
        Unable to load the AI chip shipment data right now. Please check back shortly.
      </p>
    );
  }

  // Makers without a colour go into a grey "Other" at the top of the stack.
  const known = (m: string) => m in MAKER_COLORS;
  const hasOther = quarters.some((q) => Object.keys(q.makers).some((m) => !known(m)));
  const colors = hasOther ? { ...MAKER_COLORS, [OTHER]: "var(--ink-4)" } : MAKER_COLORS;
  const rows: QuarterRow[] = quarters.map((q) => {
    const row: QuarterRow = { name: q.name, total: q.total, partial: q.partial };
    for (const [maker, h100e] of Object.entries(q.makers)) {
      const group = known(maker) ? maker : OTHER;
      row[group] = ((row[group] as number | undefined) ?? 0) + h100e;
    }
    return row;
  });

  const growth = latest.total / before.total;
  const sinceStart = quarters.reduce((s, q) => s + q.total, 0);
  const firstYear = quarters[0].start.slice(0, 4);
  const pastYear = quarters
    .filter((q) => q.start > before.start && q.start <= latest.start)
    .reduce((s, q) => s + q.total, 0);
  const nvidiaNow = share(latest, ["NVIDIA"]);
  const nvidiaBefore = share(before, ["NVIDIA"]);
  const custom = ["Google", "Amazon"];
  const customNow = share(latest, custom);
  const customBefore = share(before, custom);
  const chinaNow = share(latest, CHINESE);
  const firstQuarter = (maker: string) => quarters.find((q) => maker in q.makers)?.name;
  const lateStarters = Object.keys(MAKER_COLORS)
    .map((m) => [m, firstQuarter(m)] as const)
    .filter(([, first]) => first && first !== quarters[0].name);
  const partials = quarters.filter((q) => q.partial).map((q) => q.name);

  return (
    <ChipShipmentsCard
      title="AI accelerator shipments"
      what={`Chips shipped in ${latest.name} added ${formatH100e(latest.total)} H100-equivalents of computing capacity, ${growth.toFixed(1)} times ${before.name}. At least ${formatH100e(sinceStart)} have shipped since ${firstYear}, ${Math.round((pastYear / sinceStart) * 100)}% of them in the four quarters to ${latest.name}.`}
      unitLabel="New computing capacity a quarter, in H100-equivalents (M = million). Faded bars are partial."
      rows={rows}
      colors={colors}
      notes={chartNotes(
        [
          `NVIDIA still supplies most of the new capacity, ${nvidiaNow}% in ${latest.name} against ${nvidiaBefore}% a year earlier.`,
          `Chips the cloud companies design themselves are ${customNow > customBefore ? "gaining ground" : "holding their place"}: Google's TPUs and Amazon's Trainium made ${customNow}% of ${latest.name}'s capacity, from ${customBefore}% a year earlier. Each one bought is a chip not bought from NVIDIA.`,
          `Chinese chips from Huawei and Cambricon made ${chinaNow}% of ${latest.name}'s capacity. US export controls keep the most powerful chips out of China, and domestic output has not filled the gap.`,
        ],
        [
          "Watch NVIDIA's quarterly results: it is the largest share by far, and its figures arrive first, so they set the direction for each new quarter.",
          "Watch the share of custom chips. If TPUs and Trainium keep gaining, pricing power moves from NVIDIA to the cloud companies.",
          "The narrative weakens if shipments stop growing year on year, because the data centres in the next section would then be built faster than chips arrive to fill them.",
        ],
        [
          "H100-equivalent (H100e): a chip's peak dense 8-bit operations a second divided by an NVIDIA H100's, so chips of different generations add up to one figure. It is a measure on paper, not of real-world speed.",
          `Epoch estimates these from company filings, disclosures and analyst coverage, and most ranges span about a factor of two. Coverage starts in ${firstYear}${lateStarters.length ? `; ${lateStarters.map(([m, first]) => `${m} from ${first}`).join(", ")}` : ""}.`,
          `Partial quarters (${partials.join(", ")}) are faded: some makers' figures are not in yet, or Epoch counts only part of the quarter because a company's fiscal quarters do not match the calendar.`,
        ],
      )}
      source={{
        label: "Epoch AI, Data on AI chip sales (CC BY)",
        href: "https://epoch.ai/data/ai-chip-sales",
      }}
    />
  );
}
