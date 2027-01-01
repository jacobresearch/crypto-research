import { getLibrary } from "./market";

export type LibraryKind = "podcast_episode" | "newsletter_post" | "news_article" | "report";

/** One thing the research agents read: a public title, source, date and link. Never a summary. */
export type LibraryItem = {
  kind: LibraryKind;
  source: string;
  title: string;
  url: string | null;
  published_at: string | null;
  categories: string[];
  /** The source itself covers the sector, rather than one episode or post touching on it. */
  source_match: boolean;
  /** Up to five summary points in the research agents' own words; empty for news and paid posts. */
  points?: string[];
};

export const LIBRARY_SECTIONS: { kind: LibraryKind; title: string; blurb: string }[] = [
  { kind: "podcast_episode", title: "Podcasts", blurb: "Latest episodes from the shows on the research list." },
  { kind: "news_article", title: "News", blurb: "Stories the news agent rated significant, from official and trade sources." },
  { kind: "newsletter_post", title: "Newsletters & articles", blurb: "Latest posts from the newsletters on the research list." },
  { kind: "report", title: "Institutional reports", blurb: "Working papers and reports from central banks and standard setters." },
];

export async function fetchLibrary(category: string, limit = 12, days = 60): Promise<LibraryItem[]> {
  return getLibrary<LibraryItem[]>(`/library?category=${encodeURIComponent(category)}&limit=${limit}&days=${days}`, []);
}
