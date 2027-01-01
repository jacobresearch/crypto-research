// Articles and newsletters published from the private research terminal, read
// from content/research/*.json at build time. Server-only: it reads the disk.
import { readdirSync, readFileSync } from "node:fs";
import path from "node:path";
import { articles as linkedArticles, type Article } from "@/app/research/data";

export type PublishedArticle = Article & {
  kind: "article" | "newsletter";
  standfirst: string;
  /** HTML written by market-terminal/app/publish.py from Markdown, with raw HTML escaped. */
  html: string;
  /** ISO date, for sorting. */
  published: string;
};

const DIR = path.join(process.cwd(), "content", "research");

export function publishedArticles(): PublishedArticle[] {
  let files: string[] = [];
  try {
    files = readdirSync(DIR).filter((f) => f.endsWith(".json"));
  } catch {
    return [];
  }
  return files
    .map((f) => JSON.parse(readFileSync(path.join(DIR, f), "utf8")) as PublishedArticle)
    .sort((a, b) => b.published.localeCompare(a.published));
}

// Archive dates are "D Mon YYYY" or "Mon YYYY"; a month-only date sorts as day 0, with no day invented.
function archiveKey(date: string): number {
  const [year, month, day] = date.split(" ").reverse();
  const index = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(" ").indexOf(month);
  return Number(year) * 10000 + (index + 1) * 100 + Number(day ?? 0);
}

const sortKey = (a: Article | PublishedArticle): number =>
  "published" in a ? Number(a.published.slice(0, 10).replaceAll("-", "")) : archiveKey(a.date);

/** Every piece, newest first: published pieces and the older articles hosted elsewhere together. */
export function allArticles(): (Article | PublishedArticle)[] {
  return [...publishedArticles(), ...linkedArticles].sort((a, b) => sortKey(b) - sortKey(a));
}

export const isPublished = (a: Article | PublishedArticle): a is PublishedArticle => "html" in a;
