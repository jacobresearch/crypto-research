/** The calendar quarter end nearest a date, as YYYY-MM-DD, so that fiscal
 * quarters ending in different months line up (NVIDIA's ends in late October,
 * Oracle's in November). Matches the aggregation in the market-terminal signals. */
export function nearestQuarterEnd(day: string): string {
  const d = Date.parse(`${day}T00:00:00Z`);
  const year = new Date(d).getUTCFullYear();
  const candidates = [
    Date.UTC(year - 1, 11, 31),
    Date.UTC(year, 2, 31),
    Date.UTC(year, 5, 30),
    Date.UTC(year, 8, 30),
    Date.UTC(year, 11, 31),
    Date.UTC(year + 1, 2, 31),
  ];
  const best = candidates.reduce((a, b) => (Math.abs(b - d) < Math.abs(a - d) ? b : a));
  return new Date(best).toISOString().slice(0, 10);
}

/** "2026-09-30" as "Q3 2026". */
export const quarterLabel = (quarterEnd: string) =>
  `Q${Math.ceil(Number(quarterEnd.slice(5, 7)) / 3)} ${quarterEnd.slice(0, 4)}`;

/** The quarter a year before a calendar quarter end. */
export const yearBefore = (quarterEnd: string) =>
  `${Number(quarterEnd.slice(0, 4)) - 1}${quarterEnd.slice(4)}`;
