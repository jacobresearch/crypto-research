import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { categories } from "@/lib/categories";
import { allReports, makeSlug, protocolResearch, seriesMeta, type SeriesKey } from "../../reports/data";

const serif = { fontFamily: "var(--font-dm-serif), Georgia, serif" };

// Categories that already have a dashboard use their own folder instead.
export const dynamicParams = false;

export function generateStaticParams() {
  return categories.filter((c) => !c.live).map((c) => ({ category: c.slug }));
}

type Params = { params: Promise<{ category: string }> };

export async function generateMetadata({ params }: Params): Promise<Metadata> {
  const { category: slug } = await params;
  const category = categories.find((c) => c.slug === slug);
  return category
    ? { title: `${category.name} — Market Intelligence — Jacob Joseph`, description: category.summary }
    : {};
}

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

function latestInSeries(series: SeriesKey) {
  const [latest] = allReports()
    .filter((r) => r.series === series)
    .sort((a, b) => b.year - a.year || MONTHS.indexOf(b.month) - MONTHS.indexOf(a.month));
  return {
    href: `/reports/${makeSlug(series, latest.month, latest.year)}`,
    title: seriesMeta[series].label,
    date: `${latest.month} ${latest.year}`,
  };
}

function relatedReports(slug: string) {
  if (slug === "crypto") {
    return (["exchange-review", "stablecoins-report", "institutional-adoption"] as const).map(latestInSeries);
  }
  if (slug === "tokenization") {
    return [latestInSeries("stablecoins-report")];
  }
  if (slug === "fintech") {
    return protocolResearch
      .filter((r) => r.slug === "race-for-the-financial-super-app")
      .map((r) => ({ href: `/reports/${r.slug}`, title: r.title, date: r.date }));
  }
  return [];
}

export default async function CategoryPage({ params }: Params) {
  const { category: slug } = await params;
  const category = categories.find((c) => c.slug === slug);
  if (!category) notFound();
  const related = relatedReports(slug);

  return (
    <section>
      <h1 className="text-4xl mb-2" style={serif}>
        {category.name}
      </h1>
      <p className="text-sm text-ink-3 mb-10">{category.summary}</p>

      <div className="border border-dashed border-line px-8 py-12 text-center">
        <p className="text-sm text-ink-3">The {category.name} dashboard is in development.</p>
      </div>

      {related.length > 0 && (
        <div className="mt-12">
          <h2 className="text-2xl mb-4" style={serif}>
            Latest research
          </h2>
          {related.map((r) => (
            <article key={r.href} className="border-t border-line py-4">
              <p className="text-sm text-ink-3">{r.date}</p>
              <Link href={r.href} className="hover:text-accent underline underline-offset-4">
                {r.title}
              </Link>
            </article>
          ))}
        </div>
      )}
    </section>
  );
}
