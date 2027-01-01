import RankedBarsCard from "@/components/RankedBarsCard";
import { chartNotes } from "@/lib/notes";

// Robots installed and in use, as IFR and companies publish them.
// market-terminal/app/ingestion/physical_ai_adoption.py (figures in app/config/physical_ai_figures.yaml).

type Figure = {
  value: number;
  kind: "reported" | "forecast";
  class: string;
  source: string;
  url: string;
  published: string;
  approximate?: boolean;
  stated?: string;
};
type ByRegion = Record<string, Record<string, Figure>>;
export type PhysicalAiAdoptionData = { as_of: string; series: Record<string, ByRegion> };

const IFR = "https://ifr.org/ifr-press-releases/news/five-million-robots-now-operate-in-factories-globally";
const count = (v: number) => (v >= 1e6 ? `${(v / 1e6).toFixed(v % 1e6 ? 2 : 0)}M` : v >= 1e3 ? `${Math.round(v / 1e3)}K` : String(v));
const words = (v: number) => v.toLocaleString("en-GB");

function Unavailable() {
  return <p className="card p-6 text-sm text-ink-3">The robot adoption figures arrive with the next daily update. Please check back shortly.</p>;
}

function Stat({ label, value, note, href }: { label: string; value: string; note: string; href: string }) {
  return (
    <div className="card p-5">
      <p className="text-xs text-ink-3 mb-1">{label}</p>
      <p className="text-2xl tabular-nums" style={{ fontFamily: "var(--font-dm-serif), Georgia, serif" }}>
        {value}
      </p>
      <p className="text-xs text-ink-3 mt-1">
        {note}{" "}
        <a className="underline" href={href}>
          Source
        </a>
      </p>
    </div>
  );
}

export function AdoptionStats({ data }: { data: PhysicalAiAdoptionData | null }) {
  const world = data?.series.robot_installations?.World;
  const stock = data?.series.robot_stock?.World;
  const amazon = data?.series.company_robot_fleet?.Amazon;
  if (!world || !stock) return <Unavailable />;
  const reported = Object.keys(world).filter((y) => world[y].kind === "reported").sort();
  const year = reported.at(-1)!;
  const forecast = Object.keys(world).filter((y) => world[y].kind === "forecast").sort()[0];
  const stockYear = Object.keys(stock).sort().at(-1)!;
  const amazonMonth = amazon ? Object.keys(amazon).sort().at(-1) : undefined;
  return (
    <div className="grid gap-4 sm:grid-cols-2 lg:col-span-2">
      <Stat label={`Industrial robots installed, ${year}`} value={world[year].approximate ? `${count(world[year].value)}+` : count(world[year].value)}
        note={`IFR: ${world[year].stated ?? words(world[year].value)}.`} href={world[year].url} />
      <Stat label={`Industrial robots in operation, end ${stockYear}`} value={count(stock[stockYear].value)}
        note={`IFR: ${stock[stockYear].stated ?? words(stock[stockYear].value)}.`} href={stock[stockYear].url} />
      {forecast && (
        <Stat label={`IFR forecast for ${forecast} installations`} value={count(world[forecast].value)}
          note="A forecast by the industry body, not a count." href={world[forecast].url} />
      )}
      {amazon && amazonMonth && (
        <Stat label="Robots in Amazon's warehouses" value={count(amazon[amazonMonth].value)}
          note={`Company-reported, ${new Date(`${amazonMonth}-01T00:00:00Z`).toLocaleDateString("en-GB", { month: "short", year: "numeric", timeZone: "UTC" })}: it ${amazon[amazonMonth].stated ?? "says so"}.`}
          href={amazon[amazonMonth].url} />
      )}
    </div>
  );
}

export function InstallationsByCountry({ data }: { data: PhysicalAiAdoptionData | null }) {
  const byRegion = data?.series.robot_installations;
  if (!byRegion) return <Unavailable />;
  const year = Object.keys(byRegion.World ?? {}).filter((y) => byRegion.World[y].kind === "reported").sort().at(-1);
  if (!year) return <Unavailable />;
  const prev = String(Number(year) - 1);
  const rows = Object.entries(byRegion)
    .filter(([region, f]) => region !== "World" && f[year]?.kind === "reported")
    .map(([region, f]) => {
      const now = f[year];
      const before = f[prev];
      const change = before ? Math.round((now.value / before.value - 1) * 100) : null;
      return {
        name: region,
        value: now.value,
        label: `${now.approximate ? "~" : ""}${words(now.value)}`,
        details: [
          ...(before ? ([[prev, words(before.value)]] as [string, string][]) : []),
          ...(change !== null ? ([["Change", `${change >= 0 ? "+" : "−"}${Math.abs(change)}%`]] as [string, string][]) : []),
        ],
      };
    })
    .sort((a, b) => b.value - a.value);
  if (rows.length < 3) return <Unavailable />;
  const china = byRegion.China?.[year];
  const world = byRegion.World?.[year];
  const share = china && world ? Math.round((china.value / world.value) * 100) : null;
  const falls = rows.filter((r) => byRegion[r.name][prev] && byRegion[r.name][year].value < byRegion[r.name][prev].value).map((r) => r.name);
  return (
    <RankedBarsCard
      title={`Industrial robots installed in ${year}, by country`}
      what={`${share !== null ? `China installed about ${share}% of the world's new industrial robots in ${year}. ` : ""}${
        falls.length ? `Installations fell in ${falls.join(" and ")} from ${prev}.` : ""
      }`}
      unitLabel={`Robots installed in ${year} (change on ${prev} in the tooltip)`}
      rows={rows}
      notes={chartNotes(
        [
          "Factory robots are the physical AI that is already deployed at scale; humanoids are counted in the thousands, these in the hundreds of thousands a year.",
          "China's lead keeps widening, and its own suppliers now sell more robots there than foreign ones, which matters for US–China trade limits on robot parts.",
        ],
        ["Watch next September's IFR release: whether the US keeps second place and whether Japan's fall continues."],
        [
          "IFR World Robotics press releases (the headline figures only; the full report is paid). Figures marked ~ are given by IFR as 'almost' a number. The world share is China's figure divided by IFR's world figure of more than 600,000, so it is approximate.",
        ],
      )}
      source={{ label: "International Federation of Robotics", href: IFR }}
    />
  );
}
