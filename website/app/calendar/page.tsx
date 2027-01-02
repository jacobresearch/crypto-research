import type { Metadata } from "next";
import CalendarFilters from "@/components/catalysts/CalendarFilters";
import { fetchCatalysts, upcoming } from "@/lib/catalysts";

export const revalidate = 3600;

export const metadata: Metadata = {
  title: "Catalyst Calendar — Jacob Joseph",
  description:
    "Confirmed dates that can move the sectors Jacob Joseph covers: central bank decisions, economic data, earnings, regulatory deadlines, SEC crypto ETF decisions and FDA meetings.",
};

const serif = { fontFamily: "var(--font-dm-serif), Georgia, serif" };

export default async function CalendarPage() {
  const data = await fetchCatalysts();
  const events = upcoming(data);
  return (
    <section className="mx-auto max-w-5xl px-5 sm:px-8 py-12 sm:py-16">
      <p className="text-[11px] font-medium uppercase tracking-[0.14em] text-ink-3 mb-2">Calendar</p>
      <h1 className="text-4xl sm:text-5xl mb-3" style={serif}>
        Catalyst Calendar
      </h1>
      <p className="text-sm text-ink-2 leading-relaxed max-w-2xl mb-8">
        Confirmed dates that can move the sectors covered here: central bank decisions, economic data, earnings, regulatory
        deadlines, SEC decisions on crypto ETFs and FDA advisory meetings. Each date links to the official page that announced
        it. Dates that have not been announced are left out rather than estimated.
      </p>
      {events.length ? (
        <CalendarFilters events={events} />
      ) : (
        <p className="border border-dashed border-line px-8 py-12 text-center text-sm text-ink-3">The calendar is being updated.</p>
      )}
      {data && <p className="text-xs text-ink-4 mt-10">Updated {data.as_of}.</p>}
    </section>
  );
}
