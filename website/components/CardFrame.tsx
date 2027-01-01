import CardActions from "./CardActions";
import ChartNotes, { type ChartNote } from "./ChartNotes";
import { chartId, type TableRow } from "@/lib/share";

const serif = { fontFamily: "var(--font-dm-serif), Georgia, serif" };

export type CardText = {
  title: string;
  /** The What: one or two sentences shown above the chart. */
  what: React.ReactNode;
  /** What the chart's vertical axis measures. */
  unitLabel: string;
  notes: ChartNote[];
  source: { label: string; href: string };
};

// The card every narrative chart sits in. Cards go two to a row, and an odd one
// out at the end takes the full width.
export default function CardFrame({
  title,
  what,
  unitLabel,
  notes,
  source,
  legend,
  table,
  children,
}: CardText & {
  legend: React.ReactNode;
  /** The chart's data, offered as a CSV download. */
  table?: TableRow[];
  children: React.ReactNode;
}) {
  const id = chartId(title);
  return (
    <article id={id} className="card chart-card p-5 sm:p-6 lg:last:odd:col-span-2 scroll-mt-32">
      <div className="flex items-start justify-between gap-3 mb-1">
        <h3 className="text-lg" style={serif}>
          <a href={`#${id}`} className="hover:text-accent transition-colors">
            {title}
          </a>
        </h3>
        <CardActions id={id} title={title} table={table} />
      </div>
      <p className="text-sm text-ink-2 leading-relaxed mb-4">{what}</p>

      <p className="text-xs text-ink-3 mb-2">{unitLabel}</p>
      <ChartNotes notes={notes} legend={legend}>
        {children}
      </ChartNotes>

      <p className="text-xs text-ink-3 mt-5">
        Source:{" "}
        <a className="underline" href={source.href}>
          {source.label}
        </a>
      </p>
      <p className="export-only text-xs text-ink-3 mt-2">jacobjoseph.net · Jacob Joseph, Market Intelligence</p>
    </article>
  );
}
