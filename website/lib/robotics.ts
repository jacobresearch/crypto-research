/** The robotics signals, as the market-terminal imports store them. */

export type JaraQuarter = {
  orders_units: number;
  orders_yen_m: number;
  production_units: number;
  production_yen_m: number;
  domestic_units: number;
  export_units: number;
  shipments_units: number;
  shipments_yen_m: number;
  book_to_bill: number;
  yen_m_per_unit: number;
  export_share: number;
  /** Application to units shipped. */
  applications?: Record<string, number>;
};

export type JaraData = {
  as_of: string;
  /** Quarter ("2026-Q3") to figures. */
  quarters: Record<string, JaraQuarter>;
  latest: string;
  source: string;
};

export type TradeFlow = Record<string, { value: number; units: number | null }>;

export type RobotTradeData = {
  as_of: string;
  years: Record<string, { exports: TradeFlow; imports: TradeFlow }>;
  complete_years: string[];
  latest_complete: string;
  /** ISO3 code to country name. */
  countries: Record<string, string>;
  hs_code: string;
  source: string;
};

/** "2026-Q3" as "2026-07", the quarter's first month, for monthly charts. */
export const quarterMonth = (q: string) => `${q.slice(0, 4)}-${String((Number(q.slice(6)) - 1) * 3 + 1).padStart(2, "0")}`;

/** "2026-Q3" as "Q3 2026". */
export const quarterName = (q: string) => `${q.slice(5)} ${q.slice(0, 4)}`;

/** The same quarter a year earlier. */
export const yearBefore = (q: string) => `${Number(q.slice(0, 4)) - 1}${q.slice(4)}`;
