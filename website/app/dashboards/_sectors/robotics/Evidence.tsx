import CardActions from "@/components/CardActions";
import { chartId } from "@/lib/share";

// How well robots work, as tested, and the largest announced deals.
// market-terminal/app/ingestion/robotics_evidence.py (items in app/config/robotics_evidence.yaml).

type Result = {
  system: string; developer: string; tested_by: "company" | "independent" | "paper"; tester: string; date: string;
  test: string; what: string; result: string; value?: number; unit?: string; compared?: string; source: string; url: string;
};
type Round = {
  company: string; amount_usd: number; valuation_usd?: number; round: string; leads?: string; date: string;
  what: string; source: string; url: string;
};
type Exit = { company: string; kind: "ipo" | "listing" | "acquisition"; venue: string; amount: string; date: string; what: string; source: string; url: string };
export type RoboticsEvidenceData = { as_of: string; results: Result[]; rounds: Round[]; exits: Exit[] };

const serif = { fontFamily: "var(--font-dm-serif), Georgia, serif" };
const WHO: Record<Result["tested_by"], { label: string; tone: string }> = {
  independent: { label: "Independent test", tone: "text-accent" },
  company: { label: "Company's own test", tone: "text-warn" },
  paper: { label: "Research paper", tone: "text-ink-2" },
};
const KIND: Record<Exit["kind"], string> = { ipo: "IPO", listing: "Listing", acquisition: "Acquisition" };
const day = (d: string) => new Date(`${d}T00:00:00Z`).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" });
const billions = (v: number) => `$${(v / 1e9).toFixed(v % 1e9 ? 1 : 0)}B`;

function Frame({ title, what, table, children, note }: {
  title: string; what: string; table: Record<string, unknown>[]; children: React.ReactNode; note: React.ReactNode;
}) {
  const id = chartId(title);
  return (
    <article id={id} className="card chart-card p-5 sm:p-6 lg:col-span-2 scroll-mt-32">
      <div className="flex items-start justify-between gap-3 mb-1">
        <h3 className="text-lg" style={serif}><a href={`#${id}`} className="hover:text-accent transition-colors">{title}</a></h3>
        <CardActions id={id} title={title} table={table as never} />
      </div>
      <p className="text-sm text-ink-2 leading-relaxed mb-4 max-w-2xl">{what}</p>
      {children}
      <p className="text-xs text-ink-3 mt-4 leading-relaxed">{note}</p>
    </article>
  );
}

function Unavailable({ what }: { what: string }) {
  return <p className="card p-6 text-sm text-ink-3 lg:col-span-2">The {what} arrive with the next daily update. Please check back shortly.</p>;
}

export function RobotTestResults({ data }: { data: RoboticsEvidenceData | null }) {
  const results = data?.results ?? [];
  if (!results.length) return <Unavailable what="robot test results" />;
  const independent = results.filter((r) => r.tested_by === "independent").length;
  return (
    <Frame
      title="Robot test results"
      what={`How robots and robot models did in published tests. ${independent} of the ${results.length} were run by someone other than the developer; the rest are the developers' own results, which set their own tasks and pass marks.`}
      table={results.map((r) => ({ system: r.system, developer: r.developer, test: r.test, result: r.result, compared_with: r.compared ?? "",
        tested_by: WHO[r.tested_by].label, tester: r.tester, date: r.date, source: r.url }))}
      note="Results as published, with each developer's own definition of success, so they are not comparable with each other: a 56% rate in homes a robot has never seen and a 97% rate on a fixed set of tabletop tasks measure different things."
    >
      <ul className="divide-y divide-line">
        {results.map((r) => (
          <li key={`${r.system}-${r.test}`} className="py-3 grid gap-1 sm:grid-cols-[minmax(0,14rem)_1fr] sm:gap-4">
            <div>
              <p className="text-sm text-ink">{r.system}</p>
              <p className="text-xs text-ink-3">{r.developer} · {day(r.date)}</p>
              <p className={`text-xs mt-0.5 ${WHO[r.tested_by].tone}`}>
                {WHO[r.tested_by].label}{r.tested_by === "independent" ? `: ${r.tester}` : ""}
              </p>
            </div>
            <div className="text-sm leading-relaxed">
              <p className="text-ink-2">{r.test}. {r.what}.</p>
              <p className="mt-0.5">
                <strong className="tabular-nums">{r.result}</strong>
                {r.compared ? <span className="text-ink-2">; against {r.compared[0].toLowerCase() + r.compared.slice(1)}</span> : null}.{" "}
                <a className="underline text-xs text-ink-3" href={r.url}>{r.source}</a>
              </p>
            </div>
          </li>
        ))}
      </ul>
    </Frame>
  );
}

export function RoundsAndExits({ data }: { data: RoboticsEvidenceData | null }) {
  const rounds = data?.rounds ?? [];
  const exits = data?.exits ?? [];
  if (!rounds.length && !exits.length) return <Unavailable what="funding rounds" />;
  return (
    <Frame
      title="Largest announced rounds and exits"
      what="Three of the largest physical AI funding rounds of 2026, each announced by the company, and the year's main listings and takeovers of robot and robot-model makers."
      table={[
        ...rounds.map((r) => ({ type: "round", company: r.company, amount_usd: r.amount_usd, valuation_usd: r.valuation_usd ?? "", detail: r.round, date: r.date, source: r.url })),
        ...exits.map((e) => ({ type: KIND[e.kind], company: e.company, amount_usd: "", valuation_usd: "", detail: `${e.venue}: ${e.amount}`, date: e.date, source: e.url })),
      ]}
      note="Only rounds the company announced, so deals known only from press reports (such as Physical Intelligence's in December) are left out. This is a list of the largest, not a total for the sector. Valuations are after the money came in, as announced."
    >
      <div className="overflow-x-auto" tabIndex={0} role="region" aria-label="Largest announced funding rounds">
        <table className="w-full min-w-[560px] text-sm">
          <thead>
            <tr className="text-ink-3 text-xs text-left">
              <th className="py-1 font-normal">Company</th>
              <th className="py-1 font-normal text-right">Raised</th>
              <th className="py-1 font-normal text-right">Valued at</th>
              <th className="py-1 font-normal pl-4">Round</th>
              <th className="py-1 font-normal">Announced</th>
            </tr>
          </thead>
          <tbody>
            {rounds.map((r) => (
              <tr key={r.company} className="border-t border-line align-top">
                <td className="py-2">
                  {r.company}
                  <span className="block text-xs text-ink-3">{r.what}</span>
                </td>
                <td className="py-2 text-right tabular-nums">{billions(r.amount_usd)}</td>
                <td className="py-2 text-right tabular-nums">{r.valuation_usd ? billions(r.valuation_usd) : "—"}</td>
                <td className="py-2 pl-4">
                  {r.round}
                  {r.leads && <span className="block text-xs text-ink-3">{r.leads}</span>}
                </td>
                <td className="py-2 whitespace-nowrap">
                  {day(r.date)} <a className="underline text-xs text-ink-3" href={r.url}>Source</a>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {exits.length > 0 && (
        <>
          <h4 className="text-sm text-ink-3 mt-6 mb-2">Listings and takeovers</h4>
          <ul className="divide-y divide-line text-sm">
            {exits.map((e) => (
              <li key={e.company} className="py-2 leading-relaxed">
                <strong>{e.company}</strong> <span className="text-ink-3">· {KIND[e.kind]}, {e.venue} · {day(e.date)}</span>
                <span className="block text-ink-2">
                  {e.amount[0].toUpperCase() + e.amount.slice(1)}. {e.what}.{" "}
                  <a className="underline text-xs text-ink-3" href={e.url}>{e.source}</a>
                </span>
              </li>
            ))}
          </ul>
        </>
      )}
    </Frame>
  );
}
