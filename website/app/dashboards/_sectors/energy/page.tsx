import QuarterlyLinesCard, { type QuarterView } from "@/components/QuarterlyLinesCard";
import StackedBarsCard from "@/components/StackedBarsCard";
import { quarterName } from "@/lib/decks";
import { chartNotes } from "@/lib/notes";
import { indicators, latest, megapack, period, points, quarters, slide, titles, type Quarter, type Transform } from "@/lib/energy";

const blue = "var(--chart-1)";
const orange = "var(--chart-2)";
const teal = "var(--chart-3)";
const serif = { fontFamily: "var(--font-dm-serif), Georgia, serif" };
const formats: Transform[] = ["Quarterly", "Trailing year"];
const gasAndWind = (["gas", "wind"] as const).flatMap(fuel =>
  formats.map((metric): QuarterView => ({
    group: fuel === "gas" ? "Gas" : "Wind & repowering",
    metric, unit: "GW", exportUnit: "GW", quarterlyDetail: true,
    unitLabel: `GE Vernova · GW · Through ${period}${metric === "Trailing year" ? " · Four-quarter sums" : ""}`,
    series: [
      { name: "Orders", color: blue, data: points(r => r[`${fuel}_orders_gw`], metric) },
      { name: "Sales", color: orange, data: points(r => r[`${fuel}_sales_gw`], metric) },
    ],
  }))
);

const grid = (["Backlog", "New orders"] as const).flatMap(group =>
  (["Quarterly", "Year-on-year growth"] as const).map((metric): QuarterView => {
    const read = (r: Quarter) => (group === "Backlog" ? r.grid_backlog_m : r.grid_orders_m) / 1000;
    const growth = metric === "Year-on-year growth";
    return {
      group, metric, exportUnit: growth ? "% YoY" : "US$ billions", unit: growth ? "percent" : "usdBillions", quarterlyDetail: true,
      unitLabel: `GE Vernova · ${growth ? "% YoY" : "US$ billions"} · Through ${period}`,
      series: [{name: group === "Backlog" ? "Quarter-end backlog" : "Orders during quarter", color: blue, data: points(read, metric)}],
    };
  })
);

const storage = [...formats, "Year-on-year growth" as const].map((metric): QuarterView => ({
  metric, exportUnit: metric === "Year-on-year growth" ? "% YoY" : "GWh", unit: metric === "Year-on-year growth" ? "percent" : "GWh", quarterlyDetail: true,
  unitLabel: `Tesla · ${metric === "Year-on-year growth" ? "% YoY" : "GWh"} · Through ${period}`,
  series: [{ name: "Storage deployed", color: teal, data: points(r => r.storage.gwh, metric) }],
}));

const factories = Object.entries(megapack.annual_gwh).sort((a, b) => b[1] - a[1]);
const total = factories.reduce((sum, [, capacity]) => sum + capacity, 0);
const update = {label: `Tesla · ${period} update`, href: latest.storage.url};

export default function PowerMarkets() {
  return (
    <div className="space-y-7">
      <div>
        <p className="text-xs uppercase tracking-wide text-accent font-medium mb-2">Power infrastructure · {period}</p>
        <h2 style={serif} className="text-2xl sm:text-3xl mb-4">How fast can supply catch up?</h2>
        <div className="grid gap-3 sm:grid-cols-3">
          {indicators.map(s => (
            <a key={s.href} href={s.href} className="card card-hover px-4 py-3 flex items-center justify-between sm:block gap-3">
              <span className="block text-sm text-ink-2">{s.label}</span>
              <span style={serif} className="block whitespace-nowrap tabular-nums text-xl sm:text-2xl sm:mt-1">{s.value}</span>
            </a>
          ))}
        </div>
      </div>
      <nav aria-label="Power infrastructure sections" className="flex flex-wrap gap-x-5 gap-y-2 text-sm text-accent">
        <a href="#generation">Turbines</a><a href="#grid">Grid equipment</a>
        <a href="#storage">Battery storage</a><a href="#sources">Sources</a>
      </nav>
      <section id="generation" className="scroll-mt-32">
        <QuarterlyLinesCard title={titles.generation} views={gasAndWind}
          what="GE Vernova took orders for 16.6 GW of gas turbines in Q3 2026, more than three times the 5.3 GW it sold. Wind showed the opposite pattern, with sales ahead of orders."
          source={{label: "GE Vernova · Q3 2026, slide 34", href: slide(latest.deck, "turbines")}}
          notes={chartNotes(
            ["A sustained gap between orders and sales suggests that turbine manufacturers could be a bottleneck for new power projects."],
            ["Switch to the trailing year to see whether the gap persists beyond a single large order. Watch for higher sales as factories expand."],
            ["Gigawatts describe the rated capacity of equipment ordered or sold. A sale can relate to an earlier order, and a turbine may enter service later. These are one supplier’s figures.",
             "The wind series includes repowering from Q2 2023. We use the revised Q1 2024 comparison from the Q1 2025 deck. Four-quarter sums use rounded quarterly figures."],
          )}/>
      </section>
      <div className="grid items-start gap-6 xl:grid-cols-2">
        <section id="grid" className="scroll-mt-32 min-w-0">
          <QuarterlyLinesCard title={titles.grid} views={grid}
            what={<>GE Vernova’s Electrification equipment backlog reached $42.2B. Its <a href="https://www.gevernova.com/sites/default/files/gev_webcast_pressrelease_10282026.pdf" className="underline">Q3 release</a> attributes $5B to Prolec GE, so acquisitions explain part of the increase.</>}
            source={{label: "GE Vernova · Q3 2026, slide 31", href: slide(latest.deck, "grid")}}
            notes={chartNotes(
              ["The equipment business covers transmission, grid integration, power conversion and storage. Its backlog gives a broader measure of equipment demand than transformer orders alone."],
              ["Watch new orders alongside the quarter-end balance. A rising balance can reflect longer delivery times as well as strong demand."],
              ["Backlog uses equipment remaining performance obligations. New orders cover the quarter. Both exclude services. Growth compares reported dollars with the same quarter a year earlier, including acquisitions."],
            )}/>
        </section>
        <section id="storage" className="scroll-mt-32 min-w-0">
          <QuarterlyLinesCard title={titles.storage} views={storage}
            what="Tesla deployed 13.7 GWh of batteries in Q3 2026, up from 12.5 GWh a year earlier. The trailing year smooths out the effect of timing on large projects."
            source={{...update, label: update.label + ", slide 5"}}
            notes={chartNotes(
              ["Storage can shift electricity from periods of abundant generation to hours of peak demand. GWh measures the energy a battery can hold. GW measures how quickly it can supply power."],
              ["Compare annual deployments with the prior year to see whether higher production capacity is reaching customers."],
              ["Tesla combines utility and residential deployments. We divide MWh by 1,000 through Q1 2024 and use reported GWh thereafter. Calculated growth and trailing totals use the published quarterly precision."],
            )}/>
        </section>
      </div>
      <StackedBarsCard title={titles.factories} legend={null} labelWidth="5rem" format={v => v + " GWh"}
        what={`Tesla lists ${total} GWh of annual Megapack manufacturing capacity across three sites. Texas is the largest. The deployment figures above also include Powerwall, so dividing them by this capacity would give a misleading utilisation rate.`}
        unitLabel={`Installed annual capacity · GWh per year · ${quarterName(megapack.period)}`}
        rows={factories.map(([label, value]) => ({label, total: value + " GWh", parts: [{name:"Megapack (GWh/year)", value, color:teal}]}))}
        source={{...update, label: update.label + ", slide 6"}}
        notes={chartNotes(
          ["Manufacturing capacity sets a potential production rate. Actual output depends on ramp-up, cell supply and downtime."],
          ["Look for disclosures of factory output and customer deliveries as production ramps up in Texas."],
          ["We sum Megapack sites Tesla lists in production. We exclude Powerwall, cell manufacturing and planned factories."],
        )}/>
      <section id="sources" className="scroll-mt-32">
        <h2 className="text-2xl" style={serif}>Investor presentations</h2>
        <p className="text-sm text-ink-2 max-w-2xl mt-2 mb-4">
          Reviewed through {period}. Each link opens the deck containing that quarter’s figures, sometimes in a comparison column. The first wind figure predates consistent reporting of repowering and is left blank.
        </p>
        <table className="w-full text-xs sm:text-sm text-right tabular-nums">
          <thead className="text-ink-3"><tr>{["Period", "Gas", "Wind", "Grid", "Storage"].map(h =>
            <th scope="col" className="first:text-left py-2 font-medium" key={h}>{h}</th>)}</tr></thead>
          <tbody>{quarters.slice().reverse().map(r => (
            <tr key={r.q} className="border-t border-line text-accent">
              <th scope="row" className="text-left text-ink font-normal py-2.5">{quarterName(r.q)}</th>
              <td><a className="underline" href={slide(r.deck,"turbines")}>GEV</a></td>
              <td>{r.wind_deck ? <a className="underline" href={slide(r.wind_deck,"turbines")}>GEV</a> : "—"}</td>
              <td><a className="underline" href={slide(r.deck,"grid")}>GEV</a></td>
              <td><a className="underline" href={r.storage.url}>Tesla</a></td>
            </tr>
          ))}</tbody>
        </table>
      </section>
    </div>
  );
}
