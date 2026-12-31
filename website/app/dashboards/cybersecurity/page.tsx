import type { Metadata } from "next";
import MonthlyBarsCard, { type MonthBar } from "@/components/MonthlyBarsCard";
import { formatMonth } from "@/lib/format";
import { fetchSignalMetadata } from "@/lib/market";
import { chartNotes } from "@/lib/notes";
import type { BankIncidentsData } from "@/lib/cyber";

export const revalidate = 3600;

export const metadata: Metadata = {
  title: "Cybersecurity — Market Intelligence — Jacob Joseph",
};

const serif = { fontFamily: "var(--font-dm-serif), Georgia, serif" };
// Months shown, most recent last.
const MAX_MONTHS = 24;

const pct = (v: number) => `${Math.round(v)}%`;
const monthName = (month: string) => formatMonth(`${month}-01`);

function BankIncidents({ data }: { data: BankIncidentsData | null }) {
  const keys = Object.keys(data?.months ?? {}).sort().slice(-MAX_MONTHS);
  if (!data || keys.length < 3) {
    return (
      <p className="card p-6 text-sm text-ink-3 lg:last:odd:col-span-2">
        Unable to load the bank incidents data right now. Please check back shortly.
      </p>
    );
  }
  const count = (k: string) => data.months[k];
  const latest = keys[keys.length - 1];
  const first = keys[0];
  const partial = latest === data.partial_month;
  const lastThree = keys.slice(-3).reduce((s, k) => s + count(k), 0);
  const shown = keys.reduce((s, k) => s + count(k), 0);
  // The months before the latest whose combined total it beats, counting back from the earliest.
  let beaten = 0;
  let beatenTotal = 0;
  for (const k of keys.slice(0, -1)) {
    if (beatenTotal + count(k) >= count(latest)) break;
    beaten += 1;
    beatenTotal += count(k);
  }
  const typeShare = (t: string) => {
    const n = keys.slice(-3).reduce((s, k) => s + (data.types[k]?.[t] ?? 0), 0);
    return lastThree ? (n / lastThree) * 100 : 0;
  };

  const rows: MonthBar[] = keys.map((k) => ({
    month: k,
    value: count(k),
    partial: k === data.partial_month,
    details: Object.entries(data.types[k] ?? {})
      .filter(([, n]) => n > 0)
      .sort((a, b) => b[1] - a[1])
      .map(([t, n]) => [t, String(n)]),
  }));

  return (
    <MonthlyBarsCard
      title="Cyber incidents at banks"
      what={`Institutions disclosed ${count(first)} incidents in ${monthName(first)} and ${count(latest)} in ${monthName(latest)}${
        partial ? " so far" : ""
      }.${
        beaten >= 3
          ? ` ${monthName(latest).split(" ")[0]} alone beat ${monthName(keys[0]).split(" ")[0]}–${monthName(keys[beaten - 1]).split(" ")[0]} combined (${beatenTotal}).`
          : ""
      }`}
      unitLabel="Confirmed incidents disclosed each month, at banks and related institutions"
      valueLabel="incidents"
      color="var(--chart-8)"
      rows={rows}
      notes={chartNotes(
        [
          `The last three months account for ${pct((lastThree / shown) * 100)} of the ${shown} incidents recorded since ${monthName(first)}.`,
          `Data breaches made up ${pct(typeShare("Data breach"))} of the last three months' incidents, services down ${pct(typeShare("Services down"))} and money stolen ${pct(typeShare("Money stolen"))}. An incident can be more than one type.`,
          "A rise in disclosures can mean more attacks, more breaches at shared suppliers that many institutions report at once, stricter disclosure rules, or a register finding more of them. The count alone does not say which.",
        ],
        [
          "Watch whether monthly counts stay near the latest level or fall back towards earlier months: a lasting rise matters more than one bad month.",
          "Watch money stolen, the type with the most direct cost, against data breaches and outages.",
          "The narrative weakens if the rise turns out to be a few supplier breaches counted once for each institution, rather than many separate attacks.",
        ],
        [
          "One record is one confirmed incident at one institution, dated by its first official disclosure. A supplier breach disclosed by several institutions counts once for each.",
          `Covers banks and credit unions, payment firms, lenders, central banks, clearing houses and shared suppliers, in ${data.countries} countries so far.${
            data.undated ? ` ${data.undated} records with no disclosure date are left out.` : ""
          }`,
          partial
            ? `${monthName(latest)} is still being reported and may rise as late disclosures are added, so it is shown faded.`
            : "The latest month may still rise as late disclosures are added.",
          "Source: Bank Incidents, bankincidents.org, CC BY 4.0. Counted by month; no records changed.",
        ],
      )}
      source={{ label: "Bank Incidents register (CC BY 4.0)", href: data.source }}
    />
  );
}

export default async function CybersecurityPage() {
  const incidents = await fetchSignalMetadata<BankIncidentsData>("bank_incidents");

  return (
    <section>
      <h1 className="text-4xl mb-2" style={serif}>
        Cybersecurity
      </h1>
      <p className="text-sm text-ink-3 mb-10">
        Threats, breaches and the spending and companies that defend against them.
      </p>

      <h2 id="banks" className="text-2xl mb-4 scroll-mt-32" style={serif}>
        Banks
      </h2>
      <div className="grid items-start gap-6 lg:grid-cols-2 mb-12">
        <BankIncidents data={incidents} />
      </div>
    </section>
  );
}
