import type { Metadata } from "next";
import Link from "next/link";
import { PROFILES } from "@/lib/profiles";
import { categories } from "@/lib/categories";
import Directory, { type Row } from "@/components/companies/Directory";
import { directory } from "@/lib/companies/directory";

export const metadata: Metadata = {
  title: "Companies — Jacob Joseph",
  description: "Every company Jacob Joseph covers, searchable by name, ticker and industry: business analyses, sector profiles and investor-deck figures.",
};

const serif = { fontFamily: "var(--font-dm-serif), Georgia, serif" };

export default function CompaniesPage() {
  const all = directory();
  const rows: Row[] = all.map((e) => ({
    slug: e.slug, name: e.name, ticker: e.ticker, sectors: e.sectors.map((s) => s.name), sectorSlugs: e.sectors.map((s) => s.slug),
    hasAnalysis: e.links.some((l) => l.kind === "analysis"), hasDeck: e.links.some((l) => l.kind === "deck"),
  }));
  return (
    <div className="max-w-4xl mx-auto px-6 py-10 lg:py-16">
      <h1 className="text-4xl mb-2" style={serif}>
        Companies
      </h1>
      <p className="text-sm text-ink-3 mb-8 max-w-2xl">
        Every company covered on this site, searchable by name, ticker and industry. Each has one page bringing together its business
        analysis, sector profiles and investor-deck figures.
      </p>
      <div className="mb-12">
        <Directory rows={rows} sectors={categories.map((c) => ({ slug: c.slug, name: c.name }))} />
      </div>
      <h2 className="text-2xl mb-2" style={serif}>
        Investor-deck profiles
      </h2>
      <p className="text-sm text-ink-3 mb-5 max-w-2xl">
        Segment revenue, margins, free cash flow and guidance, read from each company&apos;s quarterly investor presentations, with
        every figure checked against the page it came from.
      </p>
      <div className="grid gap-4 sm:grid-cols-2 mb-12">
        {PROFILES.map((p) => (
          <Link key={p.ticker} href={`/companies/${p.ticker.toLowerCase()}`} className="card card-hover block p-6">
            <h2 className="text-2xl mb-1" style={serif}>
              {p.name} <span className="text-base text-ink-3">{p.ticker}</span>
            </h2>
            <p className="text-sm text-ink-3">{p.sectors.map((s) => s.name).join(" · ")}</p>
          </Link>
        ))}
      </div>
      <h2 className="text-2xl mb-3" style={serif}>
        Directories by sector
      </h2>
      <p className="text-sm text-ink-2 flex flex-wrap gap-x-4 gap-y-2">
        {categories.map((c) => (
          <Link key={c.slug} href={`/dashboards/${c.slug}/companies`} className="text-accent hover:underline underline-offset-4">
            {c.name}
          </Link>
        ))}
      </p>
    </div>
  );
}
