// One entry per company across the site: its sector profiles, tokenized-equities profile,
// business analysis, investor-deck profile and landscape listings, joined by ticker or by name.
// Drives /companies (the searchable directory), /company/[slug] (each company's hub page),
// the sitemap and the Terminal search, so a company is found whichever page it appears on.
import { ANALYSES } from "@/lib/analysis";
import { categories } from "@/lib/categories";
import { landscapes } from "@/lib/landscapes";
import { PROFILES } from "@/lib/profiles";
import { sectorProfiles, sectorsWithProfiles } from "@/lib/sectorProfiles";
import { companies as tokenized } from "@/lib/tokenizedEquities";
import { LANDSCAPE_VIEW } from "@/lib/sectors/views";

export type Link = { label: string; href: string; kind: "analysis" | "deck" | "sector" | "tokenized" | "landscape" };
export type DirectoryEntry = {
  slug: string;
  name: string;
  ticker?: string;
  summary: string;
  sectors: { slug: string; name: string }[];
  links: Link[];
  /** The best single page: the analysis, else the deck profile, else the first profile. */
  primary: string;
};

const sectorName = (slug: string) => categories.find((c) => c.slug === slug)?.name ?? slug;
const keyName = (name: string) =>
  name.toLowerCase().replace(/\(.*?\)/g, "").replace(/\b(inc|corp|corporation|ltd|plc|group|holdings|the)\b/g, "").replace(/[^a-z0-9]+/g, "");
const slugify = (name: string) => name.toLowerCase().replace(/\(.*?\)/g, "").replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");

let cached: DirectoryEntry[] | null = null;

export function directory(): DirectoryEntry[] {
  if (cached) return cached;
  const byTicker = new Map<string, DirectoryEntry>();
  const byName = new Map<string, DirectoryEntry>();
  const entry = (name: string, ticker?: string): DirectoryEntry => {
    const t = ticker?.toUpperCase();
    let e = (t && byTicker.get(t)) || byName.get(keyName(name));
    if (!e) {
      e = { slug: slugify(name), name, ticker: t, summary: "", sectors: [], links: [], primary: "" };
      byName.set(keyName(name), e);
    }
    if (t && !e.ticker) e.ticker = t;
    if (t) byTicker.set(t, e);
    return e;
  };
  const addSector = (e: DirectoryEntry, slug: string) => {
    if (!e.sectors.some((s) => s.slug === slug)) e.sectors.push({ slug, name: sectorName(slug) });
  };
  const addLink = (e: DirectoryEntry, link: Link) => {
    if (!e.links.some((l) => l.href === link.href)) e.links.push(link);
  };

  for (const [ticker, a] of Object.entries(ANALYSES)) {
    const e = entry(a.name, ticker);
    e.summary ||= a.summary;
    addLink(e, { label: "Business analysis", href: `/companies/${ticker.toLowerCase()}/analysis`, kind: "analysis" });
  }
  for (const p of PROFILES) {
    const e = entry(p.name, p.ticker);
    addLink(e, { label: "Investor-deck profile: segments, margins and guidance", href: `/companies/${p.ticker.toLowerCase()}`, kind: "deck" });
    p.sectors.forEach((s) => addSector(e, s.slug));
  }
  for (const sector of sectorsWithProfiles()) {
    for (const c of sectorProfiles(sector)) {
      const e = entry(c.name, c.ticker);
      e.summary ||= c.summary;
      addSector(e, sector);
      addLink(e, { label: `${sectorName(sector)} profile`, href: `/dashboards/${sector}/companies/${c.slug}`, kind: "sector" });
    }
  }
  for (const c of tokenized) {
    const e = entry(c.name, c.ticker);
    e.summary ||= c.summary;
    addSector(e, "tokenization");
    addLink(e, { label: "Tokenized equities profile", href: `/dashboards/tokenization/tokenized-equities/${c.slug}`, kind: "tokenized" });
  }
  for (const l of landscapes) {
    for (const g of l.groups) {
      for (const co of g.companies) {
        const e = entry(co.name, co.ticker);
        addSector(e, l.slug);
        if (!e.links.some((x) => x.kind !== "landscape" && x.href.startsWith(`/dashboards/${l.slug}/`))) {
          addLink(e, { label: `${sectorName(l.slug)} landscape: ${g.name}`, href: `/dashboards/${l.slug}/${LANDSCAPE_VIEW.id}`, kind: "landscape" });
        }
      }
    }
  }

  const order: Link["kind"][] = ["analysis", "deck", "tokenized", "sector", "landscape"];
  const seen = new Set<string>();
  const out = [...new Set(byName.values())].map((e) => {
    e.links.sort((a, b) => order.indexOf(a.kind) - order.indexOf(b.kind));
    e.primary = e.links[0]?.href ?? "/companies";
    let slug = e.slug || "company";
    if (seen.has(slug)) slug = `${slug}-${(e.ticker ?? String(seen.size)).toLowerCase()}`;
    seen.add(slug);
    e.slug = slug;
    return e;
  });
  // Only companies with a page of their own (not only a landscape mention) get a hub.
  cached = out.filter((e) => e.links.some((l) => l.kind !== "landscape")).sort((a, b) => a.name.localeCompare(b.name));
  return cached;
}

export const directoryEntry = (slug: string) => directory().find((e) => e.slug === slug);
export const companyHubHref = (slug: string) => `/company/${slug}`;
