import type { Metadata } from "next";
import AgeingPopulation from "./AgeingPopulation";
import Deglobalisation from "./Deglobalisation";
import HealthSpending from "./HealthSpending";
import PensionSpending from "./PensionSpending";
import ChartNotes, { type ChartNote } from "@/components/ChartNotes";
import SignalChart, { type ChartSeries } from "@/components/SignalChart";
import { keepLastGoodPage } from "@/lib/market";
import { chartNotes } from "@/lib/notes";

export const revalidate = 3600;

export const metadata: Metadata = {
  title: "Macro — Market Intelligence — Jacob Joseph",
};

const serif = { fontFamily: "var(--font-dm-serif), Georgia, serif" };

const API_URL = process.env.MARKET_TERMINAL_API_URL;
const HISTORY_DAYS = 180;

const SIGNAL_ORDER = [
  "yield_curve_2s10s",
  "dgs10_velocity",
  "dfii10_velocity",
  "rate_move_decomposition",
] as const;

type SignalName = (typeof SIGNAL_ORDER)[number];

const SIGNAL_TITLES: Record<SignalName, string> = {
  yield_curve_2s10s: "10Y-2Y Yield Curve",
  dgs10_velocity: "10Y Yield Velocity",
  dfii10_velocity: "10Y Real Yield Velocity",
  rate_move_decomposition: "Rate Move Decomposition",
};

type Status = "green" | "amber" | "red";

const STATUS_COLORS: Record<Status, string> = {
  green: "var(--pos)",
  amber: "var(--warn)",
  red: "var(--neg)",
};

const NAVY = "var(--accent)";
const SLATE = "var(--accent-2)";

type SignalPoint = {
  signal_name: string;
  date: string;
  value: number | null;
  metadata: Record<string, unknown>;
};

type ChartPoint = { date: string; value: number };

type Card = {
  valueDisplay: string;
  secondary: string;
  what: string;
  notes: ChartNote[];
  status: Status;
};

function daysAgoISO(days: number): string {
  const d = new Date();
  d.setDate(d.getDate() - days);
  return d.toISOString().slice(0, 10);
}

function formatBps(value: number): string {
  const bps = Math.round(value * 100);
  const sign = bps > 0 ? "+" : "";
  return `${sign}${bps} bps`;
}

async function fetchJson(path: string): Promise<SignalPoint[]> {
  const res = await fetch(`${API_URL}${path}`, { next: { revalidate: 3600 } });
  // A signal the API does not have is empty, not an error.
  if (res.status === 404) return [];
  if (!res.ok) {
    throw new Error(`Request to ${path} failed with status ${res.status}`);
  }
  return res.json();
}

async function fetchLatestSignals(): Promise<Record<string, SignalPoint>> {
  const rows = await fetchJson("/signals/latest");
  return Object.fromEntries(rows.map((r) => [r.signal_name, r]));
}

async function fetchSignalHistory(signalName: SignalName): Promise<ChartPoint[]> {
  const startDate = daysAgoISO(HISTORY_DAYS);
  const rows = await fetchJson(`/signals/${signalName}?start_date=${startDate}`);
  // Values are stored in percentage points; convert to bps, matching the
  // headline number above each chart (formatBps) and the decomposition chart.
  return rows
    .filter((r): r is SignalPoint & { value: number } => r.value !== null)
    .map((r) => ({ date: r.date.slice(5), value: r.value * 100 }));
}

// rate_move_decomposition's headline value (real_contribution_pct) is a ratio that
// swings wildly when the nominal 10Y move is near zero, since that's a near-zero
// denominator. Its chart plots the raw nominal/real deltas (bps) instead, which
// don't have that divide-by-near-zero problem.
async function fetchDecompositionDeltaHistory(): Promise<{
  nominal: ChartPoint[];
  real: ChartPoint[];
}> {
  const startDate = daysAgoISO(HISTORY_DAYS);
  const rows = await fetchJson(`/signals/rate_move_decomposition?start_date=${startDate}`);

  const nominal: ChartPoint[] = [];
  const real: ChartPoint[] = [];

  for (const r of rows) {
    const meta = r.metadata as {
      dgs10_delta_10d: number | null;
      dfii10_delta_10d: number | null;
    };
    const date = r.date.slice(5);
    if (meta.dgs10_delta_10d !== null && meta.dgs10_delta_10d !== undefined) {
      nominal.push({ date, value: meta.dgs10_delta_10d * 100 });
    }
    if (meta.dfii10_delta_10d !== null && meta.dfii10_delta_10d !== undefined) {
      real.push({ date, value: meta.dfii10_delta_10d * 100 });
    }
  }

  return { nominal, real };
}

function yieldCurveStatus(value: number): Status {
  if (value > 0) return "green";
  if (value > -0.2) return "amber";
  return "red";
}

// Percentiles rank rises above falls, so a sharp fall scores near 0. Measure the
// distance from the middle, so big moves in either direction stand out.
function velocityStatus(percentile: number): Status {
  const tail = Math.max(percentile, 100 - percentile);
  if (tail < 75) return "green";
  if (tail <= 90) return "amber";
  return "red";
}

// Below 0 or above 100, real yields and breakevens moved in opposite directions.
function decompositionStatus(realContributionPct: number): Status {
  if (realContributionPct < 0 || realContributionPct > 100) return "red";
  return realContributionPct < 50 ? "green" : "amber";
}

function buildYieldCurveCard(point: SignalPoint): Card {
  const value = point.value ?? 0;
  const meta = point.metadata as { dgs10: number; dgs2: number };
  const bps = Math.abs(Math.round(value * 100));

  return {
    valueDisplay: formatBps(value),
    secondary: `10Y ${meta.dgs10?.toFixed(2)}% · 2Y ${meta.dgs2?.toFixed(2)}%`,
    what:
      bps === 0
        ? "The 10-year Treasury yields the same as the 2-year."
        : `The 10-year Treasury yields ${bps} bps ${value > 0 ? "more" : "less"} than the 2-year, so the curve ${value > 0 ? "slopes upward" : "is inverted"}.`,
    notes: chartNotes(
      [
        value >= 0
          ? "Investors are paid extra to lend for longer, which is the usual state. The smaller the gap, the closer the curve is to inverting."
          : "Investors accept less to lend for longer, which usually means they expect the Fed to cut rates.",
        "The curve has inverted before most US recessions of the past 50 years, but the lead time varies widely and it can give false alarms.",
        "Banks borrow short and lend long, so a flatter curve squeezes lending margins.",
      ],
      [
        "Check which end is moving. A curve that steepens because 2-year yields fall points to expected rate cuts. One that steepens because 10-year yields rise points to inflation or debt worries.",
        "A move below zero would be the warning sign. So would a fast steepening after an inversion, which has often come closer to the recession itself.",
      ],
      [
        "Term spread: 10-year yield − 2-year yield. The 2-year mostly reflects expected Fed policy. The 10-year adds long-run growth, inflation and the extra return for holding longer debt.",
      ],
    ),
    status: yieldCurveStatus(value),
  };
}

function buildVelocityCard(point: SignalPoint, kind: "nominal" | "real"): Card {
  const value = point.value ?? 0;
  const meta = point.metadata as {
    percentile: number;
    z_score: number;
    delta_5d: number;
    delta_20d: number;
  };
  const status = velocityStatus(meta.percentile);
  const rising = value >= 0;
  const bps = Math.abs(Math.round(value * 100));
  const size = { green: "within the normal range", amber: "larger than usual", red: "unusually sharp" }[
    status
  ];
  const name = kind === "nominal" ? "10-year yield" : "10-year real yield";

  const soWhat =
    kind === "nominal"
      ? [
          rising
            ? "Rising yields lift borrowing costs, including mortgages and corporate debt, and lower what future profits are worth today."
            : "Falling yields ease borrowing costs and support asset prices, unless they are falling because growth is weakening.",
          "Speed matters as well as level: markets can absorb a slow move that would cause stress if it happened in two weeks.",
        ]
      : [
          rising
            ? "Higher real yields raise the return on safe assets after inflation, which weighs on assets that pay no income, such as gold and bitcoin, and on highly valued growth stocks."
            : "Lower real yields reduce the return on safe assets after inflation, which tends to support gold, bitcoin and highly valued growth stocks.",
          "Real yields are the inflation-adjusted cost of borrowing, so they show whether financial conditions are really tightening.",
        ];

  const nowWhat =
    kind === "nominal"
      ? [
          "Compare with the real yield below. If both move together, the cost of money is changing. If only this one moves, inflation expectations are.",
          "Watch for a move into the top or bottom 10% of past moves, where the dot turns red.",
        ]
      : [
          "Watch how bitcoin, gold and growth stocks react. If they rise while real yields rise, something else is driving them.",
          "Watch for a move into the top or bottom 10% of past moves, where the dot turns red.",
        ];

  return {
    valueDisplay: `${formatBps(value)} / 10 sessions`,
    secondary: `5d ${formatBps(meta.delta_5d)} · 20d ${formatBps(meta.delta_20d)} · z ${meta.z_score?.toFixed(2)}`,
    what:
      bps === 0
        ? `The ${name} is unchanged over the past 10 sessions.`
        : `The ${name} ${rising ? "rose" : "fell"} ${bps} bps over the past 10 sessions, which is ${size}.`,
    notes: chartNotes(soWhat, nowWhat, [
      `Rate of change: today's ${name} minus its level 10 sessions ago, ranked against every 10-session move since 2020.`,
      ...(kind === "real"
        ? ["The real yield comes from inflation-protected Treasuries (TIPS)."]
        : []),
    ]),
    status,
  };
}

function buildDecompositionCard(point: SignalPoint): Card {
  const meta = point.metadata as {
    dgs10_delta_10d: number | null;
    dfii10_delta_10d: number | null;
    breakeven_delta_10d: number | null;
    real_contribution_pct: number | null;
    implied_breakeven: number;
  };

  const nowWhat = [
    "Watch which part leads the next big move. Rises led by real yields have been the harder ones for risk assets.",
    "If inflation expectations take over, watch inflation data and oil prices, and whether the Fed's tone changes.",
  ];
  const framework = [
    "Fisher equation: nominal yield ≈ real yield + expected inflation. The expected inflation part, called the breakeven, is the 10-year yield minus the 10-year TIPS yield.",
    "The breakeven also includes risk and liquidity effects, so it is not a pure inflation forecast.",
  ];

  if (point.value === null) {
    return {
      valueDisplay: "n/a",
      secondary: `implied breakeven ${meta.implied_breakeven?.toFixed(2)}%`,
      what: "The 10-year yield has barely moved over the past 10 sessions, so there is no reliable split between real yields and inflation expectations.",
      notes: chartNotes(
        ["With so small a move, neither real yields nor inflation expectations are sending a clear signal."],
        nowWhat,
        framework,
      ),
      status: "amber",
    };
  }

  const value = point.value;
  const rising = (meta.dgs10_delta_10d ?? 0) >= 0;
  const move = `the 10-year yield's ${rising ? "rise" : "fall"} over the past 10 sessions`;

  let what: string;
  let meaning: string;
  if (value < 0 || value > 100) {
    what = `Real yields and inflation expectations moved in opposite directions during ${move}.`;
    const realUp = (meta.dfii10_delta_10d ?? 0) > 0;
    meaning = realUp
      ? "Real yields up with inflation expectations down is a tightening mix, and usually the hardest one for risk assets."
      : "Real yields down with inflation expectations up is an easing mix. It tends to help assets seen as inflation hedges.";
  } else {
    what = `Real yields account for ${value.toFixed(0)}% of ${move}, and inflation expectations for the rest.`;
    if (Math.round(value) === 50) {
      meaning = "The move is evenly split, so it is not clearly about either tighter money or inflation.";
    } else if (value > 50) {
      meaning = rising
        ? "The rise comes mostly from a higher real cost of money, which tends to weigh on risk assets."
        : "The fall comes mostly from a lower real cost of money, which tends to support risk assets.";
    } else {
      meaning = rising
        ? "The rise comes mostly from higher inflation expectations, which is generally less threatening for risk assets than higher real yields."
        : "The fall comes mostly from lower inflation expectations, which can be a sign of weaker demand.";
    }
  }

  return {
    valueDisplay:
      value < 0 || value > 100 ? "Opposite directions" : `${value.toFixed(0)}% real-yield-led`,
    secondary: `nominal ${formatBps(meta.dgs10_delta_10d ?? 0)} · real ${formatBps(meta.dfii10_delta_10d ?? 0)} · breakeven ${formatBps(meta.breakeven_delta_10d ?? 0)}`,
    what,
    notes: chartNotes(
      [
        meaning,
        "The same rise in yields can mean different things: stronger growth or tighter policy lifts real yields, while inflation worries lift expectations.",
      ],
      nowWhat,
      framework,
    ),
    status: decompositionStatus(value),
  };
}

const CARD_BUILDERS: Record<SignalName, (point: SignalPoint) => Card> = {
  yield_curve_2s10s: buildYieldCurveCard,
  dgs10_velocity: (point) => buildVelocityCard(point, "nominal"),
  dfii10_velocity: (point) => buildVelocityCard(point, "real"),
  rate_move_decomposition: buildDecompositionCard,
};

const CHART_SIGNALS = SIGNAL_ORDER.filter(
  (name) => name !== "rate_move_decomposition",
) as Exclude<SignalName, "rate_move_decomposition">[];

export default async function DashboardsPage() {
  let latestByName: Record<string, SignalPoint> = {};
  const historyByName: Record<SignalName, ChartPoint[]> = {} as Record<SignalName, ChartPoint[]>;
  let decompositionDeltaHistory: { nominal: ChartPoint[]; real: ChartPoint[] } = {
    nominal: [],
    real: [],
  };
  let fetchError: string | null = null;

  try {
    latestByName = await fetchLatestSignals();
    const [histories, decompositionDelta] = await Promise.all([
      Promise.all(CHART_SIGNALS.map((name) => fetchSignalHistory(name))),
      fetchDecompositionDeltaHistory(),
    ]);
    CHART_SIGNALS.forEach((name, i) => {
      historyByName[name] = histories[i];
    });
    decompositionDeltaHistory = decompositionDelta;
  } catch (err) {
    // Outside a build, keep serving the last good page instead of this message.
    keepLastGoodPage(err);
    fetchError = err instanceof Error ? err.message : "Unknown error fetching live signals.";
  }

  return (
    <section>
      <h1 className="text-4xl mb-2" style={serif}>
        Macro
      </h1>
      <p className="text-sm text-ink-3 mb-10">
        Aging populations and what they cost, whether trade is fragmenting as the dollar spreads,
        and what is driving US Treasury yields.
      </p>

      <h2 id="aging-population" className="text-2xl mb-4 scroll-mt-32" style={serif}>
        Aging Population
      </h2>
      <div className="grid items-start gap-6 lg:grid-cols-2 mb-12">
        <AgeingPopulation />
        <HealthSpending />
        <PensionSpending />
      </div>

      <h2 id="deglobalisation" className="text-2xl mb-4 scroll-mt-32" style={serif}>
        Deglobalisation, Industrial Policy and the Dollar
      </h2>
      <p className="text-sm text-ink-2 leading-relaxed mb-6 max-w-xl">
        Is the physical economy becoming more fragmented while the digital economy extends the
        dollar&apos;s reach? These charts follow trade, the factories being built in the United
        States, the currencies central banks hold and the dollar stablecoins used online.
      </p>
      <div className="grid items-start gap-6 lg:grid-cols-2 mb-12">
        <Deglobalisation />
      </div>

      <h2 id="yields" className="text-2xl mb-4 scroll-mt-32" style={serif}>
        Yields
      </h2>

      {fetchError ? (
        <div className="border border-dashed border-line px-8 py-12 text-center">
          <p className="text-sm text-ink-4">
            Unable to load live signals right now. Please check back shortly.
          </p>
        </div>
      ) : (
        <div className="space-y-10">
          {SIGNAL_ORDER.map((name) => {
            const point = latestByName[name];
            if (!point) return null;

            const card = CARD_BUILDERS[name](point);

            const series: ChartSeries[] =
              name === "rate_move_decomposition"
                ? [
                    { label: "Nominal 10Y", color: NAVY, data: decompositionDeltaHistory.nominal },
                    { label: "Real 10Y", color: SLATE, data: decompositionDeltaHistory.real },
                  ]
                : [{ label: SIGNAL_TITLES[name], color: NAVY, data: historyByName[name] ?? [] }];

            const hasChartData = series.some((s) => s.data.length > 1);

            return (
              <div key={name} className="border border-line p-6">
                <div className="flex items-start justify-between gap-4 mb-4">
                  <div>
                    <div className="flex items-center gap-2 mb-1">
                      <span
                        className="inline-block w-2 h-2 rounded-full shrink-0"
                        style={{ backgroundColor: STATUS_COLORS[card.status] }}
                      />
                      <h2 className="text-sm font-medium">{SIGNAL_TITLES[name]}</h2>
                    </div>
                    <p className="text-2xl mt-2" style={serif}>
                      {card.valueDisplay}
                    </p>
                    <p className="text-xs text-ink-4 mt-1">{card.secondary}</p>
                  </div>
                  <span className="text-xs text-ink-4 whitespace-nowrap pt-0.5">
                    {point.date}
                  </span>
                </div>

                <p className="text-sm text-ink-2 leading-relaxed mb-4">
                  {card.what}
                </p>

                <ChartNotes notes={card.notes}>
                  {hasChartData ? (
                    <SignalChart series={series} />
                  ) : (
                    <p className="text-xs text-ink-4">Not enough history to chart yet.</p>
                  )}
                </ChartNotes>

                <p className="text-xs text-ink-3 mt-5">
                  Source:{" "}
                  <a className="underline" href="https://fred.stlouisfed.org/">
                    Federal Reserve Bank of St. Louis, FRED
                  </a>
                  ; calculations by Jacob Joseph
                </p>
              </div>
            );
          })}
        </div>
      )}
    </section>
  );
}
