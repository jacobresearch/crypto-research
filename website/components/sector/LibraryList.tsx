import type { LibraryItem } from "@/lib/library";

const day = (iso: string | null) =>
  iso
    ? new Date(iso).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" })
    : "";

/** What the link to the original says, by kind and where it goes. */
function sourceLabel(item: LibraryItem): string {
  let host = "";
  try {
    host = item.url ? new URL(item.url).hostname.replace(/^www\./, "") : "";
  } catch {
    // Not a full address: fall back to naming the source.
  }
  if (item.kind === "podcast_episode") {
    if (host.includes("spotify")) return "Listen on Spotify";
    if (host.includes("apple")) return "Listen on Apple Podcasts";
    if (host.includes("youtube")) return "Watch on YouTube";
    return `Listen at ${item.source}`;
  }
  if (item.kind === "report") return `Read the report at ${item.source}`;
  if (item.kind === "newsletter_post") return `Read the post at ${item.source}`;
  return `Read at ${item.source}`;
}

const meta = (item: LibraryItem) => (
  <p className="text-xs text-ink-3 mt-0.5">
    {item.source}
    {item.published_at ? ` · ${day(item.published_at)}` : ""}
  </p>
);

// What the research agents read. An item with summary points opens to show
// them, with the link to the original underneath; one without links straight out.
export default function LibraryList({ items }: { items: LibraryItem[] }) {
  return (
    <ul className="divide-y divide-line border-y border-line">
      {items.map((item) => {
        const key = `${item.kind}-${item.url ?? item.title}`;
        if (!item.points?.length) {
          return (
            <li key={key} className="py-3">
              <a href={item.url ?? undefined} target="_blank" rel="noopener noreferrer" className="text-sm text-ink hover:text-accent transition-colors">
                {item.title}
              </a>
              {meta(item)}
            </li>
          );
        }
        return (
          <li key={key} className="py-3">
            <details className="group">
              <summary className="cursor-pointer list-none [&::-webkit-details-marker]:hidden">
                <span className="flex items-start justify-between gap-3">
                  <span className="text-sm text-ink group-hover:text-accent transition-colors">{item.title}</span>
                  <span className="shrink-0 text-xs text-ink-3 mt-0.5 group-open:hidden">Summary +</span>
                  <span className="shrink-0 text-xs text-ink-3 mt-0.5 hidden group-open:inline">Close −</span>
                </span>
                {meta(item)}
              </summary>
              <div className="mt-3 rounded-md bg-surface-2/60 px-4 py-3">
                <ul className="list-disc pl-5 space-y-1.5 text-sm text-ink-2 leading-relaxed">
                  {item.points.map((point) => (
                    <li key={point}>{point}</li>
                  ))}
                </ul>
                <p className="text-xs text-ink-4 mt-3">Summarised by Jacob Joseph&apos;s research agents from the original.</p>
                {item.url && (
                  <a
                    href={item.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-block mt-2 text-sm text-accent hover:underline underline-offset-4"
                  >
                    {sourceLabel(item)} →
                  </a>
                )}
              </div>
            </details>
          </li>
        );
      })}
    </ul>
  );
}
