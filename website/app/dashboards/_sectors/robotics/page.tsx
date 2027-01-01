import type { Metadata } from "next";
import MonthlyLinesCard from "@/components/MonthlyLinesCard";
import RankedBarsCard, { type RankedRow } from "@/components/RankedBarsCard";
import RoboticsMargins from "./RoboticsMargins";
import { FeesAgainstRewards, GeodnetMonthly, type DepinData } from "./DecentralisedRobotics";
import { formatCount } from "@/lib/format";
import { fetchSignalMetadata } from "@/lib/market";
import type { DepinMarketsData } from "../crypto/Depin";
import type { HeliumNetworkData } from "../crypto/Helium";
import { PhysicalAiMonitor, type AkashSpendData } from "./PhysicalAiMonitor";
import { AdoptionStats, InstallationsByCountry, type PhysicalAiAdoptionData } from "./Adoption";
import { HumanoidClaims, type HumanoidDisclosuresData } from "./Humanoids";
import { DeploymentScoreboard, WaymoRides } from "./Deployment";
import { RobotEconomics, ReliabilityNines } from "./Economics";
import { RobotTestResults, RoundsAndExits, type RoboticsEvidenceData } from "./Evidence";
import { chartNotes } from "@/lib/notes";
import {
  quarterMonth,
  quarterName,
  yearBefore,
  type JaraData,
  type RobotTradeData,
} from "@/lib/robotics";

export const revalidate = 3600;

export const metadata: Metadata = {
  title: "Robotics — Market Intelligence — Jacob Joseph",
};

const serif = { fontFamily: "var(--font-dm-serif), Georgia, serif" };
const TOP_EXPORTERS = 10;
// Plain names where Comtrade's own carry history, such as "USA and Puerto Rico (...1980)".
const COUNTRY_NAMES: Record<string, string> = {
  USA: "United States",
  KOR: "South Korea",
  GBR: "United Kingdom",
  CZE: "Czechia",
  TUR: "Turkey",
  RUS: "Russia",
  VNM: "Vietnam",
  TWN: "Taiwan",
};

const pct = (v: number) => `${Math.round(v)}%`;
const signed = (v: number) => `${v > 0 ? "+" : ""}${v.toFixed(1)}%`;
/** "grew 29.1%" or "fell 3.2%". */
const moved = (v: number) => `${v >= 0 ? "grew" : "fell"} ${Math.abs(v).toFixed(1)}%`;
const change = (now: number, before: number) => ((now / before - 1) * 100);
const list = (items: string[]) =>
  items.length < 2 ? items.join("") : `${items.slice(0, -1).join(", ")} and ${items[items.length - 1]}`;
const usd = (v: number) => (v >= 1e9 ? `$${(v / 1e9).toFixed(2)}B` : `$${Math.round(v / 1e6)}M`);

function Unavailable({ what }: { what: string }) {
  return (
    <p className="card p-6 text-sm text-ink-3 lg:last:odd:col-span-2">
      Unable to load the {what} right now. Please check back shortly.
    </p>
  );
}

function JapanOrders({ data }: { data: JaraData | null }) {
  const quarters = Object.keys(data?.quarters ?? {}).sort();
  if (!data || quarters.length < 6) return <Unavailable what="Japan Robot Association data" />;
  const q = data.quarters[data.latest];
  const prior = data.quarters[yearBefore(data.latest)];
  const first = data.quarters[quarters[0]];
  const highest = Math.max(...quarters.map((k) => data.quarters[k].book_to_bill));
  const line = (key: "orders_units" | "production_units") =>
    Object.fromEntries(quarters.map((k) => [quarterMonth(k), data.quarters[k][key]]));

  return (
    <MonthlyLinesCard
      title="Japanese robot orders and production"
      what={`JARA members took orders for ${formatCount(q.orders_units)} robots in ${quarterName(data.latest)}${
        prior ? `, ${signed(change(q.orders_units, prior.orders_units))} on a year earlier,` : ""
      } and made ${formatCount(q.production_units)}. Orders were ${q.book_to_bill.toFixed(2)} times production${
        q.book_to_bill === highest ? ", the highest ratio in the series" : ""
      }.`}
      unitLabel="Robots ordered and produced each quarter, units"
      unit="count"
      period="quarter"
      series={[
        { name: "Orders", color: "var(--chart-1)", strong: true, data: line("orders_units") },
        { name: "Production", color: "var(--chart-2)", data: line("production_units") },
      ]}
      notes={chartNotes(
        [
          `Orders running ahead of production build a backlog, so Japanese output should keep rising for several quarters. Orders were close to production in ${quarterName(quarters[0])}, at ${first.book_to_bill.toFixed(2)} times.`,
          `${pct(q.export_share)} of robots shipped went abroad, so Japan's robot makers depend on factory investment elsewhere, above all in China.`,
          `Value per robot shipped rose from ¥${first.yen_m_per_unit.toFixed(1)} million to ¥${q.yen_m_per_unit.toFixed(1)} million. That reflects prices, a shift to larger robots and the yen's exchange rate together.`,
        ],
        [
          "Watch the ratio of orders to production: a fall back towards 1 would mean the order surge has passed.",
          `Watch domestic shipments, ${pct(100 - q.export_share)} of the total: Japan's own labour shortage would show up there first.`,
          "The narrative weakens if orders fall while production keeps rising, which would leave makers with stock and pressure on prices.",
        ],
        [
          "Units and value from JARA's quarterly survey of its member companies, which include FANUC, Yaskawa, Kawasaki and Nachi. Members make most of Japan's industrial robots, but not all; JARA's annual figures, which include non-members, are a separate series.",
          "Each quarter's workbook also restates the same quarter a year earlier; this page uses the latest figure for each quarter. Public workbooks start in 2025, so the series starts in 2024.",
        ],
      )}
      source={{ label: "Japan Robot Association, quarterly statistics", href: data.source }}
    />
  );
}

function JapanApplications({ data }: { data: JaraData | null }) {
  const apps = data?.quarters[data.latest]?.applications;
  if (!data || !apps) return <Unavailable what="Japan Robot Association data" />;
  const before = data.quarters[yearBefore(data.latest)]?.applications ?? {};
  const total = Object.values(apps).reduce((a, b) => a + b, 0);
  const named = Object.entries(apps)
    .filter(([name]) => name !== "Unspecified" && name !== "Other applications")
    .sort((a, b) => b[1] - a[1]);
  const rest = Object.entries(apps).filter(([name]) => name === "Unspecified" || name === "Other applications");
  const growth = (name: string) => (before[name] ? change(apps[name], before[name]) : undefined);
  const row = ([name, units]: [string, number], muted = false): RankedRow => ({
    name,
    value: units,
    label: formatCount(units),
    muted,
    details: [
      ["Share of shipments", pct((units / total) * 100)],
      ...(growth(name) !== undefined ? ([["On a year earlier", signed(growth(name)!)]] as [string, string][]) : []),
    ],
  });
  const [top] = named;
  // The fastest-growing of the larger uses, other than the largest, which the sentence names already.
  const fastest = named.filter(([n]) => n !== top[0] && growth(n) !== undefined && apps[n] >= total * 0.05).sort((a, b) => growth(b[0])! - growth(a[0])!)[0];

  return (
    <RankedBarsCard
      title="What Japanese robots are used for"
      what={`${top[0]} took the most robots shipped in ${quarterName(data.latest)}, ${pct((top[1] / total) * 100)} of the total.${
        growth(top[0]) !== undefined ? ` It ${moved(growth(top[0])!)} on a year earlier.` : ""
      }${
        fastest ? ` Of the other larger uses, ${fastest[0].toLowerCase()} ${moved(growth(fastest[0])!)}, the most.` : ""
      }`}
      unitLabel={`Robots shipped by JARA members in ${quarterName(data.latest)}, by application, units`}
      rows={[...named.map((r) => row(r)), ...rest.map((r) => row(r, true))]}
      notes={chartNotes(
        [
          "Robots are moving beyond welding and painting car bodies, their traditional work, into handling, assembly and electronics.",
          "Cleanroom robots move silicon wafers and flat panels, so their shipments follow investment in chip and display plants.",
          "Material handling, such as picking and moving parts, is the work most exposed to labour shortages in warehouses and factories.",
        ],
        [
          "Watch cleanroom shipments as a read on semiconductor equipment spending.",
          "Watch assembly and material handling for robots taking on less structured work.",
          "The narrative weakens if growth stays concentrated in a single application, which would tie the industry to one cycle.",
        ],
        [
          "Units shipped, domestic and export together, by the main application JARA records. Groups such as welding combine their sub-applications (arc, spot and laser welding).",
          "Other and unspecified applications are shown in grey.",
        ],
      )}
      source={{ label: "Japan Robot Association, quarterly statistics", href: data.source }}
    />
  );
}

function RobotTrade({ data }: { data: RobotTradeData | null }) {
  const year = data?.latest_complete;
  const exports = year ? data?.years[year]?.exports : undefined;
  if (!data || !year || !exports || Object.keys(exports).length < 10) return <Unavailable what="robot trade data" />;
  const prevYear = String(Number(year) - 1);
  const prev = data.years[prevYear]?.exports ?? {};
  const imports = data.years[year].imports;
  const total = Object.values(exports).reduce((s, v) => s + v.value, 0);
  const ranked = Object.entries(exports).sort((a, b) => b[1].value - a[1].value);
  const top = ranked.slice(0, TOP_EXPORTERS);
  const others = ranked.slice(TOP_EXPORTERS);
  const name = (iso: string) => COUNTRY_NAMES[iso] ?? data.countries[iso] ?? iso;
  const rank = (flow: Record<string, { value: number }>) =>
    Object.entries(flow).sort((a, b) => b[1].value - a[1].value).map(([iso]) => iso);
  const prevRank = rank(prev);
  const climbers = top
    .map(([iso], i) => ({ iso, from: prevRank.indexOf(iso), to: i }))
    .filter((c) => c.from > c.to && c.to < 3);
  const [topImporter] = rank(imports);
  const shareOf = (iso: string) => (exports[iso] ? (exports[iso].value / total) * 100 : 0);
  const rows: RankedRow[] = [
    ...top.map(([iso, v]) => ({
      name: name(iso),
      value: v.value,
      label: usd(v.value),
      details: [
        ["Share of exports", pct((v.value / total) * 100)],
        ...(prev[iso] ? ([[`On ${prevYear}`, signed(change(v.value, prev[iso].value))]] as [string, string][]) : []),
        ...(v.units ? ([["Units reported", formatCount(v.units)]] as [string, string][]) : []),
      ] as [string, string][],
    })),
    {
      name: `${others.length} other countries`,
      value: others.reduce((s, [, v]) => s + v.value, 0),
      label: usd(others.reduce((s, [, v]) => s + v.value, 0)),
      muted: true,
    },
  ];

  return (
    <RankedBarsCard
      title="Who exports industrial robots"
      what={`Countries reported ${usd(total)} of industrial robot exports in ${year}. ${name(top[0][0])} sold the most, ${pct(shareOf(top[0][0]))} of the total${
        climbers.length ? `, and ${name(climbers[0].iso)} rose to number ${climbers[0].to + 1}, from ${climbers[0].from + 1} in ${prevYear}` : ""
      }.`}
      unitLabel={`Exports of industrial robots (HS ${data.hs_code}) in ${year}, US dollars`}
      rows={rows}
      notes={chartNotes(
        [
          `Robot making is concentrated: the three largest exporters, ${list(ranked.slice(0, 3).map(([iso]) => name(iso)))}, sold ${pct(ranked.slice(0, 3).reduce((s, [iso]) => s + shareOf(iso), 0))} of all exports.`,
          exports[topImporter] && ranked.findIndex(([iso]) => iso === topImporter) < 3
            ? `${name(topImporter)} is also the largest importer, buying ${usd(imports[topImporter].value)} of robots in ${year}: it both sells robots abroad and buys more from abroad than anyone else.`
            : `${name(topImporter)} is the largest importer, buying ${usd(imports[topImporter].value)} of robots in ${year}.`,
          "A rising Chinese share of exports would mean its makers are competing with Japanese and European ones abroad, not only at home.",
        ],
        [
          `Watch ${Number(year) + 1}'s figures as countries report: whether China keeps gaining on Japan and Germany.`,
          "Watch imports by the United States, Mexico and India, where new factories are being built as supply chains move.",
          "The narrative weakens if the trade total stalls for several years while Japanese orders keep rising, which would mean more robots are made in the countries that install them, as China increasingly does.",
        ],
        [
          `Trade in customs code HS ${data.hs_code}, "industrial robots not elsewhere specified", as each country reports it to the UN. This is trade across borders, not robots installed: robots made and installed in the same country never appear.`,
          "A year is shown once its reporters account for at least 95% of the year before's exports, since countries report over a year or more. Values are in US dollars at the exchange rates of the time.",
        ],
      )}
      source={{ label: "UN Comtrade", href: data.source }}
    />
  );
}

export default async function RoboticsPage() {
  const [jara, trade, depin, markets, helium, akash, adoption, humanoids, evidence] = await Promise.all([
    fetchSignalMetadata<JaraData>("jara_robot_statistics"),
    fetchSignalMetadata<RobotTradeData>("robot_trade"),
    fetchSignalMetadata<DepinData>("depin_robotics"),
    fetchSignalMetadata<DepinMarketsData>("depin_markets"),
    fetchSignalMetadata<HeliumNetworkData>("helium_network"),
    fetchSignalMetadata<AkashSpendData>("akash_gpu_network"),
    fetchSignalMetadata<PhysicalAiAdoptionData>("physical_ai_adoption"),
    fetchSignalMetadata<HumanoidDisclosuresData>("humanoid_disclosures"),
    fetchSignalMetadata<RoboticsEvidenceData>("robotics_evidence"),
  ]);

  return (
    <section>

      <h2 id="adoption" className="text-2xl mb-4 scroll-mt-32" style={serif}>
        Adoption
      </h2>
      <div className="grid items-start gap-6 lg:grid-cols-2 mb-12">
        <AdoptionStats data={adoption} />
        <InstallationsByCountry data={adoption} />
        <DeploymentScoreboard data={adoption} />
        <WaymoRides data={adoption} />
        <HumanoidClaims data={humanoids} />
      </div>

      <h2 id="reliability" className="text-2xl mb-4 scroll-mt-32" style={serif}>
        Reliability
      </h2>
      <p className="text-sm text-ink-2 leading-relaxed mb-6 max-w-xl">
        Demonstrations show what a robot can do once. Deployment depends on how often it succeeds, how often a person has to
        step in, and who measured it.
      </p>
      <div className="grid items-start gap-6 lg:grid-cols-2 mb-12">
        <RobotTestResults data={evidence} />
      </div>

      <h2 id="economics" className="text-2xl mb-4 scroll-mt-32" style={serif}>
        Economics
      </h2>
      <div className="grid items-start gap-6 lg:grid-cols-2 mb-12">
        <RobotEconomics />
        <ReliabilityNines />
      </div>

      <h2 id="funding" className="text-2xl mb-4 scroll-mt-32" style={serif}>
        Funding and Exits
      </h2>
      <div className="grid items-start gap-6 lg:grid-cols-2 mb-12">
        <RoundsAndExits data={evidence} />
      </div>

      <h2 id="production" className="text-2xl mb-4 scroll-mt-32" style={serif}>
        Production
      </h2>
      <div className="grid items-start gap-6 lg:grid-cols-2 mb-12">
        <JapanOrders data={jara} />
      </div>

      <h2 id="demand" className="text-2xl mb-4 scroll-mt-32" style={serif}>
        Demand
      </h2>
      <div className="grid items-start gap-6 lg:grid-cols-2 mb-12">
        <JapanApplications data={jara} />
        <RobotTrade data={trade} />
      </div>

      <h2 id="companies" className="text-2xl mb-4 scroll-mt-32" style={serif}>
        Companies
      </h2>
      <div className="grid items-start gap-6 lg:grid-cols-2 mb-12">
        <RoboticsMargins />
      </div>

      <h2 id="physical-ai-depin" className="text-2xl mb-4 scroll-mt-32" style={serif}>
        DePIN for Physical AI
      </h2>
      <p className="text-sm text-ink-2 leading-relaxed mb-6 max-w-xl">
        Crypto networks are more likely to supply robot makers than to compete with them: real-world data, positioning,
        compute and connectivity. The test is whether paying customers show up.
      </p>
      <div className="grid items-start gap-6 lg:grid-cols-2 mb-12">
        <PhysicalAiMonitor markets={markets} robotics={depin} helium={helium} akash={akash} />
      </div>

      <h2 id="decentralised-robotics" className="text-2xl mb-4 scroll-mt-32" style={serif}>
        Decentralised Robotics
      </h2>
      <p className="text-sm text-ink-2 leading-relaxed mb-6 max-w-xl">
        Crypto networks that sell services to robots and machines, positioning from GEODNET and shared maps from Auki:
        do paying customers cover the token rewards that fund the hardware?
      </p>
      <div className="grid items-start gap-6 lg:grid-cols-2 mb-12">
        <FeesAgainstRewards data={depin} />
        <GeodnetMonthly data={depin} />
      </div>
    </section>
  );
}
