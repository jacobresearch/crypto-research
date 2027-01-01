import NarrativeCard from "@/components/NarrativeCard";
import { chartNotes } from "@/lib/notes";
import { loadRegions, regionLines, toCommonYear } from "@/lib/regions";

const BASE_YEAR = 2000;
const PRE_PANDEMIC_YEAR = 2019;

const list = (items: string[]) => new Intl.ListFormat("en").format(items);

export default async function HealthSpending() {
  const { regions, lastYear, valueIn } = toCommonYear(
    await loadRegions("government_health_spending"),
  );
  const latest = valueIn("wld", lastYear);
  const base = valueIn("wld", BASE_YEAR);
  if (latest === undefined || base === undefined) {
    return (
      <p className="card p-6 text-sm text-ink-3 lg:last:odd:col-span-2">
        Unable to load the health spending data right now. Please check back shortly.
      </p>
    );
  }

  const change = (code: string, since: number) =>
    (valueIn(code, lastYear) ?? NaN) - (valueIn(code, since) ?? NaN);
  const countries = regions.filter((r) => r.code !== "wld");
  const biggestRises = countries
    .map((r) => ({ text: r.inText, rise: change(r.code, BASE_YEAR) }))
    .filter((r) => r.rise > 0)
    .sort((a, b) => b.rise - a.rise)
    .slice(0, 3)
    .map((r) => `${r.text} (+${r.rise.toFixed(1)} points)`);
  const abovePrePandemic = countries
    .filter((r) => change(r.code, PRE_PANDEMIC_YEAR) > 0)
    .map((r) => r.inText);

  return (
    <NarrativeCard
      title="Governments are spending more on health"
      what={`Governments worldwide spent ${latest.toFixed(1)}% of GDP on health in ${lastYear}, compared with ${base.toFixed(1)}% in ${BASE_YEAR}.`}
      unitLabel="Government health spending, % of GDP"
      valueSuffix="%"
      lines={regionLines(regions)}
      notes={chartNotes(
        [
          ...(biggestRises.length > 0
            ? [`Since ${BASE_YEAR} the share of GDP has risen most in ${list(biggestRises)}.`]
            : []),
          ...(abovePrePandemic.length > 0
            ? [
                `Spending jumped during the pandemic. In ${lastYear} it was still above its ${PRE_PANDEMIC_YEAR} share of GDP in ${list(abovePrePandemic)}.`,
              ]
            : []),
          "Health competes with defence, education and interest payments for the same budget. If it keeps growing faster than GDP, governments have to raise taxes, cut elsewhere or borrow.",
        ],
        [
          "Compare with the aging chart. Countries with fast-aging populations and low public health spending today are likely to face the biggest increases.",
          "Watch drug pricing, public insurance reform, and whether AI and automation lower the cost of care.",
          "The narrative weakens if aging countries hold spending flat as a share of GDP.",
        ],
        [
          "Fiscal share: government health spending ÷ GDP. The share rises when spending grows faster than the economy, and also when GDP falls, which is part of the 2020 jump.",
          "It covers spending funded by governments and public health insurance. It leaves out what households and private insurers pay.",
        ],
      )}
      source={{
        label: "World Bank, government health expenditure",
        href: "https://data.worldbank.org/indicator/SH.XPD.GHED.GD.ZS",
      }}
    />
  );
}
