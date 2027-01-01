/** 4.05e11 as "405 billion". */
export function formatCount(value: number): string {
  for (const [size, word] of [
    [1e12, "trillion"],
    [1e9, "billion"],
    [1e6, "million"],
  ] as const) {
    if (value >= size) return `${Number((value / size).toPrecision(3))} ${word}`;
  }
  return Math.round(value).toLocaleString("en-US");
}

export const formatMonth = (date: string) =>
  new Date(`${date}T00:00:00Z`).toLocaleDateString("en-US", {
    month: "short",
    year: "numeric",
    timeZone: "UTC",
  });

/** The grey group for anything without its own colour. Safe to use on the server. */
export const OTHER = "Other";

/** Axis ticks from 0 in round steps (1, 2 or 5 times a power of ten), about `count` of them. */
export function niceTicks(peak: number, count = 5): number[] {
  const rough = peak / count;
  const power = 10 ** Math.floor(Math.log10(rough));
  const step = [1, 2, 5, 10].map((m) => m * power).find((s) => s >= rough) ?? power * 10;
  return Array.from({ length: Math.ceil(peak / step) + 1 }, (_, i) => i * step);
}

/** AI tokens: 3.29T, 561B, 138M. */
export const formatTokens = (v: number) =>
  v >= 1e12 ? `${(v / 1e12).toFixed(2)}T` : v >= 1e9 ? `${Math.round(v / 1e9).toLocaleString("en-US")}B` : `${Math.round(v / 1e6)}M`;
