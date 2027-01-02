// Business analyses by ticker. A ticker listed here gets /companies/<ticker>/analysis.
import { NVDA } from "./nvda";
import { HOOD } from "./hood";
import { CRCL } from "./crcl";
import { COIN } from "./coin";
import { MSTR } from "./mstr";
import { IREN } from "./iren";
import { CORZ } from "./corz";
import { WULF } from "./wulf";
import { GLXY } from "./glxy";
import type { StockAnalysis } from "./types";

export const ANALYSES: Record<string, StockAnalysis> = { NVDA, HOOD, CRCL, COIN, MSTR, IREN, CORZ, WULF, GLXY };

export function analysisFor(ticker: string): StockAnalysis | undefined {
  return ANALYSES[ticker.toUpperCase()];
}
