import Headline from "@/components/sector/DashboardHeadline";
import QuarterlyLinesCard, { type QuarterView } from "@/components/QuarterlyLinesCard";
import { chartNotes } from "@/lib/notes";
import { quarterName } from "@/lib/decks";
import { SPACE_CHARTS } from "@/lib/sectors/views";
import { iridium, starlink, annual, s1, last, points, percent, blue, orange } from "@/lib/space";
import Sources from "./Sources";

const [subscriptions, revenue, devices] = SPACE_CHARTS.connectivity;
const current = last(starlink);
const period = quarterName(current.q);
const source = {label:"SpaceX · " + period + " connectivity metrics",href:current.url};
const initial = annual.find(r => r.year === 2024)!.subscribers_m;
const growth = starlink.map((r,i) => ({
  q:r.q, adds:Number((r.subscribers - (starlink[i-1]?.subscribers ?? initial)).toFixed(1)),
}));
const network: QuarterView[] = [
  {
    metric:"Subscriptions", unit:"M", exportUnit:"million lines", quarterlyDetail:true,
    unitLabel:"Starlink · Million consumer subscriptions at quarter end · Through " + period,
    series:[{name:"Consumer subscriptions", color:blue, data:points(starlink,r => r.subscribers)}],
  },
  {
    metric:"Net additions", unit:"M", exportUnit:"million lines", quarterlyDetail:true,
    unitLabel:"Starlink · Approximate net additions in millions per quarter · Through " + period,
    series:[{name:"Net additions", color:blue, data:points(growth,r => r.adds)}],
  },
];
const results = starlink.flatMap(({q,consumer,enterprise,connectivity,arpu}) =>
  consumer == null || enterprise == null || connectivity == null || arpu == null ? [] : [{q,consumer,enterprise,connectivity,arpu}]);
const mix: QuarterView[] = [
  {
    metric:"Revenue", unit:"usdMillions", exportUnit:"US$ millions", quarterlyDetail:true,
    unitLabel:"SpaceX · US$ millions per quarter · Through " + period,
    series:[
      {name:"Consumer",color:blue,data:points(results,r => r.consumer)},
      {name:"Enterprise & government",color:orange,data:points(results,r => r.enterprise)},
    ],
  },
  {
    metric:"Consumer ARPU", unit:"usd", exportUnit:"US$ per month", quarterlyDetail:true,
    unitLabel:"Starlink · Average monthly revenue per consumer subscription · Through " + period,
    series:[{name:"Consumer ARPU",color:blue,data:points(results,r => r.arpu)}],
  },
];
const irm = last(iridium);
const commercial: QuarterView[] = [
  {
    metric:"Subscriptions", unit:"k", exportUnit:"thousand subscriptions", quarterlyDetail:true,
    unitLabel:"Iridium · Thousands of billable subscriptions · Through " + quarterName(irm.q),
    series:[
      {name:"Internet of Things",color:blue,data:points(iridium,r => r.iot_k)},
      {name:"Voice & data",color:orange,data:points(iridium,r => r.voice_k)},
    ],
  },
  {
    metric:"IoT ARPU", unit:"usd", exportUnit:"US$ per month", quarterlyDetail:true,
    unitLabel:"Iridium · Average monthly revenue per IoT subscription · Through " + quarterName(irm.q),
    series:[{name:"IoT ARPU",color:blue,data:points(iridium,r => r.iot_arpu)}],
  },
];

export default function Connectivity() {
  return (
    <div className="space-y-7">
      <Headline label={"Satellite connectivity · " + period} title="Who pays for connectivity from orbit?" figures={[
        {label:"Starlink subscriptions",value:current.subscribers + "M",chart:subscriptions},
        {label:"Enterprise & government share of SpaceX connectivity revenue",value:percent(last(results).enterprise,last(results).connectivity).toFixed(1) + "%",chart:revenue},
        {label:"Iridium IoT subscriptions",value:(irm.iot_k / 1000).toFixed(2) + "M",chart:devices},
      ]}/>
      <QuarterlyLinesCard title={subscriptions} views={network} source={source}
        what="Starlink added roughly 1.6 million consumer subscriptions in Q3 2026. The total nearly doubled in a year, from 7.2 million to 13.6 million."
        notes={chartNotes(
          ["A single business can pay for many connections. This measure counts service lines and includes direct business plans."],
          ["Compare net additions with monthly revenue per subscription to see how growth translates into sales."],
          ["The series excludes managed enterprise and government contracts. We subtract consecutive quarter-end counts rounded to 0.1 million, starting with 4.4 million in December 2024. The archive includes the prospectus and comparative quarterly tables."],
        )}/>
      <div className="grid items-start gap-6 xl:grid-cols-2">
        <QuarterlyLinesCard title={revenue} views={mix} source={source}
          what="Enterprise and government customers generated $2.13 billion of SpaceX’s $5.25 billion in Q3 connectivity revenue. Consumer revenue per subscription rose from $66 to $69 a month."
          notes={chartNotes(
            ["Consumer subscription growth explains only part of the business. Enterprise and government contracts make up a separate revenue stream."],
            ["Compare revenue growth across the two groups and track changes in consumer pricing and plan mix."],
            ["We use the three-month columns in SpaceX’s releases. The headline divides enterprise and government revenue by total connectivity revenue. SpaceX reports consumer average revenue per user (ARPU) separately."],
          )}/>
        <QuarterlyLinesCard title={devices} views={commercial}
          source={{label:"Iridium · " + quarterName(irm.q) + " billable subscribers",href:irm.url}}
          what="Iridium added 172,000 commercial Internet of Things subscriptions in the year to September 2026. Monthly revenue per IoT subscription fell from $7.95 to $7.63."
          notes={chartNotes(
            ["An equipment tracker can send small packets of data over a satellite link. Its economics differ from a household broadband connection."],
            ["Track device growth alongside average revenue per subscription to assess changes in customer mix."],
            ["We show two commercial categories from Iridium’s billable subscriber table. Government and commercial broadband subscriptions are excluded. Iridium reports monthly IoT ARPU in US dollars."],
          )}/>
      </div>
      <Sources links={[
        {label:"SpaceX · S-1/A",url:s1},
        ...starlink.slice(-2).map(r => ({label:"SpaceX · " + quarterName(r.q),url:r.url})),
        ...iridium.slice().reverse().map(r => ({label:"Iridium · " + quarterName(r.q),url:r.url})),
      ]}/>
    </div>
  );
}
