/** One model from Epoch AI. Fields Epoch has no figure for are left out. */
export type AiModel = {
  name: string;
  org: string;
  developer: string;
  date: string;
  /** Training compute in FLOP. */
  compute: number;
  confidence?: string;
  parameters?: number;
  /** Compute cost of the training run, in 2023 US dollars. */
  cost?: number;
  dataset?: number;
  /** Dataset size counts tokens. Otherwise images, videos and so on. */
  tokens?: boolean;
  hours?: number;
  /** Among the five largest training runs when released. */
  frontier?: boolean;
};

export type AiModelData = {
  models: AiModel[];
  recent_total: number;
  recent_with_compute: number;
};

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
