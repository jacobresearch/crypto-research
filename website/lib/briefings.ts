// Daily briefings published from the private research terminal, read from
// content/briefings/*.json at build time. Server-only: it reads the disk.
import { readdirSync, readFileSync, statSync } from "node:fs";
import path from "node:path";

export type Briefing = {
  /** ISO date; also the address, /briefing/<slug>. */
  slug: string;
  title: string;
  standfirst: string;
  /** HTML written by market-terminal/app/publish.py from Markdown, with raw HTML escaped. */
  html: string;
  /** The briefing read aloud, if made (market-terminal/app/public_audio.py). */
  audio?: { src: string; minutes: number };
};

const DIR = path.join(process.cwd(), "content", "briefings");
const AUDIO = path.join(process.cwd(), "public", "audio", "briefings");

/** The MP3 is mono at 48 kbps, so its size gives its length. */
function audioFor(slug: string): Briefing["audio"] {
  try {
    const bytes = statSync(path.join(AUDIO, `${slug}.mp3`)).size;
    return { src: `/audio/briefings/${slug}.mp3`, minutes: Math.max(1, Math.round((bytes * 8) / 48000 / 60)) };
  } catch {
    return undefined;
  }
}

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
    .map((b) => ({ ...b, audio: audioFor(b.slug) }))
    .sort((a, b) => b.slug.localeCompare(a.slug));
}

/** "Thursday 31 December 2026" */
export function longDate(iso: string): string {
  const day = new Date(`${iso}T00:00:00Z`);
  const part = (options: Intl.DateTimeFormatOptions) =>
    day.toLocaleDateString("en-GB", { timeZone: "UTC", ...options });
  return `${part({ weekday: "long" })} ${part({ day: "numeric", month: "long", year: "numeric" })}`;
}
