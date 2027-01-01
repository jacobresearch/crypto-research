"""The website version of the daily briefing, published automatically each morning.

    python -m app.public_briefing     # draft the latest stored briefing (no publishing)

app.briefing calls publish_automatically after saving each morning's briefing (the
user chose, on 1 January 2027, to have the briefing published without approval).
Code cuts the public version from the finished briefing, with no model involved:
only the sections in PUBLIC_SECTIONS are carried over, so anything private (research
ideas, system health, or a section added later) stays in the terminal.

A day's draft the user has already edited, approved, rejected or published is left
alone and not published again.

Only briefings written by Claude are offered, and entries summarised by the local
model are left out: local model output is never published.
"""
import hashlib
import re
import sys
from datetime import date
from typing import Optional

from app import drafts
from app.llm import TRUSTED_PROVIDERS

KIND = "briefing"
# Private heading -> heading on the website, in the order the briefing has them.
PUBLIC_SECTIONS = {
    "Needs your attention": "What matters today",
    "News": "News",
    "From podcasts": "From podcasts",
    "From newsletters": "From newsletters",
    "New reports": "New reports",
    "What changed in the dashboards": "What changed in the data",
}
# "Moves in your data" stays private: it lists raw signal names and refers to other
# items by internal numbers (n2, w4), which mean nothing to a reader of the website.
NOTHING_NEW = ("No new data points", "Nothing significant in the feeds", "No dashboard figures changed")
PROVISIONAL = "*(summary by the local model"


def title_for(day: date) -> str:
    return f"Daily briefing: {day:%A} {day.day} {day:%B %Y}"


def without_provisional(text: str) -> str:
    """Drops each top-level bullet marked as summarised by the local model, with its sub-points."""
    entries = re.split(r"\n(?=- |\n)", text)
    return "\n".join(e for e in entries if PROVISIONAL not in e)


def without_data_references(text: str) -> str:
    """Drops "data: <signal>" citations, which point at the terminal, keeping any web sources beside them."""
    def keep_links(match: re.Match) -> str:
        parts = [p.strip() for p in match.group(1).split(";")]
        kept = [p for p in parts if p and not p.startswith("data:")]
        return f" ({'; '.join(kept)})" if kept else ""
    return re.sub(r" ?\(((?:[^()]|\([^()]*\))*?data:[^()]*?(?:\([^()]*\)[^()]*?)*)\)", keep_links, text)


def public_version(markdown: str, headline: str) -> str:
    """The briefing's public sections, opening with the headline as an italic standfirst."""
    out = [f"*{headline.replace('*', '').strip()}*"] if headline.strip() else []
    for section in re.split(r"^## ", markdown, flags=re.M)[1:]:
        heading, _, text = section.partition("\n")
        name = PUBLIC_SECTIONS.get(heading.strip())
        text = without_provisional(text.strip("\n"))
        if not name or not text.strip() or text.strip().startswith(NOTHING_NEW):
            continue
        text = re.sub(r"^  - ", "    - ", text, flags=re.M)  # Markdown nests a list at four spaces
        text = re.sub(r"\]\((?!https?://)[^)]*\)", "]", text)  # links come from feeds: web addresses only
        text = without_data_references(text)
        out.append(f"## {name}\n\n{text}")
    return "\n\n".join(out) + "\n"


def fingerprint(body: str) -> str:
    return hashlib.sha256(body.encode()).hexdigest()


def draft_for_website(conn, day: date, markdown: str, headline: str, written_by: str) -> Optional[int]:
    """Creates or refreshes the day's draft. Returns its id, or None if the user has already worked on it."""
    body = public_version(markdown, headline)
    drafts.ensure_schema(conn)
    with conn.cursor() as cur:
        cur.execute("SELECT id, status, body, metadata->>'generated' FROM drafts "
                    "WHERE kind = %s AND metadata->>'briefing_date' = %s ORDER BY id DESC LIMIT 1;", (KIND, day.isoformat()))
        row = cur.fetchone()
        if row:
            draft_id, status, current, generated = row
            if status != "draft" or fingerprint(current) != generated:
                return None  # approved, rejected, published or edited by the user: leave it alone
            cur.execute("UPDATE drafts SET body = %s, written_by = %s, updated_at = NOW(), "
                        "metadata = metadata || jsonb_build_object('generated', %s::text) WHERE id = %s;",
                        (body, written_by, fingerprint(body), draft_id))
            conn.commit()
            return draft_id
    return drafts.create(conn, KIND, title_for(day), body, [], written_by,
                         metadata={"briefing_date": day.isoformat(), "generated": fingerprint(body)})


def publish_automatically(conn, day: date, markdown: str, headline: str, written_by: str) -> str:
    """Drafts the day's website briefing and publishes it at once. Returns what happened."""
    from app import publish
    draft_id = draft_for_website(conn, day, markdown, headline, written_by)
    if draft_id is None:
        return "The day's website briefing was already reviewed or edited; left alone."
    if not public_version(markdown, headline).strip():
        return "Nothing public in today's briefing; not published."
    drafts.set_status(conn, draft_id, "approved", note="Published automatically each morning")
    url = publish.publish(conn, draft_id)
    return f"Published to the website: {url}"


def main() -> None:
    from app.ingestion.agentic import connect

    conn = connect()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT briefing_date, markdown, content->>'headline', provider, model "
                        "FROM briefings ORDER BY briefing_date DESC LIMIT 1;")
            row = cur.fetchone()
        if not row:
            sys.exit("No briefing stored yet.")
        day, markdown, headline, provider, model = row
        if provider not in TRUSTED_PROVIDERS:
            sys.exit(f"The {day} briefing was written by the local model, so it is not offered for the website.")
        draft_id = draft_for_website(conn, day, markdown, headline or "", f"{provider} ({model})")
    finally:
        conn.close()
    print(f"Draft {draft_id} is ready for review." if draft_id else "The day's draft has already been reviewed or edited; left alone.")


if __name__ == "__main__":
    main()
