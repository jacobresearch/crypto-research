import { chartId } from "@/lib/share";

export default function Headline({label, title, figures}: {
  label: string;
  title: string;
  figures: {label: string; value: string; chart: string}[];
}) {
  return (
    <header>
      <p className="text-xs uppercase tracking-wide text-accent font-medium mb-2">{label}</p>
      <h2 className="text-2xl sm:text-3xl mb-4" style={{fontFamily:"var(--font-dm-serif), Georgia, serif"}}>{title}</h2>
      <div className="grid gap-3 sm:grid-cols-3">
        {figures.map(f => (
          <a key={f.label} href={"#" + chartId(f.chart)} className="card card-hover px-4 py-3 flex items-center justify-between sm:block gap-3">
            <span className="block text-sm text-ink-2">{f.label}</span>
            <span style={{fontFamily:"var(--font-dm-serif), Georgia, serif"}} className="block whitespace-nowrap tabular-nums text-xl sm:text-2xl sm:mt-1">{f.value}</span>
          </a>
        ))}
      </div>
    </header>
  );
}
