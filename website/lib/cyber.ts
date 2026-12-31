/** The bank_incidents signal's metadata, written by market-terminal/app/ingestion/bank_incidents.py. */
export type BankIncidentsData = {
  as_of: string;
  /** Month (YYYY-MM) to incidents first disclosed that month. */
  months: Record<string, number>;
  /** Month to incidents of each type; one incident can have several types. */
  types: Record<string, Record<string, number>>;
  total: number;
  undated: number;
  countries: number;
  /** The month still being reported. */
  partial_month: string;
  source: string;
};
