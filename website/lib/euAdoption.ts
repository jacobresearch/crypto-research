/** Eurostat's enterprise AI adoption, as the market-terminal import stores it. */
export type AdoptionData = {
  as_of: string;
  updated?: string;
  /** Country code to size class to year to percent of enterprises using AI. */
  shares: Record<string, Record<string, Record<string, number>>>;
  /** Country code to year to Eurostat flag, such as "b" for a break in the series. */
  flags: Record<string, Record<string, string>>;
  countries: Record<string, string>;
  /** Technologies counted from a later year than the first, which widen the measure. */
  technologies_added: { year: string; code: string; technology: string }[];
  source: string;
};

export const EU = "EU27_2020";
export const ALL_SIZES = "GE10";

/** The 27 member states, in Eurostat's codes. */
export const EU_MEMBERS = [
  "BE", "BG", "CZ", "DK", "DE", "EE", "IE", "EL", "ES", "FR", "HR", "IT", "CY", "LV",
  "LT", "LU", "HU", "MT", "NL", "AT", "PL", "PT", "RO", "SI", "SK", "FI", "SE",
];

/** Size classes, smallest first, with chart names. */
export const SIZE_CLASSES: [string, string][] = [
  ["10-49", "10 to 49 people"],
  ["50-249", "50 to 249 people"],
  ["GE250", "250 or more"],
];

/** Years whose measure counts more technologies than the year before. */
export const widenedYears = (data: AdoptionData) => [...new Set(data.technologies_added.map((t) => t.year))].sort();

/** The latest year whose measure matches the one before it, comparable with earlier years. */
export function lastComparableYear(data: AdoptionData, years: string[]): string {
  const widened = new Set(widenedYears(data));
  const comparable = years.filter((y) => !widened.has(y) && !years.some((w) => widened.has(w) && w < y));
  return comparable[comparable.length - 1] ?? years[years.length - 1];
}
