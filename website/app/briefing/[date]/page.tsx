import type { Metadata } from "next";
import Link from "next/link";
import Subscribe from "@/components/Subscribe";
import { notFound } from "next/navigation";
import BriefingArticle from "@/components/BriefingArticle";
import { briefings } from "@/lib/briefings";

type Props = { params: Promise<{ date: string }> };

export function generateStaticParams() {
  return briefings().map((b) => ({ date: b.slug }));
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { date } = await params;
  const briefing = briefings().find((b) => b.slug === date);
  if (!briefing) return {};
  return { title: `${briefing.title} — Jacob Joseph`, description: briefing.standfirst };
}

export default async function BriefingByDatePage({ params }: Props) {
  const { date } = await params;
  const briefing = briefings().find((b) => b.slug === date);
  if (!briefing) notFound();
  return (
    <section className="max-w-3xl mx-auto px-6 py-20">
      <Link href="/briefing" className="text-xs text-ink-3 hover:text-ink transition-colors mb-10 inline-block">
        ← Latest briefing
      </Link>
      <BriefingArticle briefing={briefing} />
      <Subscribe className="mt-12" />
    </section>
  );
}
