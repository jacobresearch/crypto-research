import type { Milestone } from "@/components/MilestonesCard";

/** The crypto_inference_tokens signal's metadata, written by market-terminal/app/ingestion/crypto_inference.py. */
export type CryptoInferenceData = {
  as_of: string;
  /** Day (YYYY-MM-DD) to tokens served by each provider that day. */
  days: Record<string, Record<string, number>>;
  latest_day: string;
  latest_total: number;
  /** Provider to how it is measured and where. */
  providers: Record<string, { measure: string; source: string }>;
  /** Providers read on the latest run; `failed` holds the rest, with the error. */
  read: string[];
  failed: Record<string, string>;
  source: string;
};

// Venice's annualized revenue as its founder disclosed it. Fixed facts, so kept
// here rather than imported; add a line when a new milestone is announced.
export const VENICE_MILESTONES: Milestone[] = [
  {
    date: "2026-07-01",
    label: "Over $70M",
    note: "told to TechCrunch at the Series A",
    href: "https://techcrunch.com/?p=3138022",
  },
  {
    date: "2026-08-17",
    label: "$100M",
    note: "Erik Voorhees on X",
    href: "https://stocktwits.com/news-articles/markets/cryptocurrency/venice-token-outperforms-bitcoin-after-ai-platform-hits-100-m-revenue-run-rate/cZYcXE5RJjX",
  },
  {
    date: "2026-11-24",
    label: "$200M",
    note: "Erik Voorhees on X",
    href: "https://www.arr.club/signal/venice-hit-200m-arr-doubling-from-100m-in-three-months",
  },
  {
    date: "2026-12-31",
    label: "$300M",
    note: "Erik Voorhees on X",
    href: "https://runtimewire.com/article/venice-ai-300-million-annualized-revenue",
  },
];
