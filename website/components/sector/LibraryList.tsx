import type { LibraryItem } from "@/lib/library";

const day = (iso: string | null) =>
  iso
    ? new Date(iso).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" })
    : "";

// Titles and links to what the research agents read. Links go to the publisher.
export default function LibraryList({ items }: { items: LibraryItem[] }) {
  return (
    <ul className="divide-y divide-line border-y border-line">
      {items.map((item) => (
        <li key={`${item.kind}-${item.url ?? item.title}`} className="py-3">
          <a
            href={item.url ?? undefined}
            target="_blank"
            rel="noopener noreferrer"
            className="text-sm text-ink hover:text-accent transition-colors"
          >
            {item.title}
          </a>
          <p className="text-xs text-ink-3 mt-0.5">
            {item.source}
            {item.published_at ? ` · ${day(item.published_at)}` : ""}
          </p>
        </li>
      ))}
    </ul>
  );
}
