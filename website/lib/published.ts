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

/** Published pieces first, newest first, then the older articles hosted elsewhere. */
export function allArticles(): (Article | PublishedArticle)[] {
  return [...publishedArticles(), ...linkedArticles];
}

export const isPublished = (a: Article | PublishedArticle): a is PublishedArticle => "html" in a;
