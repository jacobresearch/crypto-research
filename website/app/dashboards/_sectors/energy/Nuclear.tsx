import Link from "next/link";
import QuarterlyLinesCard, { type QuarterView } from "@/components/QuarterlyLinesCard";
import { quarterName } from "@/lib/decks";
import { quarterPoints, type Transform } from "@/lib/energy";
import supply from "@/lib/energy/supply.json";
import { chartNotes } from "@/lib/notes";
import { ENERGY_CHARTS } from "@/lib/sectors/views";
import Headline from "@/components/sector/DashboardHeadline";

const [generation, outages, uranium] = ENERGY_CHARTS.nuclear;
const { quarters } = supply;
const last = quarters[quarters.length - 1];
const period = quarterName(last.q);
const blue = "var(--chart-1)";
const orange = "var(--chart-2)";
const issuer = { label: "Constellation · Nuclear Operations · " + period, href: last.constellation };
const transforms: Transform[] = ["Quarterly", "Trailing year"];
const fleet: QuarterView[] = [
  {
    metric: "Generation", unit: "TWh", exportUnit: "TWh", quarterlyDetail: true,
    unitLabel: "Constellation · TWh per quarter · Through " + period,
    series: [{name: "Nuclear output", color: blue, data: quarterPoints(quarters, r => r.gwh / 1000, "Quarterly")}],
  },
  {
    metric: "Capacity factor", unit: "percent", exportUnit: "%", quarterlyDetail: true,
    ticks: [90,92,94,96,98,100],
    unitLabel: "Constellation · Capacity factor · 90–100% scale · Through " + period,
    series: [{name: "Capacity factor", color: blue, data: quarterPoints(quarters, r => r.factor, "Quarterly")}],
  },
];
const downtime: QuarterView[] = transforms.map(metric => ({
  metric, unit: "days", exportUnit: "days", quarterlyDetail: true,
  unitLabel: "Constellation · Outage days · Through " + period,
  series: [
    {name:"Planned refuelling", color:blue, data:quarterPoints(quarters, r => r.refuel, metric)},
    {name:"Other outages", color:orange, data:quarterPoints(quarters, r => r.other, metric)},
  ],
}));
const volumes: QuarterView[] = transforms.map(metric => ({
  metric, unit: "M lb", exportUnit: "million lb U3O8", quarterlyDetail: true,
  unitLabel: "Cameco · Million pounds of U₃O₈ · Through " + period,
  series: [
    {name:"Production", color:blue, data:quarterPoints(quarters, r => r.production, metric)},
    {name:"Sales", color:orange, data:quarterPoints(quarters, r => r.sales, metric)},
  ],
}));

export default function Nuclear() {
  return (
    <div className="space-y-7">
      <Headline label={"Nuclear & uranium · " + period} title="How much power did the fleet deliver?" figures={[
        {label:"Constellation output", value:(last.gwh / 1000).toFixed(2) + " TWh", chart:generation},
        {label:"Fleet capacity factor", value:last.factor + "%", chart:generation},
        {label:"Cameco production", value:last.production + "M lb", chart:uranium},
      ]}/>
      <QuarterlyLinesCard title={generation} views={fleet} source={issuer}
        what="Constellation generated 46.68 TWh of nuclear electricity in Q3 2026. Its reported capacity factor rose from 93.0% in Q2 to 97.2% in Q3 as planned refuelling days fell from 86 to 20."
        notes={chartNotes(
          ["Capacity factor measures output relative to what the plants could have produced at full power over the same period. A quarter with fewer outages can deliver more power from the same equipment."],
          ["Compare the same quarter across years to reduce the effect of seasonal maintenance. Check whether changes in plant ownership explain differences in generation."],
          ["Generation includes Constellation’s share of Salem and, from Q4 2023, South Texas Project. Its reported capacity factor excludes those sites. We keep each figure on the company’s stated basis and divide GWh by 1,000 for TWh."],
        )}/>
      <div className="grid items-start gap-6 xl:grid-cols-2">
        <QuarterlyLinesCard title={outages} views={downtime} source={issuer}
          what="Constellation reported 20 days of planned refuelling and six days of other outages across its operated sites in Q3 2026."
          notes={chartNotes(
            ["Several reactors can be offline on the same day. Fleet outage days can therefore exceed the length of the quarter."],
            ["Use the trailing year to see whether downtime is moving beyond normal maintenance cycles."],
            ["We use Constellation’s planned refuelling and non-refuelling categories. Other outages may include scheduled work. The totals give each reactor day equal weight regardless of size."],
          )}/>
        <QuarterlyLinesCard title={uranium} views={volumes}
          what={<>Cameco sold 5.6 million pounds in Q3 2026 and produced 3.5 million. It also <a className="underline" href="https://www.cameco.com/media/news/cameco-reports-2026-third-quarter-results">reported purchases</a> of 1.8 million pounds.</>}
          source={{label:"Cameco · Uranium segment · " + period, href:last.cameco}}
          notes={chartNotes(
            ["Cameco can draw on inventory and purchases to deliver more than it produces in a quarter. The difference alone cannot establish a global supply shortage."],
            ["Compare the four-quarter totals to reduce the effect of customer delivery schedules. Check inventory and purchase disclosures when the gap widens."],
            ["Production reflects Cameco’s share. Sales cover its uranium segment. Volumes use the issuer’s U₃O₈ basis. Trailing figures add four rounded quarterly observations."],
          )}/>
      </div>
      <Link href="/dashboards/energy/data-centres#nuclear-power-agreements" className="block text-accent text-sm hover:underline">
        Explore the nuclear power agreements behind data centre expansion →
      </Link>
      <details className="border-y border-line py-4 text-sm" id="nuclear-sources">
        <summary className="cursor-pointer font-medium">Quarterly disclosures and source tables</summary>
        <p className="my-3 text-ink-2">Each link opens the original quarterly release or the three-month uranium segment table. Coverage is reviewed manually.</p>
        <table className="w-full text-right text-xs sm:text-sm tabular-nums">
          <thead><tr><th className="text-left">Period</th><th>Constellation</th><th>Cameco</th></tr></thead>
          <tbody>{quarters.slice().reverse().map(row => (
            <tr key={row.q} className="border-t border-line text-accent">
              <th scope="row" className="text-left py-2.5 font-normal text-ink">{quarterName(row.q)}</th>
              <td><a href={row.constellation} className="underline">{row.gwh.toLocaleString("en-GB")} GWh</a></td>
              <td><a href={row.cameco} className="underline">{row.production.toFixed(1)}M lb</a></td>
            </tr>
          ))}</tbody>
        </table>
      </details>
    </div>
  );
}
