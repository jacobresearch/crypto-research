import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { TOKENIZED_EQUITIES_HREF as BASE } from "@/lib/sectors/views";
import { profileFor } from "@/lib/profiles";
import { analysisFor } from "@/lib/analysis";
import { MODELS, bySlug, companies as teCompanies, monthLabel, sources as teSources } from "@/lib/tokenizedEquities";
import type { Company, Source } from "@/lib/tokenizedEquities";
import { sectorFile, sectorsWithProfiles } from "@/lib/sectorProfiles";
import { categories } from "@/lib/categories";

type Ctx = { c: Company; list: Company[]; sources: Record<string, Source>; base: string; backLabel: string; context: string };

function resolve(category: string, view: string, company: string): Ctx | undefined {
  if (category === "tokenization" && view === "tokenized-equities") {
    const c = bySlug(company);
    return c && { c, list: teCompanies, sources: teSources, base: BASE, backLabel: "Tokenized Equities", context: "tokenized equities" };
  }
  if (view === "companies") {
    const f = sectorFile(category);
    const c = f?.companies.find((x) => x.slug === company);
    const name = categories.find((x) => x.slug === category)?.name ?? category;
    return c && f && { c, list: f.companies, sources: f.sources, base: `/dashboards/${category}/companies`, backLabel: `${name} companies`, context: name };
  }
  return undefined;
}

const serif = { fontFamily: "var(--font-dm-serif), Georgia, serif" };
const h2 = "text-xl sm:text-2xl mb-3 mt-12";

export const dynamicParams = false;

type Params = { params: Promise<{ category: string; view: string; company: string }> };

export function generateStaticParams() {
  return [
    ...teCompanies.map((c) => ({ category: "tokenization", view: "tokenized-equities", company: c.slug })),
    ...sectorsWithProfiles().flatMap((sector) =>
      (sectorFile(sector)?.companies ?? []).map((c) => ({ category: sector, view: "companies", company: c.slug })),
    ),
  ];
}

export async function generateMetadata({ params }: Params): Promise<Metadata> {
  const { category, view, company } = await params;
  const ctx = resolve(category, view, company);
  if (!ctx) return {};
  const c = ctx.c;
  return {
    title: `${c.name} in ${ctx.context} — Jacob Joseph`,
    description: c.summary.slice(0, 300),
  };
}

// Footnote links to the public sources behind a fact.
function Refs({ ids, sources }: { ids?: string[]; sources: Record<string, Source> }) {
  if (!ids?.length) return null;
  return (
    <span className="text-[11px] text-ink-4">
      {" "}
      {ids.map((id) => (
        <a key={id} href={sources[id]?.url} target="_blank" rel="noopener noreferrer" className="hover:text-accent mr-1">
          [{sources[id]?.publisher || "source"}]
        </a>
      ))}
    </span>
  );
}

const SWOT: { key: "s" | "w" | "o" | "t"; title: string }[] = [
  { key: "s", title: "Strengths" },
  { key: "w", title: "Weaknesses" },
  { key: "o", title: "Opportunities" },
  { key: "t", title: "Threats" },
];

export default async function CompanyPage({ params }: Params) {
  const { category, view, company } = await params;
  const ctx = resolve(category, view, company);
  if (!ctx) notFound();
  const { c, list, sources, base: BASE_HREF, backLabel } = ctx;
  const i = list.indexOf(c);
  const prev = list[i - 1];
  const next = list[i + 1];
  const deals = [...c.deals].sort((a, b) => b.date.localeCompare(a.date));
  return (
    <article className="max-w-4xl">
      <Link href={BASE_HREF} className="text-xs text-ink-3 hover:text-accent">
        ← {backLabel}
      </Link>
      <p className="text-[11px] font-medium uppercase tracking-[0.14em] text-ink-3 mt-6 mb-2">{c.group}</p>
      <h2 className="text-3xl sm:text-4xl mb-2" style={serif}>
        {c.name}
      </h2>
      <p className="text-sm text-ink-3 mb-6">
        {c.hq}
        {c.ticker && <span className="ml-2 text-xs text-ink-4 tabular-nums">{c.ticker}</span>}
      </p>
      {c.ticker && (profileFor(c.ticker) || analysisFor(c.ticker)) && (
        <p className="text-sm mb-6 flex flex-wrap gap-x-5 gap-y-1">
          {profileFor(c.ticker) && (
            <Link href={`/companies/${c.ticker.toLowerCase()}`} className="text-accent hover:underline underline-offset-4">
              Company profile →
            </Link>
          )}
          {analysisFor(c.ticker) && (
            <Link href={`/companies/${c.ticker.toLowerCase()}/analysis`} className="text-accent hover:underline underline-offset-4">
              Full business analysis →
            </Link>
          )}
        </p>
      )}
      <p className="text-base text-ink-2 leading-relaxed mb-6">{c.summary}</p>

      <div className={`grid gap-px bg-line border border-line ${c.models.length ? "sm:grid-cols-3" : "sm:grid-cols-2"}`}>
        <div className="bg-bg p-4">
          <p className="text-xs text-ink-3 mb-1">Aim</p>
          <p className="text-sm text-ink">{c.aim}</p>
        </div>
        <div className="bg-bg p-4">
          <p className="text-xs text-ink-3 mb-1">Value-chain role</p>
          <p className="text-sm text-ink">{c.layers.join(", ")}</p>
        </div>
        {c.models.length > 0 && (
          <div className="bg-bg p-4">
            <p className="text-xs text-ink-3 mb-1">What the holder owns</p>
            {c.models.map((m) => (
              <p key={m} className="text-sm text-ink" title={MODELS.find((x) => x.name === m)?.owns}>
                {m}
              </p>
            ))}
          </div>
        )}
      </div>

      {c.updates.length > 0 && (
        <>
          <h2 className={h2} style={serif}>
            Latest
          </h2>
          <ul className="border-l-2 border-accent pl-4 space-y-2">
            {c.updates.map((u) => (
              <li key={u.url + u.text} className="text-sm text-ink-2">
                <span className="text-ink-3">{monthLabel(u.date)}: </span>
                {u.text}{" "}
                <a href={u.url} target="_blank" rel="noopener noreferrer" className="text-[11px] text-ink-4 hover:text-accent">
                  [{u.publisher}]
                </a>
              </li>
            ))}
          </ul>
        </>
      )}

      <h2 className={h2} style={serif}>
        {view === "tokenized-equities" ? "Tokenized equity products" : "Products"}
      </h2>
      <div className="border border-line divide-y divide-line">
        {c.products.map((p) => (
          <div key={p.name} className="grid sm:grid-cols-[13rem_1fr] gap-1 p-4">
            <div>
              <p className="text-sm font-medium text-ink">{p.name}</p>
              <p className="text-xs text-ink-3">{p.status}</p>
            </div>
            <p className="text-sm text-ink-2">{p.what}</p>
          </div>
        ))}
      </div>

      {c.adoption.length > 0 && (
        <>
          <h2 className={h2} style={serif}>
            Volumes and adoption
          </h2>
          <div className="overflow-x-auto border border-line">
            <table className="w-full text-sm">
              <thead className="bg-surface text-xs text-ink-3 text-left">
                <tr>
                  <th className="p-3 font-normal">Date</th>
                  <th className="p-3 font-normal">Measure</th>
                  <th className="p-3 font-normal text-right">Reported</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {c.adoption.map((a) => (
                  <tr key={a.metric + a.date}>
                    <td className="p-3 text-ink-3 whitespace-nowrap">{monthLabel(a.date)}</td>
                    <td className="p-3 text-ink-2">
                      {a.metric}
                      <Refs sources={sources} ids={a.src} />
                    </td>
                    <td className="p-3 text-ink text-right whitespace-nowrap">{a.value}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}

      {c.licenses.length > 0 && (
        <>
          <h2 className={h2} style={serif}>
            Licences and legal structure
          </h2>
          <ul className="list-disc pl-5 space-y-1 text-sm text-ink-2">
            {c.licenses.map((l) => (
              <li key={l.name}>
                {l.name}
                <Refs sources={sources} ids={l.src} />
              </li>
            ))}
          </ul>
        </>
      )}

      {deals.length > 0 && (
        <>
      <h2 className={h2} style={serif}>
        Investments, partnerships and milestones
      </h2>
      <ul className="divide-y divide-line border-y border-line">
        {deals.map((d) => (
          <li key={d.date + d.text} className="grid grid-cols-[6.5rem_1fr] gap-3 py-2.5 text-sm">
            <span className="text-ink-3">{monthLabel(d.date)}</span>
            <span className="text-ink-2">
              <span className="text-xs text-ink-4 mr-1.5">{d.kind}</span>
              {d.text}
              <Refs sources={sources} ids={d.src} />
            </span>
          </li>
        ))}
      </ul>
        </>
      )}

      <h2 className={h2} style={serif}>
        SWOT
      </h2>
      <div className="grid gap-px bg-line border border-line sm:grid-cols-2">
        {SWOT.map((q) => (
          <div key={q.key} className="bg-bg p-4">
            <p className="text-xs uppercase tracking-[0.12em] text-ink-3 mb-2">{q.title}</p>
            <ul className="list-disc pl-4 space-y-1 text-sm text-ink-2">
              {c.swot[q.key].map((x) => (
                <li key={x}>{x}</li>
              ))}
            </ul>
          </div>
        ))}
      </div>

      <h2 className={h2} style={serif}>
        Sources
      </h2>
      <ol className="list-decimal pl-5 space-y-1 text-xs text-ink-3">
        {c.sources.map((id) => {
          const s = sources[id];
          return (
            <li key={id}>
              <a href={s.url} target="_blank" rel="noopener noreferrer" className="hover:text-accent">
                {s.title}
              </a>
              {" "}
              · {s.publisher}
              {s.date && ` · ${monthLabel(s.date)}`}
            </li>
          );
        })}
      </ol>

      <nav className="flex justify-between gap-4 mt-14 pt-6 border-t border-line text-sm">
        {prev ? (
          <Link href={`${BASE_HREF}/${prev.slug}`} className="text-ink-2 hover:text-accent">
            ← {prev.name}
          </Link>
        ) : (
          <span />
        )}
        {next && (
          <Link href={`${BASE_HREF}/${next.slug}`} className="text-ink-2 hover:text-accent text-right">
            {next.name} →
          </Link>
        )}
      </nav>
    </article>
  );
}
