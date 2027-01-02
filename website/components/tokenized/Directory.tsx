"use client";

import Link from "next/link";
import { useState } from "react";
import type { Company } from "@/lib/tokenizedEquities";
import { TOKENIZED_EQUITIES_HREF as BASE } from "@/lib/sectors/views";

const chip = (on: boolean) =>
  `shrink-0 whitespace-nowrap rounded-full border px-3 py-1 text-xs transition-colors ${
    on ? "border-accent bg-accent text-white" : "border-line text-ink-2 hover:text-ink hover:border-ink-4"
  }`;

// Company directory with filters by group, value-chain layer and token model.
export default function Directory({
  companies,
  groups,
  layers,
  models,
}: {
  companies: Company[];
  groups: string[];
  layers: string[];
  models: string[];
}) {
  const [group, setGroup] = useState("");
  const [layer, setLayer] = useState("");
  const [model, setModel] = useState("");
  const shown = companies.filter(
    (c) => (!group || c.group === group) && (!layer || c.layers.includes(layer)) && (!model || c.models.includes(model)),
  );
  const row = (label: string, items: string[], value: string, set: (v: string) => void) => (
    <div className="flex gap-2 overflow-x-auto [scrollbar-width:none] lg:flex-wrap mb-3" role="group" aria-label={label}>
      <button type="button" className={chip(value === "")} onClick={() => set("")}>
        All {label.toLowerCase()}
      </button>
      {items.map((i) => (
        <button key={i} type="button" className={chip(value === i)} onClick={() => set(value === i ? "" : i)}>
          {i}
        </button>
      ))}
    </div>
  );
  return (
    <>
      {row("Groups", groups, group, setGroup)}
      {row("Layers", layers, layer, setLayer)}
      {row("Models", models, model, setModel)}
      <p className="text-xs text-ink-3 mt-4 mb-3">{shown.length} companies</p>
      <div className="grid gap-px bg-line border border-line sm:grid-cols-2">
        {shown.map((c) => (
          <Link key={c.slug} href={`${BASE}/${c.slug}`} className="bg-bg p-5 hover:bg-surface transition-colors">
            <p className="text-[11px] uppercase tracking-[0.12em] text-ink-4 mb-1">{c.group}</p>
            <p className="text-base font-medium text-ink mb-1">{c.name}</p>
            <p className="text-xs text-ink-3 mb-2">{c.layers.join(" · ")}</p>
            <p className="text-sm text-ink-2 leading-relaxed line-clamp-3">{c.summary}</p>
          </Link>
        ))}
      </div>
    </>
  );
}
