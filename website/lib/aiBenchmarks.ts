/** One model's GPQA Diamond result from Epoch AI, for models with a compute figure. */
export type BenchmarkModel = {
  name: string;
  org: string;
  date: string;
  /** Share of questions right, 0 to 1. */
  score: number;
  /** Training compute in FLOP. */
  compute: number;
};

export type BenchmarkData = { as_of: string; models: BenchmarkModel[] };

/** Each model that set a new low for the compute needed to reach `threshold`. */
export function frontier(models: BenchmarkModel[], threshold: number): BenchmarkModel[] {
  const steps: BenchmarkModel[] = [];
  const byDate = [...models].sort((a, b) => a.date.localeCompare(b.date) || a.compute - b.compute);
  for (const m of byDate) {
    if (m.score >= threshold && (steps.length === 0 || m.compute < steps[steps.length - 1].compute)) {
      steps.push(m);
    }
  }
  return steps;
}

/** One point in time: the frontier for each threshold, by its label. */
export type FrontierRow = { time: number } & Record<string, number | string | boolean | undefined>;

/**
 * A row at each date any frontier moves, plus one at `end` so the lines run to
 * today. For each label: the compute (`label`), the model holding it
 * (`label:name`) and whether it moved on this date (`label:new`).
 */
export function frontierRows(frontiers: Record<string, BenchmarkModel[]>, end: string): FrontierRow[] {
  const dates = new Set([end]);
  for (const steps of Object.values(frontiers)) for (const s of steps) dates.add(s.date);
  return [...dates].sort().map((day) => {
    const row: FrontierRow = { time: Date.parse(`${day}T00:00:00Z`) };
    for (const [label, steps] of Object.entries(frontiers)) {
      const held = steps.filter((s) => s.date <= day).pop();
      if (!held) continue;
      row[label] = held.compute;
      row[`${label}:name`] = held.name;
      row[`${label}:new`] = held.date === day;
    }
    return row;
  });
}

const MONTH = (365.25 / 12) * 24 * 3600 * 1000;

export const monthsBetween = (from: string, to: string) =>
  (Date.parse(`${to}T00:00:00Z`) - Date.parse(`${from}T00:00:00Z`)) / MONTH;

/** How many months it took, on average, to halve the compute, from first reaching the score to `end`. */
export function halvingMonths(steps: BenchmarkModel[], end: string): number | undefined {
  if (steps.length < 2) return undefined;
  const fall = steps[0].compute / steps[steps.length - 1].compute;
  return fall > 1 ? monthsBetween(steps[0].date, end) / Math.log2(fall) : undefined;
}
