import type { MetadataRoute } from "next";
import { allReports, makeSlug, protocolResearch } from "@/app/reports/data";
import { ANALYSES } from "@/lib/analysis";
import { directory } from "@/lib/companies/directory";
import { sectorProfiles, sectorsWithProfiles } from "@/lib/sectorProfiles";
import { companies as tokenizedCompanies } from "@/lib/tokenizedEquities";
import { briefings } from "@/lib/briefings";
import { categories } from "@/lib/categories";
import { PROFILES } from "@/lib/profiles";
import { allArticles, isPublished } from "@/lib/published";
import { sectorViews } from "@/lib/sectors/views";
import { SITE_URL } from "@/lib/share";

// Built from the same lists the pages are, so new sectors, reports, companies and
// briefings appear by themselves. A new page outside those lists is added to `fixed`.
// Dates are given only where the content has a real one.
export default function sitemap(): MetadataRoute.Sitemap {
  const daily = briefings();
  const fixed = ["", "/dashboards", "/terminal", "/calendar", "/companies", "/research", "/reports", "/media", "/about"];
  const paths = [
    ...fixed,
    ...categories
      .filter((c) => c.live)
      .flatMap((c) => [`/dashboards/${c.slug}`, ...sectorViews(c.slug).map((v) => `/dashboards/${c.slug}/${v.id}`)]),
    ...PROFILES.map((p) => `/companies/${p.ticker.toLowerCase()}`),
    ...Object.keys(ANALYSES).map((t) => `/companies/${t.toLowerCase()}/analysis`),
    ...sectorsWithProfiles().flatMap((s) => sectorProfiles(s).map((c) => `/dashboards/${s}/companies/${c.slug}`)),
    ...tokenizedCompanies.map((c) => `/dashboards/tokenization/tokenized-equities/${c.slug}`),
    ...directory().map((e) => `/company/${e.slug}`),
    ...allReports().map((r) => `/reports/${makeSlug(r.series, r.month, r.year)}`),
    ...protocolResearch.map((r) => `/reports/${r.slug}`),
  ];
  return [
    ...paths.map((path) => ({ url: `${SITE_URL}${path}` })),
    ...allArticles().map((a) => ({
      url: `${SITE_URL}/research/${a.slug}`,
      ...(isPublished(a) && { lastModified: a.published.slice(0, 10) }),
    })),
    ...(daily.length > 0 ? [{ url: `${SITE_URL}/briefing`, lastModified: daily[0].slug }] : []),
    ...daily.map((b) => ({ url: `${SITE_URL}/briefing/${b.slug}`, lastModified: b.slug })),
  ];
}
