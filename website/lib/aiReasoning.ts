/** Effort bands, least reasoning first. */
export const BANDS = ["off", "low", "medium", "highest"] as const;
export type Band = (typeof BANDS)[number];

export const BAND_LABELS: Record<Band, string> = {
  off: "Off or minimal",
  low: "Low",
  medium: "Medium",
  highest: "Highest tested",
};

/** [the lab's own name for the setting, share of questions right from 0 to 1]. */
export type BandScore = [string, number];

export type EffortModel = {
  name: string;
  org: string;
  date: string;
  /** By benchmark key, the score in each band tested. */
  scores: Record<string, Partial<Record<Band, BandScore>>>;
};

export type EffortData = { as_of: string; models: EffortModel[] };

/** Scores in band order, least reasoning first, skipping bands not tested. */
export const tested = (scores: Partial<Record<Band, BandScore>>) =>
  BANDS.flatMap((b) => (scores[b] ? [{ band: b, setting: scores[b]![0], score: scores[b]![1] }] : []));

/** Points gained from the least reasoning tested to the most, as a share (0.4 = 40 points). */
export function gain(scores: Partial<Record<Band, BandScore>>): number {
  const t = tested(scores);
  return t[t.length - 1].score - t[0].score;
}

export function median(values: number[]): number {
  const sorted = [...values].sort((a, b) => a - b);
  const mid = Math.floor(sorted.length / 2);
  return sorted.length % 2 ? sorted[mid] : (sorted[mid - 1] + sorted[mid]) / 2;
}
