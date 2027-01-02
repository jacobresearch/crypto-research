"""The production agent (Agents 10, 11 and 12, and chart ideas for 7 and 8, in PROJECT_VISION.md).

    python -m app.run app.production            # whatever is due today
    python -m app.production --podcast          # the weekly audio briefing script (Fridays)
    python -m app.production --report           # the monthly deep-dive report (first Monday)
    python -m app.production --ideas            # chart and dataset ideas (Wednesdays)
    python -m app.production --video 12         # a video script for approved article 12

Everything here is a draft in the terminal's queue, written from checked
material with numbered sources, with any number the sources lack flagged.
NOTHING IS PUBLISHED OR POSTED. An approved podcast script can be rendered to
an audio file on the Mac from the terminal (render_audio); the file stays on
the Mac until the user chooses to use it.

Video scripts are made for approved articles by app.distribution.
"""
import argparse
import re
import subprocess
from datetime import date
from pathlib import Path
from typing import Optional

from app import drafts
from app.drafting import VOICE, append_sources, flag_numbers, gather, numbered, research_ideas

AUDIO_DIR = Path(__file__).resolve().parents[2] / "pipeline/audio_out"
VOICE_NAME = "Daniel"  # British English; an enhanced voice can be downloaded in System Settings
FFMPEG = str(Path.home() / ".local/bin/ffmpeg")


def save(conn, kind: str, title: str, body: str, sources: list, result, flagged_text: str,
         extra: Optional[dict] = None, parent_id: Optional[int] = None, append: bool = True) -> int:
    flagged = flag_numbers(flagged_text, sources)
    body = append_sources(body, sources) if append else body
    cited = sorted({int(n) for n in re.findall(r"\[(\d+)\]", body) if 1 <= int(n) <= len(sources)})
    return drafts.create(conn, kind, title.strip(), body,
                         [{"id": sources[n - 1]["id"], "title": sources[n - 1]["title"], "url": sources[n - 1].get("url")} for n in cited],
                         written_by=f"{result.provider} ({result.model})", parent_id=parent_id,
                         metadata=dict(extra or {}, flagged=flagged, cost_usd_equivalent=result.cost_usd_equivalent))


# --- Podcast -------------------------------------------------------------------------

PODCAST_SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["title", "script", "show_notes"],
    "properties": {
        "title": {"type": "string"},
        "script": {"type": "string", "description": "The spoken script, 1,200 to 1,500 words, with [n] citations."},
        "show_notes": {"type": "string", "description": "Markdown: a two-sentence summary, then the topics as bullets with [n] citations."},
    },
}


def draft_podcast(conn) -> int:
    from app.llm import call_trusted

    sources = gather(conn, days=7)[:30]
    if len(sources) < 5:
        raise RuntimeError("too few checked sources this week for a podcast")
    result = call_trusted("\n".join([
        f"Write the script for this week's audio briefing (week to {date.today():%-d %B %Y}), about eight to ten minutes read aloud.",
        "It is narrated by one voice, so write for the ear: short sentences, signposting ('First...', 'The second story...'),"
        " numbers said simply ('about 220 billion dollars'), no tables, no lists, no URLs. Credit sources by name when speaking"
        " ('according to the Bank for International Settlements'). Keep [n] citations after each claim so it can be checked;"
        " they are removed before narration. Open with what matters most this week, cover three or four stories, end with"
        " what to watch next week.", "", "Sources:", numbered(sources)]), VOICE, schema=PODCAST_SCHEMA)
    a = result.data or {}
    body = f"## Script\n\n{a['script'].strip()}\n\n## Show notes\n\n{a['show_notes'].strip()}"
    return save(conn, "podcast_script", a["title"], body, sources, result, a["script"] + " " + a["show_notes"],
                {"voice": VOICE_NAME})


def spoken_text(body: str) -> str:
    """The script part of a podcast draft, without citations or Markdown, ready to narrate."""
    script = body.split("## Script", 1)[-1].split("## Show notes", 1)[0]
    script = re.sub(r"\s*\[\d+\](\[\d+\])*", "", script)
    script = re.sub(r"[*_#>`]", "", script)
    return re.sub(r"\n{3,}", "\n\n", script).strip()


def render_audio(conn, draft_id: int) -> Path:
    """Narrates an approved podcast script to an MP3 on the Mac. Publishes nothing."""
    with conn.cursor() as cur:
        cur.execute("SELECT kind, status, body FROM drafts WHERE id = %s;", (draft_id,))
        row = cur.fetchone()
    if not row or row[0] != "podcast_script":
        raise ValueError("not a podcast script")
    if row[1] not in ("approved", "scheduled", "published"):
        raise ValueError("approve the script before rendering it")
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    text_path, aiff, mp3 = (AUDIO_DIR / f"{draft_id}{ext}" for ext in (".txt", ".aiff", ".mp3"))
    text_path.write_text(spoken_text(row[2]))
    subprocess.run(["/usr/bin/say", "-v", VOICE_NAME, "-r", "175", "-f", str(text_path), "-o", str(aiff)],
                   check=True, timeout=900)
    subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-i", str(aiff), "-codec:a", "libmp3lame", "-b:a", "96k", str(mp3)],
                   check=True, timeout=600)
    aiff.unlink(missing_ok=True)
    with conn.cursor() as cur:
        cur.execute("UPDATE drafts SET metadata = metadata || jsonb_build_object('audio_file', %s::text) WHERE id = %s;",
                    (mp3.name, draft_id))
    conn.commit()
    return mp3


# --- Video ----------------------------------------------------------------------------

VIDEO_SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["title", "hook", "scenes", "description", "thumbnail"],
    "properties": {
        "title": {"type": "string"},
        "hook": {"type": "string", "description": "The first five seconds, spoken."},
        "scenes": {"type": "array", "minItems": 4, "maxItems": 12, "items": {
            "type": "object", "additionalProperties": False, "required": ["narration", "visual", "on_screen", "seconds"],
            "properties": {"narration": {"type": "string"},
                           "visual": {"type": "string", "description": "A chart from the dashboards, a data table or simple motion graphics; no stock footage of people."},
                           "on_screen": {"type": "string"}, "seconds": {"type": "integer"}}}},
        "description": {"type": "string", "description": "The YouTube description, with the piece's key points."},
        "thumbnail": {"type": "string"},
    },
}

VIDEO_SYSTEM = VOICE.replace("Cite them inline as [1], [2].", "Use only the approved piece; add no facts or figures.")


def draft_video(conn, article_id: int) -> int:
    from app.llm import call_trusted, untrusted

    with conn.cursor() as cur:
        cur.execute("SELECT kind, status, title, body FROM drafts WHERE id = %s;", (article_id,))
        kind, status, title, body = cur.fetchone()
    if kind != "article" or status not in ("approved", "scheduled", "published"):
        raise ValueError("video scripts are made from approved articles")
    result = call_trusted("\n".join([
        f"Turn this approved article into a 3 to 5 minute explainer video script: {title}",
        "Each scene pairs narration with a visual built from data (the dashboards' charts, a table, simple motion graphics).",
        "", untrusted("article", body)]), VIDEO_SYSTEM, schema=VIDEO_SCHEMA)
    a = result.data or {}
    def cell(text: str) -> str:
        return " / ".join(line.strip() for line in text.replace("|", "/").splitlines() if line.strip())

    rows = "\n".join(f"| {n} | {s['seconds']}s | {cell(s['narration'])} | {cell(s['visual'])} | {cell(s['on_screen'])} |"
                     for n, s in enumerate(a.get("scenes", []), 1))
    total = sum(s["seconds"] for s in a.get("scenes", []))
    text = "\n".join([f"**Hook:** {a['hook']}", "", f"**Running time:** about {total // 60} min {total % 60} s", "",
                      "| # | Time | Narration | Visual | On screen |", "|---|---|---|---|---|", rows, "",
                      "## Description", "", a["description"], "", "## Thumbnail", "", a["thumbnail"]])
    # Only what is said or shown is checked; scene numbers and timings are not claims.
    spoken = " ".join([a["hook"], a["description"]] + [f"{s['narration']} {s['on_screen']}" for s in a.get("scenes", [])])
    flagged = flag_numbers(spoken, [{"text": body}])
    return drafts.create(conn, "video_script", a["title"], text, [], f"{result.provider} ({result.model})", parent_id=article_id,
                         channel="YouTube", metadata={"flagged": flagged, "cost_usd_equivalent": result.cost_usd_equivalent})


# --- Monthly report ----------------------------------------------------------------------

REPORT_SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["title", "standfirst", "body"],
    "properties": {"title": {"type": "string"}, "standfirst": {"type": "string"},
                   "body": {"type": "string", "description": "2,000 to 3,000 words in Markdown with ## sections."}},
}


def draft_report(conn) -> int:
    from app.llm import call_trusted

    sources = gather(conn, days=31)[:60]
    if len(sources) < 10:
        raise RuntimeError("too few checked sources this month for a report")
    month = f"{date.today().replace(day=1):%B %Y}"
    result = call_trusted("\n".join([
        f"Write the monthly research review for the month before {month}: a deep dive for institutional readers.",
        "Structure: headline; one-sentence standfirst; 'Summary' (five bullet points); one section per sector where the month"
        " brought real developments (AI, robotics, payments and fintech, tokenization, crypto and stablecoins, macro), each with"
        " what happened, the evidence, and what it means; a 'Connections' section on links across sectors; 'Outlook' with what"
        " to watch next month and what would change the view. 2,000 to 3,000 words. Leave out sectors with nothing material.",
        "", "Sources:", numbered(sources)]), VOICE, schema=REPORT_SCHEMA)
    a = result.data or {}
    body = f"*{a['standfirst'].strip()}*\n\n{a['body'].strip()}"
    return save(conn, "report", a["title"], body, sources, result, a["body"], {"month": month})


# --- Chart and dataset ideas -----------------------------------------------------------------

IDEAS_SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["ideas"],
    "properties": {"ideas": {"type": "array", "minItems": 1, "maxItems": 4, "items": {
        "type": "object", "additionalProperties": False,
        "required": ["title", "question", "chart", "data_needed", "dashboard", "why_now", "cites"],
        "properties": {
            "title": {"type": "string"}, "question": {"type": "string", "description": "What the chart answers."},
            "chart": {"type": "string", "description": "Chart type and what it plots."},
            "data_needed": {"type": "string", "description": "The data and where it might come from, marked 'to verify' unless it is already collected."},
            "dashboard": {"type": "string"}, "why_now": {"type": "string"},
            "cites": {"type": "array", "items": {"type": "integer"}}}}}},
}


def existing_signals(conn) -> list:
    with conn.cursor() as cur:
        cur.execute("SELECT DISTINCT signal_name FROM signals ORDER BY 1;")
        return [r[0] for r in cur.fetchall()]


def draft_ideas(conn) -> list:
    from app.llm import call_trusted

    sources = gather(conn, days=14)[:40]
    ideas = research_ideas(conn, days=14)
    result = call_trusted("\n".join([
        "Propose up to four new charts or datasets for the research website's dashboards that would answer a question the"
        " recent material raises and the dashboards do not yet answer. Favour proprietary combinations of data over"
        " replicating standard databases. For data sources, say 'already collected' only if it is in the list of existing"
        " signals; otherwise name a plausible source and mark it 'to verify'.", "",
        "Existing signals:", ", ".join(existing_signals(conn)), "", "Research ideas noted recently:", *[f"- {i}" for i in ideas[:25]],
        "", "Sources:", numbered(sources)]), VOICE, schema=IDEAS_SCHEMA)
    made = []
    for idea in (result.data or {}).get("ideas", []):
        refs = " ".join(f"[{n}]" for n in idea.get("cites", []) if 1 <= n <= len(sources))
        body = "\n\n".join([f"**Question:** {idea['question']}", f"**Chart:** {idea['chart']}", f"**Data:** {idea['data_needed']}",
                            f"**Dashboard:** {idea['dashboard']}", f"**Why now:** {idea['why_now']} {refs}".rstrip()])
        made.append(save(conn, "chart_idea", idea["title"], body, sources, result, body,
                         {"note": "Approving queues it: Codex builds it overnight on its own branch, and Claude reviews it before anything is published."}))
    return made


def main(argv: Optional[list] = None) -> None:
    from app.ingestion.agentic import connect

    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--podcast", action="store_true")
    parser.add_argument("--report", action="store_true")
    parser.add_argument("--ideas", action="store_true")
    parser.add_argument("--video", type=int, metavar="ARTICLE_ID")
    args = parser.parse_args(argv)
    today = date.today()
    explicit = args.podcast or args.report or args.ideas or args.video
    conn = connect()
    try:
        drafts.ensure_schema(conn)
        if args.video:
            print(f"Video script drafted: draft {draft_video(conn, args.video)}")
        if args.podcast or (not explicit and today.weekday() == 4):
            print(f"Podcast script drafted: draft {draft_podcast(conn)}")
        if args.report or (not explicit and today.weekday() == 0 and today.day <= 7):
            print(f"Monthly report drafted: draft {draft_report(conn)}")
        if args.ideas or (not explicit and today.weekday() == 2):
            print(f"Chart ideas drafted: drafts {', '.join(map(str, draft_ideas(conn)))}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
