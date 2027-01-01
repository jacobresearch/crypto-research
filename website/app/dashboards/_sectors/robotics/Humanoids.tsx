import CardFrame from "@/components/CardFrame";
import { chartNotes } from "@/lib/notes";

// What humanoid robot companies say they have built, sold and deployed, from their own news
// posts. market-terminal/app/depin_disclosures.py --set humanoids. Company claims, not counts.

type Observation = {
  value: number;
  unit: string;
  kind: string;
  approximate: boolean;
  as_of: string;
  period: string;
  published: string;
  url: string;
  title: string;
  confidence: string;
};
type Company = { name: string; metrics: Record<string, Observation[]> };
export type HumanoidDisclosuresData = { as_of: string; projects: Record<string, Company> };

const SHOWN: [string, string][] = [
  ["units_deployed", "Working at customers"],
  ["units_shipped", "Shipped"],
  ["units_produced", "Built"],
  ["units_ordered", "On order"],
  ["paying_customers", "Paying customers"],
  ["production_capacity", "Planned a year"],
];
const number = (o: Observation) =>
  `${o.approximate ? "~" : ""}${o.unit === "usd" ? "$" : ""}${o.value >= 1e6 ? `${(o.value / 1e6).toFixed(1)}M` : o.value.toLocaleString("en-GB")}`;
const when = (d: string) =>
  new Date(`${d.length === 7 ? `${d}-01` : d.slice(0, 10)}T00:00:00Z`).toLocaleDateString("en-GB", { month: "short", year: "numeric", timeZone: "UTC" });

export function HumanoidClaims({ data }: { data: HumanoidDisclosuresData | null }) {
  const companies = Object.entries(data?.projects ?? {})
    .map(([ticker, c]) => ({
      ticker,
      name: c.name,
      latest: SHOWN.map(([key, label]) => ({ key, label, o: (c.metrics[key] ?? []).at(-1) })).filter((r) => r.o),
    }))
    .filter((c) => c.latest.length > 0);
  // Shown only once the collector has kept a figure: until then the card stays off the page.
  if (!companies.length) return null;
  const deployed = companies.filter((c) => c.latest.some((r) => r.key === "units_deployed"));
  return (
    <CardFrame
      title="Humanoid robots: what the companies say"
      what={`${companies.length} humanoid makers state unit figures in their own news posts; ${deployed.length} give a number working at customers. None of these figures is independently checked.`}
      unitLabel="Each company's latest stated figure, with the month it refers to"
      legend={null}
      table={companies.flatMap((c) =>
        c.latest.map((r) => ({ company: c.name, figure: r.label, value: r.o!.value, approximate: r.o!.approximate, as_of: r.o!.as_of, kind: r.o!.kind, class: r.o!.confidence, post: r.o!.url })),
      )}
      notes={chartNotes(
        [
          "Humanoids get attention out of proportion to their numbers: factory robots are installed by the hundred thousand each year, humanoids are counted in pilots and first orders.",
          "A target or a planned production rate is marked F: it is a claim about the future, not a count.",
        ],
        ["Watch for the first company to report humanoids working at paying customers in its audited results, not just its news posts."],
        [
          "The companies' own news posts, read by Claude; a figure is kept only if the sentence it came from is in the post. Class C is a company's statement; F is a target or forecast.",
        ],
      )}
      source={{ label: "Company news posts", href: "https://www.agilityrobotics.com/press-releases" }}
    >
      <div className="overflow-x-auto -mx-1">
        <table className="w-full text-sm tabular-nums">
          <tbody>
            {companies.map((c) =>
              c.latest.map((r, i) => (
                <tr key={`${c.ticker}-${r.key}`} className="border-b border-line/60 align-top">
                  <td className="py-2 px-1 text-ink">{i === 0 ? c.name : ""}</td>
                  <td className="py-2 px-1 text-ink-2">{r.label}</td>
                  <td className="py-2 px-1 text-right">{number(r.o!)}</td>
                  <td className="py-2 px-1 text-right text-xs text-ink-3">
                    <a className="underline" href={r.o!.url}>
                      {when(r.o!.as_of)}
                    </a>{" "}
                    · {r.o!.confidence}
                  </td>
                </tr>
              )),
            )}
          </tbody>
        </table>
      </div>
    </CardFrame>
  );
}
