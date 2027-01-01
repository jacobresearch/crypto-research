"""DePIN disclosure collector: project blogs and updates, read like earnings releases.

Much of a DePIN network's operating data (users, stations, kilometres mapped, revenue)
never reaches an API or a blockchain: it is published in the project's blog posts and
monthly updates. This does for those posts what app.deck_collector and app.decks do for
company presentations, in two steps:

1. Collect. Each project's sitemaps (app/config/depin_sources.yaml) list its posts. New
   posts are fetched, their text and publication date kept in
   data/depin_disclosures/<PROJECT>/ (private; .sources.json records each post's address,
   title, date, where the date came from, and a hash). Posts before `start` are skipped.
2. Extract. Claude reads each post with figures in it and returns the project's metrics,
   each with the sentence it came from. A figure is kept only if its quote is in the
   post and its value is written in the quote; the rest are recorded as dropped.

Every figure carries a confidence class:
    A  reproducible blockchain data          (from the on-chain imports, not this module)
    B  first-party operational data (APIs)   (from the API imports, not this module)
    C  official report or announcement       (a figure a project states in its own post)
    D  independently disclosed relationship  (set by hand when a customer confirms it)
    E  our calculation from stated figures   (set where we derive a figure)
    F  claim without sufficient support      (targets, forecasts and aspirations)
so the website can show how much each figure rests on. Figures are never interpolated:
a period with no disclosure stays blank.

The same two steps read humanoid robot companies' newsrooms (--set humanoids, config
app/config/humanoid_sources.yaml, signal humanoid_disclosures): units built, shipped, on
order and deployed, as each company states them. Those are class C at best: no one checks them.

Runs on the Mac (Claude Code) after the company collector:
    ./venv/bin/python -m app.depin_disclosures                 # collect and extract
    ./venv/bin/python -m app.depin_disclosures --collect-only
    ./venv/bin/python -m app.depin_disclosures --project GEOD --max-posts 5
    ./venv/bin/python -m app.depin_disclosures --set humanoids
    ./venv/bin/python -m app.depin_disclosures --set desci     # BIO, VitaDAO, ResearchHub
"""
import argparse
import hashlib
import json
import re
import sys
import time
import xml.etree.ElementTree as ET
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Optional
from urllib.parse import urlparse

import requests
import yaml

from app.decks import normalise, written_in

ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / "app/config/depin_sources.yaml"
ARCHIVE = ROOT / "data/depin_disclosures"
SIGNAL = "depin_disclosures"
KIND = "depin_disclosure"
# Each set: its config, private archive, signal and how the model should see the writer.
SETS = {
    "depin": {"config": CONFIG_PATH, "archive": ARCHIVE, "signal": SIGNAL, "subject": "a DePIN project"},
    "humanoids": {"config": ROOT / "app/config/humanoid_sources.yaml", "archive": ROOT / "data/humanoid_disclosures",
                  "signal": "humanoid_disclosures", "subject": "a humanoid robot company"},
    "desci": {"config": ROOT / "app/config/desci_sources.yaml", "archive": ROOT / "data/desci_disclosures",
              "signal": "desci_disclosures", "subject": "a decentralised science (DeSci) project"},
}
TIMEOUT_SECONDS = 60
PAUSE_SECONDS = 1.0
MAX_NEW_POSTS = 60        # per project per run, so a first backfill is spread over a few mornings
MAX_EXTRACTIONS = 40      # per run, across projects
MAX_CHARS_FOR_MODEL = 30000
MIN_CHARS = 400
UNITS = ["count", "usd", "tb", "gb", "km", "hours", "percent", "tokens"]
KINDS = ["cumulative", "point_in_time", "period", "target", "forecast"]
CLASSES = {
    "A": "Reproducible blockchain data",
    "B": "First-party operational data (API)",
    "C": "Official report or announcement",
    "D": "Independently disclosed commercial relationship",
    "E": "Our calculation from stated figures",
    "F": "Claim without sufficient support (target, forecast or aspiration)",
}
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-GB,en;q=0.9",
}
FIGURE = re.compile(r"\d[\d,.]*\s*(?:%|k\b|m\b|b\b|thousand|million|billion|tb|gb|pb|km|kilomet)|\d{1,3}(?:,\d{3})+|\d{4,}", re.I)


def load_config(path: Path = CONFIG_PATH) -> dict:
    return yaml.safe_load(path.read_text())


# --- Step 1: collect ---------------------------------------------------------------------

def session() -> requests.Session:
    s = requests.Session()
    s.headers.update(HEADERS)
    return s


def sitemap_entries(xml: bytes, fetch) -> list:
    """[(address, lastmod or None)] from a sitemap, following a sitemap index to its children."""
    root = ET.fromstring(xml)
    tag = root.tag.split("}")[-1]
    ns = {"s": root.tag.split("}")[0].strip("{")} if "}" in root.tag else {}
    find = (lambda el, name: el.find(f"s:{name}", ns)) if ns else (lambda el, name: el.find(name))
    items = root.findall("s:sitemap", ns) if ns else root.findall("sitemap")
    if tag == "sitemapindex":
        out = []
        for child in items:
            loc = find(child, "loc")
            if loc is not None and loc.text:
                try:
                    out += sitemap_entries(fetch(loc.text.strip()), fetch)
                except (requests.RequestException, ET.ParseError):
                    continue
        return out
    urls = root.findall("s:url", ns) if ns else root.findall("url")
    out = []
    for u in urls:
        loc, mod = find(u, "loc"), find(u, "lastmod")
        if loc is not None and loc.text:
            out.append((loc.text.strip(), (mod.text or "").strip()[:10] if mod is not None and mod.text else None))
    return out


def wanted(url: str, project: dict) -> bool:
    path = urlparse(url).path
    if not any(p in path for p in project.get("include") or ["/"]):
        return False
    if any(p in path for p in project.get("exclude") or []):
        return False
    return path.rstrip("/") not in {p.rstrip("/") for p in project.get("include") or []}  # not the index page itself


class Page(HTMLParser):
    """The post's title, publication date and readable text."""
    SKIP = {"script", "style", "nav", "footer", "header", "noscript", "svg", "form"}
    BLOCKS = {"p", "h1", "h2", "h3", "h4", "li", "td", "th", "blockquote", "figcaption"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title, self.dates, self.parts, self._skip, self._buf, self._in_title, self._ld = "", [], [], 0, [], False, False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in self.SKIP:
            self._skip += 1
        if tag == "title":
            self._in_title = True
        if tag == "meta" and (a.get("property") or a.get("name") or a.get("itemprop")) in (
                "article:published_time", "og:published_time", "datePublished", "publish_date", "date"):
            if a.get("content"):
                self.dates.append(("meta", a["content"][:10]))
        if tag == "time" and a.get("datetime"):
            self.dates.append(("time", a["datetime"][:10]))
        if tag == "script" and a.get("type") == "application/ld+json":
            self._ld = True

    def handle_endtag(self, tag):
        if tag in self.SKIP and self._skip:
            self._skip -= 1
        if tag == "script":
            self._ld = False
        if tag == "title":
            self._in_title = False
        if tag in self.BLOCKS and self._buf:
            text = " ".join(" ".join(self._buf).split())
            if text:
                self.parts.append(text)
            self._buf = []

    def handle_data(self, data):
        if self._ld:
            m = re.search(r'"datePublished"\s*:\s*"(\d{4}-\d{2}-\d{2})', data)
            if m:
                self.dates.append(("json-ld", m.group(1)))
            return
        if self._in_title:
            self.title += data
        elif not self._skip:
            self._buf.append(data)


def read_post(html: str) -> dict:
    p = Page()
    p.feed(html)
    order = {"json-ld": 0, "meta": 1, "time": 2}
    dates = sorted((order[k], d) for k, d in p.dates if re.fullmatch(r"\d{4}-\d{2}-\d{2}", d))
    return {"title": " ".join(p.title.split()), "published": dates[0][1] if dates else None,
            "date_source": [k for k, v in order.items() if dates and v == dates[0][0]][0] if dates else None,
            "text": "\n".join(dict.fromkeys(p.parts))}  # drop repeated blocks, keep order


def slug(url: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", urlparse(url).path.lower()).strip("-")
    return (s[-90:] or "post").lstrip("-")


def read_manifest(folder: Path) -> dict:
    path = folder / ".sources.json"
    return json.loads(path.read_text()) if path.exists() else {}


def write_manifest(folder: Path, manifest: dict) -> None:
    (folder / ".sources.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")


def collect(ticker: str, project: dict, http: requests.Session, start: str, root: Path = ARCHIVE) -> dict:
    """Fetches new posts. Returns counts for the log."""
    folder = root / ticker
    folder.mkdir(parents=True, exist_ok=True)
    manifest = read_manifest(folder)
    seen = {m["url"] for m in manifest.values()}

    def fetch(url: str) -> bytes:
        r = http.get(url, timeout=TIMEOUT_SECONDS)
        r.raise_for_status()
        return r.content

    entries = []
    for sm in project["sitemaps"]:
        entries += sitemap_entries(fetch(sm), fetch)
    posts = [(u, m) for u, m in dict(entries).items() if wanted(u, project)]
    # Newest first, where the sitemap dates them, so a capped first run gets recent posts.
    posts.sort(key=lambda p: p[1] or "", reverse=True)
    new = [(u, m) for u, m in posts if u not in seen and (not m or m >= start)]
    saved = early = failed = 0
    for url, lastmod in new[:MAX_NEW_POSTS]:
        time.sleep(PAUSE_SECONDS)
        try:
            post = read_post(http.get(url, timeout=TIMEOUT_SECONDS).text)
        except requests.RequestException:
            failed += 1
            continue
        published, source = post["published"], post["date_source"]
        if not published and lastmod:
            published, source = lastmod, "sitemap (may be the last update)"
        name = slug(url)
        entry = {"url": url, "title": post["title"], "published": published, "date_source": source,
                 "chars": len(post["text"]), "sha256": hashlib.sha256(post["text"].encode()).hexdigest(),
                 "fetched": date.today().isoformat(), "file": f"{name}.txt"}
        if published and published < start:
            entry["skipped"] = "before start"
            early += 1
        else:
            (folder / entry["file"]).write_text(f"{post['title']}\n{url}\nPublished: {published}\n\n{post['text']}\n")
            saved += 1
        manifest[name] = entry
    write_manifest(folder, manifest)
    return {"listed": len(posts), "new": len(new), "saved": saved, "before_start": early, "failed": failed,
            "left_for_later": max(0, len(new) - MAX_NEW_POSTS)}


# --- Step 2: extract ---------------------------------------------------------------------

SYSTEM = """You extract operating and financial figures from {subject}'s own blog post, news
release or update, the way an analyst reads an earnings release.

Rules:
- Extract only the metrics listed, and only figures the post states about this company or project
  itself (a customer's own fleet counts only if the post says the units are this company's).
  Ignore figures about the market, competitors or the wider industry.
- The quote must be copied exactly from the post: one sentence or table cell containing the figure.
- value is the number as a plain figure: "1.2 million" is 1200000, "$7.3M" is 7300000, "45%" is 45.
- approximate is true when the post qualifies the figure ("over", "more than", "nearly", "~", "+").
- kind: cumulative (a running total to date), point_in_time (a level at a date, such as users now),
  period (over a stated period, such as revenue in Q3), target or forecast (a goal or projection).
- as_of: the date the figure refers to, YYYY-MM-DD or YYYY-MM, if the post states or clearly implies
  it; otherwise null (the publication date is used). period: the period as written, or "".
- Never calculate, convert currencies or estimate. If a metric is not stated, leave it out.
- Return an empty list when the post has no such figures (guides, opinion, product explainers)."""


def schema(project: dict) -> dict:
    return {"type": "object", "additionalProperties": False, "required": ["figures"],
            "properties": {"figures": {"type": "array", "items": {
                "type": "object", "additionalProperties": False,
                "required": ["metric", "value", "unit", "kind", "approximate", "as_of", "period", "quote"],
                "properties": {"metric": {"type": "string", "enum": list(project["metrics"])},
                               "value": {"type": "number"}, "unit": {"type": "string", "enum": UNITS},
                               "kind": {"type": "string", "enum": KINDS}, "approximate": {"type": "boolean"},
                               "as_of": {"type": ["string", "null"]}, "period": {"type": "string"},
                               "quote": {"type": "string"}}}}}}


def prompt(project: dict, text: str) -> str:
    from app.llm import untrusted
    lines = [f"Project: {project['name']}. Metrics to extract:"]
    lines += [f"- {k}: {d}" for k, d in project["metrics"].items()]
    lines += ["", "The post:", untrusted("post", text[:MAX_CHARS_FOR_MODEL]), "", "Return the figures as JSON in the required format."]
    return "\n".join(lines)


SCALES = ((1e9, ("billion", "bn", "b")), (1e6, ("million", "mn", "m")), (1e3, ("thousand", "k")))


def stated(value: float, quote: str) -> bool:
    """True if the quote writes the value, directly or scaled ("1.2 million", "$7.3M", "90K")."""
    if written_in(value, quote):
        return True
    low = quote.lower()
    for size, words in SCALES:
        if abs(value) >= size and written_in(round(value / size, 3), quote) and any(re.search(rf"\d\s*{w}\b", low) for w in words):
            return True
    return False


def check(answer: dict, text: str, project: dict) -> tuple:
    kept, dropped, body = [], [], normalise(text)
    for f in answer.get("figures") or []:
        label = f"{f.get('metric')} {f.get('value')}"
        quote = str(f.get("quote") or "")
        if f.get("metric") not in project["metrics"]:
            dropped.append(f"{label}: not a listed metric")
        elif len(quote) < 6 or normalise(quote) not in body:
            dropped.append(f"{label}: quote not in the post")
        elif not stated(float(f["value"]), quote):
            dropped.append(f"{label}: value not written in its quote")
        else:
            kept.append(f)
    return kept, dropped


def confidence(figure: dict) -> str:
    return "F" if figure["kind"] in ("target", "forecast") else "C"


def to_observation(figure: dict, post: dict) -> dict:
    return {"value": figure["value"], "unit": figure["unit"], "kind": figure["kind"], "approximate": figure["approximate"],
            "as_of": figure.get("as_of") or post["published"], "period": figure.get("period") or "",
            "published": post["published"], "date_source": post["date_source"], "url": post["url"],
            "title": post["title"], "quote": figure["quote"], "confidence": confidence(figure)}


def merge(metadata: dict, ticker: str, project: dict, post: dict, kept: list, dropped: list) -> None:
    p = metadata.setdefault("projects", {}).setdefault(ticker, {"name": project["name"], "metrics": {}, "posts": {}})
    p["name"] = project["name"]
    p["posts"][post["url"]] = {"title": post["title"], "published": post["published"], "kept": len(kept), "dropped": dropped}
    for f in kept:
        obs = to_observation(f, post)
        rows = [o for o in p["metrics"].setdefault(f["metric"], []) if o["url"] != post["url"] or o["quote"] != obs["quote"]]
        rows.append(obs)
        rows.sort(key=lambda o: (str(o["as_of"]), str(o["published"])))
        p["metrics"][f["metric"]] = rows
    p["definitions"] = project["metrics"]


def has_figures(text: str) -> bool:
    return len(text) >= MIN_CHARS and bool(FIGURE.search(text))


def extract(ticker: str, project: dict, metadata: dict, budget: int, root: Path = ARCHIVE,
            subject: str = "a DePIN project") -> tuple:
    """Reads this project's unread posts, newest first. Returns (posts read, figures kept)."""
    from app.llm import generate, trusted
    folder = root / ticker
    manifest = read_manifest(folder)
    todo = sorted((k for k, m in manifest.items() if not m.get("skipped") and not m.get("extracted")),
                  key=lambda k: manifest[k].get("published") or "", reverse=True)
    read = figures = 0
    for key in todo:
        entry = manifest[key]
        text = (folder / entry["file"]).read_text()
        if not has_figures(text):
            entry["extracted"] = "no figures"
            continue
        if read >= budget:
            break
        result = generate(prompt(project, text), system=SYSTEM.format(subject=subject),
                          task=f"{ticker} disclosure extraction", schema=schema(project))
        if not trusted(result):
            raise RuntimeError(f"Claude Code and Codex unavailable ({result.fallback_reason}); disclosure figures are only taken from Claude or Codex")
        kept, dropped = check(result.data or {}, text, project)
        merge(metadata, ticker, project, {**entry, "url": entry["url"]}, kept, dropped)
        entry["extracted"] = date.today().isoformat()
        entry["kept"], entry["dropped"] = len(kept), len(dropped)
        read, figures = read + 1, figures + len(kept)
    write_manifest(folder, manifest)
    return read, figures


def store(conn, metadata: dict, signal: str = SIGNAL) -> None:
    from psycopg2.extras import Json
    metadata["as_of"] = date.today().isoformat()
    metadata["classes"] = CLASSES
    total = sum(len(rows) for p in metadata.get("projects", {}).values() for rows in p["metrics"].values())
    with conn.cursor() as cur:
        cur.execute("""
            INSERT INTO signals (signal_name, date, value, metadata) VALUES (%s, %s, %s, %s)
            ON CONFLICT (signal_name, date) DO UPDATE SET value = EXCLUDED.value, metadata = EXCLUDED.metadata;
        """, (signal, date.today(), total, Json(metadata)))
    conn.commit()


def main(argv: Optional[list] = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--set", default="depin", choices=sorted(SETS), help="which sources to read")
    parser.add_argument("--project", help="one project, by ticker")
    parser.add_argument("--collect-only", action="store_true")
    parser.add_argument("--max-posts", type=int, default=MAX_EXTRACTIONS, help="posts to read with the model this run")
    args = parser.parse_args(argv)
    chosen = SETS[args.set]
    config = load_config(chosen["config"])
    projects = {k: v for k, v in config["projects"].items() if not args.project or k == args.project.upper()}
    start, http, failures = config.get("start", "2023-01-01"), session(), []
    for ticker, project in projects.items():
        try:
            counts = collect(ticker, project, http, start, chosen["archive"])
            print(f"{ticker}: {counts['listed']} posts listed, {counts['new']} new, {counts['saved']} saved, "
                  f"{counts['before_start']} before {start}, {counts['failed']} failed, {counts['left_for_later']} left for later runs")
        except (requests.RequestException, ET.ParseError) as exc:
            failures.append(ticker)
            print(f"{ticker}: could not read the sitemap ({exc})")
    if args.collect_only:
        return
    from app.ingestion.agentic import connect, latest_metadata
    conn = connect()
    try:
        metadata = latest_metadata(conn, chosen["signal"]) or {"projects": {}}
        budget = args.max_posts
        for ticker, project in projects.items():
            if budget <= 0:
                break
            read, figures = extract(ticker, project, metadata, budget, chosen["archive"], chosen["subject"])
            budget -= read
            print(f"{ticker}: {read} posts read, {figures} figures kept")
        metadata["last_run_failures"] = failures
        store(conn, metadata, chosen["signal"])
    finally:
        conn.close()


if __name__ == "__main__":
    sys.exit(main())
