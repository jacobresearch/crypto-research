import data from "../content/charters/charters.json";

export type CharterStatus = "approved" | "conditional" | "filed" | "denied" | "withdrawn";
export type CharterEvent = { date: string; what: string; url: string };
export type Charter = {
  firm: string;
  entity: string;
  charter: "trust" | "full-service" | "conversion";
  status: CharterStatus;
  sector: string;
  events: CharterEvent[];
  note: string;
};

export const CHARTERS = data as {
  as_of: string;
  checked_by: string;
  sources: { name: string; url: string }[];
  existing_banks: { bank: string; what: string; date: string; url: string }[];
  charters: Charter[];
};

export const STATUS_ORDER: CharterStatus[] = ["approved", "conditional", "filed", "denied", "withdrawn"];
export const STATUS_LABEL: Record<CharterStatus, string> = {
  approved: "Final approval",
  conditional: "Conditionally approved",
  filed: "Applied",
  denied: "Denied",
  withdrawn: "Withdrawn",
};
export const CHARTER_LABEL: Record<Charter["charter"], string> = {
  trust: "National trust bank",
  conversion: "Trust company converting to national trust bank",
  "full-service": "National bank (deposits and lending)",
};

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
/** "2026-07-10" → "10 Jul 2026"; "2021-01" → "Jan 2021"; "2025" → "2025". */
export function charterDate(d: string): string {
  const [y, m, day] = d.split("-");
  if (!m) return y;
  return `${day ? `${Number(day)} ` : ""}${MONTHS[Number(m) - 1]} ${y}`;
}

export const latestEvent = (c: Charter): CharterEvent => c.events[c.events.length - 1];

export function chartersFor(slug: string): Charter[] {
  // Stablecoins shows everything (most charters are about custody and stablecoin reserves);
  // Fintech and Payments lead with their own firms but show the rest too.
  const rank = (c: Charter) => (slug === "stablecoins" || c.sector === slug ? 0 : 1);
  return [...CHARTERS.charters].sort(
    (a, b) =>
      STATUS_ORDER.indexOf(a.status) - STATUS_ORDER.indexOf(b.status) ||
      rank(a) - rank(b) ||
      latestEvent(b).date.localeCompare(latestEvent(a).date),
  );
}
