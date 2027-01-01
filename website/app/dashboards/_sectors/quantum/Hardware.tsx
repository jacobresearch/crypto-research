"use client";

import { useState } from "react";
import CardFrame from "@/components/CardFrame";
import MilestonesCard from "@/components/MilestonesCard";
import { chartNotes } from "@/lib/notes";
import { milestones, roadmap, rigettiLaunch, rigettiResults } from "@/lib/quantum/hardware";
import { QUANTUM_CHARTS } from "@/lib/sectors/views";

const [timelineTitle, rigettiTitle, targetsTitle] = QUANTUM_CHARTS.hardware;
const architectures = ["All", ...new Set(milestones.map(m => m.architecture))];
const years = [...new Set(milestones.map(m => m.year))].sort();

export default function Hardware() {
  const [architecture, setArchitecture] = useState("All");
  const [selected, setSelected] = useState("Cepheus");
  const visible = milestones.filter(m => architecture === "All" || m.architecture === architecture);
  const active = visible.find(m => m.system === selected) ?? visible[0];
  const companies = [...new Set(visible.map(m => m.company))];

  return (
    <div className="space-y-6">
      <CardFrame
        title={timelineTitle}
        what="Select a processor to see what its maker demonstrated. The same qubit count can describe very different machines, from programmable chips to specialised annealers."
        unitLabel="Selected disclosures by year · Through November 2026"
        legend={null}
        table={visible.map(m => ({ ...m }))}
        source={{label: active.company + " · " + active.system + " disclosure", href: active.source}}
        notes={chartNotes(
          ["A physical qubit is a hardware resource. A logical qubit can use several physical qubits to protect information against errors."],
          ["Track whether a larger device maintains gate quality and whether customers can run workloads on it."],
          ["Each entry marks a disclosure year. Blank years mean no event was selected. IonQ’s algorithmic qubits describe benchmark results. Photonic modes, atoms and annealing qubits have distinct meanings."],
        )}
      >
        <div className="mb-5 flex flex-wrap gap-2" role="group" aria-label="Architecture">
          {architectures.map(a => (
            <button key={a} type="button" aria-pressed={a === architecture}
              onClick={() => setArchitecture(a)}
              className={`cursor-pointer rounded-full border px-3 py-1.5 text-xs ${a === architecture ? "border-accent bg-accent/10 text-accent" : "border-line text-ink-2 hover:border-accent"}`}>
              {a}
            </button>
          ))}
        </div>
        <div className="hidden md:grid grid-cols-6 text-center text-xs tabular-nums text-ink-3 pb-2">
          <span className="text-left">Company</span>
          {years.map(year => <span key={year}>{year}</span>)}
        </div>
        {companies.map(company => {
          const events = visible.filter(m => m.company === company);
          return (
            <div key={company} className="grid grid-cols-[7rem_1fr] md:grid-cols-6 items-center gap-1 border-t border-line py-2">
              <div className="text-sm font-medium">{company}
                <span className="block font-normal text-xs text-ink-3">{events[0].architecture}</span>
              </div>
              <div className="flex flex-wrap gap-1 md:contents">
                {years.map(year => {
                  const event = events.find(m => m.year === year);
                  if (!event) return <span key={year} className="hidden md:block border-t border-dashed border-line" />;
                  return (
                    <button type="button" key={year} aria-pressed={active === event}
                      aria-label={`${company} ${event.system}, ${year}`}
                      onClick={() => setSelected(event.system)}
                      className={`text-xs px-2 py-2 rounded cursor-pointer font-medium ${active === event ? "bg-ink text-surface" : "bg-accent/10 hover:bg-accent/20 text-accent"}`}>
                      <span className="md:hidden">{year} · </span>{event.system}
                    </button>
                  );
                })}
              </div>
            </div>
          );
        })}
        <div aria-live="polite" className="border-l-2 border-accent pl-4 mt-4 text-sm leading-relaxed">
          <p className="text-xs text-ink-3 mb-1">{active.company} · {active.system} · {active.year}</p>
          <p className="font-medium text-lg tabular-nums">{active.metric}</p>
          <p className="text-ink-2">{active.note}</p>
        </div>
      </CardFrame>
      <div className="grid items-start gap-6 lg:grid-cols-2">
        <MilestonesCard title={rigettiTitle}
          what="Rigetti set a 99.5% fidelity target when it released Cepheus. It reported reaching that target in November on the same 108-qubit design."
          unitLabel="Median two-qubit gate fidelity · 2026"
          milestones={[
            {date:"2026-04-07", label:"99.1% at launch", note:"Rigetti launch", href:rigettiLaunch},
            {date:"2026-11-10", label:"99.5% reported", note:"Q3 results", href:rigettiResults},
          ]}
          source={{label:"Rigetti · Q3 2026", href:rigettiResults}}
          notes={chartNotes(
            ["More reliable gates reduce one source of errors in longer calculations."],
            ["Watch whether the next generation can sustain this level as Rigetti connects more chiplets."],
            ["The dates refer to announcements. The median summarises gate performance across the system. It does not measure the success rate of an entire computation."],
          )}
        />
        <CardFrame title={targetsTitle} legend={null} table={roadmap}
          what="Three company targets for future systems. The dates and specifications may change before customers get access."
          unitLabel="Target year · As stated in company roadmaps, January 2027"
          source={{label:"Company roadmaps linked above", href:"#roadmaps"}}
          notes={chartNotes(
            ["Providing customers with access is a separate milestone from demonstrating a prototype."],
            ["Check the release date, available capacity and benchmark conditions against the original plan."],
            ["Targets retain the units each company uses. Physical and error-corrected qubits cannot be ranked on one scale."],
          )}>
          <ol id="roadmaps" className="divide-y divide-line scroll-mt-32">
            {roadmap.map(r => (
              <li key={r.company} className="grid grid-cols-[3rem_1fr] py-3 text-sm">
                <span className="text-ink-3 tabular-nums">{r.year}</span>
                <div><a className="text-accent underline underline-offset-2" href={r.url}>{r.company} · {r.system}</a>
                  <p className="text-ink-2 mt-1">{r.target}</p></div>
              </li>
            ))}
          </ol>
        </CardFrame>
      </div>
    </div>
  );
}
