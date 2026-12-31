import MonthlyLinesCard from "@/components/MonthlyLinesCard";
import StackedShareCard from "@/components/StackedShareCard";
import {
  type FxReservesData,
  type ManufacturingConstructionData,
  type StablecoinSupplyData,
  type WorldTradeData,
} from "@/lib/deglobalisation";
import { formatMonth } from "@/lib/format";
import { fetchSignalMetadata } from "@/lib/market";
import { chartNotes } from "@/lib/notes";
import { quarterMonth, quarterName } from "@/lib/robotics";

const TRADE_COLORS: Record<string, string> = {
  WLD: "var(--chart-1)",
  USA: "var(--chart-2)",
  CHN: "var(--chart-8)",
  JPN: "var(--chart-3)",
  IND: "var(--chart-4)",
};
// Bottom of the stack first, so the dollar sits on the axis.
const RESERVE_COLORS: Record<string, string> = {
  "US dollar": "var(--chart-1)",
  Euro: "var(--chart-2)",
  "Japanese yen": "var(--chart-3)",
  "Pound sterling": "var(--chart-7)",
  "Chinese renminbi": "var(--chart-8)",
  Other: "var(--ink-4)",
};
// Plain names for DefiLlama's peg codes.
const PEG_NAMES: Record<string, string> = {
  EUR: "euro",
  VAR: "basket or inflation-linked",
  RUB: "rouble",
  REAL: "Brazilian real",
  JPY: "yen",
  CHF: "Swiss franc",
  GBP: "pound",
  CAD: "Canadian dollar",
  ARS: "Argentine peso",
  SGD: "Singapore dollar",
  TRY: "Turkish lira",
  MXN: "Mexican peso",
  CNY: "renminbi",
};

const one = (v: number) => v.toFixed(1);
const signed = (v: number) => `${v > 0 ? "+" : ""}${v.toFixed(1)}`;
const change = (now: number, before: number) => (now / before - 1) * 100;
const list = (items: string[]) =>
  items.length < 2 ? items.join("") : `${items.slice(0, -1).join(", ")} and ${items[items.length - 1]}`;
const month = (m: string) => formatMonth(`${m}-01`);
const sum = (values: Record<string, number>) => Object.values(values).reduce((a, b) => a + b, 0);
const usdBn = (v: number) =>
  v >= 1000 ? `$${(v / 1000).toFixed(2)} trillion` : v >= 1 ? `$${v.toFixed(1)}B` : `$${Math.round(v * 1000)}M`;
const day = (iso: string) =>
  new Date(`${iso}T00:00:00Z`).toLocaleDateString("en-US", {
    month: "long",
    day: "numeric",
    year: "numeric",
    timeZone: "UTC",
  });
/** The key with the largest value. */
const peakOf = (values: Record<string, number>) =>
  Object.keys(values).reduce((a, b) => (values[b] > values[a] ? b : a));

function Unavailable({ what }: { what: string }) {
  return (
    <p className="card p-6 text-sm text-ink-3 lg:last:odd:col-span-2">
      Unable to load the {what} right now. Please check back shortly.
    </p>
  );
}

function WorldTrade({ data }: { data: WorldTradeData | null }) {
  const world = data?.series.WLD ?? {};
  const years = Object.keys(world).sort();
  if (!data || years.length < 30) return <Unavailable what="World Bank trade data" />;
  const latest = years[years.length - 1];
  const peak = peakOf(world);
  const since2008 = years.filter((y) => y >= "2008").map((y) => world[y]);
  const [low, high] = [Math.min(...since2008), Math.max(...since2008)];
  const lowYears = years.filter((y) => y >= "2008" && world[y] === low);
  const china = data.series.CHN ?? {};
  const chinaYears = Object.keys(china).sort();
  const chinaPeak = chinaYears.length ? peakOf(china) : null;
  const chinaLatest = chinaYears[chinaYears.length - 1];
  const us = data.series.USA ?? {};
  const usLatest = Object.keys(us).sort().pop();
  const droppedWorld = data.dropped?.WLD ?? [];
  const pendingYear = droppedWorld.find((y) => y > latest);
  const byYear = (code: string) =>
    Object.fromEntries(Object.entries(data.series[code] ?? {}).map(([y, v]) => [`${y}-01`, v]));

  return (
    <MonthlyLinesCard
      title="World trade as a share of GDP"
      what={`World trade was ${one(world[latest])}% of GDP in ${latest}${
        peak === latest
          ? ", the highest on record."
          : `, ${one(world[peak] - world[latest])} points below its ${peak} peak of ${one(world[peak])}%.`
      }${
        chinaPeak && chinaPeak !== chinaLatest
          ? ` China's share has fallen from ${one(china[chinaPeak])}% in ${chinaPeak} to ${one(china[chinaLatest])}%.`
          : ""
      }`}
      unitLabel="Exports plus imports of goods and services, % of GDP"
      unit="percent"
      period="year"
      series={Object.keys(data.countries)
        .filter((c) => Object.keys(data.series[c] ?? {}).length)
        .map((c) => ({ name: data.countries[c], color: TRADE_COLORS[c] ?? "var(--ink-4)", strong: c === "WLD", data: byYear(c) }))}
      notes={chartNotes(
        [
          `Trade grew much faster than output from 1970 to 2008, as tariffs fell, shipping got cheaper and China joined the WTO in 2001. Since 2008 the world share has stayed between ${one(low)}% and ${one(high)}%: globalisation has stalled rather than reversed.`,
          chinaPeak && chinaPeak !== chinaLatest
            ? `China now trades a much smaller share of its output than at its ${chinaPeak} peak, as its economy relies more on spending at home and its exports face higher tariffs.`
            : "Single economies can move very differently from the world as a whole.",
          usLatest
            ? `The United States trades about ${Math.round(us[usLatest])}% of its output, one of the lowest shares of any large economy, because its home market is so large.`
            : "Large economies trade a smaller share of their output than small ones.",
          "The share rises and falls with commodity prices: the 2022 jump came largely from dearer energy and food, not from more goods shipped.",
        ],
        [
          pendingYear
            ? `Watch for the ${pendingYear} world figure once more countries have reported. The World Bank's first estimate is left out here because it did not match world exports plus imports.`
            : "Watch each new year's figure for a move outside the range of the past fifteen years.",
          `A fall below ${one(low)}%, the ${list(lowYears)} low, without a recession to explain it would be a clearer sign of deglobalisation.`,
          "The deglobalisation narrative weakens if the world share climbs back above its 2008 level while commodity prices are steady.",
        ],
        [
          "Exports plus imports of goods and services divided by GDP, in current US dollars, from the World Bank's World Development Indicators. In the world figure, trade between countries counts twice, once as an export and once as an import.",
          "A falling share can mean less trade, or more output in sectors that trade little, such as services. It does not show where trade flows: supply chains moving from China to Vietnam or Mexico leave it unchanged.",
          ...(droppedWorld.length
            ? [`Left out: the world figure for ${list(droppedWorld)}, which differed from world exports plus imports by more than 5 points. In other years the two differ by up to about 3.5 points, because each is built from the countries that reported.`]
            : []),
        ],
      )}
      source={{ label: "World Bank, NE.TRD.GNFS.ZS", href: data.source }}
    />
  );
}

function ManufacturingConstruction({ data }: { data: ManufacturingConstructionData | null }) {
  const months = data?.months ?? {};
  const keys = Object.keys(months).sort();
  if (!data || keys.length < 60) return <Unavailable what="manufacturing construction data" />;
  const latest = data.latest;
  const peak = peakOf(months);
  const average = (year: string) => {
    const values = keys.filter((m) => m.startsWith(year)).map((m) => months[m]);
    return values.length === 12 ? values.reduce((a, b) => a + b, 0) / 12 : null;
  };
  const before = average("2019");
  const early = average("2021");
  const fromPeak = change(months[latest], months[peak]);

  return (
    <MonthlyLinesCard
      title="US spending on building factories"
      what={`US spending on manufacturing construction was ${usdBn(months[latest])} at an annual rate in ${month(latest)}${
        peak === latest
          ? ", the highest on record."
          : `, ${Math.abs(fromPeak).toFixed(0)}% below its peak of ${usdBn(months[peak])} in ${month(peak)}.`
      }${before ? ` That is still ${(months[latest] / before).toFixed(1)} times the 2019 average.` : ""}`}
      unitLabel="Private manufacturing construction put in place, US$ billions, seasonally adjusted annual rate"
      unit="usdBillions"
      series={[{ name: "Manufacturing construction", color: "var(--chart-1)", strong: true, data: months }]}
      notes={chartNotes(
        [
          early
            ? `Factory construction rose ${(months[peak] / early).toFixed(1)} times from its 2021 average to its peak, led by chip plants supported by the CHIPS Act and battery and electric-vehicle plants supported by the Inflation Reduction Act.`
            : "Factory construction rose sharply after 2021, led by chip, battery and electric-vehicle plants supported by federal subsidies.",
          ...(peak !== latest
            ? ["Spending falls as those plants are finished. A fall from the peak is expected; the question is where it settles."]
            : []),
          "Construction is investment, not production: the output and jobs from these plants come years after the spending.",
        ],
        [
          before
            ? `Watch whether spending settles above its 2019 level of about $${Math.round(before)}B a year. Staying well above it would mean the shift in factory investment is lasting.`
            : "Watch where spending settles once the current projects are finished.",
          "Watch US manufacturing output and employment for the plants built since 2022 to show up in production.",
          "The reshoring narrative weakens if spending falls back to its pre-2021 level, which would make the boom a one-off driven by subsidies.",
        ],
        [
          "The value of private construction put in place on manufacturing buildings each month, from the US Census Bureau, at a seasonally adjusted annual rate.",
          "In current dollars, not adjusted for construction costs, which rose fast in 2021 to 2023, so part of the rise is higher prices.",
          "It measures investment in new US factories, not capacity moved from abroad: a new plant may serve demand that imports never met.",
        ],
      )}
      source={{ label: "US Census Bureau via FRED, TLMFGCONS", href: data.source }}
    />
  );
}

function ReserveCurrencies({ data }: { data: FxReservesData | null }) {
  const quarters = data?.quarters ?? {};
  const keys = Object.keys(quarters).sort();
  if (!data || keys.length < 40 || !quarters[data.latest]?.["US dollar"]) {
    return <Unavailable what="IMF reserves data" />;
  }
  const now = quarters[data.latest];
  const first = quarters[keys[0]];
  const share = (q: Record<string, number>, c: string) => q[c] ?? 0;
  const usdLost = share(first, "US dollar") - share(now, "US dollar");
  const recent = keys.slice(-12).map((k) => quarters[k]["US dollar"]);
  const cnyKeys = keys.filter((k) => quarters[k]["Chinese renminbi"] !== undefined);
  const cnyPeak = cnyKeys.length
    ? cnyKeys.reduce((a, b) => (quarters[b]["Chinese renminbi"] > quarters[a]["Chinese renminbi"] ? b : a))
    : null;
  const allocated = data.reserves_usd[data.latest]?.allocated;
  // Every group that gained share since the first quarter, biggest gain first.
  const gainers = Object.keys(RESERVE_COLORS)
    .filter((c) => c !== "US dollar")
    .map((c) => [c, share(now, c) - share(first, c)] as const)
    .filter(([, gain]) => gain >= 0.5)
    .sort((a, b) => b[1] - a[1]);
  const gainName = (c: string) =>
    ({
      Euro: "the euro",
      "Japanese yen": "the yen",
      "Pound sterling": "sterling",
      "Chinese renminbi": "the renminbi",
      Other: "smaller currencies grouped as Other",
    })[c] ?? c;

  return (
    <StackedShareCard
      title="Which currencies central banks hold"
      what={`The US dollar made up ${one(now["US dollar"])}% of the foreign exchange reserves central banks reported in ${quarterName(data.latest)}, down from ${one(first["US dollar"])}% in ${quarterName(keys[0])}. The euro held ${one(share(now, "Euro"))}% and the renminbi ${one(share(now, "Chinese renminbi"))}%.`}
      unitLabel="Share of allocated foreign exchange reserves, by currency, %"
      quarters={Object.fromEntries(keys.map((k) => [quarterMonth(k), quarters[k]]))}
      colors={RESERVE_COLORS}
      notes={chartNotes(
        [
          gainers.length
            ? `Of the ${one(usdLost)} points the dollar has lost since ${keys[0].slice(0, 4)}, ${list(gainers.map(([c, g]) => `${gainName(c)} gained ${one(g)}`))}: central banks are spreading their reserves, not moving to one rival.`
            : `The dollar's share has moved ${signed(-usdLost)} points since ${keys[0].slice(0, 4)}.`,
          "Reserves are savings countries keep for a crisis, so a falling share shows slow diversification, not a flight from the dollar, which still makes up more than half.",
          "Shares move with exchange rates: when the dollar strengthens, its share rises even if no central bank buys or sells a dollar.",
        ],
        [
          cnyPeak
            ? `Watch the renminbi, ${one(share(now, "Chinese renminbi"))}% now against a peak of ${one(quarters[cnyPeak]["Chinese renminbi"])}% in ${quarterName(cnyPeak)}. A sustained rise would be the clearest sign of a single rival emerging.`
            : "Watch the renminbi's share for a single rival emerging.",
          "Gold is not in these figures. Central banks have bought it in large amounts since 2022, which some read as a move away from the dollar that COFER does not show.",
          `The dollar-decline narrative weakens if its share holds near the range of the past three years, ${one(Math.min(...recent))}% to ${one(Math.max(...recent))}%.`,
        ],
        [
          `Shares of allocated reserves: those whose currency central banks report to the IMF in confidence${
            allocated ? `, ${usdBn(allocated / 1e9)} in ${quarterName(data.latest)}` : ""
          }. The IMF publishes only the world total, not each country's holdings.`,
          "Valued in US dollars at each quarter's exchange rates.",
          "The renminbi is reported on its own from Q4 2016; before that it is in Other. Australian and Canadian dollars and Swiss francs are in Other throughout, and so are the currencies the euro replaced.",
        ],
      )}
      source={{ label: "IMF, Currency Composition of Official Foreign Exchange Reserves (COFER)", href: data.source }}
    />
  );
}

function DollarStablecoins({ data }: { data: StablecoinSupplyData | null }) {
  const months = data?.months ?? {};
  const keys = Object.keys(months).sort();
  if (!data || keys.length < 24 || !data.latest["US dollar"]) return <Unavailable what="stablecoin supply data" />;
  const usd = data.latest["US dollar"];
  const usdShare = (usd / data.latest_total) * 100;
  const yearAgo = data.year_ago?.["US dollar"];
  const dollarByMonth = Object.fromEntries(keys.map((k) => [k, months[k]["US dollar"] ?? 0]));
  const otherByMonth = Object.fromEntries(keys.map((k) => [k, sum(months[k]) - (months[k]["US dollar"] ?? 0)]));
  const peak = peakOf(dollarByMonth);
  const shrinking = yearAgo !== undefined && usd < yearAgo;
  const others = data.top_other_pegs.slice(0, 3).map(([peg, v]) => `${PEG_NAMES[peg] ?? peg} ${usdBn(v)}`);
  const euro = data.latest.Euro ?? 0;

  return (
    <MonthlyLinesCard
      title="Dollar stablecoins"
      what={`Dollar stablecoins worth ${usdBn(usd)} were in circulation on ${day(data.latest_day)}, ${one(usdShare)}% of all stablecoins.${
        yearAgo
          ? ` That is ${Math.abs(change(usd, yearAgo)).toFixed(1)}% ${usd < yearAgo ? "less" : "more"} than a year earlier`
          : ""
      }${
        yearAgo && peak !== keys[keys.length - 1] && dollarByMonth[peak] > usd
          ? `, and below the peak of ${usdBn(dollarByMonth[peak])} at the end of ${month(peak)}.`
          : yearAgo
            ? "."
            : ""
      }`}
      unitLabel="Stablecoins in circulation at each month's end, US$ billions"
      unit="usdBillions"
      series={[
        { name: "US dollar", color: "var(--chart-1)", strong: true, data: dollarByMonth },
        { name: "All other currencies", color: "var(--ink-4)", data: otherByMonth },
      ]}
      notes={chartNotes(
        [
          `Almost every stablecoin is a dollar. The largest of the rest are ${list(others)}; euro coins are ${one((euro / data.latest_total) * 100)}% of the total.`,
          "Issuers back dollar stablecoins mostly with US Treasury bills and bank deposits, so their growth adds demand for US government debt from outside the banking system.",
          "They let people outside the United States hold and send dollars without a US bank account, extending the dollar's reach in a way the reserve figures do not capture.",
        ],
        [
          "Compare with the reserve chart: dollar stablecoins growing while the dollar's reserve share falls would mean the dollar's reach is moving from central banks to private holders.",
          "Watch whether euro and other non-dollar stablecoins grow faster than dollar ones, now that the EU's MiCA rules and other regimes give issuers a licence to operate.",
          `The digital-dollarisation narrative weakens if supply keeps shrinking${shrinking ? ", as it has over the past year" : ""}, or if non-dollar coins take a meaningful share.`,
        ],
        [
          "The US dollar value of every stablecoin DefiLlama tracks, at each month's last recorded day, grouped by the currency it is pegged to. Other includes coins pegged to a basket or to inflation.",
          "Supply is not use: a coin can sit unused on an exchange or with its issuer. Shares of dollar coins held outside the United States are estimates, so this chart shows reach, not where holders are.",
        ],
      )}
      source={{ label: "DefiLlama stablecoins", href: data.source }}
    />
  );
}

export default async function Deglobalisation() {
  const [trade, construction, reserves, stablecoins] = await Promise.all([
    fetchSignalMetadata<WorldTradeData>("world_trade_gdp"),
    fetchSignalMetadata<ManufacturingConstructionData>("us_manufacturing_construction"),
    fetchSignalMetadata<FxReservesData>("fx_reserve_composition"),
    fetchSignalMetadata<StablecoinSupplyData>("stablecoin_supply"),
  ]);
  return (
    <>
      <WorldTrade data={trade} />
      <ManufacturingConstruction data={construction} />
      <ReserveCurrencies data={reserves} />
      <DollarStablecoins data={stablecoins} />
    </>
  );
}
