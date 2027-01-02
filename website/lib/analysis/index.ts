// Business analyses by ticker. A ticker listed here gets /companies/<ticker>/analysis.
import { NVDA } from "./nvda";
import { HOOD } from "./hood";
import type { StockAnalysis } from "./types";

export const ANALYSES: Record<string, StockAnalysis> = { NVDA, HOOD };

export function analysisFor(ticker: string): StockAnalysis | undefined {
  return ANALYSES[ticker.toUpperCase()];
}
