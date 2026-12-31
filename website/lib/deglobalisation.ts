/** The deglobalisation and dollar signals, as the market-terminal imports store them. */

export type WorldTradeData = {
  as_of: string;
  /** ISO3 code to {year: trade as % of GDP}. */
  series: Record<string, Record<string, number>>;
  /** Years left out because the trade share disagreed with exports plus imports. */
  dropped?: Record<string, string[]>;
  countries: Record<string, string>;
  source_updated: string | null;
  source: string;
};

export type FxReservesData = {
  as_of: string;
  /** Quarter ("2026-Q3") to {currency: % of allocated reserves}. */
  quarters: Record<string, Record<string, number>>;
  latest: string;
  /** Quarter to US dollar values. */
  reserves_usd: Record<string, { allocated?: number; total?: number }>;
  currencies: string[];
  source: string;
};

export type ManufacturingConstructionData = {
  as_of: string;
  /** Month ("2026-10") to US$ billions, seasonally adjusted annual rate. */
  months: Record<string, number>;
  latest: string;
  source: string;
};

export type StablecoinSupplyData = {
  as_of: string;
  latest_day: string;
  /** Month to US$ billions by currency group, at the month's last recorded day. */
  months: Record<string, Record<string, number>>;
  latest: Record<string, number>;
  latest_total: number;
  year_ago_day: string | null;
  year_ago: Record<string, number> | null;
  /** [peg, US$ billions], the largest non-dollar pegs on the latest day. */
  top_other_pegs: [string, number][];
  source: string;
};
