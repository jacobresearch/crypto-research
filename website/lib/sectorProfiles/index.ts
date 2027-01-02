// Sector company profiles: what each company does in one sector, with its products, licences,
// deals, adoption figures, a SWOT and public sources. One JSON file per sector. A company can have
// a profile in several sectors; its whole-business analysis (listed companies only) lives under
// /companies/<ticker>/analysis.

import type { Company, Source } from "../tokenizedEquities";
import stablecoins from "./stablecoins.json";
import crypto from "./crypto.json";
import tokenization from "./tokenization.json";
import ai from "./ai.json";
import energy from "./energy.json";
import fintech from "./fintech.json";
import payments from "./payments.json";

export type MarketFigure = { label: string; value: string; note: string; url: string; publisher: string };
export type SectorMarket = {
  /** What the market is, measured how, in a sentence. */
  intro: string;
  figures: MarketFigure[];
  /** Public forecasts of where the market could go, each with its source. Stated as the source's view. */
  outlook: { text: string; url: string; publisher: string }[];
};

export type SectorProfile = Company & { aliases?: string[] };

type SectorFile = {
  as_of: string;
  market?: SectorMarket;
  companies: SectorProfile[];
  sources: Record<string, Source>;
};

const FILES: Record<string, SectorFile> = {
  stablecoins: stablecoins as SectorFile,
  crypto: crypto as SectorFile,
  tokenization: tokenization as SectorFile,
  ai: ai as SectorFile,
  energy: energy as SectorFile,
  fintech: fintech as SectorFile,
  payments: payments as SectorFile,
};

export const sectorsWithProfiles = () => Object.keys(FILES);
export const sectorFile = (sector: string): SectorFile | undefined => FILES[sector];
export const sectorProfiles = (sector: string): SectorProfile[] => FILES[sector]?.companies ?? [];
export const sectorMarket = (sector: string): SectorMarket | undefined => FILES[sector]?.market;

export function sectorProfile(sector: string, slug: string): SectorProfile | undefined {
  return sectorProfiles(sector).find((c) => c.slug === slug);
}

const norm = (s: string) => s.toLowerCase().replace(/\s*\(.*?\)\s*/g, " ").replace(/[^a-z0-9]+/g, " ").trim();

/** The sector profile for a name as written in a landscape or company list, if there is one. */
export function sectorProfileHref(sector: string, name: string): string | undefined {
  const n = norm(name);
  const hit = sectorProfiles(sector).find(
    (c) => norm(c.name) === n || (c.aliases ?? []).some((a) => a === name || norm(a) === n),
  );
  return hit ? `/dashboards/${sector}/companies/${hit.slug}` : undefined;
}

/** Every sector profile a listed company has, for links from its analysis page. */
export function sectorProfilesForTicker(ticker: string): { sector: string; profile: SectorProfile }[] {
  const t = ticker.toLowerCase();
  return Object.entries(FILES).flatMap(([sector, f]) =>
    f.companies.filter((c) => c.ticker?.toLowerCase() === t).map((profile) => ({ sector, profile })),
  );
}
