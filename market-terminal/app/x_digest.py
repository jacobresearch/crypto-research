"""X digests: Jacob's Grok bot reads the accounts he follows on X and writes a research digest
to Notion every 3 days. This imports each new digest into the knowledge base.

    python -m app.x_digest                 # import new digests from Notion (run before the briefing)
    python -m app.x_digest --file D.json   # import a digest saved as a file
    python -m app.x_digest --check         # list the Notion pages and what would be imported

Notion: each digest is a child page of the page in NOTION_X_DIGEST_PAGE, titled
"X digest YYYY-MM-DD", holding the digest JSON in a code block. "X account upkeep YYYY-MM-DD"
pages (monthly) are saved to data/x_digest/ for reference and not imported. The Mac reads
with an internal Notion integration (NOTION_TOKEN, read-only), which can see only the pages
shared with it.

Each post becomes a document of kind x_post: the author as source, Grok's summary, its "why
it matters" and each figure with its source as an item. Grok's category maps to a sector where
one matches; the tagging step re-sorts the rest. PRIVATE: posts are other people's words, summarised
by Grok and not checked against the post, so they stay in the terminal and the private brief.
"""
import argparse
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import requests

from app import documents

KIND = "x_post"
ROOT = Path(__file__).resolve().parents[1]
SAVE_DIR = ROOT / "data/x_digest"
NOTION = "https://api.notion.com/v1"
NOTION_VERSION = "2022-06-28"
TIMEOUT = 30
CATEGORY_SECTORS = {"space economy": "space-economy", "quantum computing": "quantum-computing", "quantum": "quantum-computing",
                    "tokenisation": "tokenization", "artificial intelligence": "ai", "cyber": "cybersecurity"}
DIGEST_TITLE = re.compile(r"^X digest (\d{4}-\d{2}-\d{2})", re.I)
UPKEEP_TITLE = re.compile(r"^X account upkeep (\d{4}-\d{2}-\d{2})", re.I)


# --- Notion --------------------------------------------------------------------

def page_id(link: str) -> str:
    """The 32-character page id at the end of a Notion link (or the id itself)."""
    found = re.findall(r"[0-9a-f]{32}|[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", (link or "").lower())
    if not found:
        raise ValueError("NOTION_X_DIGEST_PAGE is not a Notion page link or id")
    return found[-1].replace("-", "")


def children(block: str, token: str) -> list:
    out, cursor = [], None
    while True:
        response = requests.get(f"{NOTION}/blocks/{block}/children", timeout=TIMEOUT,
                                params={"page_size": 100, **({"start_cursor": cursor} if cursor else {})},
                                headers={"Authorization": f"Bearer {token}", "Notion-Version": NOTION_VERSION})
        if response.status_code in (401, 403, 404):
            raise RuntimeError(f"Notion refused ({response.status_code}): is the page connected to the integration?")
        response.raise_for_status()
        data = response.json()
        out += data["results"]
        if not data.get("has_more"):
            return out
        cursor = data["next_cursor"]


def code_text(blocks: list) -> str:
    """The text of every code block, joined: Notion splits long text into 2,000-character pieces."""
    return "".join("".join(t.get("plain_text", "") for t in b["code"]["rich_text"]) for b in blocks if b.get("type") == "code")


def notion_pages(token: str, parent: str) -> list:
    """(kind, date, title, page id) for each digest or upkeep page under the parent, oldest first."""
    pages = []
    for block in children(parent, token):
        if block.get("type") != "child_page":
            continue
        title = block["child_page"]["title"].strip()
        for kind, pattern in (("digest", DIGEST_TITLE), ("upkeep", UPKEEP_TITLE)):
            if m := pattern.match(title):
                pages.append((kind, m.group(1), title, block["id"]))
    return sorted(pages, key=lambda p: p[1])


# --- Parsing -------------------------------------------------------------------

def parse_time(text: str) -> Optional[datetime]:
    text = (text or "").strip().replace(" GMT", "+00:00").replace("Z", "+00:00")
    for fmt in ("%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%d %H:%M:%S%z", "%Y-%m-%dT%H:%M%z"):
        try:
            return datetime.strptime(text, fmt).astimezone(timezone.utc)
        except ValueError:
            pass
    return None


def figures(value) -> list:
    """Figures as [{"text", "source"}]: the new list format, or the first sample's single string."""
    if isinstance(value, list):
        return [{"text": str(f.get("text", "")).strip(), "source": f.get("source") or None}
                for f in value if isinstance(f, dict) and str(f.get("text", "")).strip()]
    if isinstance(value, str) and value.strip():
        out = []
        for part in re.split(r"(?<=\))\.\s+|(?<=\))\s*;\s+", value.strip()):
            m = re.match(r"(.*)\(([^()]*)\)\.?\s*$", part.strip(), re.S)
            text, source = (m.group(1).strip(" .;"), m.group(2).strip()) if m else (part.strip(" ."), None)
            out.append({"text": text, "source": None if not source or source.lower() == "source not stated" else source})
        return [f for f in out if f["text"]]
    return []


def sector(category: str, slugs: set) -> list:
    key = (category or "").strip().lower()
    slug = CATEGORY_SECTORS.get(key, re.sub(r"[^a-z0-9]+", "-", key).strip("-"))
    return [slug] if slug in slugs else []


def posts(digest: dict, slugs: set) -> list:
    out = []
    for item in digest.get("items") or []:
        url = str(item.get("url") or "").strip()
        summary = str(item.get("summary") or "").strip()
        if not re.match(r"https://(x|twitter)\.com/", url) or not summary:
            continue
        author = str(item.get("author") or "").strip() or "@" + url.split("/")[3]
        first = re.split(r"(?<=[.!?])\s", summary, 1)[0]
        out.append({"author": author, "url": url, "posted": parse_time(item.get("posted")), "summary": summary,
                    "title": f"{author}: {first[:140]}", "category": item.get("category") or "", "type": item.get("type") or "post",
                    "why": str(item.get("why") or "").strip(), "figures": figures(item.get("figures")),
                    "sectors": sector(item.get("category"), slugs)})
    return out


# --- Storing -------------------------------------------------------------------

def store(conn, digest: dict, origin: str) -> int:
    from app.tagging import load_sectors
    slugs = {s["slug"] for s in load_sectors()[0]}
    day = str(digest.get("date") or "")[:10]
    added = 0
    with conn.cursor() as cur:
        for post in posts(digest, slugs):
            meta = {"private": True, "digest_date": day, "category": post["category"], "type": post["type"], "why": post["why"],
                    "complete": digest.get("complete"), "origin": origin, "summarised_by": "grok"}
            if post["sectors"]:
                meta["tags"] = {"sectors": post["sectors"]}
            cur.execute("""
                INSERT INTO documents (kind, source, title, url, published_at, dedupe_key, categories, status, summary, metadata)
                VALUES (%s, %s, %s, %s, %s, %s, %s, 'summarised', %s, %s) ON CONFLICT (dedupe_key) DO NOTHING RETURNING id;
            """, (KIND, post["author"], post["title"], post["url"], post["posted"] or datetime.now(timezone.utc),
                  documents.dedupe_key(KIND, guid=post["url"].split("?")[0]), post["sectors"], post["summary"], json.dumps(meta)))
            row = cur.fetchone()
            if not row:
                continue
            added += 1
            rows = [("statistic", f["text"], None, f"Source: {f['source']}" if f["source"] else "Source not stated") for f in post["figures"]]
            if post["why"]:
                rows.append(("finding", f"Why it matters: {post['why']}", None, None))
            for kind, text, quote, where in rows:
                cur.execute("INSERT INTO items (document_id, kind, text, quote, location, categories) VALUES (%s, %s, %s, %s, %s, %s);",
                            (row[0], kind, text, quote, where, post["sectors"]))
    conn.commit()
    return added


def save(kind: str, day: str, data: dict) -> Path:
    SAVE_DIR.mkdir(parents=True, exist_ok=True)
    path = SAVE_DIR / f"{'x-digest' if kind == 'digest' else 'x-account-upkeep'}-{day}.json"
    path.write_text(json.dumps(data, indent=1, ensure_ascii=False))
    return path


def run(check: bool = False) -> str:
    from dotenv import load_dotenv
    from app.ingestion.agentic import ENV_PATH, connect
    load_dotenv(ENV_PATH)
    token, link = os.environ.get("NOTION_TOKEN"), os.environ.get("NOTION_X_DIGEST_PAGE")
    if not token or not link:
        return "Skipped: NOTION_TOKEN and NOTION_X_DIGEST_PAGE are not set in .env"
    done = []
    conn = None if check else connect()
    try:
        for kind, day, title, pid in notion_pages(token, page_id(link)):
            saved = SAVE_DIR / f"{'x-digest' if kind == 'digest' else 'x-account-upkeep'}-{day}.json"
            if saved.exists() and not check:
                continue
            text = code_text(children(pid, token))
            try:
                data = json.loads(text)
            except json.JSONDecodeError as exc:
                done.append(f"{title}: no readable JSON ({exc.msg})")
                continue
            if check:
                done.append(f"{title}: {len(data.get('items') or [])} posts" if kind == "digest" else f"{title}: upkeep")
                continue
            added = store(conn, data, f"notion:{pid}") if kind == "digest" else 0
            save(kind, day, data)
            done.append(f"{title}: {added} posts added" if kind == "digest" else f"{title}: saved")
    finally:
        if conn:
            conn.close()
    return "; ".join(done) or "No new digests"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--file", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.file:
        from app.ingestion.agentic import connect
        data = json.loads(args.file.read_text())
        conn = connect()
        try:
            print(f"{store(conn, data, f'file:{args.file.name}')} posts added")
        finally:
            conn.close()
        save("digest", str(data.get("date", ""))[:10], data)
        return
    try:
        print(run(args.check))
    except (requests.RequestException, RuntimeError, ValueError) as exc:
        print(f"X digest import failed: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
