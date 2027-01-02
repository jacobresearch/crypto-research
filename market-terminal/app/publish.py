"""Publishes an approved piece to the website: its Research section, or Daily briefing (roadmap item 5.4).

Called from the terminal's "Publish to website" button on an approved draft, where
the user's click is the approval; and, for the daily briefing only, by the morning
briefing job, which the user chose to publish without approval (app.public_briefing).

    python -m app.publish 12 --dry-run     # write the file to a temporary folder and show it; no git

Steps:
1. Renders the draft's Markdown to HTML with raw HTML escaped (as the terminal does).
2. Writes website/content/research/<slug>.json (content/briefings/<date>.json for a briefing), which the website reads at build time.
3. Commits that one file and pushes to main, so Vercel deploys it.
4. Marks the draft published, with its address.

If the push fails, the draft stays approved and the error is returned, so the
user can try again; the local commit is pushed with the next publish.
"""
import argparse
import html
import json
import re
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path
from typing import Optional

import markdown

from app import drafts

REPO = Path(__file__).resolve().parents[2]
CONTENT = REPO / "website/content/research"
BRIEFINGS = REPO / "website/content/briefings"
SITE = "https://www.jacobjoseph.net"
PUBLISHABLE = ("article", "newsletter", "report", "briefing")


def slugify(title: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    if len(slug) > 80:
        slug = slug[:81].rsplit("-", 1)[0]  # end on a whole word
    return slug or "untitled"


def split_standfirst(body: str) -> tuple:
    """(standfirst, rest): a draft opens with its standfirst in italics."""
    m = re.match(r"\s*\*(?!\*)(.+?)\*\s*\n", body)
    if m:
        return m.group(1).strip(), body[m.end():].lstrip()
    return "", body


def render(body: str) -> str:
    return markdown.markdown(html.escape(body), extensions=["tables", "sane_lists"])


def build(draft: dict, today: date) -> dict:
    standfirst, rest = split_standfirst(draft["body"])
    if draft["kind"] == "briefing":
        day = date.fromisoformat(draft["metadata"]["briefing_date"])
        return {
            "slug": day.isoformat(),
            "kind": "briefing",
            "title": draft["title"],
            "published": day.isoformat(),
            "standfirst": standfirst,
            "url": f"{SITE}/briefing/{day.isoformat()}",
            "html": render(rest),
            "draft_id": draft["id"],
        }
    slug = draft["metadata"].get("slug") or slugify(draft["title"])
    return {
        "slug": slug,
        "kind": "article" if draft["kind"] == "report" else draft["kind"],
        "title": draft["title"],
        "date": f"{today.day} {today:%b %Y}",
        "published": today.isoformat(),
        "standfirst": standfirst,
        "description": standfirst,
        "topics": draft["metadata"].get("topic") or draft["title"],
        "url": f"{SITE}/research/{slug}",
        "source": "jacobjoseph.net",
        "html": render(rest),
        "sources": draft["sources"],
        "draft_id": draft["id"],
    }


def git(*args: str) -> str:
    done = subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, text=True, timeout=120)
    if done.returncode != 0:
        raise RuntimeError(f"git {args[0]} failed: {(done.stderr or done.stdout).strip()[-300:]}")
    return done.stdout.strip()


def load(conn, draft_id: int) -> dict:
    with conn.cursor() as cur:
        cur.execute("SELECT id, kind, title, body, sources, status, metadata FROM drafts WHERE id = %s;", (draft_id,))
        row = cur.fetchone()
    if not row:
        raise ValueError(f"no draft {draft_id}")
    return dict(zip(("id", "kind", "title", "body", "sources", "status", "metadata"), row))


def publish(conn, draft_id: int, dry_run: bool = False) -> str:
    """Publishes the draft and returns its address. Raises with a reason if it can't."""
    draft = load(conn, draft_id)
    if draft["kind"] not in PUBLISHABLE:
        raise ValueError(f"a {draft['kind']} is not published to the website")
    if draft["status"] != "approved" and not dry_run:
        raise ValueError("only an approved draft can be published")
    piece = build(draft, date.today())
    folder = Path(tempfile.mkdtemp(prefix="publish-")) if dry_run else BRIEFINGS if draft["kind"] == "briefing" else CONTENT
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{piece['slug']}.json"
    if path.exists() and json.loads(path.read_text()).get("draft_id") != draft_id:
        if draft["kind"] == "briefing":
            raise ValueError("a briefing for this day is already on the website")
        piece["slug"] = f"{piece['slug']}-{draft_id}"
        piece["url"] = f"{SITE}/research/{piece['slug']}"
        path = folder / f"{piece['slug']}.json"
    path.write_text(json.dumps(piece, indent=2, ensure_ascii=False) + "\n")
    if dry_run:
        return str(path)

    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        path.unlink()
        raise RuntimeError("the repository is not on main; publish from main")
    relative = str(path.relative_to(REPO))
    git("add", relative)
    git("commit", "-m", f"Publish: {draft['title']}\n\nApproved and published from the research terminal (draft {draft_id}).", "--", relative)
    try:
        git("push", "origin", "main")
    except RuntimeError:
        # The Mac's copy is behind GitHub (new code was pushed since its last pull):
        # bring it up to date, keeping this commit on top, and push again.
        try:
            git("pull", "--rebase", "--autostash", "origin", "main")
        except RuntimeError:
            subprocess.run(["git", "-C", str(REPO), "rebase", "--abort"], capture_output=True)
            raise
        git("push", "origin", "main")
    with conn.cursor() as cur:
        cur.execute("UPDATE drafts SET metadata = metadata || %s WHERE id = %s;",
                    (json.dumps({"slug": piece["slug"], "url": piece["url"], "published_on": piece["published"]}), draft_id))
    conn.commit()
    drafts.set_status(conn, draft_id, "published")
    if draft["kind"] == "briefing":
        start_public_audio(piece["slug"])
    return piece["url"]


def start_public_audio(day: str) -> None:
    """Reads the just-published briefing aloud for the website, in the background (it takes a
    minute or two), and commits the MP3 separately. A failure never affects the publish."""
    log = REPO / "pipeline/logs/public_audio.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    try:
        subprocess.Popen([sys.executable, "-m", "app.public_audio", "--date", day, "--commit"],
                         cwd=str(REPO / "market-terminal"), stdout=open(log, "a"), stderr=subprocess.STDOUT,
                         start_new_session=True)
    except OSError:
        pass


def main(argv: Optional[list] = None) -> None:
    from app.ingestion.agentic import connect

    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("draft_id", type=int)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    conn = connect()
    try:
        print(publish(conn, args.draft_id, dry_run=args.dry_run))
    finally:
        conn.close()


if __name__ == "__main__":
    main()
