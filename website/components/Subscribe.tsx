import { CONTACT_EMAIL, SUBSCRIBE_URL } from "@/lib/contact";

const serif = { fontFamily: "var(--font-dm-serif), Georgia, serif" };

// Newsletter signup and contact, at the foot of the homepage, the Market
// Intelligence overview and the Daily Briefing.
export default function Subscribe({ className = "" }: { className?: string }) {
  return (
    <aside className={`card p-6 sm:p-8 flex flex-col gap-6 md:flex-row md:items-center md:justify-between ${className}`}>
      <div className="max-w-xl">
        <h2 className="text-2xl mb-2" style={serif}>
          Get the research by email
        </h2>
        <p className="text-sm text-ink-2 leading-relaxed">
          New research, the charts that moved and what to watch next, free on Substack. For research enquiries,
          speaking or collaborations, email{" "}
          <a className="underline hover:text-accent" href={`mailto:${CONTACT_EMAIL}`}>
            {CONTACT_EMAIL}
          </a>
          .
        </p>
      </div>
      <a
        href={SUBSCRIBE_URL}
        target="_blank"
        rel="noopener noreferrer"
        className="inline-flex items-center justify-center shrink-0 rounded-full bg-accent px-6 py-3 text-sm font-medium text-white hover:opacity-90 transition-opacity"
      >
        Subscribe on Substack
      </a>
    </aside>
  );
}
