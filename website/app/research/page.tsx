import type { Metadata } from "next";
import Link from "next/link";
import { articles } from "./data";

export const metadata: Metadata = {
  title: "Research — Jacob Joseph",
};

const serif = { fontFamily: "var(--font-dm-serif), Georgia, serif" };

// Archive dates are English "D Mon YYYY" or "Mon YYYY". Keep month-only precision on screen.
function archiveKey(date: string) {
  const [year, month, day] = date.split(" ").reverse();
  const index = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(" ").indexOf(month);
  return Number(year) * 10000 + index * 100 + Number(day ?? 0);
}

export default function ResearchPage() {
  const latestFirst = [...articles].sort((a, b) => archiveKey(b.date) - archiveKey(a.date));
  return (
    <section className="max-w-3xl mx-auto px-6 py-20">
      <h1 className="text-4xl mb-2" style={serif}>
        Research
      </h1>
      <p className="text-sm text-ink-3 mb-12">
        Personal analysis, thought pieces, and market commentary.
      </p>

      <div className="space-y-8">
        {latestFirst.map((a) => (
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
