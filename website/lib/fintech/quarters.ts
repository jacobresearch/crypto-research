import type { DeckMetricsData } from "../decks";
import history from "./history.json";

type Ticker = keyof typeof history;
export type Point = {
  file: string;
  net_deposits?: number;
  total_platform_assets?: number;
  net_new_assets?: number;
  total_client_assets?: number;
  revenue?: number;
  transaction_revenue?: number;
  net_interest_revenue?: number;
  other_revenue?: number;
};
type Metric = Exclude<keyof Point, "file">;
const metrics: Record<Ticker, Metric[]> = {
  HOOD: ["net_deposits", "total_platform_assets", "revenue", "transaction_revenue", "net_interest_revenue", "other_revenue"],
  SCHW: ["net_new_assets", "total_client_assets"],
};

export function exhibit(file: string) {
  const match = /^(HOOD|SCHW)\/8-K_(\d{10}-\d{2}-\d{6})_([\w.-]+\.htm)$/.exec(file);
  if (!match) return;
  const [, ticker, accession, name] = match;
  return `https://www.sec.gov/Archives/edgar/data/${ticker === "HOOD" ? "1783879" : "316709"}/${accession.replaceAll("-", "")}/${name}`;
}

// Archived output of app.decks.check + merge, stripped of quotes and private paths.
// Only extend it with own-quarter facts from the existing deck signal.
export function observations(data: DeckMetricsData | null, ticker: Ticker) {
  const rows: Record<string, Point> = structuredClone(history[ticker]);
  const held: string[] = [];
  for (const [q, figures] of Object.entries(data?.companies?.[ticker]?.quarters ?? {})) {
    if (!/^\d{4}-Q[1-4]$/.test(q) || q < "2024-Q4") continue;
    for (const key of metrics[ticker]) {
      const f = figures[key];
      if (!f?.own || f.from_quarter !== q || f.unit !== "usd_bn" || !Number.isFinite(f.value)
        || !f.file.startsWith(ticker + "/") || !exhibit(f.file)
        || !["quote-checked","spot-checked"].includes(f.validation ?? "")
        || f.basis !== (key.endsWith("assets") ? "balance" : "quarter")) continue;
      if (key === "total_platform_assets" && q < "2025-Q1") continue;
      const row = rows[q] ??= {file: f.file};
      if (row.file !== f.file || (row[key] !== undefined && row[key] !== f.value)) {
        held.push(`${ticker} ${q} ${key}`);
        delete row[key];
      } else row[key] = f.value;
    }
  }
  return { rows, held };
}

export function previous(q: string) {
  const [year, n] = q.split("-Q").map(Number);
  return n === 1 ? `${year - 1}-Q4` : `${year}-Q${n - 1}`;
}

export function revenueSplit(p: Point) {
  const { transaction_revenue:a, net_interest_revenue:b, other_revenue:c, revenue:total } = p;
  if (a === undefined || b === undefined || c === undefined || !total || total <= 0
    || Math.abs(a + b + c - total) > 0.00101) return;
  return [a,b,c].map(v => v / total * 100);
}
