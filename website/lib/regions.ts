import type { NarrativeLine } from "@/components/NarrativeCard";
import { fetchSignalPoints } from "@/lib/market";

// Regions used on the Macro narrative cards. Each keeps its colour on all charts. `inText` is how the name reads mid-sentence.
const REGIONS = [
  { code: "jpn", name: "Japan", inText: "Japan", color: "var(--chart-1)" },
  { code: "euu", name: "European Union", inText: "the EU", color: "var(--chart-2)" },
  { code: "kor", name: "South Korea", inText: "South Korea", color: "var(--chart-3)" },
  { code: "usa", name: "United States", inText: "the US", color: "var(--chart-4)" },
  { code: "chn", name: "China", inText: "China", color: "var(--chart-5)" },
  { code: "wld", name: "World", inText: "the world", color: "var(--ink)", strong: true },
  { code: "ind", name: "India", inText: "India", color: "var(--chart-6)" },
  { code: "oecd", name: "OECD average", inText: "the OECD", color: "var(--ink)", strong: true },
  { code: "fra", name: "France", inText: "France", color: "var(--chart-7)" },
  { code: "ita", name: "Italy", inText: "Italy", color: "var(--chart-8)" },
  { code: "deu", name: "Germany", inText: "Germany", color: "var(--chart-9)" },
];

const WORLD_BANK_REGIONS = ["jpn", "euu", "kor", "usa", "chn", "wld", "ind"];

export type RegionPoint = { year: number; value: number; metadata: Record<string, unknown> };
export type Region = (typeof REGIONS)[number] & { data: RegionPoint[] };

/** One yearly series per region, from signals named `<prefix>_<code>`. */
export function loadRegions(prefix: string, codes = WORLD_BANK_REGIONS): Promise<Region[]> {
  return Promise.all(
    REGIONS.filter((r) => codes.includes(r.code)).map(async (region) => {
      const points = await fetchSignalPoints(`${prefix}_${region.code}`, "1960-01-01");
      return {
        ...region,
        data: points.map((p) => ({
          year: Number(p.date.slice(0, 4)),
          value: p.value,
          metadata: p.metadata,
        })),
      };
    }),
  );
}

/** Countries report at different speeds: stop at the last year all of them have. */
export function toCommonYear(regions: Region[]) {
  const lastYear = Math.min(...regions.map((r) => r.data.at(-1)?.year ?? 0));
  const trimmed = regions.map((r) => ({ ...r, data: r.data.filter((d) => d.year <= lastYear) }));
  const valueIn = (code: string, year: number) =>
    trimmed.find((r) => r.code === code)?.data.find((d) => d.year === year)?.value;
  return { regions: trimmed, lastYear, valueIn };
}

/** Chart lines, highest latest value first so the legend matches the chart. */
export function regionLines(regions: Region[]): NarrativeLine[] {
  return regions
    .map(({ name, color, strong, data }) => ({
      name,
      color,
      strong,
      data: data.map(({ year, value }) => ({ year, value })),
    }))
    .sort((a, b) => (b.data.at(-1)?.value ?? 0) - (a.data.at(-1)?.value ?? 0));
}
