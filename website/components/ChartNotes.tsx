"use client";

import { useId, useState } from "react";

export type ChartNote = { label: string; points: string[] };

// The site's standard commentary under a chart: So what, Now what and Framework
// as buttons, closed until asked for. Clicking the chart opens the first one.
// (The What is the sentence each card shows next to its chart.)
export default function ChartNotes({
  notes,
  children,
  legend,
}: {
  notes: ChartNote[];
  /** The chart itself. */
  children: React.ReactNode;
  /** Anything that sits between the chart and the buttons. */
  legend?: React.ReactNode;
}) {
  const [open, setOpen] = useState<number | null>(null);
  const panelId = useId();

  // Leave the chart's own controls (mode buttons, range slider) alone.
  const onControl = (e: React.MouseEvent) =>
    (e.target as Element).closest("button, .recharts-brush") !== null;

  return (
    <>
      {/* Mouse shortcut only: the buttons below do the same for keyboard users. */}
      <div
        className="cursor-pointer"
        onClick={(e) => {
          if (!onControl(e)) setOpen((o) => o ?? 0);
        }}
        // Keeps a mouse click from drawing a focus ring; keyboard focus still shows one.
        onMouseDown={(e) => {
          if (!onControl(e)) e.preventDefault();
        }}
      >
        {children}
      </div>
      {legend}

      <div className="flex flex-wrap gap-2 mt-5" data-export-hide>
        {notes.map((note, i) => (
          <button
            key={note.label}
            type="button"
            aria-expanded={open === i}
            aria-controls={panelId}
            onClick={() => setOpen(open === i ? null : i)}
            className={`rounded-full border px-3 py-1.5 text-sm cursor-pointer transition-colors ${
              open === i
                ? "border-accent text-ink font-medium"
                : "border-line text-ink-2 hover:text-ink hover:border-ink-4"
            }`}
          >
            {note.label}
          </button>
        ))}
      </div>
      <div id={panelId} data-export-hide>
        {open !== null && (
          <ul className="list-disc pl-5 mt-4 space-y-2 text-sm text-ink-2 leading-relaxed">
            {notes[open].points.map((point) => (
              <li key={point}>{point}</li>
            ))}
          </ul>
        )}
      </div>
    </>
  );
}
