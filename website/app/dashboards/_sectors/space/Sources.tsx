export default function Sources({links}: {links: {label: string; url: string}[]}) {
  return (
    <details className="border-y border-line py-4 text-sm scroll-mt-32" id="sources">
      <summary className="cursor-pointer font-medium">Source archive and reporting periods</summary>
      <p className="mt-3 text-ink-2">This archive is reviewed manually. Each link opens the disclosure behind the figures.</p>
      <ul className="mt-4 grid gap-3 sm:grid-cols-2">
        {links.map(link => <li key={link.label}><a className="text-accent hover:underline" href={link.url}>{link.label} ↗</a></li>)}
      </ul>
    </details>
  );
}
