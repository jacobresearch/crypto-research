import type { Metadata } from "next";
import { CONTACT_EMAIL, LINKEDIN_URL, SUBSTACK_URL, X_URL } from "@/lib/contact";

export const metadata: Metadata = {
  title: "About — Jacob Joseph",
};

const experience = [
  {
    period: "Jan 2025 — Present",
    role: "Senior Research Analyst",
    org: "CoinDesk",
  },
  {
    period: "Feb 2022 — Dec 2024",
    role: "Research Analyst",
    org: "CCData",
  },
  {
    period: "Sept 2020 — Jul 2021",
    role: "President, Blockchain Society",
    org: "University of Sussex",
  },
  {
    period: "Oct 2019 — Apr 2020",
    role: "Finance Intern",
    org: "Daikin Middle East and Africa",
  },
];

const education = [
  {
    period: "2020 — 2021",
    qualification: "MSc FinTech, Risk and Investment Analysis",
    institution: "University of Sussex",
  },
  {
    period: "2015 — 2018",
    qualification: "Affiliate",
    institution: "ACCA",
  },
  {
    period: "2015 — 2018",
    qualification: "Bachelor of Commerce",
    institution: "Manipal University, Dubai",
  },
];

export default function AboutPage() {
  return (
    <div className="max-w-3xl mx-auto px-6 py-20">
      <h1
        className="text-4xl mb-12"
        style={{ fontFamily: "var(--font-dm-serif), Georgia, serif" }}
      >
        About
      </h1>

      {/* BIO */}
      <section className="mb-16">
        <div className="space-y-4 text-ink-2 leading-relaxed max-w-2xl">
          <p>
            Jacob Joseph is a Senior Research Analyst at CoinDesk, with nearly
            five years of institutional research on digital asset markets. He
            leads CoinDesk&rsquo;s monthly market reports covering centralized
            exchanges, stablecoin markets and on-chain data.
          </p>
          <p>
            On this site he applies the same approach across markets: tracking
            the narratives behind macro, AI, robotics, fintech and tokenization,
            and the data that shows whether they are playing out. The dashboards
            run on a data pipeline he built himself, and every chart sets out
            what the data shows, why it matters and what to watch next.
          </p>
          <p>
            Before CoinDesk, Jacob founded and led the Blockchain Society at
            the University of Sussex while completing his postgraduate studies
            in FinTech, Investment, and Risk Analysis.
          </p>
        </div>
      </section>

      <hr className="border-line mb-16" />

      {/* EXPERIENCE */}
      <section className="mb-16">
        <h2
          className="text-2xl mb-10"
          style={{ fontFamily: "var(--font-dm-serif), Georgia, serif" }}
        >
          Experience
        </h2>
        <div className="space-y-8">
          {experience.map(({ period, role, org }) => (
            <div key={`${role}-${org}`} className="flex gap-8">
              <div className="w-44 shrink-0 pt-0.5">
                <span className="text-xs text-ink-4">{period}</span>
              </div>
              <div>
                <p className="text-sm font-medium text-ink mb-0.5">{role}</p>
                <p className="text-xs text-accent font-medium">{org}</p>
              </div>
            </div>
          ))}
        </div>
      </section>

      <hr className="border-line mb-16" />

      {/* EDUCATION */}
      <section className="mb-16">
        <h2
          className="text-2xl mb-10"
          style={{ fontFamily: "var(--font-dm-serif), Georgia, serif" }}
        >
          Education
        </h2>
        <div className="space-y-8">
          {education.map(({ period, qualification, institution }) => (
            <div key={`${qualification}-${institution}`} className="flex gap-8">
              <div className="w-44 shrink-0 pt-0.5">
                <span className="text-xs text-ink-4">{period}</span>
              </div>
              <div>
                <p className="text-sm font-medium text-ink mb-0.5">{qualification}</p>
                <p className="text-xs text-accent font-medium">{institution}</p>
              </div>
            </div>
          ))}
        </div>
      </section>

      <hr className="border-line mb-16" />

      {/* RESUME */}
      <section className="mb-16">
        <h2
          className="text-2xl mb-6"
          style={{ fontFamily: "var(--font-dm-serif), Georgia, serif" }}
        >
          Resume
        </h2>
        <a
          href="/resume.pdf"
          target="_blank"
          rel="noopener noreferrer"
          className="inline-flex items-center gap-2 border border-ink px-5 py-2.5 text-sm font-medium hover:bg-ink hover:text-bg transition-colors"
        >
          Download Resume (PDF)
        </a>
      </section>

      <hr className="border-line mb-16" />

      {/* CONTACT */}
      <section id="contact" className="scroll-mt-32">
        <h2
          className="text-2xl mb-8"
          style={{ fontFamily: "var(--font-dm-serif), Georgia, serif" }}
        >
          Contact
        </h2>
        <p className="text-ink-2 leading-relaxed mb-6">
          For research enquiries, speaking opportunities and collaborations, email{" "}
          <a className="underline hover:text-accent" href={`mailto:${CONTACT_EMAIL}`}>
            {CONTACT_EMAIL}
          </a>
          .
        </p>
        <div className="flex flex-col gap-4 text-sm">
          <a
            href={`mailto:${CONTACT_EMAIL}`}
            className="flex items-center gap-3 text-ink-2 hover:text-accent transition-colors"
          >
            <span className="w-20 text-ink-4">Email</span>
            <span>{CONTACT_EMAIL}</span>
          </a>
          <a
            href={SUBSTACK_URL}
            target="_blank"
            rel="noopener noreferrer"
            className="flex items-center gap-3 text-ink-2 hover:text-accent transition-colors"
          >
            <span className="w-20 text-ink-4">Newsletter</span>
            <span>jacobjoseph.substack.com</span>
          </a>
          <a
            href={X_URL}
            target="_blank"
            rel="noopener noreferrer"
            className="flex items-center gap-3 text-ink-2 hover:text-accent transition-colors"
          >
            <span className="w-20 text-ink-4">X</span>
            <span>@jacobjoseph97</span>
          </a>
          <a
            href={LINKEDIN_URL}
            target="_blank"
            rel="noopener noreferrer"
            className="flex items-center gap-3 text-ink-2 hover:text-accent transition-colors"
          >
            <span className="w-20 text-ink-4">LinkedIn</span>
            <span>@jacobjoseph97</span>
          </a>
        </div>
      </section>
    </div>
  );
}
