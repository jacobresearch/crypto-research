import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Media — Jacob Joseph",
  description: "Interviews, research videos and press coverage featuring Jacob Joseph.",
};

const formats = ["Press", "Research videos", "Podcasts"] as const;

// Only add cleared, published appearances with a direct source link.
const appearances: {
  format: (typeof formats)[number];
  title: string;
  publisher: string;
  date: string;
  url: `https://${string}`;
}[] = [];

export default function MediaPage() {
  const serif = { fontFamily: "var(--font-dm-serif), Georgia, serif" };
  return (
    <div className="max-w-3xl mx-auto px-6 py-20">
      <h1 className="text-4xl mb-6" style={serif}>Media</h1>
      {appearances.length === 0 && (
        <p className="text-ink-2">
          For interview requests or questions about my research,{" "}
          <a className="underline underline-offset-4" href="/about">get in touch</a>.
        </p>
      )}
      {formats.map((format) => {
        const items = appearances.filter((item) => item.format === format)
          .sort((a, b) => b.date.localeCompare(a.date));
        return items.length > 0 && (
          <section key={format} className="mt-12">
            <h2 className="text-2xl mb-4" style={serif}>{format}</h2>
            {items.map((item) => (
              <article className="border-t border-line py-5" key={item.url}>
                <p className="text-sm text-ink-3 mb-2">{item.publisher} · <time>{item.date}</time></p>
                <a href={item.url} className="hover:text-accent underline">{item.title}</a>
              </article>
            ))}
          </section>
        );
      })}
    </div>
  );
}
