import { fetchSignalMetadata } from "./market";

// The catalyst calendar: confirmed dates only, each linked to the official page that announced it.
// Built on the Mac by market-terminal/app/catalysts.py (hand-checked dates in app/config/catalysts.yaml,
// earnings from company investor sites, SEC crypto ETF deadlines, FDA advisory committee meetings).

export type CatalystKind = "central_bank" | "macro" | "earnings" | "crypto" | "regulation" | "biotech" | "launch";

export type Catalyst = {
  date: string;
  time?: string;
  title: string;
  kind: CatalystKind;
  sectors: string[];
  source: string;
  url: string;
  note?: string;
  company?: string;
};

export type CatalystData = {
  as_of: string;
  events: Catalyst[];
  kinds: Record<CatalystKind, string>;
  sources: Record<string, string>;
};

export const KIND_LABELS: Record<CatalystKind, string> = {
  central_bank: "Central bank",
  macro: "Data release",
  earnings: "Earnings",
  crypto: "Crypto",
  regulation: "Regulation",
  biotech: "Biotech",
  launch: "Launch",
};

export async function fetchCatalysts(): Promise<CatalystData | null> {
  return fetchSignalMetadata<CatalystData>("catalysts");
}

/** Upcoming events (today onwards), optionally for one sector. */
export function upcoming(data: CatalystData | null, sector?: string, today = new Date().toISOString().slice(0, 10)): Catalyst[] {
  return (data?.events ?? []).filter((e) => e.date >= today && (!sector || e.sectors.includes(sector)));
}
