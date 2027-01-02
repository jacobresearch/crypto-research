import { CHARTERS, CHARTER_LABEL, STATUS_LABEL, STATUS_ORDER, charterDate, chartersFor, latestEvent } from "@/lib/charters";

const serif = { fontFamily: "var(--font-dm-serif), Georgia, serif" };
const TONE: Record<string, string> = {
  approved: "text-emerald-700 dark:text-emerald-400",
  conditional: "text-ink",
  filed: "text-ink-2",
  denied: "text-red-700 dark:text-red-400",
  withdrawn: "text-ink-3",
};

// The Bank Charters tab under Stablecoins, Fintech and Payments.
export default function CharterTracker({ slug }: { slug: string }) {
  const rows = chartersFor(slug);
  const count = (s: string) => rows.filter((r) => r.status === s).length;
  return (
    <div>
      <h2 className="text-3xl sm:text-4xl mb-3" style={serif}>
        How crypto and fintech firms are becoming banks
      </h2>
      <p className="text-sm text-ink-2 leading-relaxed max-w-3xl mb-4">
        Since mid-2025, crypto and fintech firms have been applying to the Office of the Comptroller of the Currency (OCC) for
        their own US charters instead of relying on partner banks. A <strong>national trust bank</strong> can hold customer
        assets, manage stablecoin reserves and, under the GENIUS Act, issue stablecoins, but cannot take deposits or lend. A{" "}
        <strong>national bank</strong> can do both. Conditional approval is only halfway: the bank must meet the OCC&apos;s
        conditions and open within 18 months, or the approval lapses.
      </p>
      <p className="text-xs text-ink-3 mb-10">
        As of {charterDate(CHARTERS.as_of)}. Each date links to the OCC decision letter or, where the OCC has not posted one, the
        company&apos;s announcement. Sources:{" "}
        {CHARTERS.sources.map((s, i) => (
          <span key={s.url}>
            {i > 0 && ", "}
            <a href={s.url} target="_blank" rel="noopener noreferrer" className="underline">
              {s.name}
            </a>
          </span>
        ))}
        .
      </p>

      <div className="grid gap-px bg-line border border-line grid-cols-2 lg:grid-cols-4 mb-12">
        {STATUS_ORDER.filter((s) => count(s) > 0).map((s) => (
          <a key={s} href={`#${s}`} className="bg-bg p-5 hover:bg-surface">
            <p className="text-xs text-ink-3 mb-2">{STATUS_LABEL[s]}</p>
            <p className={`text-3xl mb-1 ${TONE[s]}`} style={serif}>
              {count(s)}
            </p>
          </a>
        ))}
      </div>

      {STATUS_ORDER.filter((s) => count(s) > 0).map((s) => (
        <section key={s} id={s} className="mb-12 scroll-mt-24">
          <h3 className="text-2xl mb-4" style={serif}>
            {STATUS_LABEL[s]}
          </h3>
          <div className="border-t border-line">
            {rows
              .filter((r) => r.status === s)
              .map((r) => {
                const last = latestEvent(r);
                return (
                  <details key={r.entity} className="border-b border-line py-3 group">
                    <summary className="cursor-pointer list-none flex flex-wrap items-baseline gap-x-4 gap-y-1">
                      <span className="text-ink font-medium min-w-[10rem]">{r.firm}</span>
                      <span className="text-xs text-ink-3 flex-1">{CHARTER_LABEL[r.charter]}</span>
                      <span className="text-xs text-ink-2">
                        {charterDate(last.date)} · {last.what.replace(/ \((CA|CD) \d+\)$/, "")}
                      </span>
                    </summary>
                    <div className="pt-3 pl-1 text-sm text-ink-2">
                      <p className="text-xs text-ink-3 mb-2">{r.entity}</p>
                      <ol className="space-y-1 mb-2">
                        {r.events.map((e) => (
                          <li key={e.date + e.what}>
                            <a href={e.url} target="_blank" rel="noopener noreferrer" className="underline">
                              {charterDate(e.date)}
                            </a>{" "}
                            {e.what}
                          </li>
                        ))}
                      </ol>
                      {r.note && <p className="text-xs">{r.note}</p>}
                    </div>
                  </details>
                );
              })}
          </div>
        </section>
      ))}

      <section className="mb-12">
        <h3 className="text-2xl mb-4" style={serif}>
          Existing banks moving to an OCC charter
        </h3>
        <ul className="border-t border-line">
          {CHARTERS.existing_banks.map((b) => (
            <li key={b.bank} className="border-b border-line py-3 text-sm flex flex-wrap gap-x-4">
              <span className="text-ink font-medium min-w-[10rem]">{b.bank}</span>
              <span className="text-ink-2 flex-1">{b.what}</span>
              <a href={b.url} target="_blank" rel="noopener noreferrer" className="text-xs underline text-ink-2">
                {charterDate(b.date)}
              </a>
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}
