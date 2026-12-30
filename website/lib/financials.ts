import { fetchSignalPoints } from "@/lib/market";
import { nearestQuarterEnd } from "@/lib/quarters";

export type Company = {
  ticker: string;
  name: string;
  color: string;
  /** Dashed in line charts: Oracle's red is close to Alphabet's orange. */
  dashed?: boolean;
};

/** Hyperscalers, in the colours the Data Centres chart gives them as site owners. */
export const HYPERSCALERS: Company[] = [
  { ticker: "MSFT", name: "Microsoft", color: "var(--chart-1)" },
  { ticker: "GOOGL", name: "Alphabet", color: "var(--chart-2)" },
  { ticker: "META", name: "Meta", color: "var(--chart-3)" },
  { ticker: "AMZN", name: "Amazon", color: "var(--chart-4)" },
  { ticker: "ORCL", name: "Oracle", color: "var(--chart-8)", dashed: true },
];

/** Chip makers, in the colours the Semiconductors charts give NVIDIA and AMD. */
export const CHIP_MAKERS: Company[] = [
  { ticker: "NVDA", name: "NVIDIA", color: "var(--chart-1)" },
  { ticker: "AMD", name: "AMD", color: "var(--chart-8)" },
  { ticker: "AVGO", name: "Broadcom", color: "var(--chart-6)" },
];

/** US-listed robotics and automation companies, for the Robotics dashboard. */
export const ROBOTICS_COMPANIES: (Company & { business: string })[] = [
  { ticker: "ISRG", name: "Intuitive Surgical", color: "var(--chart-1)", business: "surgical robots" },
  { ticker: "ROK", name: "Rockwell Automation", color: "var(--chart-2)", business: "factory control systems" },
  { ticker: "CGNX", name: "Cognex", color: "var(--chart-3)", business: "machine vision" },
  { ticker: "TER", name: "Teradyne", color: "var(--chart-4)", business: "collaborative robots and chip testing" },
  { ticker: "SYM", name: "Symbotic", color: "var(--chart-7)", business: "warehouse automation" },
];

export type QuarterPoint = { quarter: string; value: number };

/** A signal's quarters since `start`, each placed at its nearest calendar quarter end. */
export async function quarterly(signalName: string, start: string): Promise<QuarterPoint[]> {
  const points = await fetchSignalPoints(signalName, start);
  return points.map((p) => ({ quarter: nearestQuarterEnd(p.date), value: p.value }));
}

/** The value for a quarter, if there is one. */
export const valueAt = (points: QuarterPoint[], quarter: string) =>
  points.find((p) => p.quarter === quarter)?.value;

/** Leaves out series that stopped being reported: none in the latest `maxAgeDays`. */
export const isCurrent = (points: QuarterPoint[], latestQuarter: string, maxAgeDays = 400) =>
  points.length > 0 &&
  Date.parse(latestQuarter) - Date.parse(points[points.length - 1].quarter) <= maxAgeDays * 86_400_000;
