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
        <p className="text-lg text-ink-2 leading-relaxed mb-10">{briefing.standfirst}</p>
      )}
      {briefing.audio && (
        <div className="mb-10 rounded-xl border border-line bg-surface p-4">
          <p className="text-sm font-medium mb-2">
            Listen to this briefing <span className="text-ink-3 font-normal">· about {briefing.audio.minutes} min</span>
          </p>
          <audio controls preload="none" src={briefing.audio.src} className="w-full">
            <a href={briefing.audio.src}>Download the audio</a>
          </audio>
          <p className="text-xs text-ink-3 mt-2">Read by an AI voice. Sources and links are in the text below.</p>
        </div>
      )}
      {/* Written by our own exporter from Markdown, with any raw HTML escaped. */}
      <div className="article-body" dangerouslySetInnerHTML={{ __html: briefing.html }} />
    </article>
  );
}
