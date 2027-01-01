import type { Metadata } from "next";
import Link from "next/link";
import Subscribe from "@/components/Subscribe";
import { briefings, longDate } from "@/lib/briefings";
import { categories } from "@/lib/categories";
import { fetchOverviewSignals, narratives } from "@/lib/overview";

export const revalidate = 3600;

export const metadata: Metadata = {
  title: "Market Intelligence — Jacob Joseph",
  description:
    "Live signals across AI, macro, crypto, stablecoins, tokenization, payments and robotics, the narratives they feed and the dashboards behind them.",
};

const serif = { fontFamily: "var(--font-dm-serif), Georgia, serif" };

export default async function MarketIntelligencePage() {
  const signals = await fetchOverviewSignals();
  const [briefing] = briefings();
  const live = categories.filter((c) => c.live);
  const coming = categories.filter((c) => !c.live);

  return (
    <section>
      <h1 className="text-4xl mb-2" style={serif}>
        Market Intelligence
      </h1>
      <p className="text-sm text-ink-3 mb-10 max-w-2xl">
        Live signals across sectors, the narratives they feed, and the dashboards behind them. Every figure links to
        its chart, with what it shows, why it matters and what to watch next.
      </p>

      {/* KEY SIGNALS */}
      {signals.length > 0 && (
        <>
          <h2 className="text-2xl mb-4" style={serif}>
            Key signals
          </h2>
          <div className="grid gap-3 grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 mb-12">
            {signals.map((s) => (
              <Link key={s.label} href={s.href} className="card card-hover group flex flex-col p-5">
                <p className="text-xs font-medium uppercase tracking-wide text-accent mb-3">{s.theme}</p>
                <p className="text-sm text-ink-2 mb-1">{s.label}</p>
                <p
                  className={`text-3xl tabular-nums mb-2 ${s.direction < 0 && s.value.startsWith("−") ? "text-neg" : ""}`}
                  style={serif}
                >
                  {s.value}
                </p>
                <p className="text-xs text-ink-3 leading-relaxed">{s.context}</p>
                <p className="text-xs text-ink-4 mt-auto pt-3 flex justify-between gap-2">
                  <span>{s.period}</span>
                  <span className="group-hover:text-accent transition-colors" aria-hidden="true">
                    Chart →
                  </span>
                </p>
              </Link>
            ))}
          </div>
        </>
      )}

      {/* NARRATIVES */}
      <h2 className="text-2xl mb-1" style={serif}>
        Narratives to monitor
      </h2>
      <p className="text-sm text-ink-3 mb-4">Themes that cut across sectors, and the charts that test them.</p>
      <div className="grid gap-4 lg:grid-cols-2 mb-12">
        {narratives.map((n) => (
          <article key={n.title} className="card p-6 flex flex-col">
            <h3 className="text-xl mb-2" style={serif}>
              {n.title}
            </h3>
            <p className="text-sm text-ink-2 leading-relaxed mb-3">{n.thesis}</p>
            <p className="text-sm text-ink-2 leading-relaxed mb-4">
              <span className="font-medium text-ink">Watch: </span>
              {n.watch}
            </p>
            <ul className="space-y-1.5 text-sm mb-5">
              {n.charts.map((c) => (
                <li key={c.href}>
                  <Link href={c.href} className="text-accent hover:underline underline-offset-4">
                    {c.title} →
                  </Link>
                </li>
              ))}
            </ul>
            <div className="flex flex-wrap gap-2 mt-auto">
              {n.dashboards.map((d) => (
                <Link
                  key={d.href}
                  href={d.href}
                  className="rounded-full border border-line px-3 py-1 text-xs text-ink-2 hover:text-ink hover:border-ink-4 transition-colors"
                >
                  {d.name}
                </Link>
              ))}
            </div>
          </article>
        ))}
      </div>

      {/* BRIEFING */}
      {briefing && (
        <Link href="/briefing" className="card card-hover group block p-6 mb-12">
          <p className="text-xs font-medium uppercase tracking-wide text-accent mb-2">
            Daily Briefing · {longDate(briefing.slug)}
          </p>
          <h2 className="text-xl mb-2 group-hover:text-accent transition-colors" style={serif}>
            {briefing.title}
          </h2>
          <p className="text-sm text-ink-2 leading-relaxed">{briefing.standfirst}</p>
        </Link>
      )}

      {/* DASHBOARDS */}
      <h2 className="text-2xl mb-4" style={serif}>
        Dashboards
      </h2>
      <div className="grid gap-4 sm:grid-cols-2 mb-6">
        {live.map((c) => (
          <Link key={c.slug} href={`/dashboards/${c.slug}`} className="card card-hover block p-5 h-full">
            <div className="flex items-baseline justify-between gap-4 mb-1">
              <h3 className="text-xl" style={serif}>
                {c.name}
              </h3>
              <span className="text-xs shrink-0 text-pos">{c.liveLabel ?? "Live data"}</span>
            </div>
            <p className="text-sm text-ink-2 leading-relaxed">{c.summary}</p>
          </Link>
        ))}
      </div>
      {coming.length > 0 && (
        <p className="text-sm text-ink-3 mb-12">
          In development:{" "}
          {coming.map((c, i) => (
            <span key={c.slug}>
              <Link href={`/dashboards/${c.slug}`} className="underline underline-offset-4 hover:text-ink">
                {c.name}
              </Link>
              {i < coming.length - 1 ? ", " : "."}
            </span>
          ))}
        </p>
      )}

      <Subscribe />
    </section>
  );
}
