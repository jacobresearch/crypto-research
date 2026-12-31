import { longDate, type Briefing } from "@/lib/briefings";

const serif = { fontFamily: "var(--font-dm-serif), Georgia, serif" };

export default function BriefingArticle({ briefing }: { briefing: Briefing }) {
  return (
    <article>
      <p className="text-xs font-medium text-accent uppercase tracking-wide mb-3">Daily Briefing</p>
      <h1 className="text-4xl mb-4" style={serif}>
        {longDate(briefing.slug)}
      </h1>
      {briefing.standfirst && (
        <p className="text-lg text-ink-2 leading-relaxed mb-4">{briefing.standfirst}</p>
      )}
      <p className="text-xs text-ink-4 mb-10">
        Drafted with AI from the linked sources and reviewed by Jacob Joseph before publication.
      </p>
      {/* Written by our own exporter from Markdown, with any raw HTML escaped. */}
      <div className="article-body" dangerouslySetInnerHTML={{ __html: briefing.html }} />
    </article>
  );
}
