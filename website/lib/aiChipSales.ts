/** One calendar quarter of AI chip shipments from Epoch AI. */
export type ChipQuarter = {
  /** First day of the quarter, YYYY-MM-DD. */
  start: string;
  /** "Q2 2026". */
  name: string;
  /** New computing capacity in H100-equivalents, by chip maker. */
  makers: Record<string, number>;
  total: number;
  /** Not every maker's figures are in, or Epoch counts only part of the quarter. */
  partial?: boolean;
};

export type ChipSalesData = { as_of: string; quarters: ChipQuarter[] };

/** 6.33e6 as "6.33 million", 245000 as "245,000". */
export function formatH100e(value: number): string {
  if (value >= 1e6) return `${Number((value / 1e6).toPrecision(3))} million`;
  return Number(value.toPrecision(3)).toLocaleString("en-US");
}
