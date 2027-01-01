import MonthlyLinesCard from "@/components/MonthlyLinesCard";
import type { DataCenterConstructionData } from "@/lib/cashFlow";
import { formatMonth } from "@/lib/format";
import { fetchSignalMetadata } from "@/lib/market";
import { chartNotes } from "@/lib/notes";

const monthName = (m: string) => formatMonth(`${m}-01`);
const usd = (v: number) => `$${v.toFixed(1)}B`;
const pct = (v: number) => `${Math.round(v)}%`;
const yearBefore = (m: string) => `${Number(m.slice(0, 4)) - 1}${m.slice(4)}`;

export default async function DataCenterConstruction() {
  const data = await fetchSignalMetadata<DataCenterConstructionData>("us_data_center_construction");
  const months = Object.keys(data?.months ?? {}).sort();
  if (!data || months.length < 24) {
    return (
      <p className="card p-6 text-sm text-ink-3 lg:last:odd:col-span-2">
        Unable to load the data centre construction data right now. Please check back shortly.
      </p>
    );
  }
  const latest = months[months.length - 1];
  const now = data.months[latest];
  const then = data.months[yearBefore(latest)];
  const growth = then ? (now.data_centers / then.data_centers - 1) * 100 : undefined;
  const share = (now.data_centers / now.nonresidential) * 100;
  const restNow = now.nonresidential - now.data_centers;
  const restGrowth = then ? (restNow / (then.nonresidential - then.data_centers) - 1) * 100 : undefined;
  const passedOffice = months.find((m) => data.months[m].data_centers > data.months[m].general_office);
  const line = (key: "data_centers" | "general_office" | "manufacturing") =>
    Object.fromEntries(months.map((m) => [m, data.months[m][key]]));
  const preliminary = data.preliminary.includes(latest);

  return (
    <MonthlyLinesCard
      title="US data centre construction spending"
      what={`US data centre construction ran at ${usd(now.data_centers)} a year in ${monthName(latest)}${preliminary ? " (preliminary)" : ""}${
        growth !== undefined ? `, up ${pct(growth)} on a year earlier` : ""
      }. Data centres were ${pct(share)} of all private nonresidential building.`}
      unitLabel="Value of construction put in place, seasonally adjusted annual rate, US$ billions"
      unit="usdBillions"
      series={[
        { name: "Data centres", color: "var(--chart-1)", strong: true, data: line("data_centers") },
        { name: "General offices", color: "var(--chart-4)", data: line("general_office") },
        { name: "Manufacturing", color: "var(--chart-3)", data: line("manufacturing") },
      ]}
      notes={chartNotes(
        [
          "This is the building side of the AI build: shells, power and cooling going up in the US. It shows whether capex plans are turning into physical capacity.",
          restGrowth !== undefined
            ? `Without data centres, private nonresidential building ${restGrowth >= 0 ? "grew" : "fell"} ${pct(Math.abs(restGrowth))} over the year, so data centres are carrying the category.`
            : "Data centres are a growing share of all private nonresidential building.",
          passedOffice
            ? `Spending on data centres passed spending on general offices in ${monthName(passedOffice)} and has stayed above.`
            : "Spending on data centres is approaching spending on general offices.",
        ],
        [
          "Watch the monthly pace: projects take about two years from start to finish, so a flattening here would show up in capacity a year or two later.",
          "Watch it against hyperscaler capex on this page: buildings are a fraction of the total, with chips and servers the larger part.",
          "The narrative weakens if spending stalls while announced capex keeps rising, which would point to power, permits or financing holding projects back.",
        ],
        [
          "Value of construction put in place each month on private data centres, at a seasonally adjusted annual rate. It counts the buildings and their electrical and mechanical systems, not the servers and racks inside, which are most of the spending.",
          "Census counts data centres as part of its office category; general offices are the rest of it. The latest months are preliminary and are revised in later releases.",
        ],
      )}
      source={{ label: "US Census Bureau, Value of Construction Put in Place", href: data.source }}
    />
  );
}
