import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import type { Article } from "../data";
import { allArticles, isPublished } from "@/lib/published";
import { metaDescription } from "@/lib/seo";

const serif = { fontFamily: "var(--font-dm-serif), Georgia, serif" };

const linkedSummary = (a: Article) => a.description ?? `Thought piece on ${a.topics}.`;

export function generateStaticParams() {
  return allArticles().map((a) => ({ slug: a.slug }));
}

export async function generateMetadata({
  params,
}: {
  params: Promise<{ slug: string }>;
}): Promise<Metadata> {
  const { slug } = await params;
  const article = allArticles().find((a) => a.slug === slug);
  if (!article) return {};
  return {
    title: `${article.title} — Jacob Joseph`,
    description: metaDescription(isPublished(article) ? article.standfirst : linkedSummary(article)),
  };
}

export default async function ArticlePage({
  params,
}: {
  params: Promise<{ slug: string }>;
}) {
  const { slug } = await params;
  const article = allArticles().find((a) => a.slug === slug);
  if (!article) notFound();

  if (isPublished(article)) {
    return (
      <article className="max-w-3xl mx-auto px-6 py-20">
        <Link href="/research" className="text-xs text-ink-3 hover:text-ink transition-colors mb-10 inline-block">
          ← Research
        </Link>
        <p className="text-xs font-medium text-accent uppercase tracking-wide mb-3">
          {article.kind === "newsletter" ? "Newsletter" : "Research"}
        </p>
        <h1 className="text-4xl mb-4" style={serif}>
          {article.title}
        </h1>
        <p className="text-lg text-ink-2 leading-relaxed mb-4">{article.standfirst}</p>
        <p className="text-xs text-ink-4 mb-10">{article.date} · Jacob Joseph</p>
        {/* Written by our own exporter from Markdown, with any raw HTML escaped. */}
        <div className="article-body" dangerouslySetInnerHTML={{ __html: article.html }} />
      </article>
    );
  }

  return (
    <article className="max-w-3xl mx-auto px-6 py-20">
      <Link
        href="/research"
        className="text-xs text-ink-3 hover:text-ink transition-colors mb-10 inline-block"
      >
        ← Research
      </Link>

      <p className="text-xs font-medium text-accent uppercase tracking-wide mb-3">
        Market Spotlight
      </p>

      <h1 className="text-4xl mb-6" style={serif}>
        {article.title}
      </h1>

      <p className="text-xs text-ink-4 mb-10">{article.date}</p>

      <p className="text-ink-2 leading-relaxed max-w-xl mb-12">
        {linkedSummary(article)}
      </p>

      <hr className="border-line mb-10" />

      <a
        href={article.url}
        target="_blank"
        rel="noopener noreferrer"
        className="inline-flex items-center gap-2 text-sm font-medium text-ink border border-ink px-5 py-2.5 hover:bg-ink hover:text-bg transition-colors"
      >
        Read on {article.source ?? "Medium"} →
      </a>
    </article>
  );
}
