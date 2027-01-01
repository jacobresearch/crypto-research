import { allReports, makeSlug, seriesMeta, type SeriesKey } from "@/app/reports/data";
import { articles } from "@/app/research/data";

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

// Jacob's monthly report series that belong to each sector.
const SERIES: Record<string, SeriesKey[]> = {
  crypto: ["exchange-review", "institutional-adoption"],
  stablecoins: ["stablecoins-report"],
  tokenization: ["stablecoins-report"],
  payments: ["stablecoins-report"],
};

// Words in an article's topics that tie it to a sector.
const TOPIC_WORDS: Record<string, string[]> = {
  crypto: ["crypto", "bitcoin", "ethereum", "exchange", "defi", "xrp", "token"],
  stablecoins: ["stablecoin"],
  tokenization: ["tokeniz", "rwa", "real-world"],
  macro: ["macro", "regulat", "rates"],
  ai: ["ai", "artificial intelligence"],
};

export type ResearchLink = { title: string; date: string; href: string; external: boolean };

/** Jacob's own research for a sector: the latest edition of each report series, then matching articles. */
export function sectorResearch(slug: string): ResearchLink[] {
  const reports = (SERIES[slug] ?? []).map((series) => {
    const [latest] = allReports()
      .filter((r) => r.series === series)
      .sort((a, b) => b.year - a.year || MONTHS.indexOf(b.month) - MONTHS.indexOf(a.month));
    return {
      title: `${seriesMeta[series].label}, ${latest.month} ${latest.year}`,
      date: `${latest.month} ${latest.year}`,
      href: `/reports/${makeSlug(series, latest.month, latest.year)}`,
      external: false,
    };
  });
  const words = TOPIC_WORDS[slug] ?? [];
  const pieces = articles
    .filter((a) => words.some((w) => new RegExp(`\\b${w}`, "i").test(a.topics)))
    .slice(0, 4)
    .map((a) => ({ title: a.title, date: a.date, href: `/research/${a.slug}`, external: false }));
  return [...reports, ...pieces];
}
