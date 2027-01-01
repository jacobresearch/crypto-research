/** The company_deck_metrics signal's metadata, written by market-terminal/app/decks.py. */

export type DeckFigure = {
  validation?: "quote-checked" | "spot-checked";
  basis?: "quarter" | "balance" | "ttm";
  /** US$ billions, or percent for margins. */
  value: number;
  unit: "usd_bn" | "pct";
  low?: number;
  high?: number;
  page: number;
  quote: string;
  /** The deck it came from, "NVDA/NVDA-F3Q27-Quarterly-Presentation.pdf". */
  file: string;
  /** True if the deck reports this quarter; false if it came from a comparison column. */
  own: boolean;
  from_quarter: string;
};

export type DeckCompany = {
  name: string;
  note: string;
  /** Calendar quarter ("2026-Q3") to metric to figure. Outlook metrics start with guide_. */
  quarters: Record<string, Record<string, DeckFigure>>;
  decks: { file: string; sha256: string; quarter: string; kept: number; dropped: string[] }[];
  /** The quarter as the company names it and the date it ended, where the document says. */
  periods?: Record<string, { label: string | null; ends: string | null; file: string }>;
};

export type DeckMetricsData = { as_of: string; companies: Record<string, DeckCompany> };

/** "2026-Q3" as the calendar quarter end "2026-09-30", the key the quarterly charts use. */
export const quarterEnd = (q: string) => {
  const year = q.slice(0, 4);
  return { "1": `${year}-03-31`, "2": `${year}-06-30`, "3": `${year}-09-30`, "4": `${year}-12-31` }[q.slice(6)] ?? q;
};

/** "2026-Q3" as "Q3 2026". */
export const quarterName = (q: string) => `${q.slice(5)} ${q.slice(0, 4)}`;

/** A reported figure, not an outlook. */
export function figure(company: DeckCompany | undefined, quarter: string, metric: string): number | undefined {
  return company?.quarters[quarter]?.[metric]?.value;
}

/**
 * Data centre revenue: as the deck states it, or the sum of the sub-markets it
 * reports instead (compute and networking, or Hyperscale and ACIE).
 */
export function dataCenter(company: DeckCompany | undefined, quarter: string): number | undefined {
  const stated = figure(company, quarter, "data_center_revenue");
  if (stated !== undefined) return stated;
  for (const [a, b] of [["dc_hyperscale", "dc_acie"], ["dc_compute", "dc_networking"]]) {
    const x = figure(company, quarter, a);
    const y = figure(company, quarter, b);
    if (x !== undefined && y !== undefined) return Math.round((x + y) * 10) / 10;
  }
  return undefined;
}

/** Quarters with a reported value, oldest first. */
export function series(company: DeckCompany | undefined, metric: string | ((q: string) => number | undefined)) {
  if (!company) return [];
  const read = typeof metric === "string" ? (q: string) => figure(company, q, metric) : metric;
  return Object.keys(company.quarters)
    .sort()
    .flatMap((q) => {
      const value = read(q);
      return value === undefined ? [] : [{ quarter: quarterEnd(q), q, value }];
    });
}

/** The year-earlier quarter: "2026-Q3" -> "2025-Q3". */
export const yearBefore = (q: string) => `${Number(q.slice(0, 4)) - 1}${q.slice(4)}`;

/** The deck file name without its folder, for source notes. */
export const deckName = (file: string) => file.split("/").pop() ?? file;
