// The Terminal's search over what the site already publishes: charts, dashboards, companies and
// research. Server-only (research is read from disk). No model writes anything: results are the
// site's own pages, ranked by how many of the search words they contain.
import { categories } from "@/lib/categories";
import { landscapes } from "@/lib/landscapes";
import { getLibrary } from "@/lib/market";
import type { LibraryItem, LibraryKind } from "@/lib/library";
import { PROFILES, profileHref } from "@/lib/profiles";
import { allArticles } from "@/lib/published";
import { briefings } from "@/lib/briefings";
import { chartId } from "@/lib/share";
import {
  LANDSCAPE_VIEW,
  SECTOR_SECTIONS,
  chartHref,
  chartTitles,
  dashboardViews,
  dashboardsHref,
  hasLandscape,
  sectionHref,
} from "@/lib/sectors/views";
import chartIndex from "./chart-index.json";
import { allReports, makeSlug, protocolResearch, seriesMeta } from "@/app/reports/data";

export type Hit = { kind: "briefing" | "chart" | "dashboard" | "company" | "research"; title: string; href: string; context: string;
  /** YYYYMMDD for dated pieces (day 0 when only the month is known), for newest-first order. */
  date?: number };
type Entry = Hit & { text: string };

const MONTHS = "jan feb mar apr may jun jul aug sep oct nov dec".split(" ");
/** "2026-12-03…", "3 Apr 2023", "Jun 2025" or month + year as a sortable YYYYMMDD number. */
function dateKey(date: string): number | undefined {
  const iso = date.match(/^(\d{4})-(\d{2})-(\d{2})/);
  if (iso) return Number(`${iso[1]}${iso[2]}${iso[3]}`);
  const parts = date.trim().split(/\s+/).reverse();
  const year = Number(parts[0]);
  const month = MONTHS.indexOf((parts[1] ?? "").slice(0, 3).toLowerCase());
  if (!year || month < 0) return undefined;
  return year * 10000 + (month + 1) * 100 + (Number(parts[2]) || 0);
}

const sectorName = (slug: string) => categories.find((c) => c.slug === slug)?.name ?? slug;
const norm = (s: string) =>
  s.toLowerCase().normalize("NFKD").replace(/[\u0300-\u036f]/g, "").replace(/[^a-z0-9%$.]+/g, " ");

export const searchWords = (q: string): string[] =>
  [...new Set(norm(q).split(" ").map((w) => w.replace(/^\.+|\.+$/g, "")).filter((w) => w.length >= 2))].slice(0, 8);

function chartLink(slug: string, title: string): string {
  const views = dashboardViews(slug);
  if (views.some((v) => chartTitles(slug, v.id).includes(title))) return chartHref(slug, title);
  if (views.length === 1) return `/dashboards/${slug}/${views[0].id}#${chartId(title)}`;
  return dashboardsHref(slug) ?? `/dashboards/${slug}`;
}

let cached: Entry[] | null = null;

function entries(): Entry[] {
  if (cached) return cached;
  const out: Entry[] = [];
  const add = (hit: Hit, extra = "") => out.push({ ...hit, text: norm(`${hit.title} ${hit.context} ${extra}`) });

  for (const { slug, title } of chartIndex as { slug: string; title: string }[]) {
    add({ kind: "chart", title, href: chartLink(slug, title), context: `${sectorName(slug)} dashboards` });
  }
  for (const c of categories) {
    add({ kind: "dashboard", title: `${c.name} overview`, href: `/dashboards/${c.slug}`, context: c.summary });
    if (hasLandscape(c.slug)) {
      add({ kind: "dashboard", title: `${c.name} industry landscape`, href: `/dashboards/${c.slug}/${LANDSCAPE_VIEW.id}`,
        context: "Who is building the sector, in groups" }, "companies map");
    }
    const views = dashboardViews(c.slug);
    for (const v of views.length > 1 ? views : []) {
      add({ kind: "dashboard", title: `${c.name}: ${v.name}`, href: `/dashboards/${c.slug}/${v.id}`, context: v.description ?? `${c.name} dashboards` });
    }
    for (const s of SECTOR_SECTIONS[c.slug] ?? []) {
      add({ kind: "dashboard", title: `${c.name}: ${s.name}`, href: sectionHref(c.slug, s.id), context: s.description ?? `${c.name} dashboards` });
    }
  }
  const profiled = new Set<string>();
  for (const p of PROFILES) {
    profiled.add(p.name);
    add({ kind: "company", title: p.name, href: `/companies/${p.ticker.toLowerCase()}`,
      context: `Company profile · ${p.ticker} · ${p.sectors.map((s) => s.name).join(", ")}` });
  }
  const listed = new Map<string, Entry>();
  for (const l of landscapes) {
    for (const g of l.groups) {
      for (const co of g.companies) {
        if (profiled.has(co.name)) continue;
        const where = `${sectorName(l.slug)}: ${g.name}`;
        const prior = listed.get(co.name);
        if (prior) {
          prior.context += ` · ${where}`;
          prior.text += ` ${norm(where)}`;
          continue;
        }
        const hit: Entry = {
          kind: "company",
          title: co.name,
          href: profileHref(co.name, co.ticker) ?? `/dashboards/${l.slug}/${LANDSCAPE_VIEW.id}`,
          context: `${co.ticker ? `${co.ticker} · ` : ""}${where}`,
          text: norm(`${co.name} ${co.ticker ?? ""} ${where}`),
        };
        listed.set(co.name, hit);
        out.push(hit);
      }
    }
  }
  for (const a of allArticles()) {
    const about = "standfirst" in a ? a.standfirst : (a.description ?? a.topics);
    add({ kind: "research", title: a.title, href: `/research/${a.slug}`, context: `${a.date} · ${about}`,
      date: dateKey("published" in a ? a.published : a.date) });
  }
  for (const b of briefings()) {
    // The whole briefing is published, so its text is searched, not only its title.
    const body = b.html.replace(/<[^>]+>/g, " ").replace(/&[a-z#0-9]+;/gi, " ");
    add({ kind: "briefing", title: b.title, href: `/briefing/${b.slug}`, context: b.standfirst, date: dateKey(b.slug) }, body);
  }
  for (const r of allReports()) {
    add({ kind: "research", title: `${seriesMeta[r.series].label}, ${r.month} ${r.year}`, href: `/reports/${makeSlug(r.series, r.month, r.year)}`,
      context: `Report · ${r.month} ${r.year} · ${r.insight}`, date: dateKey(`${r.month} ${r.year}`) });
  }
  for (const r of protocolResearch) {
    add({ kind: "research", title: r.title, href: `/reports/${r.slug}`, context: `Report · ${r.date} · ${r.description[0] ?? ""}`,
      date: dateKey(r.date) });
  }
  cached = out;
  return out;
}

const matches = (text: string, word: string) => text.includes(word);

/** Site pages matching the words: every word where possible, else the most words. */
export function searchSite(words: string[], perKind = 8): Record<Hit["kind"], Hit[]> {
  const scored = entries()
    .map((e) => {
      const found = words.filter((w) => matches(e.text, w)).length;
      const inTitle = words.filter((w) => norm(e.title).includes(w)).length;
      return { e, found, score: found * 10 + inTitle };
    })
    .filter((s) => s.found > 0);
  const all = scored.filter((s) => s.found === words.length);
  const pool = all.length ? all : words.length > 1 ? scored.filter((s) => s.found >= Math.ceil(words.length / 2)) : [];
  // Dated pieces newest first; undated pages (charts, dashboards, companies) by how well they match.
  pool.sort((a, b) => (b.e.date ?? 0) - (a.e.date ?? 0) || b.score - a.score);
  const by: Record<Hit["kind"], Hit[]> = { briefing: [], chart: [], dashboard: [], company: [], research: [] };
  for (const { e } of pool) {
    if (by[e.kind].length < perKind) by[e.kind].push({ kind: e.kind, title: e.title, href: e.href, context: e.context, date: e.date });
  }
  return by;
}

export const MEDIA_GROUPS: { id: string; title: string; kinds: LibraryKind[]; blurb: string }[] = [
  { id: "podcasts", title: "Podcasts", kinds: ["podcast_episode"], blurb: "Episodes from the shows on the research list, with summary points." },
  { id: "reports", title: "Reports & articles", kinds: ["report", "newsletter_post"], blurb: "Institutional reports and newsletter posts, with summary points where the source is free." },
  { id: "news", title: "News", kinds: ["news_article"], blurb: "Stories the news agent rated significant. Headline and link only." },
];

/** Podcasts, reports, articles and news: the latest, or those matching every word. */
export async function searchMedia(words: string[], limit = 8): Promise<Record<string, LibraryItem[]>> {
  const q = encodeURIComponent(words.join(" "));
  const lists = await Promise.all(
    MEDIA_GROUPS.map((g) =>
      getLibrary<LibraryItem[]>(`/library/search?q=${q}&kinds=${g.kinds.join(",")}&limit=${limit}&days=${words.length ? 180 : 30}`, []),
    ),
  );
  return Object.fromEntries(
    MEDIA_GROUPS.map((g, i) => [
      g.id,
      [...lists[i]].sort((a, b) => (b.published_at ?? "").localeCompare(a.published_at ?? "")).slice(0, limit),
    ]),
  );
}
