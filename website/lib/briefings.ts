// Daily briefings published from the private research terminal, read from
// content/briefings/*.json at build time. Server-only: it reads the disk.
import { readdirSync, readFileSync } from "node:fs";
import path from "node:path";

export type Briefing = {
  /** ISO date; also the address, /briefing/<slug>. */
  slug: string;
  title: string;
  standfirst: string;
  /** HTML written by market-terminal/app/publish.py from Markdown, with raw HTML escaped. */
  html: string;
};

const DIR = path.join(process.cwd(), "content", "briefings");

/** Newest first. */
export function briefings(): Briefing[] {
  let files: string[] = [];
  try {
    files = readdirSync(DIR).filter((f) => f.endsWith(".json"));
  } catch {
    return [];
  }
  return files
    .map((f) => JSON.parse(readFileSync(path.join(DIR, f), "utf8")) as Briefing)
    .sort((a, b) => b.slug.localeCompare(a.slug));
}

/** "Thursday 31 December 2026" */
export function longDate(iso: string): string {
  const day = new Date(`${iso}T00:00:00Z`);
  const part = (options: Intl.DateTimeFormatOptions) =>
    day.toLocaleDateString("en-GB", { timeZone: "UTC", ...options });
  return `${part({ weekday: "long" })} ${part({ day: "numeric", month: "long", year: "numeric" })}`;
}
