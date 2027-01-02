import type { Metadata } from "next";
import Link from "next/link";
import { tokenizedProfileForTicker } from "@/lib/tokenizedEquities";
import { TOKENIZED_EQUITIES_HREF } from "@/lib/sectors/views";
import { notFound } from "next/navigation";
import { ANALYSES, analysisFor } from "@/lib/analysis";
import { profileFor } from "@/lib/profiles";
import { sectorProfilesForTicker } from "@/lib/sectorProfiles";
import { categories } from "@/lib/categories";
import type { AnalysisSection, AnalysisTable } from "@/lib/analysis/types";

export const dynamicParams = false;

export function generateStaticParams() {
  return Object.keys(ANALYSES).map((t) => ({ ticker: t.toLowerCase() }));
}

type Params = { params: Promise<{ ticker: string }> };

export async function generateMetadata({ params }: Params): Promise<Metadata> {
  const { ticker } = await params;
  const a = analysisFor(ticker);
  return a
    ? {
        title: `${a.name} (${a.ticker}): business analysis — Jacob Joseph`,
        description: `${a.name}: the business, its moat, market, management, financial health, customers and risks, as of ${a.asOf}.`,
      }
    : {};
}

const serif = { fontFamily: "var(--font-dm-serif), Georgia, serif" };

function Table({ t }: { t: AnalysisTable }) {
  return (
    <figure className="card p-4 sm:p-5 my-5 overflow-x-auto">
      <figcaption className="text-sm font-medium text-ink mb-3">{t.caption}</figcaption>
      <table className="w-full text-sm tabular-nums">
        <thead>
          <tr className="border-b border-line text-ink-3 text-xs">
            {t.head.map((h, i) => (
              <th key={i} className={`py-2 pr-3 font-medium ${i === 0 ? "text-left" : "text-right"}`}>
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {t.rows.map((r, i) => (
            <tr key={i} className="border-b border-line last:border-0">
              {r.map((c, j) => (
                <td key={j} className={`py-2 pr-3 ${j === 0 ? "text-left text-ink-2" : "text-right text-ink whitespace-nowrap"}`}>
                  {c}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      {t.note && <p className="text-xs text-ink-3 mt-3 leading-relaxed">{t.note}</p>}
    </figure>
  );
}

function Swot({ s }: { s: NonNullable<AnalysisSection["swot"]> }) {
  const boxes: [string, string[]][] = [
    ["Strengths", s.strengths],
    ["Weaknesses", s.weaknesses],
    ["Opportunities", s.opportunities],
    ["Threats", s.threats],
  ];
  return (
    <div className="grid gap-3 sm:grid-cols-2 my-5">
      {boxes.map(([title, items]) => (
        <div key={title} className="card p-5">
          <p className="text-xs font-medium uppercase tracking-wide text-accent mb-2">{title}</p>
          <ul className="text-sm text-ink-2 leading-relaxed space-y-1.5 list-disc pl-4">
            {items.map((x) => (
              <li key={x}>{x}</li>
            ))}
          </ul>
        </div>
      ))}
    </div>
  );
}

function Scores({ rows }: { rows: [string, number, string][] }) {
  const avg = rows.reduce((t, r) => t + r[1], 0) / rows.length;
  return (
    <div className="card p-5 my-5">
      <ul className="space-y-3">
        {rows.map(([name, score, why]) => (
          <li key={name}>
            <div className="flex items-baseline justify-between gap-3 text-sm">
              <span className="text-ink">{name}</span>
              <span className="tabular-nums text-ink font-medium">{score}/10</span>
            </div>
            <div className="h-1.5 rounded-full bg-line mt-1.5 overflow-hidden">
              <div className="h-full rounded-full" style={{ width: `${score * 10}%`, background: "var(--chart-1)" }} />
            </div>
            <p className="text-xs text-ink-3 mt-1">{why}</p>
          </li>
        ))}
      </ul>
      <p className="text-sm text-ink-2 mt-4 pt-4 border-t border-line">
        Average: <span className="tabular-nums text-ink font-medium">{avg.toFixed(1)}/10</span>
      </p>
    </div>
  );
}

export default async function AnalysisPage({ params }: Params) {
  const { ticker } = await params;
  const a = analysisFor(ticker);
  if (!a) notFound();

  return (
    <article className="max-w-3xl mx-auto px-6 py-10 lg:py-16">
      <p className="text-xs font-medium uppercase tracking-wide text-accent mb-2">
        {profileFor(a.ticker) && (
          <Link href={`/companies/${a.ticker.toLowerCase()}`} className="hover:underline">
            {a.name} profile
          </Link>
        )}
        {tokenizedProfileForTicker(a.ticker) && (
          <>
            {profileFor(a.ticker) && " · "}
            <Link href={`${TOKENIZED_EQUITIES_HREF}/${tokenizedProfileForTicker(a.ticker)!.slug}`} className="hover:underline">
              Tokenized equities profile
            </Link>
          </>
        )}
        {sectorProfilesForTicker(a.ticker).map(({ sector, profile }) => (
          <span key={sector + profile.slug}>
            {" · "}
            <Link href={`/dashboards/${sector}/companies/${profile.slug}`} className="hover:underline">
              {categories.find((c) => c.slug === sector)?.name ?? sector} profile
            </Link>
          </span>
        ))}
      </p>
      <h1 className="text-4xl mb-2" style={serif}>
        {a.name}: business analysis
      </h1>
      <p className="text-sm text-ink-3 mb-8">
        As of {a.asOf}. An analysis of the business, not a valuation or a recommendation.
      </p>

      <div className="grid gap-3 grid-cols-2 md:grid-cols-4 mb-8">
        {a.stats.map((s) => (
          <div key={s.label} className="card p-4">
            <p className="text-xs text-ink-3 mb-1">{s.label}</p>
            <p className="text-2xl tabular-nums" style={serif}>
              {s.value}
            </p>
            {s.note && <p className="text-xs text-ink-3 mt-1">{s.note}</p>}
          </div>
        ))}
      </div>

      <section className="card p-6 mb-10 border-l-4" style={{ borderLeftColor: "var(--chart-1)" }}>
        <p className="text-xs font-medium uppercase tracking-wide text-accent mb-2">In brief</p>
        <p className="text-[15px] text-ink-2 leading-relaxed">{a.summary}</p>
      </section>

      <nav aria-label="Sections" className="mb-10">
        <ol className="text-sm columns-1 sm:columns-2 gap-6 space-y-1 list-decimal pl-5 text-ink-2">
          {a.sections.map((s) => (
            <li key={s.id}>
              <a href={`#${s.id}`} className="hover:text-accent">
                {s.title}
              </a>
            </li>
          ))}
        </ol>
      </nav>

      {a.sections.map((s) => (
        <section key={s.id} id={s.id} className="mb-12 scroll-mt-24">
          <h2 className="text-2xl mb-4" style={serif}>
            {s.title}
          </h2>
          {s.paras?.map((p, i) => (
            <p key={i} className="text-[15px] text-ink-2 leading-relaxed mb-4">
              {p}
            </p>
          ))}
          {s.bullets && (
            <ul className="text-[15px] text-ink-2 leading-relaxed space-y-2 list-disc pl-5 mb-4">
              {s.bullets.map((b) => (
                <li key={b}>{b}</li>
              ))}
            </ul>
          )}
          {s.swot && <Swot s={s.swot} />}
          {s.scores && <Scores rows={s.scores} />}
          {s.table && <Table t={s.table} />}
        </section>
      ))}

      <section className="mb-8">
        <h2 className="text-2xl mb-4" style={serif}>
          Sources
        </h2>
        <ul className="text-sm space-y-1.5">
          {a.sources.map((s) => (
            <li key={s.href}>
              <a href={s.href} className="text-accent hover:underline underline-offset-4" target="_blank" rel="noopener noreferrer">
                {s.label}
              </a>
            </li>
          ))}
        </ul>
      </section>
    </article>
  );
}
