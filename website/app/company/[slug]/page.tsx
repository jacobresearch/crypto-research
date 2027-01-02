import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { directory, directoryEntry } from "@/lib/companies/directory";

const serif = { fontFamily: "var(--font-dm-serif), Georgia, serif" };
const KIND_TITLES: Record<string, string> = {
  analysis: "Business analysis",
  deck: "From its investor presentations",
  tokenized: "Tokenized equities",
  sector: "Sector profiles",
  landscape: "In the industry landscapes",
};

export const dynamicParams = false;
export function generateStaticParams() {
  return directory().map((e) => ({ slug: e.slug }));
}

type Props = { params: Promise<{ slug: string }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const e = directoryEntry((await params).slug);
  if (!e) return {};
  return {
    title: `${e.name}${e.ticker ? ` (${e.ticker})` : ""} — Jacob Joseph`,
    description: e.summary.slice(0, 200) || `Everything Jacob Joseph covers on ${e.name}.`,
  };
}

export default async function CompanyHub({ params }: Props) {
  const e = directoryEntry((await params).slug);
  if (!e) notFound();
  const groups = Object.keys(KIND_TITLES)
    .map((kind) => ({ kind, links: e.links.filter((l) => l.kind === kind) }))
    .filter((g) => g.links.length);
  return (
    <article className="max-w-3xl mx-auto px-6 py-10 lg:py-16">
      <Link href="/companies" className="text-sm text-ink-3 hover:text-accent">
        ← All companies
      </Link>
      <h1 className="text-4xl mt-4 mb-1" style={serif}>
        {e.name}
      </h1>
      <p className="text-sm text-ink-3 mb-5">
        {[e.ticker, ...e.sectors.map((s) => s.name)].filter(Boolean).join(" · ")}
      </p>
      {e.summary && <p className="text-base text-ink-2 leading-relaxed mb-8">{e.summary}</p>}
      {groups.map((g) => (
        <section key={g.kind} className="mb-6">
          <h2 className="text-[11px] font-medium uppercase tracking-[0.14em] text-ink-3 mb-2">{KIND_TITLES[g.kind]}</h2>
          <ul className="divide-y divide-line border-y border-line">
            {g.links.map((l) => (
              <li key={l.href} className="py-2.5">
                <Link href={l.href} className="text-sm text-ink hover:text-accent">
                  {l.label} →
                </Link>
              </li>
            ))}
          </ul>
        </section>
      ))}
      <p className="text-xs text-ink-3 mt-10">
        One page for everything on this site about {e.name}. Profiles and analyses describe the business from public sources; none is
        a valuation or a recommendation.
      </p>
    </article>
  );
}
