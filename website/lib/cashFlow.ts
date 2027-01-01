/** US$ billions for one quarter. */
export type CashFlowQuarter = { ocf: number; capex: number; fcf: number };

/** The hyperscaler_free_cash_flow signal's metadata, written by market-terminal/app/signals/free_cash_flow.py. */
export type HyperscalerCashFlowData = {
  as_of: string;
  /** Ticker to its name and {quarter end (YYYY-MM-DD): figures}. */
  companies: Record<string, { name: string; quarters: Record<string, CashFlowQuarter> }>;
  /** The five together, for quarters where all five have both figures. */
  total: Record<string, CashFlowQuarter>;
  latest_quarter: string;
  source: string;
};

/** The us_data_center_construction signal's metadata, written by market-terminal/app/ingestion/data_center_construction.py. */
export type DataCenterConstructionData = {
  as_of: string;
  /** Month (YYYY-MM) to US$ billions at a seasonally adjusted annual rate. */
  months: Record<string, { data_centers: number; general_office: number; manufacturing: number; nonresidential: number }>;
  latest_month: string;
  /** Months Census still marks as preliminary. */
  preliminary: string[];
  source: string;
};
