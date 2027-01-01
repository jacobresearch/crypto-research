import RankedBarsCard from "@/components/RankedBarsCard";
import StackedBarsCard from "@/components/StackedBarsCard";
import { BACKING, DEALS, type Backing } from "@/lib/credit/deals";
import { dealYields, FORMULAS, maturityWall, totals, yieldByBacking } from "@/lib/credit/derived";
import { chartNotes } from "@/lib/notes";

// AI infrastructure credit: the bonds that pay for data centres, from the issuers' SEC filings.

const serif = { fontFamily: "var(--font-dm-serif), Georgia, serif" };
const SOURCE = { label: "Issuers' SEC filings (8-K, 10-Q, 10-K), listed in the table below", href: "#bond-tracker" };
const bn = (m: number) => `$${(m / 1000).toFixed(1)}B`;
const pct = (v: number, d = 1) => `${v.toFixed(d)}%`;
const date = (iso: string) =>
  new Date(`${iso}T00:00:00Z`).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" });
const ORDER: Backing[] = ["hyperscaler", "ai-tenant", "undisclosed", "corporate"];

function Legend({ only }: { only?: Backing[] }) {
  return (
    <ul className="flex flex-wrap gap-x-4 gap-y-1 mt-3 text-xs text-ink-2">
      {ORDER.filter((b) => !only || only.includes(b)).map((b) => (
        <li key={b} className="flex items-center gap-1.5">
          <span className="w-3 h-[3px] rounded-full" style={{ backgroundColor: BACKING[b].color }} />
          {BACKING[b].label}
        </li>
      ))}
    </ul>
  );
}

function Stat({ value, label }: { value: string; label: string }) {
  return (
    <div className="card p-4">
      <p className="text-2xl tabular-nums" style={serif}>
        {value}
      </p>
      <p className="text-xs text-ink-3 mt-1 leading-snug">{label}</p>
    </div>
  );
}

function YieldByBond() {
  const ys = dealYields();
  const rows = ys.map((y) => ({
    name: `${y.deal.sponsor} ${y.deal.coupon}% ${y.deal.maturity.slice(0, 4)}`,
    value: y.yield,
    label: pct(y.yield, 2),
    color: BACKING[y.deal.backing].color,
    details: [
      ["Issuer", y.deal.issuer],
      ["Tenant", y.deal.tenant],
      ["Coupon", pct(y.deal.coupon, 3)],
      ["Price", `${y.price} (${y.basis})`],
      ["Matures", date(y.deal.maturity)],
    ] as [string, string][],
  }));
  const top = ys[0];
  const low = ys[ys.length - 1];
  return (
    <RankedBarsCard
      title="What it cost to borrow against a data centre"
      what={
        <>
          Yield at issue for each bond whose issue price is public, highest first. {top.deal.sponsor}&rsquo;s{" "}
          {top.deal.coupon}% {top.deal.maturity.slice(0, 4)} notes were priced to yield {pct(top.yield, 2)};{" "}
          {low.deal.sponsor}&rsquo;s {low.deal.coupon}% {low.deal.maturity.slice(0, 4)} notes {pct(low.yield, 2)}.
        </>
      }
      unitLabel="Yield at issue, % a year, coloured by who pays the rent"
      rows={rows}
      legend={<Legend />}
      notes={chartNotes(
        [
          "Bonds of similar length, secured the same way, priced several points apart. The tenant is the most visible difference, but not the only one.",
          "Several bonds sold below par, so investors earn more than the coupon: the discount is part of the price of the risk.",
        ],
        ["Watch the next issues from the same landlords: a new tenant or a hyperscaler backstop is the quickest way to borrow for less."],
        [FORMULAS.yieldAtIssue, FORMULAS.discount, "CoreWeave's 9.75% 2031 yield uses the price of its additional notes; its other issue prices are not in the filings."],
      )}
      source={SOURCE}
    />
  );
}

function YieldByTenant() {
  const groups = yieldByBacking().sort((a, b) => ORDER.indexOf(a.backing) - ORDER.indexOf(b.backing));
  const h = groups.find((g) => g.backing === "hyperscaler");
  const a = groups.find((g) => g.backing === "ai-tenant");
  return (
    <RankedBarsCard
      title="Who pays the rent sets the price"
      what={
        h && a ? (
          <>
            Weighted by size, bonds backed by a hyperscaler tenant or backstop were priced to yield {pct(h.yield)}; bonds
            leased to an AI lab or neocloud with no such backstop, {pct(a.yield)}. A small sample, and tenant is not the only
            difference between them.
          </>
        ) : (
          "Average yield at issue by who pays the rent."
        )
      }
      unitLabel="Average yield at issue, % a year, weighted by principal"
      rows={groups.map((g) => ({
        name: BACKING[g.backing].label,
        value: g.yield,
        label: pct(g.yield),
        color: BACKING[g.backing].color,
        details: [
          ["Bonds", String(g.n)],
          ["What it means", BACKING[g.backing].note],
        ] as [string, string][],
      }))}
      notes={chartNotes(
        [
          "Project bonds lean on the tenant's credit: a lease from Oracle, Meta or a Google-backed tenant is a stronger promise than the landlord could make on its own.",
          "Investors charge more for a lease from an AI lab or a neocloud, whose revenue depends on demand for computing holding up.",
        ],
        ["A tenant's downgrade or a hyperscaler backstop lapsing would move these bonds more than anything the landlord does."],
        [
          FORMULAS.yieldAtIssue,
          "Averages weight each bond by its principal; bonds without a public issue price are left out. The groups mix five-year bonds with Hut 8's sixteen-year bonds, which were priced lower.",
          "Tenant is not the only difference: maturity, amortisation, when each bond was sold (rates moved through 2025 and 2026), the sponsor's own credit and the sample size (3 to 7 bonds a group) all affect the price. Read the gap as an association, not a measured tenant premium.",
        ],
      )}
      source={SOURCE}
    />
  );
}

function MaturityWall() {
  const wall = maturityWall();
  const t = totals();
  const biggest = [...wall].sort((x, y) => Object.values(y.parts).reduce((s, v) => s + v, 0) - Object.values(x.parts).reduce((s, v) => s + v, 0))[0];
  const biggestTotal = Object.values(biggest.parts).reduce((s, v) => s + v, 0);
  return (
    <StackedBarsCard
      title="When the money falls due"
      what={
        <>
          Principal due at final maturity, by year: {bn(biggestTotal)} of the {bn(t.usd)} tracked matures in {biggest.year}.
          Most project bonds repay part of it earlier, once their buildings are finished.
        </>
      }
      unitLabel="US$ billions due at final maturity"
      rows={wall.map((w) => ({
        label: w.year,
        parts: ORDER.map((b) => ({ name: BACKING[b].label, value: w.parts[b], color: BACKING[b].color })),
        total: bn(Object.values(w.parts).reduce((s, v) => s + v, 0)),
      }))}
      format={bn}
      legend={<Legend />}
      notes={chartNotes(
        [
          "Most project bonds here run about five years; the leases the filings describe run ten to twenty. Whatever is still owed at maturity has to be refinanced while the lease runs on.",
          "CoreWeave's corporate bonds fall due in the same years as the project bonds leased to it.",
        ],
        ["The refinancing test is the rent left under contract at maturity against the balance still owed."],
        [FORMULAS.totals, "Shown at final maturity; scheduled amortisation is in each indenture and not modelled here."],
      )}
      source={SOURCE}
    />
  );
}

function Tracker() {
  const deals = [...DEALS].sort((a, b) => a.issued.localeCompare(b.issued));
  return (
    <article id="bond-tracker" className="card p-5 sm:p-6 lg:col-span-2 scroll-mt-32">
      <h3 className="text-lg mb-1" style={serif}>
        Bond tracker
      </h3>
      <p className="text-sm text-ink-2 leading-relaxed mb-4">
        Every bond here, as the filings describe it. Tap a row for the structure and the sources.
      </p>
      <div className="divide-y divide-line text-sm">
        {deals.map((d) => (
          <details key={d.id} className="py-3 group">
            <summary className="cursor-pointer list-none grid grid-cols-[1fr_auto] gap-x-3 gap-y-0.5">
              <span className="text-ink">
                <span className="inline-block w-2 h-2 rounded-full mr-2 align-middle" style={{ backgroundColor: BACKING[d.backing].color }} />
                {d.sponsor} · {d.name}
              </span>
              <span className="text-ink tabular-nums text-right">
                {d.currency === "EUR" ? `€${(d.principal / 1000).toFixed(1)}B` : bn(d.principal)}
              </span>
              <span className="text-xs text-ink-3">
                {d.security} · {d.structure === "project" ? "Project bond" : "Corporate bond"} · matures {date(d.maturity)}
              </span>
              <span className="text-xs text-ink-3 text-right">{d.issuePrice !== null ? `Issued at ${d.issuePrice}` : ""}</span>
            </summary>
            <dl className="mt-3 grid grid-cols-[7rem_1fr] gap-x-3 gap-y-1 text-xs">
              <dt className="text-ink-3">Issuer</dt>
              <dd className="text-ink-2">{d.issuer}</dd>
              {d.site && (
                <>
                  <dt className="text-ink-3">Site</dt>
                  <dd className="text-ink-2">{d.site}</dd>
                </>
              )}
              <dt className="text-ink-3">Tenant</dt>
              <dd className="text-ink-2">{d.tenant}</dd>
              <dt className="text-ink-3">Support</dt>
              <dd className="text-ink-2">{d.support}</dd>
              <dt className="text-ink-3">Issued</dt>
              <dd className="text-ink-2">
                {date(d.issued)}
                {d.taps?.map((t) => ` · plus ${bn(t.principal)} at ${t.price} on ${date(t.issued)}`)}
              </dd>
              <dt className="text-ink-3">Repayment</dt>
              <dd className="text-ink-2">{d.amortisation}</dd>
              <dt className="text-ink-3">Fixed-price call</dt>
              <dd className="text-ink-2">{d.callDate ? `From ${date(d.callDate)}; before that, only with a make-whole premium` : "Make-whole until shortly before maturity"}</dd>
              <dt className="text-ink-3">Sources</dt>
              <dd className="text-ink-2">
                {[...d.sources, ...(d.taps ?? []).map((t) => t.source)].map((s, i) => (
                  <span key={s.href}>
                    {i > 0 && " · "}
                    <a className="underline" href={s.href} target="_blank" rel="noreferrer">
                      {s.label}
                    </a>
                  </span>
                ))}
              </dd>
            </dl>
          </details>
        ))}
      </div>
      <p className="text-xs text-ink-3 mt-4">
        Terms as stated in each filing, checked 1 January 2027. A tenant the offering filing does not name is shown as not named,
        even where it has been reported elsewhere. {FORMULAS.totals}
      </p>
    </article>
  );
}

function HowItWorks() {
  const blocks = [
    ["Project bonds", "A subsidiary owns one campus and borrows against it. Its cash is the rent; lenders hold the buildings, the leases and the issuer's shares as security, and usually nothing else."],
    ["Completion guarantees", "The listed parent promises to fund construction if the bond money runs short. It is not a guarantee of the bonds: once the buildings are finished, lenders rely on the rent."],
    ["Repayment starts with rent", "Most project bonds repay principal twice a year, but only after each building is complete and the tenant is paying. A late building delays the repayments and can leave more owed at maturity."],
    ["Corporate bonds", "CoreWeave borrows as a company, unsecured. Holders are paid from all its customers' payments, and rank behind any lenders secured on specific assets, such as financed equipment."],
  ];
  return (
    <div className="card p-5 sm:p-6 lg:col-span-2">
      <h3 className="text-lg mb-3" style={serif}>
        How the structures work
      </h3>
      <div className="grid gap-4 sm:grid-cols-2">
        {blocks.map(([h, p]) => (
          <div key={h}>
            <p className="text-sm text-ink mb-1">{h}</p>
            <p className="text-sm text-ink-2 leading-relaxed">{p}</p>
          </div>
        ))}
      </div>
    </div>
  );
}

export default function AiCredit() {
  const t = totals();
  return (
    <>
      <p className="text-sm text-ink-2 leading-relaxed mb-6 max-w-xl">
        Data centre landlords, most of them companies that began as bitcoin miners, lease buildings to AI labs, neoclouds
        and hyperscalers and sell bonds secured on the rent. This page tracks those bonds, and CoreWeave&rsquo;s own, from
        the companies&rsquo; SEC filings.
      </p>
      <div className="grid gap-3 grid-cols-2 lg:grid-cols-4 mb-8">
        <Stat value={bn(t.usd)} label={`US$ bonds tracked, plus €${(t.eur / 1000).toFixed(1)}B`} />
        <Stat value={bn(t.project)} label="Secured on a data centre and its leases" />
        <Stat value={bn(t.corporate)} label="CoreWeave corporate bonds, unsecured" />
        <Stat value={`${t.count}`} label={`Bonds from ${t.issuers} companies`} />
      </div>
      <div className="grid items-start gap-6 lg:grid-cols-2 mb-6">
        <YieldByTenant />
        <MaturityWall />
      </div>
      <div className="grid items-start gap-6 lg:grid-cols-2 mb-6">
        <YieldByBond />
      </div>
      <div className="grid items-start gap-6 lg:grid-cols-2 mb-12">
        <HowItWorks />
        <Tracker />
      </div>
    </>
  );
}
