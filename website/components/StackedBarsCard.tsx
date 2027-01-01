import CardFrame, { type CardText } from "./CardFrame";

export type StackPart = { name: string; value: number; color: string };
export type StackRow = { label: string; parts: StackPart[]; total: string };

// One horizontal bar per row, split into coloured parts, scaled to the largest total.
// Plain HTML, so labels stay crisp; the parts are listed for screen readers.
export default function StackedBarsCard({
  rows,
  legend,
  format,
  labelWidth = "3.5rem",
  ...text
}: CardText & { rows: StackRow[]; legend: React.ReactNode; format: (v: number) => string; labelWidth?: string }) {
  const top = Math.max(...rows.map((r) => r.parts.reduce((s, p) => s + p.value, 0)));
  return (
    <CardFrame
      {...text}
      legend={legend}
      table={rows.flatMap((r) => r.parts.filter((p) => p.value > 0).map((p) => ({ row: r.label, part: p.name, value: p.value })))}
    >
      <div className="grid gap-x-2 text-xs" style={{ gridTemplateColumns: `${labelWidth} 1fr 4.5rem` }}>
        {rows.map((r) => (
          <div key={r.label} className="contents">
            <div className="py-[5px] text-ink-2 tabular-nums">{r.label}</div>
            <div
              className="my-[5px] flex rounded-sm overflow-hidden"
              role="img"
              aria-label={`${r.label}: ${r.parts.filter((p) => p.value > 0).map((p) => `${p.name} ${format(p.value)}`).join(", ")}`}
            >
              {r.parts
                .filter((p) => p.value > 0)
                .map((p) => (
                  <span
                    key={p.name}
                    title={`${p.name}: ${format(p.value)}`}
                    className="h-full"
                    style={{ width: `${(p.value / top) * 100}%`, backgroundColor: p.color }}
                  />
                ))}
            </div>
            <div className="py-[5px] text-right tabular-nums text-ink">{r.total}</div>
          </div>
        ))}
      </div>
    </CardFrame>
  );
}
