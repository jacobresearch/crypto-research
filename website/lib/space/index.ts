import { chartHref, SPACE_CHARTS } from "@/lib/sectors/views";
import type { Signal } from "@/lib/overview";
import { quarterEnd, quarterName } from "@/lib/decks";
import history from "./history.json";

export const { RKLB: rocket, PL: planet, IRDM: iridium, starlink, annual, s1, nine } = history;
export const last = <T,>(rows: T[]) => rows[rows.length - 1];
export const blue = "var(--chart-1)";
export const orange = "var(--chart-2)";
export const teal = "var(--chart-3)";
export const percent = (part: number, total: number) => Number((100 * part / total).toFixed(2));
export const points = <T extends {q: string}>(rows: T[], read: (r: T) => number) =>
  rows.map(r => ({quarter: quarterEnd(r.q), value: read(r)}));
export const fiscalDate = (end: string) =>
  new Date(end + "T00:00:00Z").toLocaleDateString("en-GB", {day:"numeric",month:"short",year:"numeric",timeZone:"UTC"});

function signal(label: string, value: string, context: string, period: string, title: string): Signal {
  return {theme:"Space Economy", sectors:["space-economy"], direction:0, label, value, context, period,
    href:chartHref("space-economy", title)};
}
export const spaceIndicators = [
  signal("Rocket Lab backlog", "$" + (last(rocket).total / 1000).toFixed(2) + "B",
    "Launch services and space systems combined.", quarterName(last(rocket).q), SPACE_CHARTS.launch[0]),
  signal("Starlink consumer subscriptions", last(starlink).subscribers + "M",
    "Direct personal and business service lines.", quarterName(last(starlink).q), SPACE_CHARTS.connectivity[0]),
  signal("Planet recurring contract share", last(planet).acv_pct + "%",
    "Recurring share of annual contract value.", fiscalDate(last(planet).end), SPACE_CHARTS["earth-observation"][1]),
];
