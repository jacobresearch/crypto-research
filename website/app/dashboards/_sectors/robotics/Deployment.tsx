import RankedBarsCard from "@/components/RankedBarsCard";
import { chartNotes } from "@/lib/notes";
import type { PhysicalAiAdoptionData } from "./Adoption";

// Where robots are doing paid work: robotaxi rides, fleets and cities, and humanoid shipments.
// Same signal as Adoption.tsx (market-terminal/app/ingestion/physical_ai_adoption.py).

const serif = { fontFamily: "var(--font-dm-serif), Georgia, serif" };
const WAYMO = "https://waymo.com/blog/2026/12/2026-year-in-review/";
const count = (v: number) => (v >= 1e6 ? `${(v / 1e6).toFixed(1).replace(/\.0$/, "")}M` : v >= 1e3 ? `${Math.round(v / 1e3)}K` : String(v));
const month = (p: string) =>
  new Date(`${p}-01T00:00:00Z`).toLocaleDateString("en-GB", { month: "short", year: "numeric", timeZone: "UTC" });

type Figure = PhysicalAiAdoptionData["series"][string][string][string];
const latest = (byPeriod: Record<string, Figure> | undefined, kind = "reported") => {
  const period = Object.keys(byPeriod ?? {}).filter((p) => byPeriod![p].kind === kind).sort().at(-1);
  return period ? { period, ...byPeriod![period] } : undefined;
};
const shown = (f: Figure) => `${count(f.value)}${f.approximate ? "+" : ""}`;

function Tile({ label, value, note, href }: { label: string; value: string; note: string; href: string }) {
  return (
    <div className="card p-5">
      <p className="text-xs text-ink-3 mb-1">{label}</p>
      <p className="text-2xl tabular-nums" style={serif}>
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

export function DeploymentScoreboard({ data }: { data: PhysicalAiAdoptionData | null }) {
  const s = data?.series;
  const rides = latest(s?.robotaxi_weekly_rides?.Waymo);
  const fleet = latest(s?.robotaxi_fleet?.Waymo);
  const cities = s?.robotaxi_cities?.Waymo;
  const apollo = latest(s?.driverless_rides_quarter?.["Apollo Go"]);
  const apolloCities = latest(s?.robotaxi_cities?.["Apollo Go"]);
  const humanoids = latest(s?.humanoid_shipments_ytd?.World);
  const humanoidForecast = latest(s?.humanoid_shipments?.World, "forecast");
  if (!rides || !humanoids) {
    return <p className="card p-6 text-sm text-ink-3 lg:col-span-2">The deployment figures arrive with the next daily update. Please check back shortly.</p>;
  }
  const cityPeriods = Object.keys(cities ?? {}).sort();
  const firstCity = cityPeriods[0] ? cities![cityPeriods[0]] : undefined;
  const lastCity = cityPeriods.at(-1) ? cities![cityPeriods.at(-1)!] : undefined;
  return (
    <div className="lg:col-span-2">
      <h3 className="text-lg mb-1" style={serif}>
        Deployment scoreboard
      </h3>
      <p className="text-sm text-ink-2 leading-relaxed mb-4 max-w-2xl">
        Robots doing paid work outside the factory, as the operators and one research firm count them. Each figure is the latest
        published; a company&apos;s own count is marked as such.
      </p>
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        <Tile label={`Waymo rides in a week, ${month(rides.period)}`} value={shown(rides)} note={`Company-reported: ${rides.stated}.`} href={rides.url} />
        {fleet && lastCity && firstCity && (
          <Tile label="Waymo fleet and cities" value={`${shown(fleet)} cars`}
            note={`Company-reported: ${lastCity.value} US cities at the end of 2026, up from ${firstCity.value} at the start.`} href={fleet.url} />
        )}
        {apollo && (
          <Tile label="Baidu Apollo Go driverless rides, Q1 2026" value={count(apollo.value)}
            note={`Company-reported${apolloCities ? `; ${apolloCities.value} cities by ${month(apolloCities.period)}` : ""}.`} href={apollo.url} />
        )}
        <Tile label={`Humanoids shipped worldwide, Jan–${month(humanoids.period).split(" ")[0]} 2026`} value={shown(humanoids)}
          note="Counterpoint Research estimate, headline figure." href={humanoids.url} />
        {humanoidForecast && (
          <Tile label={`Humanoid shipments forecast, ${humanoidForecast.period}`} value={shown(humanoidForecast)}
            note="A Counterpoint forecast, not a count." href={humanoidForecast.url} />
        )}
      </div>
    </div>
  );
}

export function WaymoRides({ data }: { data: PhysicalAiAdoptionData | null }) {
  const byPeriod = data?.series.robotaxi_weekly_rides?.Waymo;
  const periods = Object.keys(byPeriod ?? {}).filter((p) => byPeriod![p].kind === "reported").sort();
  if (!byPeriod || periods.length < 2) return null;
  const first = byPeriod[periods[0]];
  const last = byPeriod[periods.at(-1)!];
  const multiple = (last.value / first.value).toFixed(1);
  const rows = periods.map((p) => ({
    name: month(p),
    value: byPeriod[p].value,
    label: shown(byPeriod[p]),
    details: [["Waymo's words", byPeriod[p].stated ?? ""]] as [string, string][],
  }));
  return (
    <RankedBarsCard
      title="Waymo rides a week"
      what={`Waymo gave ${shown(last)} rides in a week in ${month(periods.at(-1)!)}, about ${multiple} times its ${month(periods[0])} figure. Each bar is a week the company chose to report.`}
      unitLabel="Rides in one week, as Waymo reported them"
      rows={rows}
      notes={chartNotes(
        [
          "Robotaxis are the largest paid deployment of physical AI outside factories, and the one with public numbers to track.",
          "Rides grew alongside a larger fleet. Waymo does not publish rides per car or how many of its cars are in service at once, so the figures show scale, not efficiency.",
        ],
        [
          "Watch whether weekly rides pass one million, the target Waymo set for the end of 2026.",
          "Watch Baidu's quarterly results for Apollo Go, the other operator that publishes ride counts.",
        ],
        [
          "Only figures Waymo published, with the week it chose. The 2025 and March 2026 figures are paid rides; December's is all rides. Missing weeks are left out, never estimated.",
        ],
      )}
      source={{ label: "Waymo", href: WAYMO }}
    />
  );
}
