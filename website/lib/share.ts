/** The site's public address, for share links and preview images. */
export const SITE_URL = "https://www.jacobjoseph.net";

/** A chart card's anchor id, from its title: "US data centre construction spending" → "us-data-centre-construction-spending". */
export function chartId(title: string): string {
  return title
    .toLowerCase()
    .normalize("NFKD")
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "");
}

export type TableCell = string | number | boolean | null | undefined;
export type TableRow = Record<string, unknown>;

/** Rows as CSV. Columns are every key with a plain value, in first-seen order; nested values are left out. */
export function toCsv(rows: TableRow[]): string {
  const columns: string[] = [];
  for (const row of rows) {
    for (const [key, value] of Object.entries(row)) {
      const plain = value === null || ["string", "number", "boolean"].includes(typeof value);
      if (plain && !columns.includes(key)) columns.push(key);
    }
  }
  const cell = (value: unknown, column = "") => {
    if (value === null || value === undefined) return "";
    // Charts keep dates on a time axis as milliseconds; write them as dates.
    if (column === "time" && typeof value === "number" && value > 1e11) return new Date(value).toISOString().slice(0, 10);
    const text = String(value);
    return /[",\n]/.test(text) ? `"${text.replace(/"/g, '""')}"` : text;
  };
  return [columns.map((c) => cell(c)).join(","), ...rows.map((row) => columns.map((c) => cell(row[c], c)).join(","))].join("\n");
}
