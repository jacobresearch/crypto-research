"""The Chief Research Agent (Phase 6; section 6 of PROJECT_VISION.md).

    python -m app.run app.research            # the weekly research memo (Sundays)

Not a summariser: it connects what the other agents collected into research.
Each week it reads two weeks of checked material (news, podcasts, newsletters,
reports and their quoted findings, the capex guidance dataset) and every
revision in company guidance, which code works out from the guidance database,
together with the hypotheses it is already tracking. It returns:

- narratives: themes across sources and sectors, marked emerging, strengthening
  or fading;
- contradictions: sources that disagree, side by side;
- updates to tracked hypotheses: new evidence for or against, each citing a
  source, and a revised confidence;
- new hypotheses: testable statements, with what would confirm or refute them
  and the data needed;
- the agenda: research priorities, ranked, each with a suggested output.

Hypotheses persist in their own table with a running evidence log. The agent
may change its confidence, but can only SUGGEST that a hypothesis is supported
or refuted; the user decides in the terminal's Research page. Every evidence
entry must cite a real source, and any number its source lacks is flagged. The
memo is private, shown in the terminal; the drafting agent takes its article
topics from the agenda. Implications are hypotheses, never investment advice.
"""
import json
import re
import sys
from collections import defaultdict
from datetime import date
from typing import Optional

from app.drafting import gather, numbered

LOOKBACK_DAYS = 14
MAX_SOURCES = 70
MAX_NEW_HYPOTHESES = 4

SCHEMA_STATEMENTS = [
    """
    CREATE TABLE IF NOT EXISTS hypotheses (
        id BIGSERIAL PRIMARY KEY,
        statement TEXT NOT NULL,
        categories TEXT[] NOT NULL DEFAULT '{}',
        status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'supported', 'refuted', 'retired')),
        suggested_status TEXT,
        confidence TEXT NOT NULL DEFAULT 'low' CHECK (confidence IN ('low', 'medium', 'high')),
        priority INTEGER NOT NULL DEFAULT 3,
        test TEXT,
        data_needed TEXT,
        evidence JSONB NOT NULL DEFAULT '[]',
        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
        reviewed_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
        decided_at TIMESTAMPTZ
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS research_memos (
        id BIGSERIAL PRIMARY KEY,
        memo_date DATE NOT NULL UNIQUE,
        content JSONB NOT NULL,
        markdown TEXT NOT NULL,
        written_by TEXT NOT NULL,
        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
    );
    """,
]

SYSTEM = """You are the chief research officer of an independent research firm run by one
analyst covering AI, robotics, payments, fintech, tokenization, crypto,
stablecoins and macro. You turn the week's collected material into research:
connections across sources and sectors, contradictions worth resolving,
testable hypotheses and a prioritised agenda. British English. Specific,
evidence-led and sceptical; no hype and no investment advice.

Rules:
- Use only the numbered sources and the guidance revisions provided. Cite
  sources by number in every evidence entry, narrative and contradiction.
- Do not state any number that is not in what you cite.
- A hypothesis must be testable: say what evidence would confirm it and what
  would refute it, and what data would test it.
- Prefer connections across sectors and sources over restating single stories.
- For tracked hypotheses, only add evidence the sources actually bear on, and
  move confidence only when the evidence warrants it. You may suggest that a
  hypothesis is now supported or refuted; the analyst decides."""

SCHEMA = {
    "type": "object", "additionalProperties": False,
    "required": ["summary", "narratives", "contradictions", "updates", "new_hypotheses", "agenda"],
    "properties": {
        "summary": {"type": "string", "description": "Three sentences: what changed in the research picture this week."},
        "narratives": {"type": "array", "maxItems": 6, "items": {
            "type": "object", "additionalProperties": False, "required": ["theme", "momentum", "explanation", "cites"],
            "properties": {"theme": {"type": "string"}, "momentum": {"type": "string", "enum": ["emerging", "strengthening", "fading"]},
                           "explanation": {"type": "string"}, "cites": {"type": "array", "items": {"type": "integer"}, "minItems": 1}}}},
        "contradictions": {"type": "array", "maxItems": 4, "items": {
            "type": "object", "additionalProperties": False, "required": ["topic", "view_a", "cites_a", "view_b", "cites_b", "how_to_resolve"],
            "properties": {"topic": {"type": "string"}, "view_a": {"type": "string"}, "cites_a": {"type": "array", "items": {"type": "integer"}},
                           "view_b": {"type": "string"}, "cites_b": {"type": "array", "items": {"type": "integer"}},
                           "how_to_resolve": {"type": "string"}}}},
        "updates": {"type": "array", "items": {
            "type": "object", "additionalProperties": False, "required": ["hypothesis_id", "evidence", "confidence", "suggested_status"],
            "properties": {
                "hypothesis_id": {"type": "integer"},
                "evidence": {"type": "array", "items": {
                    "type": "object", "additionalProperties": False, "required": ["direction", "text", "cites"],
                    "properties": {"direction": {"type": "string", "enum": ["for", "against"]}, "text": {"type": "string"},
                                   "cites": {"type": "array", "items": {"type": "integer"}, "minItems": 1}}}},
                "confidence": {"type": "string", "enum": ["low", "medium", "high"]},
                "suggested_status": {"type": "string", "enum": ["open", "supported", "refuted"]}}}},
        "new_hypotheses": {"type": "array", "maxItems": MAX_NEW_HYPOTHESES, "items": {
            "type": "object", "additionalProperties": False,
            "required": ["statement", "categories", "test", "data_needed", "evidence", "confidence"],
            "properties": {
                "statement": {"type": "string"}, "categories": {"type": "array", "items": {"type": "string"}},
                "test": {"type": "string", "description": "What would confirm it and what would refute it."},
                "data_needed": {"type": "string"},
                "evidence": {"type": "array", "minItems": 1, "items": {
                    "type": "object", "additionalProperties": False, "required": ["direction", "text", "cites"],
                    "properties": {"direction": {"type": "string", "enum": ["for", "against"]}, "text": {"type": "string"},
                                   "cites": {"type": "array", "items": {"type": "integer"}, "minItems": 1}}}},
                "confidence": {"type": "string", "enum": ["low", "medium", "high"]}}}},
        "agenda": {"type": "array", "minItems": 1, "maxItems": 5, "items": {
            "type": "object", "additionalProperties": False, "required": ["priority", "question", "why", "output", "hypothesis"],
            "properties": {
                "priority": {"type": "integer", "minimum": 1, "maximum": 5},
                "question": {"type": "string"}, "why": {"type": "string"},
                "output": {"type": "string", "enum": ["article", "chart", "dataset", "podcast", "report"]},
                "hypothesis": {"type": "string", "description": "The tracked hypothesis id ('h12') or new hypothesis number ('new 1') it serves, or 'none'."}}}},
    },
}


# --- Inputs -----------------------------------------------------------------------------

def _mid(entity: dict) -> float:
    return (float(entity["low"]) + float(entity["high"])) / 2


def guidance_revisions(conn, days: int = 120) -> list:
    """Each guided figure whose latest release changed it, as a sentence with the release dates."""
    with conn.cursor() as cur:
        cur.execute("""
            SELECT entities FROM items WHERE kind = 'guidance'
            AND (entities->>'release_filed')::date > CURRENT_DATE - make_interval(days => %s)
            ORDER BY entities->>'release_filed';
        """, (days + 200,))
        rows = [r[0] for r in cur.fetchall()]
    series = defaultdict(list)
    for e in rows:
        metric = re.sub(r"\s*\(.*?\)", "", e["metric"].lower()).strip()
        series[(e["ticker"], metric, e["period"], e.get("basis"), e.get("unit"))].append(e)
    out = []
    cutoff = date.today().toordinal() - days
    for (ticker, metric, period, basis, unit), points in series.items():
        if len(points) < 2:
            continue
        last, before = points[-1], points[-2]
        if date.fromisoformat(last["release_filed"]).toordinal() < cutoff or abs(_mid(last) - _mid(before)) < 1e-9:
            continue
        direction = "raised" if _mid(last) > _mid(before) else "cut"
        label = metric if basis in (None, "not stated") or metric.startswith(basis.lower()) else f"{basis} {metric}"

        def span(e):
            return f"{e['low']:g}" if float(e["low"]) == float(e["high"]) else f"{e['low']:g}–{e['high']:g}"
        out.append(f"{ticker} {direction} {label} guidance for {period} from {span(before)} to {span(last)} "
                   f"({unit.replace('_', ' ')}), in its release of {last['release_filed']}")
    return sorted(out)


def open_hypotheses(conn) -> list:
    with conn.cursor() as cur:
        cur.execute("""SELECT id, statement, confidence, test, evidence FROM hypotheses
                       WHERE status = 'open' ORDER BY priority, reviewed_at DESC LIMIT 25;""")
        return [dict(zip(("id", "statement", "confidence", "test", "evidence"), r)) for r in cur.fetchall()]


def build_prompt(sources: list, revisions: list, tracked: list) -> str:
    from app.llm import untrusted

    lines = [f"Research memo for the week to {date.today():%-d %B %Y}.", "", "TRACKED HYPOTHESES:"]
    if not tracked:
        lines.append("None yet.")
    for h in tracked:
        recent = "; ".join(f"{e['direction']}: {e['text']}" for e in h["evidence"][-3:])
        lines.append(f"[h{h['id']}] {h['statement']} (confidence {h['confidence']}). Test: {h['test']}. Recent evidence: {recent or 'none'}")
    lines += ["", "COMPANY GUIDANCE REVISIONS (from earnings releases, checked):"]
    lines += [f"- {r}" for r in revisions] or ["None."]
    lines += ["", "SOURCES:", numbered(sources), "", "Return the memo as JSON in the required format. "
              "In updates, use the tracked hypothesis numbers without the h."]
    return "\n".join(lines)


# --- Checking -----------------------------------------------------------------------------

def check(answer: dict, sources: list, revisions: list, tracked_ids: set) -> tuple:
    """Drops entries citing unknown sources or tracked hypotheses; flags unsupported numbers."""
    from app.briefing import unsupported_numbers

    n = len(sources)
    texts = [s["text"] for s in sources] + revisions
    dropped, flagged = [], []

    def ok(cites: list, label: str) -> bool:
        if not cites or any(not (1 <= c <= n) for c in cites):
            dropped.append(f"{label}: cites unknown sources {cites}")
            return False
        return True

    def flag(text: str, label: str) -> None:
        missing = unsupported_numbers(re.sub(r"\[\d+\]", "", text), texts)
        if missing:
            flagged.append(f"{label}: {', '.join(sorted(missing))}")

    clean = {"summary": answer.get("summary", ""), "agenda": answer.get("agenda", [])}
    flag(clean["summary"], "summary")
    clean["narratives"] = [x for x in answer.get("narratives", []) if ok(x["cites"], f"narrative '{x['theme']}'")]
    for x in clean["narratives"]:
        flag(x["explanation"], f"narrative '{x['theme']}'")
    clean["contradictions"] = [x for x in answer.get("contradictions", [])
                               if ok(x["cites_a"], f"contradiction '{x['topic']}'") and ok(x["cites_b"], f"contradiction '{x['topic']}'")]
    clean["updates"] = []
    for u in answer.get("updates", []):
        if u["hypothesis_id"] not in tracked_ids:
            dropped.append(f"update for unknown hypothesis {u['hypothesis_id']}")
            continue
        u["evidence"] = [e for e in u["evidence"] if ok(e["cites"], f"evidence for h{u['hypothesis_id']}")]
        for e in u["evidence"]:
            flag(e["text"], f"evidence for h{u['hypothesis_id']}")
        clean["updates"].append(u)
    clean["new_hypotheses"] = []
    for h in answer.get("new_hypotheses", [])[:MAX_NEW_HYPOTHESES]:
        h["evidence"] = [e for e in h["evidence"] if ok(e["cites"], f"evidence for '{h['statement'][:40]}'")]
        if h["evidence"]:
            for e in h["evidence"]:
                flag(e["text"], f"new hypothesis '{h['statement'][:40]}'")
            clean["new_hypotheses"].append(h)
        else:
            dropped.append(f"new hypothesis without valid evidence: {h['statement'][:60]}")
    return clean, dropped, flagged


# --- Storing --------------------------------------------------------------------------------

def evidence_entries(entries: list, sources: list, today: str) -> list:
    return [{"date": today, "direction": e["direction"], "text": e["text"],
             "sources": [{"id": sources[c - 1]["id"], "title": sources[c - 1]["title"], "url": sources[c - 1].get("url")} for c in e["cites"]]}
            for e in entries]


def store(conn, answer: dict, sources: list, result, dropped: list, flagged: list) -> tuple:
    today = date.today().isoformat()
    new_ids = []
    with conn.cursor() as cur:
        for u in answer["updates"]:
            cur.execute("""
                UPDATE hypotheses SET evidence = evidence || %s, confidence = %s, reviewed_at = NOW(),
                    suggested_status = CASE WHEN %s = 'open' THEN NULL ELSE %s END
                WHERE id = %s;
            """, (json.dumps(evidence_entries(u["evidence"], sources, today)), u["confidence"],
                  u["suggested_status"], u["suggested_status"], u["hypothesis_id"]))
        for h in answer["new_hypotheses"]:
            cur.execute("""
                INSERT INTO hypotheses (statement, categories, confidence, test, data_needed, evidence)
                VALUES (%s, %s, %s, %s, %s, %s) RETURNING id;
            """, (h["statement"], h["categories"], h["confidence"], h["test"], h["data_needed"],
                  json.dumps(evidence_entries(h["evidence"], sources, today))))
            new_ids.append(cur.fetchone()[0])
        # The agenda's priorities carry over to the hypotheses it names.
        for item in answer["agenda"]:
            ref = item["hypothesis"].strip().lower()
            m_tracked, m_new = re.fullmatch(r"h(\d+)", ref), re.fullmatch(r"new (\d+)", ref)
            target = int(m_tracked.group(1)) if m_tracked else (new_ids[int(m_new.group(1)) - 1]
                                                                 if m_new and int(m_new.group(1)) <= len(new_ids) else None)
            if target:
                cur.execute("UPDATE hypotheses SET priority = LEAST(priority, %s) WHERE id = %s;", (item["priority"], target))
                item["hypothesis_id"] = target
        content = dict(answer, new_hypothesis_ids=new_ids, dropped=dropped, flagged=flagged,
                       sources=[{"n": i, "id": s["id"], "title": s["title"], "url": s.get("url")} for i, s in enumerate(sources, 1)])
        markdown = render(content)
        cur.execute("""
            INSERT INTO research_memos (memo_date, content, markdown, written_by) VALUES (%s, %s, %s, %s)
            ON CONFLICT (memo_date) DO UPDATE SET content = EXCLUDED.content, markdown = EXCLUDED.markdown,
                written_by = EXCLUDED.written_by, created_at = NOW();
        """, (today, json.dumps(content), markdown, f"{result.provider} ({result.model})"))
    conn.commit()
    return new_ids, markdown


def render(c: dict) -> str:
    src = {s["n"]: s for s in c["sources"]}

    def cite(nums: list) -> str:
        return "; ".join(f"[{src[n]['title']}]({src[n]['url']})" if src[n].get("url") else src[n]["title"] for n in nums if n in src)

    out = [f"# Research memo — week to {date.today():%-d %B %Y}", "", c["summary"], "", "## Research agenda", ""]
    for item in sorted(c["agenda"], key=lambda x: x["priority"]):
        ref = f" (hypothesis {item['hypothesis_id']})" if item.get("hypothesis_id") else ""
        out.append(f"{item['priority']}. **{item['question']}** — {item['why']} *Suggested output: {item['output']}.*{ref}")
    out += ["", "## Narratives", ""]
    out += [f"- **{n['theme']}** ({n['momentum']}): {n['explanation']} ({cite(n['cites'])})" for n in c["narratives"]] or ["None this week."]
    out += ["", "## Contradictions", ""]
    out += [f"- **{x['topic']}**: {x['view_a']} ({cite(x['cites_a'])}) *against* {x['view_b']} ({cite(x['cites_b'])}). "
            f"To resolve: {x['how_to_resolve']}" for x in c["contradictions"]] or ["None this week."]
    out += ["", "## New hypotheses", ""]
    for h, hid in zip(c["new_hypotheses"], c["new_hypothesis_ids"]):
        out.append(f"- **[{hid}] {h['statement']}** (confidence {h['confidence']}). Test: {h['test']} Data: {h['data_needed']}")
    if not c["new_hypotheses"]:
        out.append("None this week.")
    out += ["", "## Tracked hypotheses updated", ""]
    for u in c["updates"]:
        sug = f", suggested: **{u['suggested_status']}**" if u["suggested_status"] != "open" else ""
        out.append(f"- Hypothesis {u['hypothesis_id']}: confidence {u['confidence']}{sug}; "
                   f"{sum(e['direction'] == 'for' for e in u['evidence'])} for, {sum(e['direction'] == 'against' for e in u['evidence'])} against.")
    if not c["updates"]:
        out.append("None this week.")
    if c["flagged"] or c["dropped"]:
        out += ["", "## Checks", ""]
        out += [f"- Number not in its sources — {f}" for f in c["flagged"]] + [f"- Removed — {d}" for d in c["dropped"]]
    return "\n".join(out) + "\n"


def main(argv: Optional[list] = None) -> None:
    from app.ingestion.agentic import connect
    from app.llm import call_trusted

    conn = connect()
    try:
        with conn.cursor() as cur:
            for statement in SCHEMA_STATEMENTS:
                cur.execute(statement)
        conn.commit()
        sources = gather(conn, days=LOOKBACK_DAYS)[:MAX_SOURCES]
        if len(sources) < 8:
            raise SystemExit("Too little checked material for a research memo; nothing written.")
        revisions = guidance_revisions(conn)
        tracked = open_hypotheses(conn)
        result = call_trusted(build_prompt(sources, revisions, tracked), SYSTEM, schema=SCHEMA)
        answer, dropped, flagged = check(result.data or {}, sources, revisions, {h["id"] for h in tracked})
        new_ids, _ = store(conn, answer, sources, result, dropped, flagged)
    finally:
        conn.close()
    print(f"Research memo written: {len(answer['narratives'])} narratives, {len(answer['contradictions'])} contradictions, "
          f"{len(answer['updates'])} hypotheses updated, {len(new_ids)} new, {len(answer['agenda'])} agenda items; "
          f"{len(flagged)} numbers flagged, {len(dropped)} entries removed.")


if __name__ == "__main__":
    main()
