import MonthlyBarsCard from "@/components/MonthlyBarsCard";
import MonthlyLinesCard from "@/components/MonthlyLinesCard";
import RankedBarsCard from "@/components/RankedBarsCard";
import { AKASH_MATCH, CENTRALISED } from "@/lib/crossover/benchmarks";
import { fetchSignalMetadata } from "@/lib/market";
import { formatMonth } from "@/lib/format";
import { chartNotes } from "@/lib/notes";

const day = (iso: string) =>
  new Date(`${iso}T00:00:00Z`).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" });

// Decentralised compute against the clouds it competes with: is it capturing real
// demand? Akash's own figures (public Console API), set against published cloud prices.

type Day = { date: string; capacity_gpus: number | null; leased_gpus: number | null; spend_usd: number | null };
type Model = {
  model: string;
  ram: string;
  interface: string;
  total: number | null;
  available: number | null;
  providers: number | null;
  usd_per_hour: { min: number; max: number; med: number; avg: number; weightedAverage: number };
};
type AkashData = { as_of: string; daily: Day[]; models: Model[]; latest: Day };

const SOURCE = { label: "Akash Console API", href: "https://console.akash.network" };
const DECENTRAL = "var(--chart-8)";
const CENTRAL = "var(--chart-3)";
const usd = (v: number) => `$${v.toFixed(2)}`;
const UTILISATION =
  "Allocation rate: GPUs in active leases divided by GPUs providers list, each as Akash's API reports it for the day. It measures GPUs rented, not how hard they are used: an allocated GPU may sit idle. Listed capacity is not all reachable at once.";

function Unavailable() {
  return (
    <p className="card p-6 text-sm text-ink-3 lg:col-span-2">
      The Akash network data arrives with the next daily update. Please check back shortly.
    </p>
  );
}

/** Monthly averages of a daily field, keyed YYYY-MM, skipping the current part month. */
function monthly(days: Day[], read: (d: Day) => number | null, reduce: "mean" | "sum") {
  const groups: Record<string, number[]> = {};
  for (const d of days) {
    const v = read(d);
    if (v !== null && v !== undefined) (groups[d.date.slice(0, 7)] ??= []).push(v);
  }
  const current = new Date().toISOString().slice(0, 7);
  return Object.fromEntries(
    Object.entries(groups)
      .filter(([m]) => m < current)
      .map(([m, vs]) => [m, reduce === "sum" ? vs.reduce((s, v) => s + v, 0) : vs.reduce((s, v) => s + v, 0) / vs.length]),
  );
}

function Utilisation({ data }: { data: AkashData }) {
  const start = data.daily.findIndex((d) => (d.capacity_gpus ?? 0) > 0);
  const days = data.daily.slice(start);
  const capacity = monthly(days, (d) => d.capacity_gpus, "mean");
  const leased = monthly(days, (d) => d.leased_gpus, "mean");
  const l = data.latest;
  const share = l.capacity_gpus ? ((l.leased_gpus ?? 0) / l.capacity_gpus) * 100 : null;
  return (
    <MonthlyLinesCard
      title="GPUs offered and leased on Akash"
      what={
        <>
          On {day(l.date)}, {l.leased_gpus} of the {l.capacity_gpus} GPUs listed on Akash were in active leases
          {share !== null ? ` (an allocation rate of ${share.toFixed(0)}%)` : ""}. Monthly averages since the GPU market opened.
        </>
      }
      unitLabel="GPUs, monthly average"
      unit="count"
      series={[
        { name: "Listed by providers", color: "var(--ink-3)", data: capacity },
        { name: "In active leases", color: DECENTRAL, strong: true, data: leased },
      ]}
      notes={chartNotes(
        [
          "Leased GPUs are demand someone is paying for; listed GPUs are supply. The gap between them is the test of whether the network is a market or mostly incentives.",
          "A few hundred GPUs is a niche next to the clouds' fleets. Akash is a price-led market for smaller jobs, not yet a rival in scale.",
        ],
        ["Watch whether leased GPUs keep pace as providers add capacity, and whether newer models (H200, B200) are leased as fast as they are listed."],
        [UTILISATION, "Monthly averages leave out the current month until it ends."],
      )}
      source={SOURCE}
    />
  );
}

function Spending({ data }: { data: AkashData }) {
  const byMonth = monthly(data.daily, (d) => d.spend_usd, "sum");
  const months = Object.keys(byMonth).sort();
  const last = months[months.length - 1];
  const lastYear = months.slice(-12).reduce((s, m) => s + byMonth[m], 0);
  return (
    <MonthlyBarsCard
      title="What customers pay Akash"
      what={
        <>
          Customers paid ${(byMonth[last] / 1e3).toFixed(0)}k for leases on Akash in {formatMonth(`${last}-01`)}, and $
          {(lastYear / 1e6).toFixed(2)}M over the last twelve months. That is customer spending, not protocol revenue: most of
          it goes to the providers.
        </>
      }
      unitLabel="Customer spending, US$ thousands per month"
      rows={months.map((m) => ({ month: m, value: Math.round(byMonth[m] / 1e3) }))}
      color={DECENTRAL}
      valueLabel="US$ thousands"
      notes={chartNotes(
        [
          "This is organic demand: what customers paid for leases, in USDC or AKT valued in dollars. It is the number to hold against the token's market value and against the rewards paid to providers.",
        ],
        ["A rising line with flat utilisation would mean higher prices, not more usage; read it with the chart beside it."],
        [
          "Daily customer spending as Akash's API reports it (micro-dollars divided by a million), added up by calendar month. It covers every lease, CPU and storage as well as GPUs, and is paid to providers; the protocol keeps only a fee. Token rewards to providers are not included.",
        ],
      )}
      source={SOURCE}
    />
  );
}

function Prices({ data }: { data: AkashData }) {
  const akash = data.models
    .filter((m) => AKASH_MATCH[m.model] && m.usd_per_hour?.weightedAverage)
    .map((m) => ({
      provider: "Akash",
      gpu: AKASH_MATCH[m.model],
      price: m.usd_per_hour.weightedAverage,
      detail: `${m.model.toUpperCase()} ${m.ram} ${m.interface}: weighted average of ${m.providers} providers' prices, $${m.usd_per_hour.min.toFixed(2)}–$${m.usd_per_hour.max.toFixed(2)}`,
    }));
  const central = CENTRALISED.map((c) => ({ provider: c.provider, gpu: c.gpu, price: c.usdPerGpuHour, detail: c.basis }));
  const gpus = (["H100", "H200", "A100", "B200"] as const).filter((g) => akash.some((a) => a.gpu === g));
  const rows = gpus.flatMap((g) =>
    [...akash.filter((a) => a.gpu === g), ...central.filter((c) => c.gpu === g)].map((r) => ({
      name: `${g} · ${r.provider}`,
      value: r.price,
      label: usd(r.price),
      color: r.provider === "Akash" ? DECENTRAL : CENTRAL,
      details: [["Basis", r.detail]] as [string, string][],
    })),
  );
  const h100 = akash.find((a) => a.gpu === "H100");
  const cw = central.find((c) => c.gpu === "H100" && c.provider === "CoreWeave");
  const spot = central.find((c) => c.gpu === "H100" && c.provider === "CoreWeave spot");
  return (
    <RankedBarsCard
      title="What a GPU-hour costs"
      what={
        h100 && cw ? (
          <>
            An H100 on Akash listed at {usd(h100.price)} an hour on {day(data.as_of)}: {Math.round((1 - h100.price / cw.price) * 100)}%
            below CoreWeave on demand ({usd(cw.price)}), but close to CoreWeave&rsquo;s interruptible spot price
            {spot ? ` (${usd(spot.price)})` : ""}. The discount is against premium capacity, not discounted capacity.
          </>
        ) : (
          "Price per GPU per hour on Akash against the clouds' published prices."
        )
      }
      unitLabel="US$ per GPU per hour, list prices"
      rows={rows}
      legend={
        <ul className="flex flex-wrap gap-x-4 gap-y-1 mt-3 text-xs text-ink-2">
          <li className="flex items-center gap-1.5"><span className="w-3 h-[3px] rounded-full" style={{ backgroundColor: DECENTRAL }} />Decentralised (Akash)</li>
          <li className="flex items-center gap-1.5"><span className="w-3 h-[3px] rounded-full" style={{ backgroundColor: CENTRAL }} />Centralised clouds</li>
        </ul>
      }
      notes={chartNotes(
        [
          "Decentralised GPUs are cheaper per hour, but the hour is not the same product: the clouds sell clusters joined by fast networking, with support and uptime commitments, which large training jobs need.",
          "Against CoreWeave's spot price the gap nearly disappears. Both are cheap because they can be interrupted or come without guarantees: decentralised compute competes with the clouds' discounted capacity more than with their premium offer.",
        ],
        ["Watch the gap on the newest chips. A discount that narrows on H200 and B200 would say the market's edge is in older hardware."],
        [
          "Akash: each model's weighted average price across providers listing it, from the API on the date shown. CoreWeave: on-demand and spot instance prices divided by 8 GPUs; spot capacity can be interrupted. AWS: Capacity Blocks, reserved in advance, per accelerator. Published list prices, checked 1 January 2027; contract prices are usually lower.",
        ],
      )}
      source={{ label: "Akash Console API; CoreWeave and AWS published pricing", href: "https://console.akash.network" }}
    />
  );
}

type IoNetCounts = { active_gpu: number | null; verified_gpu: number | null; total_gpu: number | null };
type IoNetData = { as_of: string; source: string; daily: Record<string, IoNetCounts>; latest: IoNetCounts };

const count = (v: number) => v.toLocaleString("en-US");
const share = (part: number, whole: number) => {
  const p = (part / whole) * 100;
  return `${p < 1 ? p.toFixed(2) : p.toFixed(1)}%`;
};

/** io.net's GPUs: registered, verified and working, set against Akash's listed and leased. */
function IoNet({ data, akash }: { data: IoNetData; akash: AkashData | null }) {
  const l = data.latest;
  if (!l.total_gpu || !l.verified_gpu || l.active_gpu === null) return null;
  const a = akash?.latest;
  const days = Object.keys(data.daily).sort();
  const first = data.daily[days[0]];
  const trend =
    days.length >= 7 && first.active_gpu
      ? ` Active GPUs have ${l.active_gpu >= first.active_gpu ? "risen" : "fallen"} ${Math.abs((l.active_gpu / first.active_gpu - 1) * 100).toFixed(0)}% since ${day(days[0])}.`
      : "";
  return (
    <RankedBarsCard
      title="io.net: GPUs registered, verified and working"
      what={
        <>
          io.net counted {count(l.active_gpu)} active GPUs on {day(data.as_of)}: {share(l.active_gpu, l.total_gpu)} of the{" "}
          {count(l.total_gpu)} ever registered and {share(l.active_gpu, l.verified_gpu)} of the {count(l.verified_gpu)} verified.
          {a?.leased_gpus && a.capacity_gpus ? ` Akash, far smaller, had ${a.leased_gpus} of ${a.capacity_gpus} listed GPUs in leases.` : ""}
          {trend}
        </>
      }
      unitLabel="GPUs on io.net, as its explorer counts them"
      rows={[
        { name: "Ever registered", value: l.total_gpu, label: count(l.total_gpu), color: "var(--ink-4)" },
        { name: "Verified", value: l.verified_gpu, label: count(l.verified_gpu), color: "var(--ink-3)" },
        { name: "Active", value: l.active_gpu, label: count(l.active_gpu), color: DECENTRAL, details: [["Share of registered", share(l.active_gpu, l.total_gpu)]] },
      ]}
      notes={chartNotes(
        [
          "Headline GPU counts for decentralised networks usually mean devices ever registered. What buyers can use is the active figure, which for io.net is a small fraction: registration is not supply, and it is not demand either.",
          "The gap is the clearest test of the question this page asks: a network growing on token incentives can register hardware that is rarely switched on or rented.",
        ],
        [
          "Watch active GPUs over the coming weeks against registered ones: active rising faster would show real use catching up with sign-ups.",
          "io.net does not publish what customers pay; a spending figure like Akash's would be the stronger proof of demand.",
        ],
        [
          `io.net's public explorer endpoint (network/info): total, verified and active GPU counts, recorded once a day from ${day(days[0])}; the endpoint keeps no history.`,
          "io.net does not define \"active\" on that endpoint; it is read as GPUs online and working. It is not the same measure as Akash's leased GPUs, which are rented by a customer, so the two are set side by side in words, not on one scale.",
        ],
      )}
      source={{ label: "io.net explorer", href: data.source }}
    />
  );
}

export default async function DecentralisedCompute() {
  const [data, ionet] = await Promise.all([
    fetchSignalMetadata<AkashData>("akash_gpu_network"),
    fetchSignalMetadata<IoNetData>("ionet_network"),
  ]);
  return (
    <>
      <p className="text-sm text-ink-2 leading-relaxed mb-6 max-w-xl">
        Is crypto capturing real demand for AI computing, or mainly speculative capital? This page sets decentralised GPU
        markets against the clouds they compete with: Akash (what is offered, what is leased, what customers pay and what it
        costs per hour) and io.net (how many of its GPUs are actually working).
      </p>
      <div className="grid items-start gap-6 lg:grid-cols-2 mb-12">
        {data ? (
          <>
            <Utilisation data={data} />
            <Spending data={data} />
            <Prices data={data} />
          </>
        ) : (
          <Unavailable />
        )}
        {ionet && <IoNet data={ionet} akash={data} />}
      </div>
    </>
  );
}
