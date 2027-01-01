import { notFound } from "next/navigation";
import SectorTabs from "@/components/sector/SectorTabs";
import { categories } from "@/lib/categories";
import { contentFor } from "@/lib/sectors/content";

const serif = { fontFamily: "var(--font-dm-serif), Georgia, serif" };

// Every sector shares this header: its name, one-line summary and tabs.
export default async function SectorLayout({
  children,
  params,
}: {
  children: React.ReactNode;
  params: Promise<{ category: string }>;
}) {
  const { category: slug } = await params;
  const category = categories.find((c) => c.slug === slug);
  if (!category) notFound();
  const content = contentFor(slug);

  return (
    <section>
      <h1 className="text-4xl mb-2" style={serif}>
        {category.name}
      </h1>
      <p className="text-sm text-ink-3 mb-6">{category.summary}</p>
      <SectorTabs slug={slug} directoryLabel={content?.directoryLabel ?? "Companies"} />
      {children}
    </section>
  );
}
