/** The payments_volume signal's metadata, written by market-terminal/app/ingestion/payments.py. */
export type PaymentsQuarter = {
  /** Payment volume as the company defines it, US$ billions. */
  volume_usd_bn: number;
  /** Year-on-year growth stated in the release, if any. */
  stated_growth_pct: number | null;
  /** The passage of the earnings release the figure was read from. */
  evidence: string;
  filed: string;
  /** Address of the earnings release on EDGAR. */
  source: string;
  revenue_usd_bn: number | null;
  /** Revenue as a share of volume, %. */
  take_rate_pct: number | null;
};

export type PaymentsData = {
  as_of: string;
  /** Ticker to company. Quarters are keyed "2026-Q3". */
  companies: Record<
    string,
    {
      name: string;
      metric: string;
      kind: string;
      quarters: Record<string, PaymentsQuarter>;
      /** Quarters left out because they failed the consistency checks. */
      excluded: { quarter: string; reason: string; volume_usd_bn: number; source: string | null }[];
    }
  >;
  source: string;
};

/** "2026-Q3" to "2026-07", the first month of the quarter, as the charts key quarters. */
export const quarterStart = (q: string) => `${q.slice(0, 4)}-${String((Number(q.slice(-1)) - 1) * 3 + 1).padStart(2, "0")}`;
/** "2026-Q3" to "Q3 2026". */
export const quarterLabel = (q: string) => `${q.slice(-2)} ${q.slice(0, 4)}`;
/** The same quarter a year earlier. */
export const yearAgo = (q: string) => `${Number(q.slice(0, 4)) - 1}${q.slice(4)}`;
