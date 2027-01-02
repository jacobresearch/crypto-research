import Link from "next/link";
import CardActions from "@/components/CardActions";
import { LANDSCAPE_AS_OF, type Landscape as LandscapeData } from "@/lib/landscapes";
import { profileHref } from "@/lib/profiles";
import { tokenizedProfileHref } from "@/lib/tokenizedEquities";
import { sectorProfileHref } from "@/lib/sectorProfiles";
import { chartId } from "@/lib/share";

const serif = { fontFamily: "var(--font-dm-serif), Georgia, serif" };

// The industry map: who is building the sector, in groups. Names only, no logos. A company
// with a profile on the site links to it.
export default function Landscape({ data, sectorName, slug }: { data: LandscapeData; sectorName: string; slug?: string }) {
  const title = `${sectorName} Industry Landscape`;
  const id = chartId(title);
  const table = data.groups.flatMap((g) => g.companies.map((c) => ({ group: g.name, company: c.name, ticker: c.ticker ?? "" })));
  return (
    <article id={id} className="card chart-card p-5 sm:p-8 scroll-mt-32">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-[11px] font-medium uppercase tracking-[0.14em] text-ink-3 mb-2">
            {LANDSCAPE_AS_OF}
          </p>
          <h2 className="text-2xl sm:text-3xl leading-tight mb-6" style={serif}>
            {title}
          </h2>
        </div>
        <CardActions id={id} title={title} table={table} />
      </div>
      <div className="columns-1 md:columns-2 xl:columns-3 gap-4">
        {data.groups.map((g) => (
          <section key={g.name} className="mb-4 break-inside-avoid rounded-xl border border-accent/40 px-4 py-4">
            <h3 className="text-sm font-semibold text-accent text-center mb-3">{g.name}</h3>
            <ul className="flex flex-wrap justify-center gap-x-4 gap-y-2">
              {g.companies.map((c) => {
                const href = (slug ? sectorProfileHref(slug, c.name) : undefined) ?? (slug === "tokenization" ? tokenizedProfileHref(c.name) : undefined) ?? profileHref(c.name, c.ticker);
                return (
                  <li key={c.name} className="text-[13px] leading-snug text-ink">
                    {href ? (
                      <Link href={href} className="underline decoration-line underline-offset-4 hover:text-accent">
                        {c.name}
                      </Link>
                    ) : (
                      c.name
                    )}
                    {c.ticker && <span className="ml-1 text-[10px] text-ink-4 tabular-nums">{c.ticker}</span>}
                  </li>
                );
              })}
            </ul>
          </section>
        ))}
      </div>
      <p className="text-xs text-ink-3 mt-2">
        A selection, not every company. Some fit more than one group. Underlined names have a profile on this site; tickers are
        shown for listed companies. Names in brackets show an owner or former name.
      </p>
      <p className="export-only text-xs text-ink-3 mt-2">jacobjoseph.net · Jacob Joseph, Market Intelligence</p>
    </article>
  );
}
