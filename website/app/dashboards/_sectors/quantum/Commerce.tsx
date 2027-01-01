import CardFrame from "@/components/CardFrame";
import QuarterlyLinesCard, { type QuarterView } from "@/components/QuarterlyLinesCard";
import { quarterEnd, quarterName } from "@/lib/decks";
import { chartNotes } from "@/lib/notes";
import production from "@/lib/quantum/production.json";
import history from "@/lib/quantum/history.json";
import { QUANTUM_CHARTS } from "@/lib/sectors/views";

const [adoptionTitle, revenueTitle, ordersTitle, contractsTitle] = QUANTUM_CHARTS.commercialisation;
type Ticker = keyof typeof history;
type Row = { file: string; revenue: number; bookings?: number; rpo?: number; backlog?: number };
const archive: Record<Ticker, Record<string, Row>> = history;
const issuers = {
  IONQ: { name: "IonQ", cik: 1824920, color: "var(--chart-1)" },
  QBTS: { name: "D-Wave", cik: 1907982, color: "var(--chart-2)" },
  RGTI: { name: "Rigetti", cik: 1838359, color: "var(--chart-3)" },
  QUBT: { name: "Quantum Computing Inc.", cik: 1758009, color: "var(--chart-7)" },
};
const tickers = Object.keys(issuers) as Ticker[];
const quarters = [...new Set(tickers.flatMap(t => Object.keys(archive[t])))].sort();
const latest = quarters[quarters.length - 1];
const source = {label: "Quarterly releases filed with the SEC", href: "#quarterly-sources"};
const millions = (bn: number) => Number((bn * 1000).toFixed(3));
const usd = (bn: number) => "$" + millions(bn).toLocaleString("en-US", { maximumFractionDigits: 3 }) + "M";

function release(ticker: Ticker, q: string) {
  return exhibit(ticker, archive[ticker][q].file);
}

function exhibit(ticker: Ticker, file: string) {
  const parts = file.match(/8-K_(\d{10}-\d{2}-\d{6})_(.+)$/);
  if (!parts) throw new Error("Invalid SEC exhibit reference " + file);
  return `https://www.sec.gov/Archives/edgar/data/${issuers[ticker].cik}/${parts[1].replaceAll("-", "")}/${parts[2]}`;
}

function series(t: Ticker, metric: "revenue" | "bookings", periods: string[]) {
  return periods.flatMap(q => {
    const amount = archive[t][q]?.[metric];
    return amount === undefined ? [] : [{ quarter: quarterEnd(q), value: millions(amount) }];
  });
}

const views: QuarterView[] = ["All four", "Excluding IonQ", ...tickers.map(t => issuers[t].name)].flatMap(metric =>
  ["Since 2023", "Last 8 quarters"].map((group): QuarterView => {
    const periods = group === "Since 2023" ? quarters : quarters.slice(-8);
    const included = tickers.filter(t => metric === "All four" || (metric === "Excluding IonQ" ? t !== "IONQ" : issuers[t].name === metric));
    return {
      metric, group, unit: "usdMillions", quarterlyDetail: true,
      unitLabel: "Consolidated revenue · US$ millions · Through " + quarterName(latest),
      series: included.map(t => ({ ...issuers[t], data: series(t, "revenue", periods) })),
    };
  })
);
const booked = quarters.filter(q => archive.QBTS[q]?.bookings !== undefined);
const contracts = [
  { ticker: "IONQ", key: "rpo", label: "Remaining performance obligations" },
  { ticker: "QBTS", key: "rpo", label: "Remaining performance obligations" },
  { ticker: "QUBT", key: "backlog", label: "Contract backlog · approximate" },
] as const;
const balances = contracts.flatMap(({ticker, key, label}) => quarters.flatMap(q => {
  const amount = archive[ticker][q]?.[key];
  return amount === undefined ? [] : [{ company: issuers[ticker].name, measure: label, period: quarterName(q), usd_m: millions(amount), source: release(ticker, q) }];
}));

export default function Commerce() {
  return (
    <div className="space-y-6">
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {tickers.map(t => {
          const current = archive[t][latest]?.revenue;
          const prior = archive[t][Number(latest.slice(0,4)) - 1 + latest.slice(4)]?.revenue;
          const change = current !== undefined && prior ? (current / prior - 1) * 100 : null;
          return (
            <div key={t} className="border-t border-line pt-3">
              <p className="text-sm font-medium">{t === "QUBT" ? "QCi (QUBT)" : issuers[t].name}</p>
              <p className="text-xs text-ink-3 mt-1">{quarterName(latest)} revenue</p>
              {current === undefined ? <p>—</p> :
                <a href={release(t,latest)} className="block text-xl sm:text-2xl tabular-nums mt-1 hover:text-accent">{usd(current)}</a>}
              {change !== null && <p className="text-sm tabular-nums text-ink-2">{change > 0 && "+"}{change.toLocaleString("en-US", {minimumFractionDigits:1, maximumFractionDigits:1})}% YoY</p>}
            </div>
          );
        })}
      </div>
      <CardFrame title={adoptionTitle} table={production.periods} legend={null}
        what="How much of D-Wave’s quantum cloud business comes from applications that customers use in day-to-day operations? The share rose by 27.5 percentage points in a year."
        unitLabel="Production applications as a share of quantum computing as a service (QCaaS) revenue · First half"
        source={{label: "D-Wave Q2 2026 investor presentation · slide 6", href: exhibit("QBTS", production.file)}}
        notes={chartNotes(
          ["Cloud revenue from production applications increased in dollars as well as in share. The figures exclude system sales."],
          ["Look for customers expanding from one production application to a second."],
          ["Each bar spans 100% of that half’s QCaaS revenue. D-Wave supplies the percentages and rounded dollar amounts. Dividing rounded figures can produce a different share."],
        )}>
        <div className="grid gap-4 md:grid-cols-2 md:gap-10">
          <dl className="space-y-4">
            {production.periods.map(p => (
              <div key={p.half} className="text-sm tabular-nums">
                <dt className="text-ink-3">{p.half}</dt>
                <dd>
                  <div className="flex justify-between items-baseline"><span className="text-xl">{p.share_pct}%</span>
                    <span className="text-ink-2">${p.revenue_usd_m}M</span></div>
                  <div className="rounded-sm bg-surface-2 h-3 mt-1">
                    <div className="bg-accent h-full rounded-sm" style={{width: p.share_pct + "%"}} />
                  </div>
                </dd>
              </div>
            ))}
          </dl>
          <div className="text-sm leading-relaxed text-ink-2">
            <p className="mb-3">D-Wave reported revenue from more than 100 customers in Q3 2026. Commercial enterprises made up 48% of that group. One example is NTT DOCOMO, which deployed a second hybrid quantum application to reduce signalling traffic on its mobile network.</p>
            <a className="underline" href={release("QBTS","2026-Q2")}>First-half figures</a> · <a className="underline" href={release("QBTS","2026-Q3")}>Q3 customer update</a>
          </div>
        </div>
      </CardFrame>
      <QuarterlyLinesCard title={revenueTitle} views={views} source={source}
        what="Acquisitions changed the comparison. IonQ’s Q3 2026 sales included $83.5M from SkyWater Foundry Services. Quantum Computing Inc. also gained revenue from acquired photonics and packaging businesses."
        notes={chartNotes(
          ["Company revenue includes foundry work, services and hardware. Using it as a proxy for quantum computer sales overstates demand for systems."],
          ["Select a single company to see changes on its own scale. Check whether orders turn into repeat sales after delivery."],
          ["Each point covers three months. The percentage above compares the latest quarter with the same quarter a year earlier, calculated from reported totals without adjusting for acquisitions. Quantum Computing Inc. coverage begins in Q3 2025."],
        )} />
      <div className="grid gap-6 items-start lg:grid-cols-2">
        <QuarterlyLinesCard title={ordersTitle} source={source}
          what="D-Wave booked $33.4M of business in Q1 2026 and recognised $2.858M of revenue. Orders can arrive well before delivery."
          views={[{
            metric:"D-Wave", unit:"usdMillions", quarterlyDetail: true, unitLabel:"US$ millions per quarter · Q1 2025 to Q3 2026",
            series:[
              { name:"Bookings", color:"var(--chart-1)", data:series("QBTS","bookings",booked) },
              { name:"Revenue", color:"var(--chart-2)", data:series("QBTS","revenue",booked) },
            ],
          }]}
          notes={chartNotes(
            ["A large system order can dominate one quarter’s bookings. Revenue in that period may relate to earlier orders."],
            ["Look for installation, customer acceptance and subsequent service revenue."],
            ["Bookings follow D-Wave’s definition. Dividing revenue by same-quarter bookings would mix different contracts."],
          )}/>
        <CardFrame title={contractsTitle} table={balances} legend={null} source={source}
          what="D-Wave’s remaining performance obligations fell in each of the last two quarters. Quantum Computing Inc. reports a separate measure of contract backlog."
          unitLabel="US$ millions at quarter end · 2026"
          notes={chartNotes(
            ["Contracted work gives a sense of future activity. Delivery terms and cancellation rights affect how much becomes revenue."],
            ["Look for changes in expected delivery dates and the portion due within twelve months."],
            ["Remaining performance obligations measure transaction price allocated to unfulfilled obligations. Backlog follows the issuer’s definition. Figures are kept separate. A dash means no checked value."],
          )}>
          {contracts.map(({ticker, label, key}) => (
            <div className="border-t border-line py-4" key={ticker}>
              <p className="text-sm font-medium">{issuers[ticker].name}</p>
              <p className="text-xs text-ink-3">{label}</p>
              <dl className="grid grid-cols-3 mt-3 tabular-nums text-sm">
                {["2026-Q1","2026-Q2","2026-Q3"].map(q => {
                  const value = archive[ticker][q]?.[key];
                  return <div key={q}><dt className="text-ink-3 text-xs">{q.slice(5)}</dt>
                    <dd>{value === undefined ? "—" : <a className="text-accent hover:underline" href={release(ticker,q)}>{usd(value)}</a>}</dd></div>;
                })}
              </dl>
            </div>
          ))}
        </CardFrame>
      </div>
      <details id="quarterly-sources" className="scroll-mt-32 border-y border-line py-4 text-sm">
        <summary className="cursor-pointer font-medium">Quarterly sources and revenue · US$ millions</summary>
        <p className="mt-3 text-ink-2">Each value links to the original earnings release. This archive runs through {quarterName(latest)}. Dashes mark gaps in coverage.</p>
        <div className="overflow-x-auto mt-3">
          <table className="text-right tabular-nums w-full whitespace-nowrap text-xs">
            <thead><tr><th scope="col" className="text-left">Quarter</th>{tickers.map(t => <th scope="col" key={t} className="px-2">{t}</th>)}</tr></thead>
            <tbody>{quarters.slice().reverse().map(q => <tr key={q} className="border-t border-line">
              <th scope="row" className="font-normal text-left py-2">{quarterName(q)}</th>
              {tickers.map(t => <td className="px-2" key={t}>{archive[t][q] ?
                <a href={release(t,q)} className="text-accent underline">{usd(archive[t][q].revenue)}</a> : "—"}</td>)}
            </tr>)}</tbody>
          </table>
        </div>
      </details>
    </div>
  );
}
