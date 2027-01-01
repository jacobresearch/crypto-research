// Long-term analyses by ticker. A ticker listed here gets /companies/<ticker>/analysis.
import { NVDA } from "./nvda";
import type { StockAnalysis } from "./types";

export const ANALYSES: Record<string, StockAnalysis> = { NVDA };

export function analysisFor(ticker: string): StockAnalysis | undefined {
  return ANALYSES[ticker.toUpperCase()];
}
