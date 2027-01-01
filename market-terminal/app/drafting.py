"""The drafting agent (Agents 9 and 13's newsletter in PROJECT_VISION.md): article and newsletter drafts.

    python -m app.run app.drafting                 # Mondays a newsletter; Tuesdays and Thursdays an article
    python -m app.drafting --newsletter            # draft the weekly newsletter now
    python -m app.drafting --article               # draft an article now

Drafts are written only from what the system has collected and checked:
top-scored news, podcast, newsletter and report summaries with their quoted
insights, moves in tracked data, and the capex guidance dataset. Every claim
cites a numbered source; code appends the numbered source list with links.

Numbers in a draft that none of its sources contain are not removed (an
article can't lose sentences silently) but flagged on the draft in the
terminal, for the user to check before approving. Nothing is published:
drafts wait in the terminal's queue.

For an article, Claude first picks the topic from recent research ideas and
source titles (a small call), then writes with the full summaries and quotes
of the sources it chose.
"""
import argparse
import json
import re
import sys
from datetime import date, datetime, timedelta, timezone
from typing import Optional

from app import drafts

LOOKBACK_DAYS = 7
MAX_CANDIDATES = 80
MAX_SOURCES_FOR_ARTICLE = 12

VOICE = """Write for an independent research analyst's audience: investors, operators and
policymakers who follow AI, robotics, payments, fintech, tokenization, crypto,
stablecoins and macro. British English. Evidence-led, concise and specific:
no hype, no clichés, no generic commentary, no investment advice. Present any
implication as a hypothesis with its uncertainty.

Rules:
- Use only the numbered sources provided. Cite them inline as [1], [2].
- Do not state any number that is not in a source you cite.
- Make clear which points are the sources' (attributed: "Meta guided...",
  "on Odd Lots, X argued...") and which are your own analysis.
- Never refer to "the sources provided", "the material" or "the data given":
  name the source ("the BIS paper", "Meta's release") or say what is not yet
  public ("the reserve ratios have not been published").
- Do not write a sources list; it is added automatically."""


# --- Gathering sources --------------------------------------------------------------

def gather(conn, days: int = LOOKBACK_DAYS) -> list:
    """Candidate sources from the last `days`, best first: [{id, kind, title, url, text}]."""
    since = datetime.now(timezone.utc) - timedelta(days=days)
    found = []
    with conn.cursor() as cur:
        # Summarised podcasts, newsletters and reports, with their checked insights.
        cur.execute("""
            SELECT d.id, d.kind, d.source, d.title, d.url, d.summary,
                   COALESCE(json_agg(json_build_object('text', i.text, 'quote', i.quote, 'kind', i.kind, 'where', i.location))
                            FILTER (WHERE i.id IS NOT NULL), '[]')
            FROM documents d LEFT JOIN items i ON i.document_id = d.id
                AND i.kind IN ('insight', 'prediction', 'data', 'contrarian', 'finding', 'statistic', 'thesis')
            WHERE d.kind IN ('podcast_episode', 'newsletter_post', 'report') AND d.status = 'summarised'
              AND d.updated_at > %s AND NOT COALESCE((d.metadata->'summary'->>'provisional')::boolean, false)
            GROUP BY d.id ORDER BY d.published_at DESC;
        """, (since,))
        for doc_id, kind, source, title, url, summary, insights in cur.fetchall():
            lines = [f"{source}: {title}", f"Summary: {summary or ''}"]
            for i in insights[:6]:
                where = f" ({i['where']})" if i.get("where", "") and str(i["where"]).startswith("p.") else ""
                lines.append(f"- {i['text']}" + (f' Quote{where}: "{i["quote"]}"' if i.get("quote") else ""))
            found.append({"id": f"doc{doc_id}", "kind": kind.replace("_", " "), "title": f"{source}: {title}", "url": url,
                          "text": "\n".join(lines)})
        # News the triage scored 4 or 5.
        cur.execute("""
            SELECT id, source, title, url, summary, metadata->>'why' FROM documents
            WHERE kind = 'news_article' AND published_at > %s AND (metadata->>'score')::int >= 4
            ORDER BY (metadata->>'score')::int DESC, published_at DESC LIMIT 40;
        """, (since,))
        for doc_id, source, title, url, summary, why in cur.fetchall():
            found.append({"id": f"doc{doc_id}", "kind": "news", "title": f"{source}: {title}", "url": url,
                          "text": f"{source}: {title}\n{summary or ''}"})
        # The capex guidance dataset, as one source.
        cur.execute("SELECT metadata FROM signals WHERE signal_name = 'capex_guidance' ORDER BY date DESC LIMIT 1;")
        row = cur.fetchone()
        if row:
            lines = ["Capex guidance dataset (company earnings releases and 10-K filings):"]
            for ticker, c in row[0]["companies"].items():
                for year, e in c["years"].items():
                    path = "; ".join(f"{u['filed']}: {u['low']}–{u['high']} billion dollars" for u in e["guidance"])
                    actual = f"; actual {e['actual']} billion dollars ({e['vs_last_guidance']} the last range)" if "actual" in e else ""
                    lines.append(f"- {c['name']} {year} capex guidance: {path}{actual}")
            found.append({"id": "capex_guidance", "kind": "dataset", "title": "Hyperscaler capex guidance tracker (own dataset)",
                          "url": "https://www.jacobjoseph.net/dashboards/ai#hyperscaler-capex", "text": "\n".join(lines)})
    return found[:MAX_CANDIDATES]


def research_ideas(conn, days: int = 14) -> list:
    with conn.cursor() as cur:
        cur.execute("""
            SELECT i.text FROM items i JOIN documents d ON d.id = i.document_id
            WHERE i.kind = 'research_idea' AND i.created_at > NOW() - make_interval(days => %s) ORDER BY i.created_at DESC LIMIT 40;
        """, (days,))
        ideas = [r[0] for r in cur.fetchall()]
        cur.execute("SELECT content FROM briefings WHERE briefing_date > CURRENT_DATE - %s;", (days,))
        for (content,) in cur.fetchall():
            ideas += [r.get("idea") for r in (content or {}).get("research_ideas", []) if r.get("idea")]
    return ideas


def research_agenda(conn) -> list:
    """The latest research memo's agenda, highest priority first, as sentences."""
    with conn.cursor() as cur:
        cur.execute("SELECT to_regclass('research_memos');")
        if not cur.fetchone()[0]:
            return []
        cur.execute("SELECT content FROM research_memos ORDER BY memo_date DESC LIMIT 1;")
        row = cur.fetchone()
    if not row:
        return []
    return [f"{a['question']} ({a['why']}; suggested output: {a['output']})"
            for a in sorted(row[0].get("agenda", []), key=lambda a: a["priority"])]


# --- Writing ------------------------------------------------------------------------------

def numbered(sources: list) -> str:
    from app.llm import untrusted
    return "\n\n".join(f"[{n}] {s['kind']}: {s['title']}\n" + untrusted(str(n), s["text"]) for n, s in enumerate(sources, 1))


def flag_numbers(body: str, sources: list) -> list:
    """Numbers in the body that no source contains (allowing rounding), each with its sentence."""
    from app.briefing import unsupported_numbers

    texts = [s["text"] for s in sources]
    flagged = []
    for sentence in re.split(r"(?<=[.!?])\s+", body):
        # Citation markers such as [29] are not figures.
        missing = unsupported_numbers(re.sub(r"\[\d+\]", "", sentence), texts)
        if missing:
            flagged.append(f"{', '.join(sorted(missing))} in “{sentence.strip()[:120]}”")
    return flagged


def append_sources(body: str, sources: list) -> str:
    """Adds the numbered sources list, keeping only sources the body cites."""
    cited = sorted({int(n) for n in re.findall(r"\[(\d+)\]", body) if 1 <= int(n) <= len(sources)})
    lines = [f"{n}. [{s['title']}]({s['url']})" if s.get("url") else f"{n}. {s['title']}" for n, s in
             ((n, sources[n - 1]) for n in cited)]
    return body.rstrip() + ("\n\n## Sources\n\n" + "\n".join(lines) if lines else "")


ARTICLE_SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["title", "standfirst", "body"],
    "properties": {"title": {"type": "string"}, "standfirst": {"type": "string", "description": "One sentence under the title."},
                   "body": {"type": "string", "description": "The article in Markdown, 700 to 1,000 words, with ## section headings."}},
}

TOPIC_SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["topic", "angle", "source_numbers"],
    "properties": {"topic": {"type": "string"}, "angle": {"type": "string", "description": "The question the article answers."},
                   "source_numbers": {"type": "array", "items": {"type": "integer"}, "maxItems": MAX_SOURCES_FOR_ARTICLE}},
}


def save(conn, kind: str, answer: dict, sources: list, result, extra: Optional[dict] = None) -> int:
    body = f"*{answer['standfirst'].strip()}*\n\n{answer['body'].strip()}" if answer.get("standfirst") else answer["body"].strip()
    flagged = flag_numbers(answer["body"], sources)
    body = append_sources(body, sources)
    cited = sorted({int(n) for n in re.findall(r"\[(\d+)\]", body) if 1 <= int(n) <= len(sources)})
    return drafts.create(conn, kind, answer["title"].strip(), body,
                         [{"id": sources[n - 1]["id"], "title": sources[n - 1]["title"], "url": sources[n - 1].get("url")} for n in cited],
                         written_by=f"{result.provider} ({result.model})",
                         metadata=dict(extra or {}, flagged=flagged, cost_usd_equivalent=result.cost_usd_equivalent))


def draft_article(conn) -> int:
    from app.llm import call_trusted

    candidates = gather(conn, days=14)
    if len(candidates) < 5:
        raise RuntimeError("too few checked sources to write from")
    ideas = research_ideas(conn)
    agenda = research_agenda(conn)
    menu = "\n".join(f"[{n}] {s['kind']}: {s['title']}" for n, s in enumerate(candidates, 1))
    pick = call_trusted("\n".join([
        "Choose the single most interesting topic for an original, data-led article this week, and the sources to write it from.",
        "Prefer the research agenda's priorities where the sources can answer them with evidence; otherwise a question that"
        " connects several sources or sectors.", "",
        "Research agenda (from the weekly research memo, highest priority first):", *([f"- {a}" for a in agenda] or ["- none yet"]), "",
        "Research ideas noted recently:", *[f"- {i}" for i in ideas[:30]], "", "Sources available:", menu]),
        "You are the editor of an independent research publication. British English.", schema=TOPIC_SCHEMA).data or {}
    chosen = [candidates[n - 1] for n in pick.get("source_numbers", []) if 1 <= n <= len(candidates)]
    if len(chosen) < 3:
        raise RuntimeError("the editor chose fewer than three usable sources")
    result = call_trusted("\n".join([
        f"Write an article on: {pick['topic']}", f"The question it answers: {pick['angle']}", "",
        "Structure: a headline, a one-sentence standfirst, then sections with ## headings. Open with the finding,"
        " not background. End with what to watch next and what would change the conclusion.", "",
        "Sources:", numbered(chosen)]), VOICE, schema=ARTICLE_SCHEMA)
    return save(conn, "article", result.data or {}, chosen, result, {"topic": pick["topic"], "angle": pick["angle"]})


def draft_newsletter(conn) -> int:
    from app.llm import call_trusted

    sources = gather(conn, days=LOOKBACK_DAYS)[:40]
    if len(sources) < 5:
        raise RuntimeError("too few checked sources this week to write a newsletter")
    week = f"week to {date.today():%-d %B %Y}"
    result = call_trusted("\n".join([
        f"Write this {week}'s newsletter.",
        "Structure: a headline; a one-sentence standfirst; 'The week in one paragraph'; then three to five short"
        " sections, each a development or theme that matters, with what it means and what to watch; then"
        " 'Worth your time': two or three podcasts, newsletters or reports with one line each on why."
        " 600 to 900 words. Pick what matters; leave out the rest.", "",
        "Sources:", numbered(sources)]), VOICE, schema=ARTICLE_SCHEMA)
    return save(conn, "newsletter", result.data or {}, sources, result, {"week": week})


def main(argv: Optional[list] = None) -> None:
    from app.ingestion.agentic import connect

    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--newsletter", action="store_true")
    parser.add_argument("--article", action="store_true")
    args = parser.parse_args(argv)
    weekday = date.today().weekday()  # Monday is 0
    want_newsletter = args.newsletter or (not args.article and weekday == 0)
    want_article = args.article or (not args.newsletter and weekday in (1, 3))
    if not (want_newsletter or want_article):
        print("Nothing to draft today (newsletters on Mondays, articles on Tuesdays and Thursdays).")
        return
    conn = connect()
    try:
        drafts.ensure_schema(conn)
        if want_newsletter:
            print(f"Newsletter drafted: draft {draft_newsletter(conn)}")
        if want_article:
            print(f"Article drafted: draft {draft_article(conn)}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
