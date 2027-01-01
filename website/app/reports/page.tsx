import type { Metadata } from "next";
import Link from "next/link";
import Reveal from "@/components/Reveal";
import {
  exchangeReview,
  stablecoinsReport,
  institutionalAdoption,
  protocolResearch,
  protocolAccent,
  seriesMeta,
  makeSlug,
  type Report,
  type SeriesKey,
} from "./data";

export const metadata: Metadata = {
  title: "Reports — Jacob Joseph",
  description:
    "Monthly reports on centralized exchanges, stablecoins and institutional adoption of digital assets, and in-depth protocol and market research.",
};

const serif = { fontFamily: "var(--font-dm-serif), Georgia, serif" };

const monthOrder = [
  "Jan", "Feb", "Mar", "Apr", "May", "Jun",
  "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
];

function groupByYear(reports: Report[]) {
  const years = Array.from(new Set(reports.map((r) => r.year))).sort(
    (a, b) => b - a
  );
  return years.map((year) => ({
    year,
    reports: reports
      .filter((r) => r.year === year)
      .sort((a, b) => monthOrder.indexOf(b.month) - monthOrder.indexOf(a.month)),
  }));
}

function ReportSeries({
  seriesKey,
  reports,
}: {
  seriesKey: SeriesKey;
  reports: Report[];
}) {
  const { label, description, accent, note } = seriesMeta[seriesKey];
  const groups = groupByYear(reports);

  return (
    <section className="mb-20">
      <h2 className="text-2xl mb-1 flex items-center gap-3" style={serif}>
        <span className="inline-block w-2.5 h-2.5 rounded-full" style={{ background: accent }} />
        {label}
      </h2>
      <p className="text-sm text-ink-3 mb-1">{description}</p>
      {note && <p className="text-xs text-ink-4 mb-8">{note}</p>}
      {!note && <div className="mb-8" />}

      <div className="space-y-10">
        {groups.map(({ year, reports }) => (
          <Reveal key={year} className="flex gap-6 sm:gap-8">
            <div className="w-12 shrink-0 pt-0.5">
              <span className="text-xs font-medium" style={{ color: accent }}>{year}</span>
            </div>
            <div className="flex-1 space-y-5 border-l pl-6" style={{ borderColor: `color-mix(in srgb, ${accent} 35%, transparent)` }}>
              {reports.map((r) => (
                <div key={`${r.month}-${r.year}`}>
                  <Link
                    href={`/reports/${makeSlug(seriesKey, r.month, r.year)}`}
                    className="text-sm font-medium text-ink hover:text-accent transition-colors"
                  >
                    {r.month} {r.year}
                    {r.kind !== "web" && (
                      <span className="ml-2 text-[10px] uppercase tracking-wide text-ink-4 font-normal align-middle">
                        {r.kind === "pdf" ? "PDF" : "archived"}
                      </span>
                    )}
                  </Link>
                  <p className="text-sm text-ink-2 leading-relaxed mt-0.5">
                    {r.insight}
                  </p>
                </div>
              ))}
            </div>
          </Reveal>
        ))}
      </div>
    </section>
  );
}

export default function ReportsPage() {
  return (
    <section className="max-w-3xl mx-auto px-6 py-20">
      <h1 className="text-4xl mb-2" style={serif}>
        Reports
      </h1>
      <p className="text-sm text-ink-3 mb-16">
        Institutional research and monthly market reports authored at CCData / CoinDesk Data since February 2022.
      </p>

      {/* PROTOCOL RESEARCH */}
      <section className="mb-20">
        <h2 className="text-2xl mb-1 flex items-center gap-3" style={serif}>
          <span className="inline-block w-2.5 h-2.5 rounded-full" style={{ background: protocolAccent }} />
          Protocol Research
        </h2>
        <p className="text-sm text-ink-3 mb-8">
          Commissioned institutional research on blockchain protocols and infrastructure.
        </p>
        <div className="grid gap-4 sm:grid-cols-2">
          {/* reversed first so same-month entries show newest-added first */}
          {[...protocolResearch]
            .reverse()
            .sort((a, b) => {
              const parse = (d: string) => new Date(`1 ${d}`).getTime();
              return parse(b.date) - parse(a.date);
            })
            .map((r, i) => (
            <Reveal key={r.slug} delay={(i % 2) * 80}>
              <Link
                href={`/reports/${r.slug}`}
                className="card card-hover group block h-full p-5 border-t-[3px]"
                style={{ borderTopColor: protocolAccent }}
              >
                <span className="text-xs text-ink-4">{r.date}</span>
                <h3 className="text-sm font-medium group-hover:text-accent transition-colors mt-1 mb-2">
                  {r.title}
                </h3>
                <p className="text-sm text-ink-2 leading-relaxed">
                  {r.description[0].slice(0, 120)}…
                </p>
              </Link>
            </Reveal>
          ))}
        </div>
      </section>

      <hr className="border-line mb-20" />

      <ReportSeries seriesKey="exchange-review" reports={exchangeReview} />

      <hr className="border-line mb-20" />

      <ReportSeries seriesKey="stablecoins-report" reports={stablecoinsReport} />

      <hr className="border-line mb-20" />

      <ReportSeries seriesKey="institutional-adoption" reports={institutionalAdoption} />
    </section>
  );
}
