import QuarterlyLinesCard, { type QuarterView } from "@/components/QuarterlyLinesCard";
import type { HyperscalerCashFlowData } from "@/lib/cashFlow";
import { dataCenter, figure, quarterEnd, quarterName, series, yearBefore, type DeckMetricsData } from "@/lib/decks";
import { fetchSignalMetadata } from "@/lib/market";
import { chartNotes } from "@/lib/notes";

// Charts from NVIDIA's and AMD's quarterly investor presentations (company_deck_metrics),
// some set against the hyperscalers' own cash flow.

const NVIDIA = "var(--chart-1)";
const AMD = "var(--chart-8)";
const HYPERSCALERS = "var(--chart-3)";
const SOURCE = { label: "NVIDIA and AMD quarterly investor presentations", href: "/companies/nvda" };
const CAPEX_SOURCE = {
  label: "Hyperscalers' 10-Q and 10-K filings (SEC company facts); NVIDIA's quarterly investor presentations",
  href: "/companies/nvda",
};
const FISCAL =
  "NVIDIA's fiscal quarters end in late April, July, October and January; they are shown as calendar quarters (fiscal Q3 FY27, to October 2026, as Q3 2026).";

const usd = (v: number) => `${v < 0 ? "−" : ""}$${Math.abs(v).toFixed(1)}B`;
const pct = (v: number) => `${Math.round(v)}%`;
const change = (now: number, before: number) => `${now >= before ? "+" : "−"}${Math.round(Math.abs(now / before - 1) * 100)}%`;

function Unavailable({ what }: { what: string }) {
  return (
    <p className="card p-6 text-sm text-ink-3 lg:last:odd:col-span-2">
      Unable to load the {what} right now. Please check back shortly.
    </p>
  );
}

async function load() {
  return fetchSignalMetadata<DeckMetricsData>("company_deck_metrics");
}

/** Latest quarter with a reported value for `read`. */
function latestWith(quarters: string[], read: (q: string) => number | undefined) {
  return [...quarters].reverse().find((q) => read(q) !== undefined);
}

export async function CapexGoes() {
  const [decks, cash] = await Promise.all([load(), fetchSignalMetadata<HyperscalerCashFlowData>("hyperscaler_free_cash_flow")]);
  const nv = decks?.companies.NVDA;
  if (!nv || !cash) return <Unavailable what="chipmaker and hyperscaler cash flow data" />;
  const start = "2023-01-01";
  const hyper = (key: "fcf" | "capex") =>
    Object.keys(cash.total)
      .filter((q) => q >= start)
      .sort()
      .map((q) => ({ quarter: q, value: cash.total[q][key] }));
  const nvFcf = series(nv, "free_cash_flow");
  const nvDc = series(nv, (q) => dataCenter(nv, q));
  // The latest quarter both sides have reported.
  const common = [...nvFcf].reverse().find((p) => cash.total[p.quarter]);
  if (!common) return <Unavailable what="chipmaker and hyperscaler cash flow data" />;
  const h = cash.total[common.quarter];
  const dc = dataCenter(nv, common.q);

  const views: QuarterView[] = [
    {
      metric: "Free cash flow",
      unitLabel: "Free cash flow per quarter, US$ billions: the five hyperscalers together against NVIDIA",
      unit: "usdBillions",
      series: [
        { name: "Five hyperscalers", color: HYPERSCALERS, strong: true, data: hyper("fcf") },
        { name: "NVIDIA", color: NVIDIA, strong: true, data: nvFcf },
      ],
      reference: { y: 0, label: "" },
    },
    {
      metric: "Capex and NVIDIA's data centre sales",
      unitLabel: "US$ billions per quarter: the five hyperscalers' total capex against NVIDIA's data centre revenue",
      unit: "usdBillions",
      series: [
        { name: "Hyperscaler capex", color: HYPERSCALERS, strong: true, data: hyper("capex") },
        { name: "NVIDIA data centre revenue", color: NVIDIA, strong: true, data: nvDc },
      ],
    },
  ];

  return (
    <QuarterlyLinesCard
      title="Where the AI capex goes"
      what={`In ${quarterName(common.q)} Microsoft, Amazon, Alphabet, Meta and Oracle spent ${usd(h.capex)} on capital expenditure (all of it, not only AI), leaving ${
        h.fcf < 0 ? `a free cash flow deficit of ${usd(-h.fcf)}` : `${usd(h.fcf)} of free cash flow`
      }. NVIDIA, which sells them much of the hardware, had ${dc !== undefined ? `${usd(dc)} of data centre revenue and ` : ""}${usd(
        common.value,
      )} of free cash flow.`}
      views={views}
      notes={chartNotes(
        [
          "The AI build moves cash from the companies buying computing capacity to the companies supplying it. The hyperscalers' free cash flow falling as NVIDIA's rises is that transfer in one picture.",
          "It lasts as long as the buyers can fund it: from operating cash first, then from cash balances and borrowing once capex outgrows it.",
        ],
        [
          "Watch whether hyperscaler free cash flow stays negative, and whether their capex guidance is cut or raised.",
          "NVIDIA's outlook for the next quarter is the nearest read on whether the spending continues.",
        ],
        [
          "Hyperscaler capex covers more than NVIDIA chips: buildings, power, networking, other suppliers' chips and their own. NVIDIA also sells to AI clouds, model builders, enterprises and governments, not only these five.",
          "So the two lines are not the same money. The chart shows the direction of the transfer, not its exact size.",
          "Capex here is each company's total capital expenditure as filed. None of them reports AI spending separately in its cash flow statement.",
          FISCAL,
        ],
      )}
      source={CAPEX_SOURCE}
    />
  );
}

export async function NvidiaCustomers() {
  const decks = await load();
  const nv = decks?.companies.NVDA;
  if (!nv) return <Unavailable what="NVIDIA customer data" />;
  const quarters = Object.keys(nv.quarters).sort();
  const latest = latestWith(quarters, (q) => figure(nv, q, "dc_acie"));
  if (!latest) return <Unavailable what="NVIDIA customer data" />;
  const before = yearBefore(latest);
  const acie = figure(nv, latest, "dc_acie")!;
  const hyper = figure(nv, latest, "dc_hyperscale")!;
  const acieBefore = figure(nv, before, "dc_acie");
  const hyperBefore = figure(nv, before, "dc_hyperscale");
  const share = (q: string) => {
    const a = figure(nv, q, "dc_acie");
    const h = figure(nv, q, "dc_hyperscale");
    return a !== undefined && h !== undefined ? (a / (a + h)) * 100 : undefined;
  };
  const shareNow = share(latest)!;
  const shareBefore = share(before);

  const views: QuarterView[] = [
    {
      metric: "Hyperscale and ACIE",
      unitLabel: "NVIDIA data centre revenue by customer type, US$ billions per quarter",
      unit: "usdBillions",
      series: [
        { name: "Hyperscale", color: HYPERSCALERS, strong: true, data: series(nv, "dc_hyperscale") },
        { name: "AI clouds, industrial and enterprise", color: NVIDIA, strong: true, data: series(nv, "dc_acie") },
      ],
    },
    {
      metric: "ACIE share",
      unitLabel: "AI clouds, industrial and enterprise as a share of NVIDIA data centre revenue",
      series: [{ name: "ACIE share", color: NVIDIA, strong: true, data: series(nv, share) }],
    },
    {
      metric: "Compute and networking",
      unitLabel: "NVIDIA data centre revenue by product, US$ billions per quarter, where reported",
      unit: "usdBillions",
      series: [
        { name: "Compute", color: NVIDIA, strong: true, data: series(nv, "dc_compute") },
        { name: "Networking", color: "var(--chart-2)", strong: true, data: series(nv, "dc_networking") },
      ],
    },
  ];

  return (
    <QuarterlyLinesCard
      title="Who buys NVIDIA's data centre chips"
      what={`AI clouds, industrial and enterprise customers (ACIE) brought NVIDIA ${usd(acie)} in ${quarterName(latest)}${
        acieBefore ? `, ${change(acie, acieBefore)} on a year earlier` : ""
      }, against ${usd(hyper)} from the hyperscalers${hyperBefore ? ` (${change(hyper, hyperBefore)})` : ""}. ACIE is now ${pct(shareNow)} of data centre revenue${
        shareBefore !== undefined ? `, up from ${pct(shareBefore)}` : ""
      }.`}
      views={views}
      notes={chartNotes(
        [
          "The biggest worry about AI demand is concentration: a handful of cloud companies buying most of the chips, all of whom are now spending more than they earn. Growth from other buyers makes NVIDIA's revenue less dependent on their budgets.",
          "ACIE covers AI clouds such as CoreWeave, companies building their own AI data centres, and governments. Much of the AI cloud demand is itself rented by model developers, so it is broader but not independent of the same few customers.",
        ],
        [
          "Watch whether ACIE keeps growing faster than Hyperscale, and whether NVIDIA names concentration in large customers in its filings.",
          "Networking growing faster than compute would show customers building larger clusters, not just buying more chips.",
        ],
        [
          "NVIDIA began reporting the Hyperscale and ACIE split with its quarter to April 2026, with year-earlier comparisons; before that it split data centre revenue into compute and networking.",
          "Hyperscale is the public clouds and the largest consumer internet companies, as NVIDIA defines it.",
          FISCAL,
        ],
      )}
      source={SOURCE}
    />
  );
}

export async function NvidiaVsAmd() {
  const decks = await load();
  const nv = decks?.companies.NVDA;
  const amd = decks?.companies.AMD;
  if (!nv || !amd) return <Unavailable what="chipmaker data" />;
  const nvDc = series(nv, (q) => dataCenter(nv, q));
  const amdDc = series(amd, "data_center_revenue");
  const growth = (points: { q: string; value: number; quarter: string }[]) => {
    const byQ = Object.fromEntries(points.map((p) => [p.q, p.value]));
    return points.flatMap((p) => (byQ[yearBefore(p.q)] ? [{ quarter: p.quarter, value: (p.value / byQ[yearBefore(p.q)] - 1) * 100 }] : []));
  };
  const latest = [...amdDc].reverse().find((p) => nvDc.some((n) => n.q === p.q));
  if (!latest) return <Unavailable what="chipmaker data" />;
  const nvNow = nvDc.find((n) => n.q === latest.q)!.value;
  const nvGrowth = growth(nvDc).find((g) => g.quarter === latest.quarter)?.value;
  const amdGrowth = growth(amdDc).find((g) => g.quarter === latest.quarter)?.value;
  const amdMargin = (q: string) => {
    const income = figure(amd, q, "dc_operating_income");
    const revenue = figure(amd, q, "data_center_revenue");
    return income !== undefined && revenue ? (income / revenue) * 100 : undefined;
  };

  const views: QuarterView[] = [
    {
      metric: "Revenue",
      unitLabel: "Data centre revenue, US$ billions per quarter",
      unit: "usdBillions",
      series: [
        { name: "NVIDIA", color: NVIDIA, strong: true, data: nvDc },
        { name: "AMD", color: AMD, strong: true, data: amdDc },
      ],
    },
    {
      metric: "Growth",
      unitLabel: "Data centre revenue, change on the same quarter a year earlier",
      series: [
        { name: "NVIDIA", color: NVIDIA, strong: true, data: growth(nvDc) },
        { name: "AMD", color: AMD, strong: true, data: growth(amdDc) },
      ],
      reference: { y: 0, label: "" },
    },
    {
      metric: "AMD margin",
      unitLabel: "AMD Data Center segment operating income as a share of its revenue",
      series: [{ name: "AMD Data Center operating margin", color: AMD, strong: true, data: series(amd, amdMargin) }],
    },
  ];

  const signed = (v: number) => `${v >= 0 ? "+" : "−"}${Math.round(Math.abs(v))}%`;
  const faster =
    nvGrowth !== undefined && amdGrowth !== undefined
      ? amdGrowth > nvGrowth
        ? ` AMD's grew faster on a year earlier, ${signed(amdGrowth)} against ${signed(nvGrowth)} for NVIDIA.`
        : ` NVIDIA's grew faster on a year earlier, ${signed(nvGrowth)} against ${signed(amdGrowth)} for AMD.`
      : "";

  return (
    <QuarterlyLinesCard
      title="NVIDIA and AMD in data centres"
      what={`NVIDIA's data centre revenue was ${usd(nvNow)} in ${quarterName(latest.q)}, ${(nvNow / latest.value).toFixed(1)} times AMD's ${usd(
        latest.value,
      )}.${faster}`}
      views={views}
      notes={chartNotes(
        [
          "AMD is the main merchant alternative to NVIDIA for AI accelerators. Its data centre growth is a measure of how far customers are willing to diversify away from NVIDIA's chips and software.",
          "The gap in scale is the point: even fast AMD growth leaves NVIDIA with most of the market for now.",
        ],
        [
          "Watch AMD's Instinct GPU ramps and the customers it names, and whether AMD's data centre margin keeps rising as GPUs become a larger part of the mix.",
          "A narrowing growth gap over several quarters would matter more than any single quarter.",
        ],
        [
          "The two are not like for like. AMD's Data Center segment includes EPYC server CPUs as well as Instinct GPUs; NVIDIA's includes networking, CPUs and systems.",
          FISCAL,
        ],
      )}
      source={SOURCE}
    />
  );
}

export async function GuidanceVsResults() {
  const decks = await load();
  const nv = decks?.companies.NVDA;
  const amd = decks?.companies.AMD;
  if (!nv || !amd) return <Unavailable what="company guidance data" />;
  const beats = (c: typeof nv) =>
    Object.keys(c.quarters)
      .sort()
      .flatMap((q) => {
        const guide = c.quarters[q].guide_revenue?.value;
        const actual = c.quarters[q].revenue?.own ? c.quarters[q].revenue.value : undefined;
        return guide !== undefined && actual !== undefined ? [{ q, beat: (actual / guide - 1) * 100 }] : [];
      });
  const view = (name: string, c: typeof nv, color: string): QuarterView => ({
    metric: "Revenue",
    group: name,
    unitLabel: `${name}'s revenue against the outlook it gave a quarter earlier (midpoint), US$ billions`,
    unit: "usdBillions",
    series: [
      { name: "Reported", color, strong: true, data: series(c, (q) => (c.quarters[q].revenue?.own ? c.quarters[q].revenue.value : undefined)) },
      { name: "Outlook", color: "var(--ink-3)", dashed: true, data: series(c, "guide_revenue") },
    ],
  });
  const beatView = (name: string, c: typeof nv, color: string): QuarterView => ({
    metric: "Beat",
    group: name,
    unitLabel: `${name}'s reported revenue above (or below) its outlook midpoint, percent`,
    series: [{ name: "Beat", color, strong: true, data: beats(c).map((b) => ({ quarter: quarterEnd(b.q), value: b.beat })) }],
    reference: { y: 0, label: "" },
  });
  const nb = beats(nv);
  const ab = beats(amd);
  const avg = (xs: { beat: number }[]) => xs.reduce((s, x) => s + x.beat, 0) / xs.length;
  const last = (xs: { q: string; beat: number }[]) => xs[xs.length - 1];
  const nextGuide = (c: typeof nv) => {
    const q = Object.keys(c.quarters).sort().reverse().find((x) => c.quarters[x].guide_revenue && !c.quarters[x].revenue?.own);
    return q ? { q, value: c.quarters[q].guide_revenue.value } : undefined;
  };
  const nvNext = nextGuide(nv);
  const amdNext = nextGuide(amd);

  return (
    <QuarterlyLinesCard
      title="Guidance against results"
      what={`NVIDIA beat the midpoint of its own revenue outlook in ${nb.filter((b) => b.beat > 0).length} of the last ${nb.length} quarters, by ${avg(
        nb,
      ).toFixed(1)}% on average and ${last(nb).beat.toFixed(1)}% in ${quarterName(last(nb).q)}. AMD beat in ${ab.filter((b) => b.beat > 0).length} of ${
        ab.length
      }, by ${avg(ab).toFixed(1)}% on average.${
        nvNext && amdNext ? ` Their outlooks for ${quarterName(nvNext.q)}: ${usd(nvNext.value)} and ${usd(amdNext.value)}.` : ""
      }`}
      views={[view("NVIDIA", nv, NVIDIA), beatView("NVIDIA", nv, NVIDIA), view("AMD", amd, AMD), beatView("AMD", amd, AMD)]}
      notes={chartNotes(
        [
          "Companies set their outlooks to be beaten, so a beat alone says little. What matters is the size of the beat against its own history: a shrinking beat is often the first sign that demand is meeting supply.",
          "The outlook itself is management's best public read on the next quarter, which makes it the most timely number either company publishes.",
        ],
        [
          "Watch the next outlook against the last result: a guide below the quarter just reported would break the pattern.",
          "NVIDIA's outlooks since early 2025 exclude data centre chip sales to China, so a change in export rules could move results well away from them.",
        ],
        [
          "The outlook line shows the midpoint each company gave one quarter earlier; both give a range, usually plus or minus 2% to 3% of revenue or a few hundred million dollars.",
          FISCAL,
        ],
      )}
      source={SOURCE}
    />
  );
}
