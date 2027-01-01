import type { Metadata } from "next";
import Link from "next/link";
import { PROFILES } from "@/lib/profiles";
import { categories } from "@/lib/categories";

export const metadata: Metadata = {
  title: "Company profiles — Jacob Joseph",
  description: "Segment revenue, margins, free cash flow and guidance, from companies' own quarterly investor presentations.",
};

const serif = { fontFamily: "var(--font-dm-serif), Georgia, serif" };

export default function CompaniesPage() {
  return (
    <div className="max-w-4xl mx-auto px-6 py-10 lg:py-16">
      <h1 className="text-4xl mb-2" style={serif}>
        Company profiles
      </h1>
      <p className="text-sm text-ink-3 mb-10 max-w-2xl">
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
