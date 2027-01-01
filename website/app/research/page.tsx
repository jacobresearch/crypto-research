import type { Metadata } from "next";
import Link from "next/link";
import { allArticles } from "@/lib/published";

export const metadata: Metadata = {
  title: "Research — Jacob Joseph",
  description: "Original research, newsletters and market commentary by Jacob Joseph, newest first.",
};

const serif = { fontFamily: "var(--font-dm-serif), Georgia, serif" };

export default function ResearchPage() {
  return (
    <section className="max-w-3xl mx-auto px-6 py-20">
      <h1 className="text-4xl mb-2" style={serif}>
        Research
      </h1>
      <p className="text-sm text-ink-3 mb-12">
        Original research, newsletters and market commentary.
      </p>

      <div className="space-y-8">
        {allArticles().map((a) => (
          <Link
            key={a.slug}
            href={`/research/${a.slug}`}
            className="group block"
          >
            <div className="flex items-start justify-between gap-4">
              <div>
                <h2
                  className="text-base font-medium group-hover:text-accent transition-colors mb-1"
                >
                  {a.title}
                </h2>
                <p className="text-sm text-ink-3 leading-relaxed">
                  {a.description ?? `Thought piece on ${a.topics}.`}
                </p>
              </div>
              <span className="text-xs text-ink-4 whitespace-nowrap pt-0.5">
                {a.date}
              </span>
            </div>
          </Link>
        ))}
      </div>
    </section>
  );
}
