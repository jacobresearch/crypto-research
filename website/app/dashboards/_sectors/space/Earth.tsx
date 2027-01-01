import Headline from "@/components/sector/DashboardHeadline";
import QuarterlyLinesCard, { type QuarterView } from "@/components/QuarterlyLinesCard";
import { chartNotes } from "@/lib/notes";
import { SPACE_CHARTS } from "@/lib/sectors/views";
import { planet, last, fiscalDate, percent, blue, orange, teal } from "@/lib/space";
import Sources from "./Sources";

const [orders, recurring, timing] = SPACE_CHARTS["earth-observation"];
const contracts = planet.flatMap(({end,rpo_k,cancel_k,backlog_k,within12,within24}) =>
  rpo_k == null || cancel_k == null || backlog_k == null || within12 == null || within24 == null ? [] :
    [{end,rpo_k,cancel_k,backlog_k,within12,within24}]);
const data = (read: (r: typeof contracts[number]) => number) =>
  contracts.map(r => ({quarter:r.end,value:read(r)}));
const latest = last(contracts);
const revision = planet.find(r => r.original)!;
const end = fiscalDate(latest.end);
const source = {label:"Planet Labs · " + end + " quarterly results",href:last(planet).url};
const balance: QuarterView[] = [
  {
    metric:"Contract value", unit:"usdMillions", exportUnit:"US$ millions", quarterlyDetail:true,
    unitLabel:"Planet · US$ millions at fiscal quarter end · Through " + end,
    series:[
      {name:"Total backlog",color:blue,strong:true,data:data(r => r.backlog_k/1000)},
      {name:"Remaining obligations",color:teal,dashed:true,data:data(r => r.rpo_k/1000)},
      {name:"Cancellable",color:orange,data:data(r => r.cancel_k/1000)},
    ],
  },
  {
    metric:"Cancellable share", unit:"percent", exportUnit:"%", quarterlyDetail:true,
    unitLabel:"Planet · Share of total backlog · Through " + end,
    series:[{name:"Cancellable",color:orange,data:data(r => percent(r.cancel_k,r.backlog_k))}],
  },
];
const acv: QuarterView[] = [{
  metric:"Recurring ACV", unit:"percent", exportUnit:"%", quarterlyDetail:true, ticks:[90,92,94,96,98,100],
  unitLabel:"Planet · Recurring share of annual contract value · 90–100% scale · Through " + end,
  series:[{name:"Recurring share",color:blue,data:planet.map(r => ({quarter:r.end,value:r.acv_pct}))}],
}];
const schedule: QuarterView[] = [{
  metric:"Expected recognition", unit:"percent", exportUnit:"% of RPO", quarterlyDetail:true,
  unitLabel:"Planet · Estimated cumulative share of remaining obligations · Through " + end,
  series:[
    {name:"Within 12 months",color:blue,data:data(r => r.within12)},
    {name:"Within 24 months",color:orange,data:data(r => r.within24)},
  ],
}];

export default function Earth() {
  return (
    <div className="space-y-7">
      <Headline label={"Earth observation · " + end} title="How much of Planet’s backlog is cancellable?" figures={[
        {label:"Total backlog",value:"$" + (latest.backlog_k/1000).toFixed(1) + "M",chart:orders},
        {label:"Cancellable share",value:percent(latest.cancel_k,latest.backlog_k).toFixed(1) + "%",chart:orders},
        {label:"Recurring share of annual contract value",value:last(planet).acv_pct + "%",chart:recurring},
      ]}/>
      <QuarterlyLinesCard title={orders} views={balance} source={source}
        what="At the end of October 2026, Planet had $715.4 million in remaining performance obligations and $62.7 million in cancellable contracts. Together they made up its $778.1 million backlog."
        notes={chartNotes(
          ["Backlog includes contracts customers can cancel. The remaining performance obligations (RPO) measure excludes this portion."],
          ["Compare the size of new contracts with the rate at which Planet delivers existing work. Both affect the quarter-end balance."],
          ["Planet reports in thousands of US dollars. We divide by 1,000 for millions and divide cancellable value by total backlog for its share. We use the revised January 2025 comparative and show both sources below."],
        )}/>
      <p className="text-sm text-ink-2">
        Planet originally reported <a className="underline" href={revision.url}>$498.458 million</a> in backlog for 31 January 2025.
        The chart uses the <a className="underline" href={revision.revised_source}>$503.749 million comparative</a> in the April release.
        The entire difference came from remaining performance obligations.
      </p>
      <div className="grid items-start gap-6 xl:grid-cols-2">
        <QuarterlyLinesCard title={recurring} views={acv} source={source}
          what="Recurring contracts represented 98% of annual contract value in October 2026, up from 94% in October 2023."
          notes={chartNotes(
            ["Annual contract value describes the mix of work on the books. Customers can still choose to leave when a contract expires."],
            ["Look for changes in the recurring share alongside changes in total contracted work."],
            ["We use Planet’s reported percentage of recurring annual contract value at each fiscal close. A renewal rate would require following the same contracts through expiry."],
          )}/>
        <QuarterlyLinesCard title={timing} views={schedule} source={source}
          what="Planet expected to recognise about 45% of remaining obligations within a year and another 22% in the second year. That leaves roughly a third beyond two years."
          notes={chartNotes(
            ["A long contract can lift backlog immediately while spreading revenue across many years."],
            ["A rising 12-month share means more of the remaining work is due soon. Check the dollar balance as well."],
            ["Each point shows management’s estimate at that date. The 24-month figure includes the first year. Subtract the 12-month share to isolate year two. The January 2025 timing estimate is as originally published."],
          )}/>
      </div>
      <Sources links={planet.slice().reverse().map(r => ({label:"Planet · " + fiscalDate(r.end),url:r.url}))}/>
    </div>
  );
}
