import type { Metadata } from "next";
import Link from "next/link";
import Subscribe from "@/components/Subscribe";
import BriefingArticle from "@/components/BriefingArticle";
import { briefings, longDate } from "@/lib/briefings";

export const metadata: Metadata = {
  title: "Daily Briefing — Jacob Joseph",
  description: "What matters today across AI, crypto, fintech, payments and macro, with sources.",
};

const serif = { fontFamily: "var(--font-dm-serif), Georgia, serif" };

export default function BriefingPage() {
  const [latest, ...earlier] = briefings();
  return (
    <section className="max-w-3xl mx-auto px-6 py-20">
      {latest ? (
        <BriefingArticle briefing={latest} />
      ) : (
        <>
          <h1 className="text-4xl mb-2" style={serif}>
            Daily Briefing
          </h1>
          <p className="text-sm text-ink-3">The first briefing will appear here soon.</p>
        </>
      )}
      <Subscribe className="mt-12" />
      {earlier.length > 0 && (
        <div className="mt-16 pt-10 border-t border-line">
          <h2 className="text-2xl mb-6" style={serif}>
            Earlier briefings
          </h2>
          <div className="space-y-6">
            {earlier.map((b) => (
              <Link key={b.slug} href={`/briefing/${b.slug}`} className="group block">
                <h3 className="text-base font-medium group-hover:text-accent transition-colors mb-1">
                  {longDate(b.slug)}
                </h3>
                <p className="text-sm text-ink-3 leading-relaxed">{b.standfirst}</p>
              </Link>
            ))}
          </div>
        </div>
      )}
    </section>
  );
}
