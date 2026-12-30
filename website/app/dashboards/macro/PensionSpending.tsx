import NarrativeCard from "@/components/NarrativeCard";
import { chartNotes } from "@/lib/notes";
import { loadRegions, regionLines, toCommonYear } from "@/lib/regions";

const BASE_YEAR = 2000;
// The OECD has no figures for China, India or the EU as a whole.
const CODES = ["oecd", "jpn", "usa", "kor", "deu", "fra", "ita"];

export default async function PensionSpending() {
  const { regions, lastYear, valueIn } = toCommonYear(
    await loadRegions("public_pension_spending", CODES),
  );

  const latest = valueIn("oecd", lastYear);
  const base = valueIn("oecd", BASE_YEAR);
  if (latest === undefined || base === undefined) {
    return (
      <p className="card p-6 text-sm text-ink-3 lg:last:odd:col-span-2">
        Unable to load the pension spending data right now. Please check back shortly.
      </p>
    );
  }

  const ranked = regions
    .filter((r) => r.code !== "oecd")
    .map((r) => ({ text: r.inText, value: valueIn(r.code, lastYear) ?? NaN }))
    .sort((a, b) => b.value - a.value);
  const highest = ranked[0];
  const lowest = ranked[ranked.length - 1];

  // Germany has aged a lot with little change in spending. Say so only while it is true.
  const germanyNow = valueIn("deu", lastYear);
  const germanyBase = valueIn("deu", BASE_YEAR);
  const germanyFlat =
    germanyNow !== undefined &&
    germanyBase !== undefined &&
    Math.abs(germanyNow - germanyBase) < 0.5;

  return (
    <NarrativeCard
      title="Pensions are taking a bigger share of GDP"
      what={`OECD countries spent an average of ${latest.toFixed(1)}% of GDP on public pensions in ${lastYear}, compared with ${base.toFixed(1)}% in ${BASE_YEAR}.`}
      unitLabel="Public pension spending, % of GDP"
      valueSuffix="%"
      lines={regionLines(regions)}
      notes={chartNotes(
        [
          `Of the countries shown, ${highest.text} spent the most in ${lastYear} (${highest.value.toFixed(1)}% of GDP) and ${lowest.text} the least (${lowest.value.toFixed(1)}%).`,
          "Pensions are hard to cut, because they are promised decades ahead and retirees vote. Governments usually adjust through later retirement, higher contributions or more debt.",
          "Low spending can mean a young system, not a cheap one. South Korea's national pension only began in 1988, so its costs will rise as more people retire with full benefits.",
        ],
        [
          "Watch changes to retirement ages, and whether pensions rise with wages, with inflation or with neither.",
          "Read it with the aging and health charts. Together they show the pressure an older population puts on public spending.",
          germanyFlat
            ? `The narrative weakens where reform holds spending down. Germany spent ${germanyBase.toFixed(1)}% of GDP in ${BASE_YEAR} and ${germanyNow.toFixed(1)}% in ${lastYear}, even as its population aged.`
            : "The narrative weakens where reform holds spending flat as a share of GDP while the population ages.",
        ],
        [
          "Pension spending ÷ GDP = older people per working-age person × share of them drawing a pension × average pension compared with GDP per working-age person. Aging pushes up the first part, and reform can lower the other two.",
          "It covers public cash benefits for old age and survivors, before tax. Private and workplace pensions are left out.",
        ],
      )}
      source={{
        label: "OECD Social Expenditure Database",
        href: "https://www.oecd.org/en/data/datasets/social-expenditure-database-socx.html",
      }}
    />
  );
}
