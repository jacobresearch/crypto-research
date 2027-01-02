/** The tokenized_assets signal's metadata, written by market-terminal/app/ingestion/tokenization.py. */
export type TokenizationData = {
  as_of: string;
  /** CoinGecko's Tokenized Assets category, US$ billions. */
  total_usd_bn: number;
  token_count: number;
  /** [asset class, US$ billions], largest first. A token can be in more than one class. */
  classes: [string, number][];
  /** The largest tokens, largest first. */
  tokens: { id: string; name: string; symbol: string; market_cap_usd_bn: number }[];
  /** Month (YYYY-MM) to US$ billions, summed across the largest tokens. */
  history: Record<string, number>;
  history_tokens: number;
  /** Share of today's total that the tokens in the history hold. */
  history_coverage_pct: number;
  /** Day (YYYY-MM-DD) to the category total, recorded since the first run. */
  daily_totals: Record<string, number>;
  /** Large tokens CoinGecko took out of the category (e.g. Figure's HELOC token, 2 January 2027). */
  category_changes?: { date: string; removed: { name: string; usd_bn: number }[]; note: string }[];
  source: string;
};
