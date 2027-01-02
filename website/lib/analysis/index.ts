// Business analyses by ticker. A ticker listed here gets /companies/<ticker>/analysis.
import { NVDA } from "./nvda";
import { HOOD } from "./hood";
import { CRCL } from "./crcl";
import { COIN } from "./coin";
import { MSTR } from "./mstr";
import type { StockAnalysis } from "./types";

export const ANALYSES: Record<string, StockAnalysis> = { NVDA, HOOD, CRCL, COIN, MSTR };

export function analysisFor(ticker: string): StockAnalysis | undefined {
  return ANALYSES[ticker.toUpperCase()];
}
