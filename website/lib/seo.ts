// Helpers for the descriptions shown in search results and link previews.

/** One line of plain text, cut at the end of a sentence if possible, otherwise at a word. */
export function metaDescription(text: string, max = 200): string {
  const line = text.replace(/\s+/g, " ").trim();
  if (line.length <= max) return line;
  const head = line.slice(0, max);
  const sentence = head.lastIndexOf(". ");
  if (sentence >= max / 2) return head.slice(0, sentence + 1);
  return `${head.slice(0, head.lastIndexOf(" ")).replace(/[\s,;:—-]+$/, "")}…`;
}

/** "Supply, Issuers & Backing and Chains" */
export function nameList(names: string[]): string {
  return names.length < 2 ? names.join("") : `${names.slice(0, -1).join(", ")} and ${names[names.length - 1]}`;
}
