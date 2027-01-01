/** The cloud_revenue signal's metadata, written by market-terminal/app/ingestion/cloud_revenue.py. */
export type CloudRevenueData = {
  as_of: string;
  /** Ticker to its cloud segment: {quarter end (YYYY-MM-DD): US$ millions} and its latest earnings release. */
  companies: Record<"AMZN" | "GOOGL", { name: string; quarters: Record<string, number>; release: string }>;
  /** The latest quarter both companies have reported. */
  latest_quarter: string;
  source: string;
};
