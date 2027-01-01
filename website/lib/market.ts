// Fetch helpers for the market-terminal API, shared by the home page and the
// site-wide market strip.
//
// When the API is down during an hourly refresh, the helpers throw: Next.js then
// keeps serving the last good page and tries again on the next request, instead
// of caching an empty one for an hour. During a build they return empty data, so
// a slow API never blocks a deploy; the live sections just hide until the next
// refresh. A signal the API does not have (404) is empty data, not an error.

const API_URL = process.env.MARKET_TERMINAL_API_URL;
const REVALIDATE_SECONDS = 3600;

export type SignalPoint = {
  signal_name: string;
  date: string;
  value: number | null;
  metadata: Record<string, unknown>;
};

/** True while `next build` is prerendering pages. */
export const isBuilding = () => process.env.NEXT_PHASE === "phase-production-build";

/**
 * For a page that catches a fetch error to show a message: rethrows outside a
 * build, so a refresh keeps the last good page rather than the message.
 */
export function keepLastGoodPage(err: unknown): void {
  if (!isBuilding()) throw err;
}

async function getJson<T>(path: string, fallback: T): Promise<T> {
  if (!API_URL) return fallback;
  let res: Response;
  try {
    res = await fetch(`${API_URL}${path}`, {
      next: { revalidate: REVALIDATE_SECONDS },
    });
  } catch (err) {
    keepLastGoodPage(err);
    return fallback;
  }
  if (res.status === 404) return fallback;
  if (!res.ok) {
    keepLastGoodPage(new Error(`Request to ${path} failed with status ${res.status}`));
    return fallback;
  }
  return (await res.json()) as T;
}

export async function fetchLatestSignals(): Promise<Record<string, SignalPoint>> {
  const rows = await getJson<SignalPoint[]>("/signals/latest", []);
  return Object.fromEntries(rows.map((r) => [r.signal_name, r]));
}

export async function fetchSignalPoints(
  signalName: string,
  startDate: string,
): Promise<(SignalPoint & { value: number })[]> {
  const rows = await getJson<SignalPoint[]>(
    `/signals/${signalName}?start_date=${startDate}`,
    [],
  );
  return rows
    .filter((r): r is SignalPoint & { value: number } => r.value !== null)
    .sort((a, b) => a.date.localeCompare(b.date));
}

export async function fetchSignalHistory(
  signalName: string,
  startDate: string,
): Promise<{ date: string; value: number }[]> {
  const points = await fetchSignalPoints(signalName, startDate);
  return points.map((p) => ({ date: p.date, value: p.value }));
}

/** For signals that carry a whole dataset in the metadata of their latest point. */
export async function fetchSignalMetadata<T>(signalName: string): Promise<T | null> {
  const point = await getJson<SignalPoint | null>(`/signals/${signalName}/latest`, null);
  return point ? (point.metadata as T) : null;
}

export function daysAgoISO(days: number): string {
  const d = new Date();
  d.setDate(d.getDate() - days);
  return d.toISOString().slice(0, 10);
}

export function formatShortDate(iso: string): string {
  return new Date(`${iso}T00:00:00Z`).toLocaleDateString("en-US", {
    month: "short",
    day: "numeric",
    timeZone: "UTC",
  });
}

// Signals stored in percentage points, shown as signed basis points.
export function formatBps(value: number): string {
  const bps = Math.round(value * 100);
  return `${bps > 0 ? "+" : ""}${bps} bps`;
}

export function formatPct(value: number): string {
  return `${value > 0 ? "+" : ""}${value.toFixed(1)}%`;
}

/** The /library endpoint: titles and links from what the research agents read. */
export async function getLibrary<T>(path: string, fallback: T): Promise<T> {
  return getJson<T>(path, fallback);
}
