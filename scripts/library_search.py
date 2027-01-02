"""Searches the library export (market-terminal/app/library_export.py) for Claude to answer questions
from Jacob's own summaries. Run where library.jsonl has been copied:

    python3 scripts/library_search.py library.jsonl "AI credit" "bond" --kind house_view --days 30 --limit 15
    python3 scripts/library_search.py library.jsonl --kind newsletter_post --days 7      # latest, no terms

Terms match title, source, summary and items (any term, case ignored); results are ranked by how
many terms match, then by date, and printed compactly with their items and links.
"""
import argparse
import json
import re
from datetime import date, timedelta


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("file")
    p.add_argument("terms", nargs="*")
    p.add_argument("--kind", action="append", help="podcast_episode, newsletter_post, house_view, report, news_article")
    p.add_argument("--days", type=int)
    p.add_argument("--source")
    p.add_argument("--sector", help="a sector from the tagging layer, e.g. ai, crypto, stablecoins")
    p.add_argument("--min-relevance", type=int, help="tagging layer relevance 1-5")
    p.add_argument("--limit", type=int, default=20)
    p.add_argument("--items", type=int, default=4, help="items shown per document")
    a = p.parse_args()
    cutoff = (date.today() - timedelta(days=a.days)).isoformat() if a.days else None
    pats = [re.compile(re.escape(t), re.I) for t in a.terms]
    hits = []
    for line in open(a.file):
        d = json.loads(line)
        if a.kind and d["kind"] not in a.kind:
            continue
        if cutoff and (d.get("published") or "") < cutoff:
            continue
        if a.source and a.source.lower() not in (d.get("source") or "").lower():
            continue
        if a.sector and a.sector.lower() not in [x.lower() for x in (d.get("sectors") or []) + (d.get("categories") or [])]:
            continue
        if a.min_relevance and (d.get("relevance") or 0) < a.min_relevance:
            continue
        text = " ".join([d.get("title") or "", d.get("source") or "", d.get("summary") or "",
                         " ".join(i.get("text", "") for i in d.get("items", []))])
        score = sum(1 for pat in pats if pat.search(text)) if pats else 1
        if score:
            hits.append((score, d.get("published") or "", d))
    hits.sort(key=lambda h: (h[0], h[1]), reverse=True)
    for score, _, d in hits[:a.limit]:
        sectors = ", ".join(d.get("sectors") or [])
        print(f"[{d['kind']}] {d.get('published')} · {d.get('source')}: {d.get('title')}"
              + (f" [{sectors}; relevance {d.get('relevance')}]" if sectors else "") + f"\n  {d.get('url')}")
        if d.get("summary"):
            print(f"  {d['summary'][:600]}")
        for i in d.get("items", [])[:a.items]:
            at = f" ({i['at']})" if i.get("at") else ""
            print(f"  - {i.get('kind')}: {i.get('text')}{at}")
        print()
    print(f"{len(hits)} matches, {min(len(hits), a.limit)} shown.")


if __name__ == "__main__":
    main()
