import QuarterlyLinesCard, { type QuarterView } from "@/components/QuarterlyLinesCard";
import { quarterEnd, quarterName, type DeckMetricsData } from "@/lib/decks";
import { exhibit, observations, previous, revenueSplit } from "@/lib/fintech/quarters";
import { fetchSignalMetadata } from "@/lib/market";
import { chartNotes } from "@/lib/notes";

const source = {label: "Robinhood and Schwab quarterly releases · view filings", href: "#fintech-sources"};
const names = ["Robinhood", "Charles Schwab"];
const colors = ["var(--chart-1)", "var(--chart-3)", "var(--chart-4)"];
const pct = (n:number) => n.toFixed(1) + "%";
const usd = (n:number) => "$" + n.toFixed(1) + "B";

function view(metric: string, labels: string[], rows: {q:string; values:number[]}[], unitLabel: string, dollars = false): QuarterView {
  return {
    metric, unit: dollars ? "usdBillions" : "percent",
    unitLabel: `${unitLabel} · ${quarterName(rows[0].q)} – ${quarterName(rows.at(-1)!.q)}`,
    series: labels.map((name,i) => ({
      name, color:colors[i], data: rows.map(({q,values}) => ({ quarter:quarterEnd(q), value:values[i] })),
    })),
  };
}

// Stop at gaps instead of drawing across an unreported quarter.
function continuous<T extends {q:string}>(rows:T[]) {
  let start = 0;
  for (let i=1;i<rows.length;i++) if (previous(rows[i].q) !== rows[i-1].q) start = i;
  return rows.slice(start);
}

export default async function Flows() {
  const signal = await fetchSignalMetadata<DeckMetricsData>("company_deck_metrics");
  const hood = observations(signal,"HOOD");
  const schw = observations(signal,"SCHW");
  const quarters = [...new Set([...Object.keys(hood.rows), ...Object.keys(schw.rows)])].sort();
  const flows = continuous(quarters.flatMap(q => {
    const a = hood.rows[q]?.net_deposits, b = schw.rows[q]?.net_new_assets;
    return a === undefined || b === undefined ? [] : [{q, values:[a,b]}];
  }));
  const rates = continuous(flows.flatMap(({q, values}) => {
    const a = hood.rows[previous(q)]?.total_platform_assets, b = schw.rows[previous(q)]?.total_client_assets;
    return a && b && a > 0 && b > 0 ? [{q, values:[100*values[0]/a,100*values[1]/b]}] : [];
  }));
  const mix = continuous(quarters.flatMap(q => {
    const values = hood.rows[q] && revenueSplit(hood.rows[q]);
    return values ? [{q, values}] : [];
  }));
  const latest = rates.at(-1);
  const latestFlows = flows.find(f => f.q === latest?.q);
  const last = mix.at(-1);
  const held = [...hood.held,...schw.held];
  const views: QuarterView[] = [];
  if (rates.length > 1) views.push(view("Share of opening assets",names,rates,"Net inflows / opening assets, %"));
  if (flows.length > 1) views.push(view("US dollars",names,flows,"Quarterly net inflows, US$ billions",true));
  return <section className="mb-10 scroll-mt-36" id="customer-flows">
    <h2 className="text-2xl font-serif mb-2">Customer flows and revenue mix</h2>
    <p className="text-sm text-ink-3 mb-5">Company disclosures · Last common quarter {latest ? quarterName(latest.q) : "unavailable"} · {signal?.companies?.HOOD || signal?.companies?.SCHW ? "Archive and deck feed" : "Checked archive only"}</p>
    {held.length > 0 && <p className="text-sm mb-4">Conflicting figures held back until the sources agree: {held.join(", ")}</p>}
    <div className="grid gap-5 items-start xl:grid-cols-2">
      {latest && latestFlows && views.length ? <QuarterlyLinesCard title="Who attracted more new money?"
        what={`In ${quarterName(latest.q)}, Schwab took in ${usd(latestFlows.values[1])} and Robinhood ${usd(latestFlows.values[0])}. Relative to opening assets, those flows were ${pct(latest.values[1])} and ${pct(latest.values[0])}, respectively.`}
        views={views} source={source}
        notes={chartNotes(
          ["The dollar view measures scale. The percentage view shows how much new money each firm attracted relative to its existing asset base."],
          ["Check whether inflows persist when market prices fall. Changes in asset values can also reflect acquisitions or market moves."],
          ["Robinhood reports net deposits. Schwab reports total net new assets, including items excluded from its core measure. The definitions differ.",
           "Divide quarterly flows by the previous quarter’s closing total platform assets or total client assets. No annualisation. Robinhood’s older custody measure is excluded."])}
        /> : <p>Waiting for consecutive quarters with comparable asset data.</p>}
      {last && mix.length > 1 ? <QuarterlyLinesCard title="How much does Robinhood earn from trading?"
        what={`Transactions accounted for ${pct(last.values[0])} of Robinhood’s net revenue in ${quarterName(last.q)}. Net interest contributed ${pct(last.values[1])} and other revenue ${pct(last.values[2])}.`}
        views={[view("Share of revenue",["Transactions","Net interest","Other"],mix,"Share of quarterly net revenue, %")]}
        source={{...source,label:"Robinhood quarterly releases · view filings"}}
        notes={chartNotes(
          ["A larger transaction share makes revenue more sensitive to changes in customer trading."],
          ["Compare the transaction share with the product volumes below. Different products earn different fees."],
          ["Each reported revenue category divided by total net revenues. Components must reconcile to the total within $1 million. Other revenue includes more than subscriptions."])}
        /> : <p>Waiting for a reconciled revenue breakdown.</p>}
    </div>
    <div className="mt-4 scroll-mt-36" id="fintech-sources">
      <h3 className="text-sm font-medium mb-2">Quarterly sources · SEC earnings releases</h3>
      {quarters.slice().reverse().map(q => <div className="inline-flex mr-4 mb-1 gap-2 text-xs text-ink-3" key={q}>
        {quarterName(q)}
        {([["HOOD",hood],["SCHW",schw]] as const).map(([ticker,co]) => {
          const href = co.rows[q] && exhibit(co.rows[q].file);
          return href && <a className="underline" key={ticker} href={href} aria-label={`${ticker} ${q} release`}>{ticker}</a>;
        })}
      </div>)}
    </div>
  </section>;
}
