import CardFrame from "@/components/CardFrame";
import RankedBarsCard from "@/components/RankedBarsCard";
import StackedBarsCard from "@/components/StackedBarsCard";
import { chartNotes } from "@/lib/notes";
import type {
  AiTrialsData,
  DesciData,
  DrugApprovalsData,
  NihFundingData,
  PatentCliffData,
  PharmaRdData,
  PharmaSheetsData,
} from "@/lib/biotech";

// The Biotech dashboard's cards. Data: market-terminal/app/ingestion/{nih_funding, drug_approvals,
// pharma_balance_sheets, ai_drug_trials, patent_cliff, desci_markets}.py.

const ACCENT = "var(--chart-1)";
const SECOND = "var(--chart-3)";
const MUTED = "var(--ink-4)";
const bn = (v: number) => `$${v >= 100 ? Math.round(v) : v.toFixed(1)}B`;
const musd = (v: number) => (v >= 1e9 ? `$${(v / 1e9).toFixed(2)}B` : v >= 1e6 ? `$${(v / 1e6).toFixed(v >= 1e8 ? 0 : 1)}M` : `$${Math.round(v / 1e3)}K`);
const pct = (v: number) => `${v >= 0 ? "+" : "−"}${Math.abs(v).toFixed(0)}%`;
const day = (d: string) => new Date(`${d}T00:00:00Z`).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" });

function Unavailable({ what }: { what: string }) {
  return <p className="card p-6 text-sm text-ink-3">The {what} arrives with the next daily update. Please check back shortly.</p>;
}

function Legend({ items }: { items: [string, string][] }) {
  return (
    <ul className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-ink-2 mt-3">
      {items.map(([name, color]) => (
        <li key={name} className="flex items-center gap-1.5">
          <span className="inline-block h-2.5 w-2.5 rounded-sm" style={{ backgroundColor: color }} />
          {name}
        </li>
      ))}
    </ul>
  );
}

// --- Research funding --------------------------------------------------------------------

export function NihGrants({ data }: { data: NihFundingData | null }) {
  const years = data ? Object.entries(data.yearly).filter(([, v]) => v.complete).slice(-12) : [];
  if (!data || years.length < 4) return <Unavailable what="NIH grant data" />;
  const [lastY, last] = years.at(-1)!;
  const [firstY, first] = years[0];
  const real = data.current_fy_to_date_bn !== null && data.previous_fy_same_months_bn;
  const pace = real ? (data.current_fy_to_date_bn! / data.previous_fy_same_months_bn! - 1) * 100 : null;
  return (
    <StackedBarsCard
      title="NIH research grants by fiscal year"
      what={`The National Institutes of Health committed ${bn(last.obligations_bn)} to research grants in fiscal ${lastY}, against ${bn(first.obligations_bn)} in ${firstY}.${
        pace !== null ? ` In the first ${data.current_fy_months} months of fiscal ${data.current_fy}, grants were ${pct(pace)} on the same months a year earlier.` : ""
      }`}
      unitLabel="Grant obligations, US$ billions, federal fiscal years (October to September)"
      rows={years.map(([y, v]) => ({ label: `FY${y.slice(2)}`, total: bn(v.obligations_bn), parts: [{ name: "Grants", value: v.obligations_bn, color: ACCENT }] }))}
      format={bn}
      legend={null}
      notes={chartNotes(
        [
          "Almost all early biology research in the US starts as a government grant. This is the money before any company or investor takes a risk on an idea: the start of the 'valley of death' between a discovery and a medicine.",
          "The figures are nominal dollars, not adjusted for inflation.",
        ],
        ["Watch each new fiscal year against the last: cuts or delays at NIH reach university labs first, and biotech start-ups a few years later."],
        ["USAspending.gov, NIH grant obligations (award types 02 to 05), by federal fiscal year, from the Department of Health and Human Services' breakdown by sub-agency. The year under way is left out until it ends."],
      )}
      source={{ label: "USAspending.gov", href: data.source }}
    />
  );
}

// --- The cost of new drugs ------------------------------------------------------------------

export function NovelApprovals({ data }: { data: DrugApprovalsData | null }) {
  const years = data ? Object.entries(data.approvals).filter(([y]) => Number(y) >= 2010).slice(-16) : [];
  if (!data || years.length < 5) return <Unavailable what="FDA approval data" />;
  const full = years.filter(([, v]) => v.complete);
  const [lastY, last] = full.at(-1)!;
  const current = years.find(([, v]) => !v.complete);
  const split = years.every(([, v]) => v.nda !== null || !v.complete);
  const avg = Math.round(full.slice(-10).reduce((s, [, v]) => s + v.total, 0) / Math.min(10, full.length));
  return (
    <StackedBarsCard
      title="New drugs approved by the FDA each year"
      what={`The FDA approved ${last.total} novel drugs in ${lastY}, against an average of ${avg} over the ten years to ${lastY}.${
        current ? ` ${current[1].total} have been approved so far in ${current[0]}${current[1].through ? `, to ${day(current[1].through)}` : ""}.` : ""
      }`}
      unitLabel="Novel drugs approved by the FDA's drug centre (CDER), by calendar year"
      rows={years.map(([y, v]) => ({
        label: v.complete ? y : `${y}*`,
        total: String(v.total),
        parts:
          v.nda !== null && v.bla !== null
            ? [
                { name: "New chemical drugs", value: v.nda, color: ACCENT },
                { name: "New biologics", value: v.bla, color: SECOND },
                { name: "Not classified", value: Math.max(0, v.total - v.nda - v.bla), color: MUTED },
              ]
            : [{ name: "Novel drugs", value: v.total, color: MUTED }],
      }))}
      format={(v) => String(v)}
      legend={split ? <Legend items={[["New chemical drugs", ACCENT], ["New biologics", SECOND], ["Not yet split by type", MUTED]]} /> : null}
      notes={chartNotes(
        [
          "A novel drug is one never approved in the US before: a new chemical entity or a new therapeutic biologic such as an antibody. New versions of existing drugs and generics are not counted.",
          "Approvals are the point where years of research either become a product or don't; the count has not risen in line with what the industry spends.",
        ],
        ["Watch the split: biologics have taken a growing share of new approvals as chemical drug discovery gets harder."],
        [
          "FDA Compilation of CDER New Molecular Entity and New Biologic Approvals; the latest year from the FDA's Novel Drug Approvals page (* = year to date, not yet split by type). Vaccines and gene therapies approved by CBER are not included.",
        ],
      )}
      source={{ label: "US Food and Drug Administration", href: data.source }}
    />
  );
}

export function RdPerApproval({ approvals, rd }: { approvals: DrugApprovalsData | null; rd: PharmaRdData | null }) {
  const years =
    approvals && rd
      ? Object.entries(rd.group_rd_bn)
          .filter(([y]) => approvals.approvals[y]?.complete && approvals.approvals[y].total > 0)
          .map(([y, v]): [string, number] => [y, Math.round((v / approvals.approvals[y].total) * 100) / 100])
          .slice(-12)
      : [];
  if (rd && years.length < 4) return <RdTotals rd={rd} />;
  if (!rd) return <Unavailable what="R&D data" />;
  const [lastY, last] = years.at(-1)!;
  const [firstY, first] = years[0];
  const n = rd.group_members.length;
  return (
    <StackedBarsCard
      title="Big pharma R&D spending for each new drug approved"
      what={`${n} of the largest drug makers spent ${bn(rd.group_rd_bn[lastY])} on research in ${lastY}: ${bn(last)} for every novel drug the FDA approved that year, against ${bn(first)} in ${firstY}.`}
      unitLabel={`R&D of ${n} large US-listed drug makers ÷ all FDA novel approvals, US$ billions`}
      rows={years.map(([y, v]) => ({ label: y, total: bn(v), parts: [{ name: "R&D per approval", value: v, color: ACCENT }] }))}
      format={bn}
      legend={null}
      notes={chartNotes(
        [
          "Eroom's law, Moore's law spelled backwards, is the observation that new drugs have kept getting more expensive to discover. This is a rough gauge of it: spending by the biggest spenders against the number of new drugs reaching patients.",
          "It is a trend, not the cost of a drug: not every approval comes from these ten companies, and their research spending also goes on existing drugs and failures.",
        ],
        ["Watch whether AI-designed drugs (the next section) start adding approvals without a matching rise in spending."],
        [
          `Research and development expense from the 10-K filings of ${rd.group_members.join(", ")} (SEC data), the companies reported in every year shown; FDA novel approvals as in the chart beside.`,
        ],
      )}
      source={{ label: "SEC filings and FDA", href: "https://www.sec.gov/edgar/search/" }}
    />
  );
}

/** Until the FDA approval counts arrive: the group's R&D on its own. */
function RdTotals({ rd }: { rd: PharmaRdData }) {
  const years = Object.entries(rd.group_rd_bn).slice(-12);
  if (years.length < 4) return <Unavailable what="R&D data" />;
  const [lastY, last] = years.at(-1)!;
  const [firstY, first] = years[0];
  return (
    <StackedBarsCard
      title="Big pharma R&D spending"
      what={`${rd.group_members.length} of the largest drug makers spent ${bn(last)} on research and development in ${lastY}, against ${bn(first)} in ${firstY}.`}
      unitLabel="Research and development expense, US$ billions, by fiscal year"
      rows={years.map(([y, v]) => ({ label: y, total: bn(v), parts: [{ name: "R&D", value: v, color: ACCENT }] }))}
      format={bn}
      legend={null}
      notes={chartNotes(
        ["Research spending keeps rising; set against the number of new drugs approved it gives a rough gauge of how much each new medicine costs to find."],
        ["Watch R&D against approvals once the FDA counts are in beside it."],
        [`10-K filings of ${rd.group_members.join(", ")} (SEC data), the companies reported in every year shown.`],
      )}
      source={{ label: "SEC filings", href: rd.source }}
    />
  );
}

// --- AI drug discovery pipeline --------------------------------------------------------------

export function AiPipeline({ data }: { data: AiTrialsData | null }) {
  const companies = data ? Object.entries(data.companies).filter(([, c]) => c.count > 0) : [];
  if (!data || companies.length < 3) return <Unavailable what="clinical trial data" />;
  const rows = companies
    .map(([name, c]) => ({
      name,
      value: c.count,
      label: String(c.count),
      details: [
        ["Active", String(c.active)],
        ["Completed", String(c.completed)],
        ["Stopped", String(c.stopped)],
        ["Furthest", c.highest_phase ?? "—"],
      ] as [string, string][],
    }))
    .sort((a, b) => b.value - a.value);
  const t = data.totals;
  return (
    <RankedBarsCard
      title="AI drug discovery companies' clinical trials"
      what={`${companies.length} AI drug discovery companies lead ${t.trials} registered clinical trials, ${t.active} of them active. ${t.phase2_or_later} are at phase 2 or later and ${t.phase3} at phase 3; ${t.stopped} were stopped or withdrawn.`}
      unitLabel="Trials each company leads on ClinicalTrials.gov (status and furthest phase in the tooltip)"
      rows={rows}
      notes={chartNotes(
        [
          "AI is meant to find drug candidates faster and cheaper. The proof is in the clinic: phase 1 tests safety, phase 2 whether the drug works, and phase 3 whether it works well enough to approve. Most drugs fail in phase 2.",
          "Only trials the company itself leads are counted. Drugs licensed to partners show up under the partner.",
        ],
        ["Watch for the first AI-designed drug to finish phase 3: the test of whether finding drugs faster also means finding better ones."],
        ["ClinicalTrials.gov, trials by lead sponsor, as registered (phases and statuses are the sponsors' own). Checked daily; changes are logged in the table below from 1 January 2027."],
      )}
      source={{ label: "ClinicalTrials.gov", href: data.source }}
    />
  );
}

export function AiPipelineChanges({ data }: { data: AiTrialsData | null }) {
  if (!data) return null;
  const events = [...data.events].reverse().slice(0, 12);
  const advanced = Object.entries(data.companies)
    .flatMap(([company, c]) => c.trials.filter((t) => t.phase >= 2 && !["TERMINATED", "WITHDRAWN", "SUSPENDED"].includes(t.status ?? "")).map((t) => ({ company, ...t })))
    .sort((a, b) => b.phase - a.phase)
    .slice(0, 10);
  return (
    <CardFrame
      title="AI-designed drugs furthest along, and what changed"
      what={
        events.length
          ? `${data.events.length} changes recorded since ${day(data.events_since)}: new trials, moves to a later phase, and trials completed or stopped.`
          : `No changes yet since tracking began on ${day(data.events_since)}. The trials furthest along are listed; changes appear here as they are registered.`
      }
      unitLabel="Trials at phase 2 or later, then changes since tracking began"
      legend={null}
      table={advanced.map((t) => ({ company: t.company, trial: t.nct, title: t.title, phase: t.phase, status: t.status }))}
      notes={chartNotes(
        ["A trial's phase and status are what its sponsor registered; ClinicalTrials.gov does not check them."],
        ["A phase 2 trial completed and followed by a phase 3 is the signal; a termination often means the drug didn't work, though companies also stop trials for business reasons."],
        ["ClinicalTrials.gov. Each trial number links to its registry entry."],
      )}
      source={{ label: "ClinicalTrials.gov", href: data.source }}
    >
      <div className="overflow-x-auto -mx-1">
        <table className="w-full text-sm">
          <tbody>
            {advanced.map((t) => (
              <tr key={t.nct} className="border-b border-line/60 align-top">
                <td className="py-2 px-1 text-ink">{t.company}</td>
                <td className="py-2 px-1 text-ink-2">
                  <a className="underline" href={`https://clinicaltrials.gov/study/${t.nct}`}>{t.nct}</a>
                  <span className="block text-xs text-ink-3">{(t.conditions ?? []).join(", ") || t.title}</span>
                </td>
                <td className="py-2 px-1 text-right text-xs text-ink-3 whitespace-nowrap">
                  Phase {t.phase} · {(t.status ?? "").toLowerCase().replaceAll("_", " ")}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {events.length > 0 && (
          <ul className="mt-4 space-y-1 text-xs text-ink-2">
            {events.map((e, i) => (
              <li key={`${e.nct}-${i}`}>
                {day(e.date)} · {e.company} ·{" "}
                <a className="underline" href={`https://clinicaltrials.gov/study/${e.nct}`}>{e.nct}</a>: {e.change}
                {e.from ? ` (from ${e.from})` : ""}
                {e.to && e.change !== "later phase" ? ` (${e.to})` : e.to ? ` to ${e.to}` : ""}
              </li>
            ))}
          </ul>
        )}
      </div>
    </CardFrame>
  );
}

// --- Patent cliff -----------------------------------------------------------------------------

export function PatentCliff({ data }: { data: PatentCliffData | null }) {
  const years = data ? Object.entries(data.years) : [];
  if (!data || years.length < 4) return <Unavailable what="patent expiry data" />;
  const next = years[0];
  const five = years.slice(0, 5);
  const total = five.reduce((s, [, v]) => s + v.count, 0);
  const examples = years.slice(0, 2).flatMap(([, v]) => v.drugs).filter((d) => d.brands.length).slice(0, 3);
  return (
    <StackedBarsCard
      title="The patent cliff: brand-name drugs losing their last protection"
      what={`${total} brand-name chemical drugs lose their last listed patent or exclusivity between ${five[0][0]} and ${five.at(-1)![0]}, ${next[1].count} of them in ${next[0]}.${
        examples.length ? ` They include ${examples.map((d) => `${d.brands[0]} (${d.company.split(" ")[0].replace(/,$/, "")}, ${new Date(`${d.ends}T00:00:00Z`).getUTCFullYear()})`).join(", ")}.` : ""
      }`}
      unitLabel="Active ingredients whose last Orange Book patent or exclusivity ends that year"
      rows={years.map(([y, v]) => ({ label: y, total: String(v.count), parts: [{ name: "Drugs", value: v.count, color: ACCENT }] }))}
      format={(v) => String(v)}
      legend={null}
      notes={chartNotes(
        [
          "When a drug's last patent or exclusivity ends, cheaper generic copies can usually be approved, and the brand's sales often fall by most of their value within months. Drug makers replace that revenue by developing or buying new drugs.",
          "Counted by drug, not by sales: the data carries no revenue, so one blockbuster and one niche product count the same.",
        ],
        ["Watch the years with the most expiries: that is when big pharma's need to buy pipeline from biotechs (the next chart) is greatest."],
        [
          "FDA Orange Book data files: for each active ingredient sold under a marketed brand-name application, the latest listed patent (delisted patents excluded) or exclusivity. Covers chemical drugs only; antibodies and other biologics are in the Purple Book. Patents can be challenged and fall earlier, and settlements can delay generics.",
        ],
      )}
      source={{ label: "FDA Orange Book", href: data.source }}
    />
  );
}

// --- Pharma buying power ----------------------------------------------------------------------

export function PharmaCash({ data }: { data: PharmaSheetsData | null }) {
  const rows = data ? data.companies.filter((c) => c.cash_and_investments_bn !== null) : [];
  if (!data || rows.length < 5) return <Unavailable what="balance sheet data" />;
  const netCash = rows.filter((r) => (r.net_cash_bn ?? -1) > 0).map((r) => r.name);
  return (
    <RankedBarsCard
      title="Big pharma's cash and short-term investments"
      what={`${rows.length} of the largest drug makers hold ${bn(data.total_cash_and_investments_bn)} in cash and short-term investments. ${
        netCash.length ? `${netCash.join(" and ")} ${netCash.length === 1 ? "holds" : "hold"} more cash than debt;` : "All carry more debt than cash;"
      } the rest would borrow to buy.`}
      unitLabel="Cash and short-term investments at the latest balance-sheet date, US$ billions (debt and net cash in the tooltip)"
      rows={rows.map((r) => ({
        name: r.name,
        value: r.cash_and_investments_bn!,
        label: bn(r.cash_and_investments_bn!),
        details: [
          ["As of", day(r.as_of) + (r.cash_includes_restricted ? " (includes restricted cash)" : "")],
          ["Debt", r.debt_bn !== null ? bn(r.debt_bn) : "not tagged"],
          ["Net cash", r.net_cash_bn !== null ? `${r.net_cash_bn < 0 ? "−" : ""}${bn(Math.abs(r.net_cash_bn))}` : "—"],
        ] as [string, string][],
      }))}
      notes={chartNotes(
        [
          "Large drug makers buy much of their pipeline: a biotech with a drug that works in trials is often acquired or licenses it to one of these companies. Cash on hand, plus what they can borrow, sets how much they can buy.",
          "For a decentralised-science project, a licence or sale to one of these companies is also the most likely way its research ever earns money.",
        ],
        ["Watch cash against the patent cliff: companies facing large expiries with cash to spend are the likeliest buyers."],
        ["Each company's latest 10-Q or 10-K (SEC XBRL data): cash and equivalents plus short-term investments; debt as tagged in the same balance sheet."],
      )}
      source={{ label: "SEC filings", href: data.source }}
    />
  );
}

// --- DeSci ------------------------------------------------------------------------------------

export function DesciTokens({ data }: { data: DesciData | null }) {
  const bio = data ? data.tokens.filter((t) => t.bio && t.market_cap_usd) : [];
  if (!data || bio.length < 3) return <Unavailable what="DeSci token data" />;
  const bioTotal = bio.reduce((s, t) => s + (t.market_cap_usd ?? 0), 0);
  const top = bio[0];
  const thin = bio.filter((t) => (t.turnover ?? 0) < 0.001).map((t) => t.name);
  return (
    <RankedBarsCard
      title="DeSci: tokens funding biology research"
      what={`The ${bio.length} decentralised-science tokens that fund biology research are worth ${musd(bioTotal)} together, ${top.name} the largest at ${musd(top.market_cap_usd!)}.${
        thin.length ? ` ${thin.length > 1 ? `${thin.slice(0, -1).join(", ")} and ${thin.at(-1)}` : thin[0]} ${thin.length === 1 ? "trades" : "trade"} less than 0.1% of ${thin.length === 1 ? "its" : "their"} value in a day.` : ""
      }`}
      unitLabel="Market value, US$ (what each does, fully diluted value, daily trading and 1-year change in the tooltip)"
      rows={bio.map((t) => ({
        name: t.name ?? t.symbol,
        value: t.market_cap_usd!,
        label: musd(t.market_cap_usd!),
        details: [
          ["What it does", t.does ?? "—"],
          ["Fully diluted", t.fdv_usd ? musd(t.fdv_usd) : "—"],
          ["Traded (24h)", t.volume_24h_usd ? (t.volume_24h_usd < 1000 ? "under $1K" : musd(t.volume_24h_usd)) : "—"],
          ["1 year", t.change_1y_pct !== null ? pct(t.change_1y_pct) : "—"],
        ] as [string, string][],
      }))}
      notes={chartNotes(
        [
          "Decentralised science (DeSci) projects raise money for research with tokens, fund labs through research DAOs and put the resulting intellectual property on chain.",
          "Token prices are not the test. The test is money reaching research and results a drug maker will pay for; the projects' own reports of funds deployed are being collected and will appear here.",
        ],
        ["Watch for a DeSci-funded asset being licensed to or bought by a drug maker: the exit the sector has not yet shown."],
        [
          `CoinGecko's Decentralized Science category, the tokens funding biology research. The full category, ${data.tokens.length} tokens worth ${musd(data.total_market_cap_usd)}, also counts data, storage and computing networks.`,
        ],
      )}
      source={{ label: "CoinGecko", href: data.source }}
    />
  );
}
