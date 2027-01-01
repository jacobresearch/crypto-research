import DailyStackedBarsCard, { type DayRow } from "@/components/DailyStackedBarsCard";
import { formatTokens } from "@/lib/format";
import MilestonesCard from "@/components/MilestonesCard";
import { VENICE_MILESTONES, type CryptoInferenceData } from "@/lib/cryptoInference";
import { chartNotes } from "@/lib/notes";

const DAYS_SHOWN = 90;
const STACKED = 7;
const OTHER = "Other providers";
const COLORS = ["var(--chart-1)", "var(--chart-7)", "var(--chart-3)", "var(--chart-2)", "var(--chart-4)", "var(--chart-5)", "var(--chart-6)"];

const pct = (v: number) => `${Math.round(v)}%`;
const signed = (v: number) => `${v > 0 ? "+" : ""}${Math.round(v)}%`;
const day = (iso: string) =>
  new Date(`${iso}T00:00:00Z`).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" });
const list = (items: string[]) =>
  items.length < 2 ? items.join("") : `${items.slice(0, -1).join(", ")} and ${items[items.length - 1]}`;

function Unavailable({ what }: { what: string }) {
  return (
    <p className="card p-6 text-sm text-ink-3 lg:last:odd:col-span-2">
      Unable to load the {what} right now. Please check back shortly.
    </p>
  );
}

export function InferenceTokens({ data }: { data: CryptoInferenceData | null }) {
  const keys = Object.keys(data?.days ?? {}).sort().slice(-DAYS_SHOWN);
  if (!data || keys.length < 14) return <Unavailable what="crypto AI inference data" />;
  const latest = keys[keys.length - 1];
  const total = (d: string) => Object.values(data.days[d] ?? {}).reduce((a, b) => a + b, 0);
  const today = data.days[latest];
  const ranked = Object.keys(today).sort((a, b) => today[b] - today[a]);
  const stacked = ranked.slice(0, STACKED);
  const grouped = Object.keys(data.providers).filter((p) => !stacked.includes(p));
  const providers = Object.keys(data.providers);
  const rows: DayRow[] = keys.map((d) => {
    const v = data.days[d];
    const row: DayRow = { day: d, total: total(d) };
    for (const p of providers) row[p] = v[p] ?? 0;
    row[OTHER] = grouped.reduce((s, p) => s + (v[p] ?? 0), 0);
    return row;
  });
  const record = keys.every((d) => total(d) <= total(latest));
  const monthAgo = keys[keys.length - 31];
  const growth = monthAgo ? (total(latest) / total(monthAgo) - 1) * 100 : undefined;
  const [top, second] = ranked;
  const openRouterOnly = providers.filter((p) => data.providers[p].measure === "OpenRouter only");
  const topShare = (today[top] / total(latest)) * 100;

  return (
    <DailyStackedBarsCard
      title="Crypto AI inference: tokens served each day"
      what={`${Object.keys(today).length} crypto-native inference providers served ${formatTokens(total(latest))} tokens on ${day(latest)}${
        record ? ", the most in the series" : ""
      }${growth !== undefined ? `, ${signed(growth)} on 30 days earlier` : ""}. ${top} served ${pct(topShare)} of it and ${second} ${pct(
        (today[second] / total(latest)) * 100,
      )}.`}
      unitLabel="Tokens served per complete UTC day, input and output"
      series={[
        ...stacked.map((name, i) => ({ name, color: COLORS[i] })),
        ...(grouped.length ? [{ name: OTHER, color: "var(--ink-4)" }] : []),
      ]}
      legendValues={Object.fromEntries([...stacked.map((p) => [p, formatTokens(today[p])]), [OTHER, formatTokens(rows[rows.length - 1][OTHER] as number)]])}
      tooltipKeys={providers}
      rows={rows}
      notes={chartNotes(
        [
          `Demand is concentrated: ${top} alone served ${pct(topShare)} of the tokens, so the total mostly tracks one platform's growth.`,
          "Most of these tokens run on open-weight models sold below centralized prices, so volume shows whether cheap, permissionless supply is winning real workloads, such as coding agents, rather than only crypto-native users.",
          "Tokens are not revenue: much of the volume is cached input, which is billed at a fraction of the price, and some platforms subsidize usage with token incentives.",
        ],
        [
          "Watch whether growth holds as subsidies and discounts fall.",
          `Watch the providers measured only on OpenRouter (${list(openRouterOnly)}): they depend on one router's traffic.`,
          "The narrative weakens if volume concentrates further in one platform, or if daily totals stall while token counts per request keep rising, which would mean fewer users running longer sessions.",
        ],
        [
          "Tokens are input plus output, with cached input included where the source reports it. Each provider's own tokenizer is used, so a token on one platform is not exactly comparable to a token on another.",
          `Own platform figures come from each provider's public stats page or API: ${list(providers.filter((p) => !openRouterOnly.includes(p)))}. For ${list(
            openRouterOnly,
          )}, the only public daily figure is their traffic on OpenRouter, so their direct traffic is not counted.`,
          "Other crypto inference networks without a public daily series, such as Dolphin and Arcium, are not included, so the total understates the sector.",
          "OpenRouter provider history starts in early October 2026 and Pearl Research's in mid November, so earlier bars leave them out.",
          ...(Object.keys(data.failed).length
            ? [`Not updated on the latest run, showing earlier days only: ${Object.keys(data.failed).join(", ")}.`]
            : []),
        ],
      )}
      source={{ label: "Provider stats pages and APIs; OpenRouter provider pages", href: "https://openrouter.ai/providers" }}
    />
  );
}

export function VeniceRevenue() {
  const ms = VENICE_MILESTONES;
  const last = ms[ms.length - 1];
  const prev = ms[ms.length - 2];
  const before = ms[ms.length - 3];
  const days = (a: string, b: string) => Math.round((Date.parse(b) - Date.parse(a)) / 86_400_000);

  return (
    <MilestonesCard
      title="Venice: annualized revenue milestones"
      what={`Venice said it passed ${last.label} of annualized revenue on ${day(last.date)}, ${days(prev.date, last.date)} days after ${prev.label}. The step before, from ${before.label} to ${prev.label}, took ${days(before.date, prev.date)} days.`}
      unitLabel="Annualized revenue as disclosed by Venice's founder, US$"
      milestones={ms}
      notes={chartNotes(
        [
          "Venice is one of the few crypto-native AI platforms that discloses revenue, so it is the clearest public test of whether private, less-restricted AI is a paying market rather than a niche.",
          `The latest $100M took ${days(prev.date, last.date)} days against ${days(before.date, prev.date)} for the one before: growth is accelerating, not just continuing.`,
        ],
        [
          "Watch the next disclosure: another step in under 40 days would confirm the acceleration.",
          "Watch Venice's on-chain activity and its OpenRouter traffic on the chart above as independent checks between disclosures.",
          "The narrative weakens if disclosures stop or the gap between them widens.",
        ],
        [
          "Annualized revenue projects a recent period of sales over a full year; it is not revenue already earned. Venice told CoinDesk its $200M figure was based on roughly 30 to 60 days of sales.",
          "Figures are the company's own, announced by Erik Voorhees on X and reported in the press; they are not audited. Dates are as announced.",
        ],
      )}
      source={{ label: "Erik Voorhees on X, via press reports", href: last.href }}
    />
  );
}
