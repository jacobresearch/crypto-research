"use client";

import { useState } from "react";

/** Which series is picked out: pointing at one previews it, clicking keeps it. */
export function useSeriesFocus() {
  const [hovered, setHovered] = useState<string | null>(null);
  const [pinned, setPinned] = useState<string | null>(null);
  return { name: hovered ?? pinned, pinned, setHovered, setPinned };
}

export default function SeriesLegend({
  items,
  focus,
}: {
  items: { name: string; color: string; value?: string }[];
  focus: ReturnType<typeof useSeriesFocus>;
}) {
  return (
    <ul className="flex flex-wrap gap-x-4 gap-y-1 mt-3 text-xs">
      {items.map(({ name, color, value }) => (
        <li key={name}>
          <button
            type="button"
            aria-pressed={focus.pinned === name}
            onClick={() => focus.setPinned((p) => (p === name ? null : name))}
            onMouseEnter={() => focus.setHovered(name)}
            onMouseLeave={() => focus.setHovered(null)}
            className={`flex items-center gap-1.5 py-1 cursor-pointer ${
              focus.name && focus.name !== name ? "text-ink-3" : "text-ink-2"
            } ${focus.pinned === name ? "underline underline-offset-4" : ""}`}
          >
            <span className="w-3 h-[3px] rounded-full" style={{ backgroundColor: color }} />
            {name}
            {value && <span className="font-medium text-ink tabular-nums">{value}</span>}
          </button>
        </li>
      ))}
    </ul>
  );
}
