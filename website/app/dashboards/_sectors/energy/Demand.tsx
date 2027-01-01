import Link from "next/link";
import CardFrame from "@/components/CardFrame";
import QuarterlyLinesCard, { type QuarterView } from "@/components/QuarterlyLinesCard";
import StackedBarsCard from "@/components/StackedBarsCard";
import { chartNotes } from "@/lib/notes";
import { quarterPoints } from "@/lib/energy";
import { cso, ireland } from "@/lib/energy/supply.json";
import { ENERGY_CHARTS } from "@/lib/sectors/views";
import Headline from "@/components/sector/DashboardHeadline";

const [metered, mix, agreements, globalTitle] = ENERGY_CHARTS["data-centres"];
const blue = "var(--chart-1)";
const green = "var(--chart-3)";
const first = ireland[0];
const last = ireland[ireland.length - 1];
const shareOfIncrease = 100 * (last.centre_gwh - first.centre_gwh) / (last.total_gwh - first.total_gwh);
const quarters = ireland.flatMap(r => r.quarter_gwh.map((gwh,i) => ({q:r.year + "-Q" + (i+1), gwh})));
const views = (["Quarterly", "Trailing year", "Year-on-year growth"] as const).map((metric): QuarterView => {
  const growth = metric === "Year-on-year growth";
  const unit = growth ? "% YoY" : "GWh";
  return {
    metric, unit: growth ? "percent" : "GWh", exportUnit: unit, quarterlyDetail: true,
    unitLabel: `Ireland · ${unit} · Through Q4 ${last.year}`,
    series: [{name:"Data centres", color:blue, data:quarterPoints(quarters,r => r.gwh,metric)}],
  };
});
const deals = [
  {buyer:"Microsoft", announced:"Sep 2024", site:"Crane", mw:835, type:"Restart",
    note:"Returning a closed reactor to service. The figure is the expected restored capacity.",
    url:"https://investors.constellationenergy.com/news-releases/news-release-details/constellation-launch-crane-clean-energy-center-restoring-jobs"},
  {buyer:"Meta", announced:"Jun 2025", site:"Clinton", mw:30, type:"Expansion",
    note:"The agreement supports continued operation. Only the planned increase in output appears here.",
    url:"https://www.constellationenergy.com/news/2025/08/constellation-reports-second-quarter-2025-results.html"},
  {buyer:"Amazon", announced:"Sep 2026", site:"Calvert Cliffs", mw:190, type:"Expansion",
    note:"Of the 690 MW covered by the agreement, about 190 MW comes from planned upgrades.",
    url:"https://www.constellationenergy.com/news/2026/09/constellation-and-amazon-announce-20-year-power-purchase-agreement-at-calvert-cliffs.html"},
  {buyer:"Google", announced:"Oct 2026", site:"Six PJM sites", mw:890, type:"Expansion",
    note:"Constellation plans to upgrade 11 nuclear units across three states.",
    url:"https://www.constellationenergy.com/news/2026/10/google-and-constellation-announce-landmark-agreement-to-bring-890-mw-of-new-nuclear-capacity-to-pjm-grid.html"},
];
const outlook = [
  {year:2025, status:"Estimate", twh:485},
  {year:2030, status:"Projection", twh:950},
];
const iea = "https://www.iea.org/reports/key-questions-on-energy-and-ai/executive-summary";

export default function Demand() {
  return (
    <div className="space-y-7">
      <Headline label="Data centre demand · Ireland, 2025" title="Where is electricity demand growing?" figures={[
        {label:"Metered consumption", value:(last.centre_gwh / 1000).toFixed(2) + " TWh", chart:metered},
        {label:"Share of metered demand", value:last.share_pct + "%", chart:mix},
        {label:"Share of growth since 2015", value:shareOfIncrease.toFixed(0) + "%", chart:mix},
      ]}/>
      <QuarterlyLinesCard title={metered} views={views}
        what="Ireland’s data centres used 1,991 GWh in the final quarter of 2025, up from 291 GWh in the first quarter of 2015. Meter readings include cloud services and other workloads alongside AI."
        source={{label:"Ireland’s Central Statistics Office · Table 2", href:cso}}
        notes={chartNotes(
          ["Ireland offers a long series of direct meter readings. These show what facilities drew from the grid after construction and commissioning."],
          ["Compare the annual growth rate with the trailing-year level. Growth can slow even while total use continues to rise."],
          ["The CSO reports quarterly electricity consumption in GWh. Year-on-year growth compares matching quarters. Four-quarter sums can differ from published annual totals because the CSO rounds each figure."],
        )}/>
      <div className="grid items-start gap-6 xl:grid-cols-2">
        <StackedBarsCard title={mix} format={v => v.toLocaleString("en-GB") + " GWh"}
          what={`Data centres accounted for ${shareOfIncrease.toFixed(0)}% of the increase in Ireland’s metered electricity use between 2015 and 2025. Their share of total consumption rose from 5% to 23%.`}
          unitLabel="Annual consumption in GWh · Right column shows data centre share"
          rows={ireland.map(r => ({
            label: String(r.year), total: r.share_pct + "%",
            parts: [{name:"Data centres (GWh)",value:r.centre_gwh,color:blue},{name:"Other customers (GWh)",value:r.other_gwh,color:"var(--ink-4)"}],
          }))}
          legend={<div className="flex flex-wrap gap-4 mt-3 text-xs text-ink-2">
            <span><span className="inline-block w-2 h-2 mr-1" style={{background:blue}}/>Data centres</span>
            <span><span className="inline-block w-2 h-2 bg-ink-4 mr-1"/>Other customers</span>
          </div>}
          source={{label:"Central Statistics Office · Table 1",href:cso}}
          notes={chartNotes(
            ["A sector can account for most of the increase in demand while remaining a minority of total use."],
            ["Track whether consumption among other customers starts to grow at a similar pace."],
            ["Growth contribution divides the increase in data centre consumption by the increase in total metered consumption. Annual shares and totals come directly from Table 1."],
          )}/>
        <CardFrame title={globalTitle} table={outlook} legend={null}
          what="The IEA projects that data centres worldwide could use 950 TWh in 2030, close to twice its 2025 estimate. This would account for around 3% of global electricity demand."
          unitLabel="Worldwide electricity use · TWh per year · IEA 2026 outlook"
          source={{label:"IEA · Key Questions on Energy and AI",href:iea}}
          notes={chartNotes(
            ["Ireland’s concentration of data centres makes its national share unusually high. Applying it to other countries would overstate demand."],
            ["Grid connections, equipment availability and more efficient computing could shift the projection."],
            ["Only the two published endpoints are shown. The IEA covers all data centres and estimates electricity consumption globally. Ireland’s series covers metered customers in one country."],
          )}>
          <dl className="space-y-6 py-4">{outlook.map(r => (
            <div key={r.year}>
              <dt className="flex items-baseline justify-between gap-2 text-sm">{r.year} · {r.status}<span className="tabular-nums font-medium">{r.twh} TWh</span></dt>
              <dd className="mt-2 h-5 bg-surface-2 rounded-sm">
                <div className={r.status === "Estimate" ? "bg-accent h-full" : "border border-dashed border-accent bg-accent/10 h-full"} style={{width:r.twh / 10 + "%"}}/>
              </dd>
            </div>
          ))}</dl>
        </CardFrame>
      </div>
      <CardFrame title={agreements} table={deals} legend={null}
        what="How much generation could these contracts add? Microsoft backed a restart, while Meta, Amazon and Google supported upgrades to operating plants. Select a company to read the announcement."
        unitLabel="US · Planned additional or restored capacity in MW · Selected Constellation announcements through October 2026"
        source={{label:"Constellation · Q3 2026 update and individual announcements above",href:"https://www.sec.gov/Archives/edgar/data/1868275/000186827526000116/ceg-20261109991.htm"}}
        notes={chartNotes(
          ["A buyer can help keep existing generation online without adding an equivalent amount of new capacity."],
          ["Follow project approvals, restart milestones and eventual grid connection dates before counting electricity delivered."],
          ["Figures reflect the initial announcements. The bars show planned increases or restorations, which may change. MW measures power, while metered electricity is measured in GWh. These agreements do not measure customer consumption."],
        )}>
        <ul className="divide-y divide-line">{deals.map(d => (
          <li key={d.buyer} className="grid gap-2 py-4 sm:grid-cols-[8rem_1fr]">
            <div><a href={d.url} className="text-accent underline underline-offset-2 text-sm">{d.buyer}</a>
              <span className="text-xs text-ink-3 ml-2 sm:ml-0 sm:block">{d.announced}</span>
            </div>
            <div>
              <div className="flex justify-between text-sm gap-2"><span>{d.site} · {d.type}</span><span className="whitespace-nowrap tabular-nums">{d.mw} MW</span></div>
              <div className="h-2 bg-surface-2 mt-2 rounded-sm"><div className="h-full rounded-sm" style={{width:d.mw / 10 + "%",background:d.type === "Restart" ? green : blue}}/></div>
              <p className="text-xs leading-relaxed text-ink-2 mt-2">{d.note}</p>
            </div>
          </li>
        ))}</ul>
      </CardFrame>
      <Link href="/dashboards/energy/nuclear" className="text-sm text-accent hover:underline">View Constellation’s reported nuclear generation →</Link>
    </div>
  );
}
