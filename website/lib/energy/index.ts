import { quarterEnd, quarterName } from "@/lib/decks";
import { yearBefore } from "@/lib/quarters";
import type { Signal } from "@/lib/overview";
import { chartHref, ENERGY_CHARTS } from "@/lib/sectors/views";
import history from "./history.json";
import supply from "./supply.json";

export const { quarters, megapack } = history;
export type Quarter = (typeof quarters)[number];
export const latest = quarters[quarters.length - 1];
export const period = quarterName(latest.q);
const prior = quarters.find(row => row.q === yearBefore(latest.q));

export function slide(id: string, topic: "turbines" | "grid") {
  const deck = history.sources[id as keyof typeof history.sources];
  return deck.url + "#page=" + deck[topic];
}

/** "GE Vernova · Q3 2026, slide 34", linked to that slide. */
export const gevSource = (topic: "turbines" | "grid") => ({
  label: `GE Vernova · ${period}, slide ${history.sources[latest.deck as keyof typeof history.sources][topic]}`,
  href: slide(latest.deck, topic),
});

export const titles = {
  generation: ENERGY_CHARTS.charts[0],
  grid: ENERGY_CHARTS.charts[1],
  storage: ENERGY_CHARTS.charts[2],
  factories: ENERGY_CHARTS.charts[3],
};

function signal(label: string, value: string, context: string, title: string, date = period): Signal {
  return { label, value, context, period: date, href: chartHref("energy", title), theme: "Energy", sectors: ["energy"], direction: 0 };
}

export const indicators = [
  signal("GE Vernova gas turbine orders", latest.gas_orders_gw + " GW",
    `Sales covered ${latest.gas_sales_gw} GW in the same quarter.`, titles.generation),
  signal("GE Vernova grid equipment backlog", "$" + (latest.grid_backlog_m / 1000).toFixed(1) + "B",
    "GE Vernova’s contracted equipment work, excluding services.", titles.grid),
  signal("Tesla storage deployments", latest.storage.gwh + " GWh",
    prior ? `${prior.storage.gwh} GWh a year earlier.` : "Megapack and Powerwall combined.", titles.storage),
];

const fleet = supply.quarters[supply.quarters.length - 1];
const demand = supply.ireland[supply.ireland.length - 1];
export const sectorIndicators = [
  ...indicators,
  signal("Constellation nuclear generation", (fleet.gwh / 1000).toFixed(2) + " TWh",
    "Quarterly electricity output at ownership share.", ENERGY_CHARTS.nuclear[0], quarterName(fleet.q)),
  signal("Cameco uranium production", fleet.production + "M lb",
    "Cameco’s share of production for the quarter.", ENERGY_CHARTS.nuclear[2], quarterName(fleet.q)),
  signal("Data centres in Ireland", demand.share_pct + "%",
    "Share of metered electricity consumption.", ENERGY_CHARTS["data-centres"][0], String(demand.year)),
];

type Measure = (row: Quarter) => number | undefined;
export type Transform = "Quarterly" | "Trailing year" | "Year-on-year growth";

const index = (q: string) => Number(q.slice(0, 4)) * 4 + Number(q.slice(-1));

// Roll up flows only when every quarter is present. Never sum backlog balances.
export function points(read: Measure, transform: Transform) {
  return quarterPoints(quarters, read, transform);
}

export function quarterPoints<T extends {q: string}>(rows: T[], read: (row: T) => number | undefined, transform: Transform) {
  return rows.flatMap((row, i) => {
    const value = read(row);
    if (value == null) return [];
    let result = value;
    if (transform === "Trailing year") {
      const window = rows.slice(Math.max(0, i - 3), i + 1);
      if (window.length !== 4 || window.some((r, j) => index(r.q) !== index(row.q) - 3 + j || read(r) == null)) return [];
      result = window.reduce((sum, r) => sum + read(r)!, 0);
    } else if (transform === "Year-on-year growth") {
      const base = rows.find(r => r.q === yearBefore(row.q));
      const before = base && read(base);
      if (!before) return [];
      result = 100 * (value / before - 1);
    }
    return [{ quarter: quarterEnd(row.q), value: Number(result.toFixed(3)) }];
  });
}
