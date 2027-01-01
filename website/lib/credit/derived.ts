// Figures calculated from the reported terms in deals.ts. Each has its formula here,
// so the page never shows a number without saying how it was made.
import { BACKING, DEALS, type Backing, type Deal } from "./deals";

export const FORMULAS = {
  yieldAtIssue:
    "Yield at issue: the annual rate (compounded twice a year) at which the coupons and the repayment at maturity, discounted back to the issue date, equal the issue price. It assumes the bond is held to maturity and repaid in one go: no call, no amortisation.",
  discount: "Discount to par: 100 minus the issue price. A bond sold at 97.5 pays back 100, so buyers earn 2.5 points on top of the coupon.",
  totals: "Totals add up principal in US dollars, including later issues of the same bond. The euro-denominated CoreWeave bond is counted separately, not converted.",
};

const YEAR_MS = 365.25 * 24 * 3600 * 1000;
export const years = (from: string, to: string) => (Date.parse(to) - Date.parse(from)) / YEAR_MS;

/** Yield to maturity at the issue date, in percent, for a semi-annual bullet bond. See FORMULAS.yieldAtIssue. */
export function yieldAtIssue(price: number, coupon: number, issued: string, maturity: string): number {
  const periods = years(issued, maturity) * 2;
  const whole = Math.floor(periods);
  const stub = periods - whole;
  const value = (y: number) => {
    const r = y / 2;
    // The first coupon is short when the bond is issued between coupon dates.
    let pv = stub > 1e-9 ? ((coupon / 2) * stub) / (1 + r) ** stub : 0;
    for (let i = 1; i <= whole; i++) pv += coupon / 2 / (1 + r) ** (stub + i);
    return pv + 100 / (1 + r) ** periods;
  };
  // y is a decimal rate (0.08 = 8%); the result is in percent.
  let lo = 0;
  let hi = 0.5;
  for (let i = 0; i < 200; i++) {
    const mid = (lo + hi) / 2;
    if (value(mid) > price) lo = mid;
    else hi = mid;
  }
  return ((lo + hi) / 2) * 100;
}

export type DealYield = { deal: Deal; price: number; yield: number; basis: string };

/** Each bond's yield at issue where its issue price is stated; for a tapped bond, the tap when the original price is not. */
export function dealYields(): DealYield[] {
  const out: DealYield[] = [];
  for (const deal of DEALS) {
    if (deal.issuePrice !== null) {
      out.push({ deal, price: deal.issuePrice, yield: yieldAtIssue(deal.issuePrice, deal.coupon, deal.issued, deal.maturity), basis: "original issue" });
    } else if (deal.taps?.length) {
      const tap = deal.taps[0];
      out.push({ deal, price: tap.price, yield: yieldAtIssue(tap.price, deal.coupon, tap.issued, deal.maturity), basis: `additional notes, ${tap.issued}` });
    }
  }
  return out.sort((a, b) => b.yield - a.yield);
}

export const usdDeals = () => DEALS.filter((d) => d.currency === "USD");

export function totals() {
  const usd = usdDeals();
  const sum = (ds: Deal[]) => ds.reduce((s, d) => s + d.principal, 0);
  const byBacking = Object.fromEntries(
    (Object.keys(BACKING) as Backing[]).map((b) => [b, sum(usd.filter((d) => d.backing === b))]),
  ) as Record<Backing, number>;
  return {
    usd: sum(usd),
    project: sum(usd.filter((d) => d.structure === "project")),
    corporate: sum(usd.filter((d) => d.structure === "corporate")),
    eur: sum(DEALS.filter((d) => d.currency === "EUR")),
    count: DEALS.length,
    issuers: new Set(DEALS.map((d) => d.sponsor)).size,
    byBacking,
  };
}

/** US$ principal falling due each year (at final maturity, before any amortisation), by who pays. */
export function maturityWall() {
  const rows: Record<string, Record<Backing, number>> = {};
  for (const d of usdDeals()) {
    const y = d.maturity.slice(0, 4);
    rows[y] ??= { hyperscaler: 0, "ai-tenant": 0, undisclosed: 0, corporate: 0 };
    rows[y][d.backing] += d.principal;
  }
  return Object.entries(rows)
    .sort(([a], [b]) => a.localeCompare(b))
    .map(([year, parts]) => ({ year, parts }));
}

/** Average yield at issue by who pays, weighted by principal, where a yield can be worked out. */
export function yieldByBacking() {
  const groups: Partial<Record<Backing, { weighted: number; principal: number; n: number }>> = {};
  for (const y of dealYields()) {
    if (y.deal.currency !== "USD") continue;
    const g = (groups[y.deal.backing] ??= { weighted: 0, principal: 0, n: 0 });
    g.weighted += y.yield * y.deal.principal;
    g.principal += y.deal.principal;
    g.n += 1;
  }
  return (Object.keys(groups) as Backing[]).map((b) => ({ backing: b, yield: groups[b]!.weighted / groups[b]!.principal, n: groups[b]!.n }));
}
