"use client";

import { useState } from "react";
import CardActions from "@/components/CardActions";
import { chartId } from "@/lib/share";

// Our own arithmetic, with the reader's inputs: what a robot costs per hour of work against a
// person's wage, and how many failures a given success rate means in a working day.

const serif = { fontFamily: "var(--font-dm-serif), Georgia, serif" };
// BLS, May 2025: median hourly wage for laborers and freight, stock and material movers, hand (53-7062).
const WAGE = 19.35;
const WAGE_SOURCE = "https://www.onetonline.org/link/localwages/53-7062.00";
const ATLAS = "https://www.therobotreport.com/boston-dynamics-targets-2x-speed-improvement-after-atlas-pilot/";
const money = (v: number) => `$${v.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
const whole = (v: number) => `$${Math.round(v).toLocaleString("en-US")}`;
const control = "w-full rounded border border-line bg-surface py-1.5 px-2 text-sm text-ink tabular-nums";

function Field({ label, value, onChange, step = 1, min = 0, hint }: {
  label: string; value: number; onChange: (v: number) => void; step?: number; min?: number; hint?: string;
}) {
  return (
    <label className="block text-xs text-ink-3">
      {label}
      <input className={`${control} mt-1`} type="number" inputMode="decimal" min={min} step={step} value={value}
        onChange={(e) => onChange(Math.max(min, Number(e.target.value) || 0))} />
      {hint && <span className="block mt-0.5">{hint}</span>}
    </label>
  );
}

export function RobotEconomics() {
  const title = "Robot economics calculator";
  const id = chartId(title);
  const [price, setPrice] = useState(100000);
  const [years, setYears] = useState(5);
  const [upkeep, setUpkeep] = useState(10);
  const [hours, setHours] = useState(20);
  const [days, setDays] = useState(300);
  const [uptime, setUptime] = useState(90);
  const [pace, setPace] = useState(50);
  const [perPerson, setPerPerson] = useState(5);
  const [wage, setWage] = useState(WAGE);

  const workHours = hours * days * (uptime / 100);
  const yearlyCost = (years > 0 ? price / years : 0) + price * (upkeep / 100);
  const machine = workHours > 0 ? yearlyCost / workHours : 0;
  const watching = perPerson > 0 ? wage / perPerson : wage;
  const perHour = machine + watching;
  // A robot working at half a person's pace needs two hours to do one person-hour of work.
  const perPersonHour = pace > 0 ? perHour / (pace / 100) : Infinity;
  const cheaper = perPersonHour < wage;
  // The robot price at which one person-hour of robot work costs the same as the wage.
  const denominator = (years > 0 ? 1 / years : 0) + upkeep / 100;
  const room = wage * (pace / 100) - watching;
  const breakEven = denominator > 0 && room > 0 ? (room * workHours) / denominator : 0;
  const table = [{ price, years, upkeep_pct: upkeep, hours_a_day: hours, days_a_year: days, uptime_pct: uptime,
    pace_pct: pace, robots_per_supervisor: perPerson, wage, cost_per_robot_hour: +perHour.toFixed(2),
    cost_per_person_hour_of_work: +perPersonHour.toFixed(2), break_even_price: Math.round(breakEven) }];

  return (
    <article id={id} className="card chart-card p-5 sm:p-6 scroll-mt-32">
      <div className="flex items-start justify-between gap-3 mb-1">
        <h3 className="text-lg" style={serif}><a href={`#${id}`} className="hover:text-accent transition-colors">{title}</a></h3>
        <CardActions id={id} title={title} table={table} />
      </div>
      <p className="text-sm text-ink-2 leading-relaxed mb-4">
        What an hour of robot work costs against a warehouse worker&apos;s wage. The starting values are illustrations, not any
        company&apos;s figures: change them to test a robot you have in mind.
      </p>
      <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 mb-5">
        <Field label="Robot price ($)" value={price} onChange={setPrice} step={1000} />
        <Field label="Working life (years)" value={years} onChange={setYears} min={1} />
        <Field label="Upkeep (% of price a year)" value={upkeep} onChange={setUpkeep} />
        <Field label="Hours a day" value={hours} onChange={(v) => setHours(Math.min(24, v))} />
        <Field label="Days a year" value={days} onChange={(v) => setDays(Math.min(365, v))} />
        <Field label="Uptime (%)" value={uptime} onChange={(v) => setUptime(Math.min(100, v))} />
        <Field label="Pace against a person (%)" value={pace} onChange={setPace} hint="Atlas ran at about 50%" />
        <Field label="Robots one person watches" value={perPerson} onChange={setPerPerson} min={1} />
        <Field label="Wage ($ an hour)" value={wage} onChange={setWage} step={0.25} hint="BLS median, May 2025" />
      </div>
      <div className="rounded bg-surface-2 px-4 py-3 text-sm leading-relaxed" aria-live="polite">
        <p>
          The robot costs <strong>{money(perHour)}</strong> an hour to run ({money(machine)} for the machine, {money(watching)} for the
          person watching it). At {pace}% of a person&apos;s pace, one person-hour of work costs{" "}
          <strong className={cheaper ? "text-accent" : "text-warn"}>{Number.isFinite(perPersonHour) ? money(perPersonHour) : "—"}</strong>{" "}
          against a wage of {money(wage)}.
        </p>
        <p className="mt-1 text-ink-2">
          {breakEven > 0
            ? `On these inputs the robot matches the wage at a price of about ${whole(breakEven)}.`
            : "On these inputs supervision alone costs as much as the work, so no robot price breaks even."}
        </p>
      </div>
      <p className="text-xs text-ink-3 mt-4 leading-relaxed">
        Cost an hour = (price ÷ years + upkeep) ÷ working hours, plus the wage shared across the robots one person watches. The
        wage leaves out benefits and overheads, which raise the true cost of a person. Wage:{" "}
        <a className="underline" href={WAGE_SOURCE}>BLS, laborers and material movers, May 2025</a>. Pace:{" "}
        <a className="underline" href={ATLAS}>Boston Dynamics&apos; Atlas trial</a>.
      </p>
    </article>
  );
}

const RATES = [90, 99, 99.9, 99.99];

export function ReliabilityNines() {
  const title = "What a success rate means in a day";
  const id = chartId(title);
  const [tasks, setTasks] = useState(1000);
  const rows = RATES.map((r) => ({ rate: r, failures: tasks * (1 - r / 100) }));
  return (
    <article id={id} className="card chart-card p-5 sm:p-6 scroll-mt-32">
      <div className="flex items-start justify-between gap-3 mb-1">
        <h3 className="text-lg" style={serif}><a href={`#${id}`} className="hover:text-accent transition-colors">{title}</a></h3>
        <CardActions id={id} title={title} table={rows.map((r) => ({ tasks, success_pct: r.rate, failures: +r.failures.toFixed(2) }))} />
      </div>
      <p className="text-sm text-ink-2 leading-relaxed mb-4">
        A robot that succeeds 98% of the time sounds ready. Across a working day of repeated tasks, each extra nine removes
        nine in ten of the failures someone has to fix.
      </p>
      <div className="max-w-[12rem] mb-4">
        <Field label="Tasks a day" value={tasks} onChange={setTasks} step={100} />
      </div>
      <table className="w-full text-sm tabular-nums">
        <thead>
          <tr className="text-ink-3 text-xs text-left">
            <th className="py-1 font-normal">Success rate</th>
            <th className="py-1 font-normal text-right">Failures a day</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.rate} className="border-t border-line">
              <td className="py-1.5">{r.rate}%</td>
              <td className="py-1.5 text-right">{r.failures >= 10 ? Math.round(r.failures).toLocaleString("en-GB") : r.failures.toFixed(1)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="text-xs text-ink-3 mt-4 leading-relaxed">
        Failures = tasks × (1 − success rate). For comparison, Boston Dynamics reported a 9.5% intervention rate for Atlas in its
        Hyundai trial, a person stepping in about once every 20 minutes.{" "}
        <a className="underline" href={ATLAS}>Source</a>
      </p>
    </article>
  );
}
