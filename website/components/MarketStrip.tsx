import Link from "next/link";
import {
  fetchLatestSignals,
  formatBps,
  formatPct,
  formatShortDate,
  type SignalPoint,
} from "@/lib/market";

type Item = { label: string; value: string; direction: number };

const CAPEX_TICKERS = ["amzn", "googl", "meta", "msft", "orcl"];

function buildItems(latest: Record<string, SignalPoint>): Item[] {
  const items: Item[] = [];
  const add = (label: string, value: number | null | undefined, format: (v: number) => string) => {
    if (value === null || value === undefined) return;
    items.push({ label, value: format(value), direction: Math.sign(value) });
  };

  // Daily market readings first, then quarterly company figures, each labelled with its frequency.
  add("10Y–2Y curve · daily", latest.yield_curve_2s10s?.value, formatBps);
  add("10Y yield · 10d", latest.dgs10_velocity?.value, formatBps);
  add("10Y real yield · 10d", latest.dfii10_velocity?.value, formatBps);

  const decomposition = latest.rate_move_decomposition?.metadata as
    | { implied_breakeven?: number; breakeven_delta_10d?: number }
    | undefined;
  if (decomposition?.implied_breakeven !== undefined) {
    items.push({
      label: "10Y breakeven · daily",
      value: `${decomposition.implied_breakeven.toFixed(2)}%`,
      direction: Math.sign(decomposition.breakeven_delta_10d ?? 0),
    });
  }

  add("Hyperscaler capex YoY · quarterly", latest.hyperscaler_capex_growth_yoy_agg?.value, formatPct);
  add("Hyperscaler revenue YoY · quarterly", latest.hyperscaler_revenue_growth_yoy_agg?.value, formatPct);
  for (const t of CAPEX_TICKERS) {
    add(`${t.toUpperCase()} capex YoY · quarterly`, latest[`capex_growth_yoy_${t}`]?.value, formatPct);
  }
  return items;
}

function Arrow({ direction }: { direction: number }) {
  if (direction === 0) return <span className="text-ink-4">•</span>;
  return (
    <span className={direction > 0 ? "text-pos" : "text-neg"} aria-hidden="true">
      {direction > 0 ? "▲" : "▼"}
    </span>
  );
}

// Site-wide scrolling strip of the latest market-terminal signals. Renders
// nothing if the API is unavailable.
export default async function MarketStrip() {
  const latest = await fetchLatestSignals();
  const items = buildItems(latest);
  if (items.length === 0) return null;

  const asOf = latest.dgs10_velocity?.date;

  const row = (hidden: boolean) => (
    <ul className="flex shrink-0 items-center gap-8 pr-8" aria-hidden={hidden || undefined}>
      {items.map((item) => (
        <li key={item.label} className="flex items-center gap-2 whitespace-nowrap">
          <span className="text-ink-3">{item.label}</span>
          <span className="font-medium text-ink tabular-nums">{item.value}</span>
          <Arrow direction={item.direction} />
        </li>
      ))}
    </ul>
  );

  return (
    <div className="border-y border-line bg-surface text-xs">
      <div className="px-4 sm:px-6 lg:px-8 flex items-center gap-4 h-9">
        <Link
          href="/dashboards"
          className="flex items-center gap-2 shrink-0 font-medium text-ink hover:text-accent transition-colors"
        >
          <span className="relative flex w-2 h-2">
            <span className="absolute inline-flex w-full h-full rounded-full bg-pos opacity-60 motion-safe:animate-ping" />
            <span className="relative inline-flex w-2 h-2 rounded-full bg-pos" />
          </span>
          Live
        </Link>
        <div className="ticker relative flex-1 min-w-0 overflow-hidden [mask-image:linear-gradient(to_right,transparent,black_24px,black_calc(100%-24px),transparent)]">
          <div className="ticker-track flex w-max">
            {row(false)}
            {row(true)}
          </div>
        </div>
        {asOf && (
          <span className="hidden sm:block shrink-0 text-ink-4">
            Rates as of {formatShortDate(asOf)}
          </span>
        )}
      </div>
    </div>
  );
}
