import Link from "next/link";
import Directory from "@/components/tokenized/Directory";
import { TOKENIZED_EQUITIES_HREF as BASE } from "@/lib/sectors/views";
import { AS_OF, GROUPS, LAYERS, MARKET, MODELS, RULES, companies, monthLabel } from "@/lib/tokenizedEquities";

const serif = { fontFamily: "var(--font-dm-serif), Georgia, serif" };
const h2 = "text-2xl sm:text-3xl mb-2";

// The Tokenized Equities tab under Tokenization.
export default function TokenizedEquitiesHub() {
  const latest = companies
    .flatMap((c) => c.updates.map((u) => ({ ...u, company: c })))
    .sort((a, b) => b.date.localeCompare(a.date));
  return (
    <div>
      <h2 className="text-3xl sm:text-4xl mb-3" style={serif}>
        Tokenized Equities
      </h2>
      <p className="text-sm text-ink-2 leading-relaxed max-w-3xl mb-10">
        Fifty companies building tokenized stocks, from crypto exchanges to the NYSE, DTCC and DeFi lenders. For each: where it
        sits in the value chain, what its token actually gives the holder, licences, deals, adoption figures and a SWOT. Every
        figure links to the company or publication that reported it. Figures are as reported and are not comparable across
        companies unless the page says so.
      </p>

      <div className="grid gap-px bg-line border border-line grid-cols-2 lg:grid-cols-4 mb-14">
        {MARKET.map((m) => (
          <a key={m.label} href={m.url} target="_blank" rel="noopener noreferrer" className="bg-bg p-5 hover:bg-surface">
            <p className="text-xs text-ink-3 mb-2">{m.label}</p>
            <p className="text-3xl text-ink mb-1" style={serif}>
              {m.value}
            </p>
            <p className="text-xs text-ink-3">
              {m.note} · {m.publisher}
            </p>
          </a>
        ))}
      </div>

      <h2 className={h2} style={serif}>
        What the holder actually owns
      </h2>
      <p className="text-sm text-ink-2 max-w-3xl mb-5">
        &ldquo;Tokenized stock&rdquo; covers very different claims. Based on the SEC staff&rsquo;s January 2026 distinction between
        tokens issued by or for the company and tokens issued by third parties.
      </p>
      <div className="border border-line divide-y divide-line mb-14">
        {MODELS.map((m) => {
          const n = companies.filter((c) => c.models.includes(m.name));
          return (
            <div key={m.name} className="grid sm:grid-cols-[14rem_1fr] gap-2 p-4">
              <p className="text-sm font-medium text-ink">{m.name}</p>
              <div>
                <p className="text-sm text-ink-2 mb-1">{m.owns}</p>
                <p className="text-xs text-ink-3">
                  {n.map((c, i) => (
                    <span key={c.slug}>
                      {i > 0 && ", "}
                      <Link href={`${BASE}/${c.slug}`} className="hover:text-accent">
                        {c.name}
                      </Link>
                    </span>
                  ))}
                </p>
              </div>
            </div>
          );
        })}
      </div>

      <h2 className={h2} style={serif}>
        The value chain
      </h2>
      <p className="text-sm text-ink-2 max-w-3xl mb-5">
        From the company whose shares are tokenized to the investor who uses the token. Most companies sit in more than one layer.
      </p>
      <div className="grid gap-px bg-line border border-line sm:grid-cols-2 lg:grid-cols-4 mb-14">
        {LAYERS.map((l, i) => (
          <div key={l.name} className="bg-bg p-5">
            <p className="text-xs text-ink-4 mb-1">{i + 1}</p>
            <p className="text-sm font-medium text-ink mb-1">{l.name}</p>
            <p className="text-xs text-ink-3 mb-3">{l.what}</p>
            <div className="flex flex-wrap gap-1.5">
              {companies
                .filter((c) => c.layers.includes(l.name))
                .map((c) => (
                  <Link
                    key={c.slug}
                    href={`${BASE}/${c.slug}`}
                    className="rounded-full border border-line px-2 py-0.5 text-[11px] text-ink-2 hover:border-accent hover:text-accent"
                  >
                    {c.name.split(" / ")[0]}
                  </Link>
                ))}
            </div>
          </div>
        ))}
      </div>

      <div className="grid gap-10 lg:grid-cols-2 mb-14">
        <div>
          <h2 className={h2} style={serif}>
            Latest
          </h2>
          <ul className="divide-y divide-line border-y border-line">
            {latest.map((u) => (
              <li key={u.url + u.text} className="py-3">
                <p className="text-xs text-ink-3 mb-1">
                  {monthLabel(u.date)} ·{" "}
                  <Link href={`${BASE}/${u.company.slug}`} className="hover:text-accent">
                    {u.company.name}
                  </Link>
                </p>
                <a href={u.url} target="_blank" rel="noopener noreferrer" className="text-sm text-ink-2 hover:text-ink">
                  {u.text} <span className="text-ink-4">({u.publisher})</span>
                </a>
              </li>
            ))}
          </ul>
        </div>
        <div>
          <h2 className={h2} style={serif}>
            Rules that changed
          </h2>
          <ul className="divide-y divide-line border-y border-line">
            {RULES.map((r) => (
              <li key={r.url} className="py-3">
                <p className="text-xs text-ink-3 mb-1">{monthLabel(r.date)}</p>
                <a href={r.url} target="_blank" rel="noopener noreferrer" className="text-sm text-ink-2 hover:text-ink">
                  {r.text} <span className="text-ink-4">({r.publisher})</span>
                </a>
              </li>
            ))}
          </ul>
        </div>
      </div>

      <h2 className={h2} style={serif}>
        All 50 companies
      </h2>
      <Directory
        companies={companies}
        groups={GROUPS}
        layers={LAYERS.map((l) => l.name)}
        models={MODELS.map((m) => m.name)}
      />
      <p className="text-xs text-ink-4 mt-10">
        Updated {monthLabel(AS_OF)}. Company figures are company-reported unless another source is named. Nothing here is
        investment advice.
      </p>
    </div>
  );
}
