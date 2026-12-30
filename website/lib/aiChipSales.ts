import { type CapacityRow } from "@/lib/aiDataCenters";

/** One calendar quarter of AI chip shipments from Epoch AI. */
export type ChipQuarter = {
  /** First day of the quarter, YYYY-MM-DD. */
  start: string;
  /** "Q2 2026". */
  name: string;
  /** New computing capacity in H100-equivalents, by chip maker. */
  makers: Record<string, number>;
  total: number;
  /** Combined rated power (TDP) of the chips shipped, in MW, by chip maker. */
  power?: Record<string, number>;
  /** Not every maker's figures are in, or Epoch counts only part of the quarter. */
  partial?: boolean;
};

export type ChipSalesData = { as_of: string; quarters: ChipQuarter[] };

/** Bottom of the stack first. Colours match the chip performance chart. */
export const MAKER_COLORS: Record<string, string> = {
  NVIDIA: "var(--chart-1)",
  Google: "var(--chart-2)",
  AMD: "var(--chart-8)",
  Amazon: "var(--chart-4)",
  Huawei: "var(--chart-7)",
  Cambricon: "var(--chart-9)",
};

/** 6.33e6 as "6.33 million", 245000 as "245,000". */
export function formatH100e(value: number): string {
  if (value >= 1e6) return `${Number((value / 1e6).toPrecision(3))} million`;
  return Number(value.toPrecision(3)).toLocaleString("en-US");
}

/** Last day of the quarter that starts on `start`, as a timestamp. */
const quarterEnd = (start: string) => {
  const d = new Date(`${start}T00:00:00Z`);
  return Date.UTC(d.getUTCFullYear(), d.getUTCMonth() + 3, 0);
};

/**
 * Rated power of every chip shipped so far, in MW by group, at the end of each
 * quarter. Starts from zero and stops at `last`, so partial quarters stay out.
 * Makers missing from `groups` count as `other`.
 */
export function cumulativePowerRows(
  quarters: ChipQuarter[],
  groups: string[],
  other: string,
  last: ChipQuarter,
): CapacityRow[] {
  const running = Object.fromEntries(groups.map((g) => [g, 0]));
  const zero = { time: Date.parse(`${quarters[0].start}T00:00:00Z`), total: 0, ...running };
  const rows = [zero as CapacityRow];
  for (const q of quarters.filter((q) => q.start <= last.start)) {
    for (const [maker, mw] of Object.entries(q.power ?? {})) {
      running[groups.includes(maker) ? maker : other] += mw;
    }
    const total = Object.values(running).reduce((a, b) => a + b, 0);
    rows.push({ time: quarterEnd(q.start), total, ...running } as CapacityRow);
  }
  return rows;
}
