/** The grey group for owners without their own colour, as the import names it. */
export const OTHER = "Other";

/** One frontier AI data centre from Epoch AI. */
export type AiDataCenter = {
  name: string;
  /** Owner of the site, not necessarily its user. */
  org: string;
  /** Owner with its own colour on the chart, else "Other". */
  group: string;
  users?: string[];
  country?: string;
  /** Operational IT power in MW on the import date. */
  power: number;
  /** [date, MW] at each change in IT power. Dates after `as_of` are Epoch's projections. */
  points: [string, number][];
};

export type AiDataCenterData = { as_of: string; centres: AiDataCenter[] };

/** IT power in MW at the end of `day`. */
export function powerOn(centre: AiDataCenter, day: string): number {
  let mw = 0;
  for (const [date, value] of centre.points) {
    if (date > day) break;
    mw = value;
  }
  return mw;
}

export const totalOn = (centres: AiDataCenter[], day: string) =>
  centres.reduce((sum, c) => sum + powerOn(c, day), 0);

/** One step of the stacked chart: MW per group from `time` until the next row. */
export type CapacityRow = { time: number; total: number } & Record<string, number>;

/** A row at every date any centre changes, from `start`, summed by group. */
export function capacityRows(centres: AiDataCenter[], groups: string[], start: string): CapacityRow[] {
  const dates = new Set([start]);
  for (const c of centres) for (const [date] of c.points) if (date > start) dates.add(date);

  const rows = [...dates].sort().map((day) => {
    const row = { time: Date.parse(day), total: 0 } as CapacityRow;
    for (const g of groups) row[g] = 0;
    for (const c of centres) {
      const mw = powerOn(c, day);
      row[c.group] += mw;
      row.total += mw;
    }
    return row;
  });

  // Carry the last step to the end of its year, so the chart does not stop mid-way.
  const last = rows[rows.length - 1];
  const endOfYear = Date.UTC(new Date(last.time).getUTCFullYear() + 1, 0, 1);
  return [...rows, { ...last, time: endOfYear }];
}

/** 16663 as "16,700 MW". */
export const formatMw = (mw: number) => `${Number(mw.toPrecision(3)).toLocaleString("en-US")} MW`;
