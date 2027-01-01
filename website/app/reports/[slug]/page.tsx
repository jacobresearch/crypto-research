import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { metaDescription } from "@/lib/seo";
import {
  allReports,
  makeSlug,
  seriesMeta,
  protocolResearch,
  protocolAccent,
  keyFigure,
} from "../data";

const serif = { fontFamily: "var(--font-dm-serif), Georgia, serif" };

export function generateStaticParams() {
  return [
    ...allReports().map((r) => ({ slug: makeSlug(r.series, r.month, r.year) })),
    ...protocolResearch.map((r) => ({ slug: r.slug })),
  ];
}

export async function generateMetadata({
  params,
}: {
  params: Promise<{ slug: string }>;
}): Promise<Metadata> {
  const { slug } = await params;
  const monthly = allReports().find(
    (r) => makeSlug(r.series, r.month, r.year) === slug
  );
  if (monthly) {
    const { label } = seriesMeta[monthly.series];
    return {
      title: `${label} — ${monthly.month} ${monthly.year} — Jacob Joseph`,
      description: metaDescription(`${label}, ${monthly.month} ${monthly.year}: ${monthly.insight}`),
    };
  }
  const protocol = protocolResearch.find((r) => r.slug === slug);
  if (protocol) {
    return { title: `${protocol.title} — Jacob Joseph`, description: metaDescription(protocol.description[0]) };
  }
  return {};
}

export default async function ReportPage({
  params,
}: {
  params: Promise<{ slug: string }>;
}) {
  const { slug } = await params;

  // Protocol research
  const protocol = protocolResearch.find((r) => r.slug === slug);
  if (protocol) {
    return (
      <article className="max-w-3xl mx-auto px-6 py-20">
        <Link
          href="/reports"
          className="text-xs text-ink-3 hover:text-ink transition-colors mb-10 inline-block"
        >
          ← Reports
        </Link>

        <p className="text-xs font-medium uppercase tracking-wide mb-3" style={{ color: protocolAccent }}>
          Protocol Research
        </p>

        <h1 className="text-4xl mb-4" style={serif}>
          {protocol.title}
        </h1>

        <p className="text-xs text-ink-4 mb-8">{protocol.date}</p>

        {protocol.figure && (
          <div className="mb-12">
            <p className="text-6xl tabular-nums" style={{ ...serif, color: protocolAccent }}>
              {protocol.figure}
            </p>
            {protocol.figureLabel && (
              <p className="text-sm text-ink-3 mt-2">{protocol.figureLabel}</p>
            )}
          </div>
        )}

        <div className="space-y-4 text-ink-2 leading-relaxed max-w-xl mb-12">
          {protocol.description.map((para, i) => (
            <p key={i}>{para}</p>
          ))}
        </div>

        <hr className="border-line mb-10" />

        <a
          href={protocol.url}
          target="_blank"
          rel="noopener noreferrer"
          className="inline-flex items-center gap-2 text-sm font-medium text-ink border border-ink px-5 py-2.5 hover:bg-ink hover:text-bg transition-colors"
        >
          Read Report →
        </a>
      </article>
    );
  }

  // Monthly series report
  const report = allReports().find(
    (r) => makeSlug(r.series, r.month, r.year) === slug
  );
  if (!report) notFound();

  const { label, accent } = seriesMeta[report.series];
  const figure = keyFigure(report.insight);

  return (
    <article className="max-w-3xl mx-auto px-6 py-20">
      <Link
        href="/reports"
        className="text-xs text-ink-3 hover:text-ink transition-colors mb-10 inline-block"
      >
        ← Reports
      </Link>

      <p className="text-xs font-medium uppercase tracking-wide mb-3" style={{ color: accent }}>
        {label}
      </p>

      <h1 className="text-4xl mb-8" style={serif}>
        {report.month} {report.year}
      </h1>

      {figure && (
        <p className="text-6xl mb-6 tabular-nums" style={{ ...serif, color: accent }}>
          {figure}
        </p>
      )}

      <p className="text-ink-2 leading-relaxed text-base max-w-xl mb-12">
        {report.insight}
      </p>

      <hr className="border-line mb-10" />

      <a
        href={report.url}
        target="_blank"
        rel="noopener noreferrer"
        className="inline-flex items-center gap-2 text-sm font-medium text-ink border border-ink px-5 py-2.5 hover:bg-ink hover:text-bg transition-colors"
      >
        Read Report →
      </a>

      {report.kind !== "web" && (
        <p className="text-xs text-ink-4 mt-4">
          {report.kind === "pdf"
            ? "This edition is hosted as a PDF on the legacy CryptoCompare domain."
            : "This edition is hosted as an archived Medium post."}
        </p>
      )}
    </article>
  );
}
