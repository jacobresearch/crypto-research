import Headline from "@/components/sector/DashboardHeadline";
import QuarterlyLinesCard, { type QuarterView } from "@/components/QuarterlyLinesCard";
import StackedBarsCard from "@/components/StackedBarsCard";
import CardFrame from "@/components/CardFrame";
import { chartNotes } from "@/lib/notes";
import { quarterName } from "@/lib/decks";
import { SPACE_CHARTS } from "@/lib/sectors/views";
import { rocket, starlink, annual, s1, nine, last, points, percent, blue, orange, teal } from "@/lib/space";
import Sources from "./Sources";

const [backlog, falcon, activity] = SPACE_CHARTS.launch;
const latest = last(rocket);
const slide = "https://investors.rocketlabcorp.com/static-files/211ee3e7-2c43-4f30-bca9-f7b8969a8ff3#page=6";
const book: QuarterView[] = [
  {
    metric:"Backlog", unit:"usdMillions", exportUnit:"US$ millions", quarterlyDetail:true,
    unitLabel:"Rocket Lab · US$ millions at quarter end · Through " + quarterName(latest.q),
    series:[
      {name:"Launch services", color:blue, data:points(rocket, r => r.launch)},
      {name:"Space systems", color:orange, data:points(rocket, r => r.systems)},
      {name:"Total", color:teal, dashed:true, data:points(rocket, r => r.total)},
    ],
  },
  {
    metric:"Share of backlog", unit:"percent", exportUnit:"%", quarterlyDetail:true,
    unitLabel:"Rocket Lab · Share of reported total · Through " + quarterName(latest.q),
    series:[
      {name:"Launch services", color:blue, data:points(rocket, r => percent(r.launch, r.total))},
      {name:"Space systems", color:orange, data:points(rocket, r => percent(r.systems, r.total))},
    ],
  },
];
const metrics = [
  ["launches","Total launches"], ["customer","Customer"], ["internal","Internal"], ["mass","Tonnes to orbit"],
] as const;
const [prior, current] = nine;
// The January–September table comes from the third-quarter release, not the latest one.
const nineMonths = starlink.find(r => r.q === current.year + "-Q3")!;
const nineSource = {label:"SpaceX · " + quarterName(nineMonths.q) + " operating metrics",href:nineMonths.url};

export default function Launch() {
  return (
    <div className="space-y-7">
      <Headline label={"Launch & spacecraft · " + quarterName(latest.q)} title="What drove Rocket Lab’s order book past $3 billion?" figures={[
        {label:"Rocket Lab backlog", value:"$" + (latest.total / 1000).toFixed(2) + "B", chart:backlog},
        {label:"Launch share of backlog", value:percent(latest.launch, latest.total).toFixed(1) + "%", chart:backlog},
        {label:"SpaceX launches · Jan–Sep", value:String(current.launches), chart:activity},
      ]}/>
      <QuarterlyLinesCard title={backlog} views={book}
        what={<>The launch segment accounted for $908 million of the $1.22 billion increase in Q3 2026. For the first time in this series, launch services overtook spacecraft and components in the <a href={latest.url} className="underline">reported backlog</a>.</>}
        source={{label:"Rocket Lab · Q3 2026 investor presentation, slide 6 · Launch backlog",href:slide}}
        notes={chartNotes(
          ["Launch contracts depend on flight schedules. Space systems include hardware that Rocket Lab can deliver to customers flying on other rockets."],
          ["Compare changes in each segment with delivery schedules. A large contract can move the mix for several quarters."],
          ["The quarterly filings in the source archive provide the two segments and total. Each share divides segment backlog by the reported total. Rounding can leave a small difference. The change reflects orders, deliveries and contract adjustments."],
        )}/>
      <div className="grid items-start gap-6 xl:grid-cols-2">
        <StackedBarsCard title={falcon} unitLabel="SpaceX · Falcon flights per year · 2023–2025"
          what="Internal flights accounted for 122 of 165 Falcon launches in 2025. Outside customers flew two fewer primary missions than in 2024."
          source={{label:"SpaceX · S-1/A · Falcon launches", href:s1}}
          legend={<div className="flex gap-5 text-xs">{["Customer","Internal"].map((name,i) =>
            <span key={name}><span className="inline-block size-2.5 mr-2" style={{background:i ? orange : blue}}/>{name}</span>)}</div>}
          rows={annual.map(r => ({label:String(r.year), total:String(r.falcon), parts:[
            {name:"Customer",value:r.customer,color:blue}, {name:"Internal",value:r.internal,color:orange},
          ]}))} format={v => v + " flights"}
          notes={chartNotes(
            ["An internal mission can expand SpaceX’s network without generating a sale to an outside launch customer."],
            ["Track customer missions separately when assessing demand for launch services."],
            ["SpaceX classifies flights by the primary payload. These calendar-year counts cover Falcon only and exclude Starship."],
          )}/>
        <CardFrame title={activity} unitLabel="SpaceX · January–September · All launches and metric tonnes"
          what="SpaceX flew 15 fewer missions in the first nine months of 2026 than a year earlier. Mass delivered to orbit fell more slowly than flight count."
          source={nineSource}
          legend={null} table={nine.map(({year,mass,...row}) => ({period:"Jan–Sep " + year,...row,tonnes_to_orbit:mass}))}
          notes={chartNotes(
            ["Mass to orbit helps distinguish a shift in payload size from a change in launch frequency."],
            ["Watch whether customer flights and internal deployment move together."],
            ["We compare the two nine-month columns for the full fleet. Change equals the current value divided by the previous value, less one. The annual Falcon series has a narrower scope."],
          )}>
          <table className="w-full tabular-nums text-right text-xs sm:text-sm">
            <thead><tr><th className="text-left">Measure</th><th>{prior.year}</th><th>{current.year}</th><th>Change</th></tr></thead>
            <tbody>{metrics.map(([key,label]) => <tr key={key} className="border-t border-line">
              <th scope="row" className="text-left py-2 font-normal">{label}</th>
              <td>{prior[key].toLocaleString("en-GB")}</td><td>{current[key].toLocaleString("en-GB")}</td>
              <td>{percent(current[key]-prior[key],prior[key]).toFixed(1)}%</td>
            </tr>)}</tbody>
          </table>
        </CardFrame>
      </div>
      <Sources links={[
        {label:"SpaceX · S-1/A",url:s1}, {label:"SpaceX · " + quarterName(nineMonths.q),url:nineMonths.url},
        {label:"Rocket Lab · Q3 2026 slides",url:slide},
        ...rocket.slice().reverse().map(r => ({label:"Rocket Lab · " + quarterName(r.q),url:r.url})),
      ]}/>
    </div>
  );
}
