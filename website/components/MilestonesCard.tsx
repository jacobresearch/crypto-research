import CardFrame, { type CardText } from "./CardFrame";

export type Milestone = {
  /** YYYY-MM-DD */
  date: string;
  label: string;
  /** Where it was disclosed, shown under the label. */
  note: string;
  href: string;
};

const DAY_MS = 86_400_000;
const daysBetween = (a: string, b: string) => Math.round((Date.parse(b) - Date.parse(a)) / DAY_MS);
const longDay = (iso: string) =>
  new Date(`${iso}T00:00:00Z`).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" });

// Disclosed milestones on a line spaced by time, with the days each step took.
export default function MilestonesCard({ milestones, ...text }: CardText & { milestones: Milestone[] }) {
  const first = milestones[0].date;
  const span = daysBetween(first, milestones[milestones.length - 1].date) || 1;
  const at = (d: string) => (daysBetween(first, d) / span) * 100;

  return (
    <CardFrame
      table={milestones.map((m) => ({ date: m.date, milestone: m.label, disclosed_by: m.note, link: m.href }))} {...text} legend={null}>
      <div className="px-2 pt-10 pb-4">
        <div className="relative h-px bg-line">
          {milestones.slice(1).map((m, i) => (
            <div
              key={m.date}
              className="absolute -top-7 text-center text-xs text-ink-3 tabular-nums"
              style={{ left: `${at(milestones[i].date)}%`, width: `${at(m.date) - at(milestones[i].date)}%` }}
            >
              {daysBetween(milestones[i].date, m.date)} days
            </div>
          ))}
          {milestones.map((m, i) => (
            <span
              key={m.date}
              className={`absolute -top-[5px] w-[11px] h-[11px] rounded-full ${i === milestones.length - 1 ? "bg-accent" : "bg-ink-2"}`}
              style={{ left: `calc(${at(m.date)}% - 5px)` }}
            />
          ))}
        </div>
      </div>
      <ol className="grid gap-3 sm:grid-cols-2 mt-4">
        {milestones.map((m, i) => (
          <li key={m.date} className="border-t border-line pt-2">
            <p className={`text-lg tabular-nums ${i === milestones.length - 1 ? "text-accent" : "text-ink"}`}>{m.label}</p>
            <p className="text-xs text-ink-3">
              {longDay(m.date)} ·{" "}
              <a className="underline" href={m.href}>
                {m.note}
              </a>
            </p>
          </li>
        ))}
      </ol>
    </CardFrame>
  );
}
