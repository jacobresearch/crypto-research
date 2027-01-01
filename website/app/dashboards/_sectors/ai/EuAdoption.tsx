import AdoptionLinesCard from "@/components/AdoptionLinesCard";
import CountryBarsCard, { type CountryRow } from "@/components/CountryBarsCard";
import {
  ALL_SIZES,
  EU,
  EU_MEMBERS,
  SIZE_CLASSES,
  lastComparableYear,
  widenedYears,
  type AdoptionData,
} from "@/lib/euAdoption";
import { fetchSignalMetadata } from "@/lib/market";
import { chartNotes } from "@/lib/notes";

/** The four largest EU economies, named in the country commentary. */
const LARGEST = ["DE", "FR", "IT", "ES"];
const SIZE_COLORS = ["var(--ord-2)", "var(--ord-3)", "var(--ord-4)"];

const pct = (v: number) => `${Math.round(v)}%`;
const points = (v: number) => `${Math.abs(v).toFixed(1)} points`;
const list = (items: string[]) =>
  items.length < 2 ? items.join("") : `${items.slice(0, -1).join(", ")} and ${items[items.length - 1]}`;

function Unavailable() {
  return (
    <p className="card p-6 text-sm text-ink-3 lg:last:odd:col-span-2">
      Unable to load the AI adoption data right now. Please check back shortly.
    </p>
  );
}

export default async function EuAdoption() {
  const data = await fetchSignalMetadata<AdoptionData>("eu_enterprise_ai_adoption");
  const eu = data?.shares[EU]?.[ALL_SIZES];
  if (!data || !eu || Object.keys(eu).length < 3) return <Unavailable />;

  const years = Object.keys(eu).sort();
  const latest = years[years.length - 1];
  const comparable = lastComparableYear(data, years);
  const comparableYears = years.filter((y) => y <= comparable);
  const [before, prior] = [comparableYears[comparableYears.length - 2], comparableYears[comparableYears.length - 3]];
  // The year to compare the latest with: the last comparable one, or the one before it.
  const compareYear = comparable === latest ? before : comparable;
  const widened = widenedYears(data).filter((y) => y > comparable);
  const added = data.technologies_added.filter((t) => widened.includes(t.year));
  const size = (code: string) => data.shares[EU]?.[code] ?? {};
  const [small, large] = [size("10-49")[latest], size("GE250")[latest]];
  const flagged = (code: string, year: string) => data.flags[code]?.[year];
  const flaggedNames = Object.entries(data.flags)
    .flatMap(([code, years]) => Object.keys(years).map((y) => `${data.countries[code] ?? code} (${y})`))
    .sort();

  const members = EU_MEMBERS.filter((c) => data.shares[c]?.[ALL_SIZES]?.[latest] !== undefined);
  const rowFor = (code: string, average = false): CountryRow => {
    const byYear = data.shares[code][ALL_SIZES];
    return {
      code,
      name: average ? "EU average" : (data.countries[code] ?? code),
      value: byYear[latest],
      earlier: compareYear === undefined ? undefined : byYear[compareYear],
      average,
      flagged: Boolean(flagged(code, latest)),
      history: Object.entries(byYear).sort(([a], [b]) => a.localeCompare(b)),
    };
  };
  const countryRows = [...members.map((c) => rowFor(c)), rowFor(EU, true)].sort((a, b) => b.value - a.value);
  const ranked = countryRows.filter((r) => !r.average);
  const [leader, laggard] = [ranked[0], ranked[ranked.length - 1]];
  const above = ranked.filter((r) => r.value > eu[latest]).length;
  const largest = LARGEST.filter((c) => members.includes(c)).map(
    (c) => `${data.countries[c]} ${pct(data.shares[c][ALL_SIZES][latest])}`,
  );
  const wider = added.length
    ? `${latest} counts ${added.length === 1 ? "one more technology" : `${added.length} more technologies`} (${list(added.map((a) => a.technology))}), so part of its rise comes from the wider measure.`
    : "";

  const framework = [
    `The share of enterprises with 10 or more people that use at least one AI technology, outside farming, mining and finance, from Eurostat's annual survey of ICT use in enterprises. There was no survey of AI use in 2022.`,
    widened.length
      ? `From ${widened[0]}, Eurostat counts ${list(added.map((a) => a.technology))} as well, so years from then on are shown with a dashed line and an asterisk, and are not strictly comparable with earlier ones.`
      : "The technologies counted are the same in every year shown.",
    ...(flaggedNames.length
      ? [`Eurostat marks breaks in the series for ${list(flaggedNames)}.`]
      : []),
  ];

  return (
    <>
      <AdoptionLinesCard
        title="Enterprise AI adoption in Europe"
        what={`In ${latest}, ${pct(eu[latest])} of EU enterprises with 10 or more people used AI, against ${pct(eu[compareYear])} in ${compareYear}. Large companies lead: ${pct(large)} of those with 250 or more people used it, against ${pct(small)} of those with 10 to 49. ${wider}`}
        unitLabel="Share of enterprises using at least one AI technology, by company size"
        lastComparable={Number(comparable)}
        series={[
          ...SIZE_CLASSES.map(([code, name], i) => ({ name, color: SIZE_COLORS[i], data: size(code) })),
          { name: "All, 10 or more people", color: "var(--ink-3)", strong: true, data: eu },
        ]}
        notes={chartNotes(
          [
            before && prior
              ? `Adoption is speeding up. On a like-for-like measure, the share rose ${points(eu[comparable] - eu[before])} between ${before} and ${comparable}, against ${points(eu[before] - eu[prior])} between ${prior} and ${before}.`
              : "Adoption is rising year by year.",
            `Large companies are ${(large / small).toFixed(1)} times as likely as small ones to use AI. They have more data, specialist staff and budget to put it to work.`,
            `${pct(100 - eu[latest])} of EU enterprises still do not use AI. For the companies selling it, most of the potential demand in Europe is still ahead.`,
          ],
          [
            "Watch the share among small companies (10 to 49 people). They are most of Europe's enterprises, so broad adoption has to reach them.",
            "Watch Eurostat's next release, which updates every country and size class at once, usually in December.",
            "The narrative weakens if the share stalls on a like-for-like measure: AI spending would then rest on fewer, larger customers.",
          ],
          framework,
        )}
        source={{ label: "Eurostat, Artificial intelligence by size class of enterprise (isoc_eb_ai)", href: data.source }}
      />
      <CountryBarsCard
        title="AI adoption by country"
        what={`Adoption ranges from ${pct(leader.value)} of enterprises in ${leader.name} to ${pct(laggard.value)} in ${laggard.name}. ${above} of the ${ranked.length} EU countries are above the EU average of ${pct(eu[latest])}. Among the largest economies: ${list(largest)}.`}
        rows={countryRows}
        latestYear={latest}
        earlierYear={compareYear}
        notes={chartNotes(
          [
            `The leaders, ${list(ranked.slice(0, 3).map((r) => r.name))}, have ${(leader.value / laggard.value).toFixed(0)} times the adoption of ${laggard.name}. They are also among the EU's most digitalised economies.`,
            "A wide gap between countries means uneven gains in productivity, and could widen differences in growth across the EU.",
          ],
          [
            "Watch whether the countries at the bottom start to close the gap, or whether the leaders pull further ahead.",
            "Watch the largest economies. Germany, France, Italy and Spain have a large share of the EU's companies, so they move the average most.",
            "The narrative weakens if adoption stays concentrated in a few small, highly digital economies.",
          ],
          [...framework, "† Eurostat flags this country's latest value as a break in its series."],
        )}
        source={{ label: "Eurostat, Artificial intelligence by size class of enterprise (isoc_eb_ai)", href: data.source }}
      />
    </>
  );
}
