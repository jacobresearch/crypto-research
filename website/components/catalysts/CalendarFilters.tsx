"use client";

import { useMemo, useState } from "react";
import CatalystList from "./CatalystList";
import type { Catalyst, CatalystKind } from "@/lib/catalysts";
import { KIND_LABELS } from "@/lib/catalysts";
import { categories } from "@/lib/categories";

const chip = (on: boolean) =>
  `shrink-0 whitespace-nowrap rounded-full border px-3 py-1 text-xs transition-colors ${
    on ? "border-accent bg-accent text-white" : "border-line text-ink-2 hover:text-ink hover:border-ink-4"
  }`;

// Filters for the Calendar page: by kind of catalyst and by sector.
export default function CalendarFilters({ events }: { events: Catalyst[] }) {
  const [kind, setKind] = useState<CatalystKind | "">("");
  const [sector, setSector] = useState("");
  const kinds = useMemo(() => (Object.keys(KIND_LABELS) as CatalystKind[]).filter((k) => events.some((e) => e.kind === k)), [events]);
  const sectors = useMemo(() => categories.filter((c) => events.some((e) => e.sectors.includes(c.slug))), [events]);
  const shown = events.filter((e) => (!kind || e.kind === kind) && (!sector || e.sectors.includes(sector)));
  return (
    <>
      <div className="flex gap-2 overflow-x-auto [scrollbar-width:none] lg:flex-wrap mb-3" role="group" aria-label="Kind">
        <button type="button" className={chip(kind === "")} onClick={() => setKind("")}>All kinds</button>
        {kinds.map((k) => (
          <button key={k} type="button" className={chip(kind === k)} onClick={() => setKind(k)}>{KIND_LABELS[k]}</button>
        ))}
      </div>
      <div className="flex gap-2 overflow-x-auto [scrollbar-width:none] lg:flex-wrap mb-8" role="group" aria-label="Sector">
        <button type="button" className={chip(sector === "")} onClick={() => setSector("")}>All sectors</button>
        {sectors.map((c) => (
          <button key={c.slug} type="button" className={chip(sector === c.slug)} onClick={() => setSector(c.slug)}>{c.name}</button>
        ))}
      </div>
      {shown.length ? (
        <CatalystList events={shown} />
      ) : (
        <p className="border border-dashed border-line px-8 py-12 text-center text-sm text-ink-3">No confirmed dates for this filter yet.</p>
      )}
    </>
  );
}
