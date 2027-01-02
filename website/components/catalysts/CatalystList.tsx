import type { Catalyst } from "@/lib/catalysts";
import { KIND_LABELS } from "@/lib/catalysts";
import { categories } from "@/lib/categories";

const sectorName = (slug: string) => categories.find((c) => c.slug === slug)?.name ?? slug;

function monthOf(iso: string) {
  return new Date(`${iso}T00:00:00Z`).toLocaleDateString("en-GB", { month: "long", year: "numeric", timeZone: "UTC" });
}

// Confirmed dates grouped by month: day, what happens, who announced it (linked), and the sectors it touches.
export default function CatalystList({ events, showSectors = true }: { events: Catalyst[]; showSectors?: boolean }) {
  const months: [string, Catalyst[]][] = [];
  for (const e of events) {
    const m = monthOf(e.date);
    if (!months.length || months[months.length - 1][0] !== m) months.push([m, []]);
    months[months.length - 1][1].push(e);
  }
  return (
    <div className="space-y-10">
      {months.map(([month, items]) => (
        <section key={month}>
          <h2 className="text-xs font-medium uppercase tracking-[0.14em] text-ink-3 mb-3">{month}</h2>
          <ul className="divide-y divide-line border-y border-line">
            {items.map((e) => {
              const d = new Date(`${e.date}T00:00:00Z`);
              return (
                <li key={`${e.date}-${e.title}`} className="flex gap-4 py-3">
                  <div className="w-12 shrink-0 text-center">
                    <div className="text-xl leading-none text-ink tabular-nums">{d.getUTCDate()}</div>
                    <div className="text-[11px] uppercase tracking-wide text-ink-3 mt-1">
                      {d.toLocaleDateString("en-GB", { weekday: "short", timeZone: "UTC" })}
                    </div>
                  </div>
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-baseline gap-x-2 gap-y-1">
                      <a href={e.url} target="_blank" rel="noopener noreferrer" className="text-sm font-medium text-ink hover:text-accent">
                        {e.title}
                      </a>
                      {e.time && <span className="text-xs text-ink-3 tabular-nums">{e.time}</span>}
                    </div>
                    {e.note && <p className="text-xs text-ink-3 mt-0.5">{e.note}</p>}
                    <div className="flex flex-wrap items-center gap-1.5 mt-1.5">
                      <span className="rounded-full border border-line px-2 py-0.5 text-[11px] text-ink-2">{KIND_LABELS[e.kind] ?? e.kind}</span>
                      {showSectors &&
                        e.sectors.filter((s) => sectorName(s) !== KIND_LABELS[e.kind]).map((s) => (
                          <a key={s} href={`/dashboards/${s}`} className="rounded-full bg-surface-2 px-2 py-0.5 text-[11px] text-ink-2 hover:text-ink">
                            {sectorName(s)}
                          </a>
                        ))}
                      <span className="text-[11px] text-ink-4">Source: {e.source}</span>
                    </div>
                  </div>
                </li>
              );
            })}
          </ul>
        </section>
      ))}
    </div>
  );
}
