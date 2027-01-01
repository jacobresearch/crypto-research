// Builds lib/terminal/chart-index.json: every chart card title written as a literal in the
// dashboard code, with its sector, so the Terminal can search charts. Runs before each build
// (npm "prebuild") and can be run by hand: node scripts/chart-index.mjs
import { readdirSync, readFileSync, statSync, writeFileSync } from "node:fs";
import path from "node:path";

const root = path.resolve(path.dirname(new URL(import.meta.url).pathname), "..");
const sectors = path.join(root, "app", "dashboards", "_sectors");
const SLUG = { quantum: "quantum-computing", space: "space-economy" };
// Literal card titles: title="…" in JSX and title: "…" in objects.
const PATTERNS = [/\btitle="([^"{}]{6,120})"/g, /\btitle:\s*"([^"{}]{6,120})"/g];
// Anything that is plainly not a chart.
const SKIP = /^(Share|Download|Source|Close|Open|Show)\b|Jacob Joseph$/i;

const files = (dir) =>
  readdirSync(dir).flatMap((name) => {
    const full = path.join(dir, name);
    return statSync(full).isDirectory() ? files(full) : /\.tsx?$/.test(name) ? [full] : [];
  });

const seen = new Set();
const charts = [];
for (const folder of readdirSync(sectors).sort()) {
  const dir = path.join(sectors, folder);
  if (!statSync(dir).isDirectory()) continue;
  const slug = SLUG[folder] ?? folder;
  for (const file of files(dir)) {
    const text = readFileSync(file, "utf8");
    for (const re of PATTERNS) {
      for (const m of text.matchAll(re)) {
        const title = m[1].trim();
        const key = `${slug}|${title}`;
        if (SKIP.test(title) || seen.has(key)) continue;
        seen.add(key);
        charts.push({ slug, title });
      }
    }
  }
}
writeFileSync(path.join(root, "lib", "terminal", "chart-index.json"), JSON.stringify(charts, null, 1) + "\n");
console.log(`chart index: ${charts.length} charts`);
