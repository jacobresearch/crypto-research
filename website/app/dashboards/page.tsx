import type { Metadata } from "next";
import Link from "next/link";
import { categories } from "@/lib/categories";

export const metadata: Metadata = {
  title: "Market Intelligence — Jacob Joseph",
  description:
    "Tracking the narratives and data behind macro, AI, robotics, crypto, stablecoins, tokenization, fintech, quantum computing, cybersecurity, the space economy, biotech and energy.",
};

const serif = { fontFamily: "var(--font-dm-serif), Georgia, serif" };

export default function MarketIntelligencePage() {
  return (
    <section>
      <h1 className="text-4xl mb-2" style={serif}>
        Market Intelligence
      </h1>
      <p className="text-sm text-ink-3 mb-10">
        Tracking the narratives shaping markets, and the data behind them.
      </p>

      <div className="grid gap-4 sm:grid-cols-2">
        {categories.map((c) => (
          <Link key={c.slug} href={`/dashboards/${c.slug}`} className="card card-hover block p-6 h-full">
            <div className="flex items-baseline justify-between gap-4 mb-2">
              <h2 className="text-2xl" style={serif}>
                {c.name}
              </h2>
              <span className={`text-xs shrink-0 ${c.live ? "text-pos" : "text-ink-3"}`}>
                {c.live ? (c.liveLabel ?? "Live data") : "In development"}
              </span>
            </div>
            <p className="text-sm text-ink-2 leading-relaxed">{c.summary}</p>
          </Link>
        ))}
      </div>
    </section>
  );
}
