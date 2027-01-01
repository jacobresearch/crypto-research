import { quarterEnd, quarterName } from "@/lib/decks";
import { yearBefore } from "@/lib/quarters";
import type { Signal } from "@/lib/overview";
import { chartHref } from "@/lib/sectors/views";
import history from "./history.json";

export const { quarters, megapack } = history;
export type Quarter = (typeof quarters)[number];
export const latest = quarters[quarters.length - 1];
export const period = quarterName(latest.q);
const prior = quarters.find(row => row.q === yearBefore(latest.q));

export function slide(id: string, topic: "turbines" | "grid") {
  const deck = history.sources[id as keyof typeof history.sources];
  return deck.url + "#page=" + deck[topic];
}

export const titles = {
  generation: "Turbine orders and sales",
  grid: "Grid equipment demand",
  storage: "Battery storage deployments",
  factories: "Megapack factory capacity",
};

function signal(label: string, value: string, context: string, title: string): Signal {
  return { label, value, context, period, href: chartHref("energy", title), theme: "Energy", sectors: ["energy"], direction: 0 };
}

export const indicators = [
  signal("GE Vernova gas turbine orders", latest.gas_orders_gw + " GW",
    `Sales covered ${latest.gas_sales_gw} GW in the same quarter.`, titles.generation),
  signal("GE Vernova grid equipment backlog", "$" + (latest.grid_backlog_m / 1000).toFixed(1) + "B",
    "GE Vernova’s contracted equipment work, excluding services.", titles.grid),
  signal("Tesla storage deployments", latest.storage.gwh + " GWh",
    prior ? `${prior.storage.gwh} GWh a year earlier.` : "Megapack and Powerwall combined.", titles.storage),
];

type Measure = (row: Quarter) => number | undefined;
export type Transform = "Quarterly" | "Trailing year" | "Year-on-year growth";

const index = (q: string) => Number(q.slice(0, 4)) * 4 + Number(q.slice(-1));

// Roll up flows only when every quarter is present. Never sum backlog balances.
export function points(read: Measure, transform: Transform) {
  return quarters.flatMap((row, i) => {
    const value = read(row);
    if (value == null) return [];
    let result = value;
    if (transform === "Trailing year") {
      const window = quarters.slice(Math.max(0, i - 3), i + 1);
      if (window.length !== 4 || window.some((r, j) => index(r.q) !== index(row.q) - 3 + j || read(r) == null)) return [];
      result = window.reduce((sum, r) => sum + read(r)!, 0);
    } else if (transform === "Year-on-year growth") {
      const base = quarters.find(r => r.q === yearBefore(row.q));
      const before = base && read(base);
      if (!before) return [];
      result = 100 * (value / before - 1);
    }
    return [{ quarter: quarterEnd(row.q), value: Number(result.toFixed(3)) }];
  });
}
