"""House views: what banks, asset managers and consultancies publish, read into the private knowledge base.

    python -m app.run app.house_views                # find, screen and summarise new articles
    python -m app.house_views --limit 2              # summarise at most two
    python -m app.house_views --check [publisher]    # show what would be found; no database, no model

Each run:
1. Lists each publisher's newest articles (app/config/sources/house_views.yaml) from its
   sitemap, insights page or feed, and opens the ones not seen before. robots.txt is
   checked first, one page is read at a time per site, and a site that refuses is left alone.
2. Keeps articles whose own publication date is in the last LOOKBACK_DAYS. Sitemap dates
   only say when a page was last touched, so they order the reading and nothing more.
   Where a publisher prints no date, an article counts as new if its address was not
   listed on an earlier run (SEEN_PATH), and is marked as dated by when we first saw it.
   Index pages (a list of links or teasers to other articles) are left out.
3. Screens titles and openings with the local model, then has Claude review what it kept. These pages mix research with investor
   education and marketing: only research or an outlook, on one of the sectors in
   sectors.yaml, scoring RELEVANT or more goes further.
4. Has Claude (or Codex) summarise those, at most PER_PUBLISHER from any one publisher: the
   year's outlooks and the non-macro sectors first. It also says what kind of page it read,
   and anything that is not an article is dropped. Every finding and figure needs an exact
   quote that code finds in the article. Each summary has a speaking framework for the
   terminal's Talk page (app/frameworks.py).

PRIVATE. The documents have their own kind (house_view), which the website's /library API,
the daily briefing (it publishes itself) and the drafting agent do not read. The articles
are copyrighted: only our summary, short quotes and the link are stored, not the text.
They are also house views, from firms that sell what they write about.
"""
import argparse
import gzip
import json
import logging
import re
import sys
import tempfile
import time
from calendar import timegm
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional
from urllib.parse import urljoin, urlparse

import requests

from app import documents, reports

KIND = "house_view"
SOURCES_PATH = Path(__file__).resolve().parent / "config/sources/house_views.yaml"
SEEN_PATH = Path(__file__).resolve().parents[1] / "data/house_views/seen.json"
LOOKBACK_DAYS = 30
RELEVANT = 4
PAGES_PER_PUBLISHER = 20  # opened per run
PER_PUBLISHER = 3         # summarised per run
SUMMARIES = 15            # summarised per run, all publishers
SPARE = 5
RUN_BUDGET_MINUTES = 40
SCREEN_BATCH = 10
SCREEN_CHARS = 900
REVIEW_BATCH = 40
MIN_TEXT = 800            # shorter than this, a page is a menu or a video, not an article
DELAY_SECONDS = 1.0
AGENT = "research-briefing"
# Articles are passed to Claude, so a site closed to Anthropic's crawler is closed to us.
ROBOTS_AGENTS = (AGENT, "claudebot", "anthropic-ai")
HEADERS = {"User-Agent": reports.USER_AGENT}
logging.getLogger("pdfminer").setLevel(logging.ERROR)  # it warns about every odd colour in a PDF


# --- robots.txt ---------------------------------------------------------------------

def robots_rules(text: str) -> dict:
    """{user agent: [(allowed, path pattern)]}; groups naming the same agent are joined (RFC 9309)."""
    rules, agents, in_rules = {}, [], False
    for line in text.splitlines():
        key, _, value = line.split("#")[0].partition(":")
        key, value = key.strip().lower(), value.strip()
        if key == "user-agent":
            if in_rules:
                agents, in_rules = [], False
            agents.append(value.lower())
            rules.setdefault(value.lower(), [])
        elif key in ("allow", "disallow"):
            in_rules = True
            if value:
                for agent in agents:
                    rules[agent].append((key == "allow", value))
    return rules


def robots_allow(rules: dict, agent: str, url: str) -> bool:
    """The longest matching rule decides, and allow wins a tie."""
    parts = urlparse(url)
    path = (parts.path or "/") + (f"?{parts.query}" if parts.query else "")
    best = (-1, True)
    for allowed, pattern in rules.get(agent, rules.get("*", [])):
        regex = re.escape(pattern).replace(r"\*", ".*")
        regex = regex[:-2] + "$" if regex.endswith(r"\$") else regex
        if re.match(regex, path):
            best = max(best, (len(pattern), allowed))
    return best[1]


class Site:
    """Polite reading: robots.txt for each host, and a pause between pages."""

    def __init__(self):
        self.rules, self.last = {}, 0.0

    def get(self, url: str) -> requests.Response:
        host = urlparse(url).netloc
        if host not in self.rules:
            r = self._fetch(f"https://{host}/robots.txt")
            if r.status_code >= 500:
                raise RuntimeError(f"robots.txt unavailable ({r.status_code})")
            self.rules[host] = robots_rules(r.text) if r.ok and "<html" not in r.text[:500].lower() else {}
        if not all(robots_allow(self.rules[host], a, url) for a in ROBOTS_AGENTS):
            raise PermissionError(f"robots.txt does not allow {url}")
        r = self._fetch(url)
        r.raise_for_status()
        return r

    def _fetch(self, url: str) -> requests.Response:
        time.sleep(max(0.0, self.last + DELAY_SECONDS - time.monotonic()))
        try:
            with requests.get(url, headers=HEADERS, timeout=30, stream=True) as r:
                body = bytearray()
                for chunk in r.iter_content(1 << 20):
                    body += chunk
                    if len(body) > reports.MAX_PDF_BYTES:
                        raise RuntimeError("page is too large")
                r._content = bytes(body)
                return r
        finally:
            self.last = time.monotonic()


# --- Finding articles ------------------------------------------------------------------

def load_publishers(path: Path = SOURCES_PATH) -> list:
    import yaml
    return [p for p in yaml.safe_load(path.read_text())["publishers"] if p.get("enabled", True)]


def wanted(publisher: dict, url: str) -> bool:
    return bool(re.search(publisher["match"], url)) and not (
        publisher.get("exclude") and re.search(publisher["exclude"], url))


def from_sitemap(content: bytes, since: datetime) -> list:
    """Addresses changed since `since`, latest first, then any the sitemap does not date."""
    if content[:2] == b"\x1f\x8b":
        content = gzip.decompress(content)
    found = []
    for body in re.findall(r"<url>(.*?)</url>", content.decode("utf-8", "replace"), re.S):
        loc = re.search(r"<loc>\s*(?:<!\[CDATA\[)?(.*?)(?:\]\]>)?\s*</loc>", body, re.S)
        mod = re.search(r"<lastmod>\s*(\d{4}-\d\d-\d\d)", body)
        if loc and (not mod or mod[1] >= since.date().isoformat()):
            found.append((mod[1] if mod else "", loc[1].strip()))
    return [{"url": url, "undated": not day} for day, url in sorted(found, reverse=True)]


def from_page(html: str, base: str) -> list:
    from bs4 import BeautifulSoup
    return [{"url": urljoin(base, a["href"].strip()).split("#")[0].split("?")[0], "on_page": True}
            for a in BeautifulSoup(html, "html.parser").find_all("a", href=True)]


def from_feed(content: bytes) -> list:
    import feedparser
    from app.briefing import plain_text
    out = []
    for e in feedparser.parse(content).entries:
        parsed = e.get("published_parsed") or e.get("updated_parsed")
        if e.get("link"):
            out.append({"url": e.link, "title": plain_text(e.get("title", "")), "abstract": plain_text(e.get("summary", ""))[:1500],
                        "published": datetime.fromtimestamp(timegm(parsed), tz=timezone.utc) if parsed else None})
    return out


def candidates(site: Site, publisher: dict, since: datetime) -> list:
    """Article addresses to consider, in reading order, without repeats."""
    if "feed" in publisher:
        found = from_feed(site.get(publisher["feed"]).content)
        found = [c for c in found if not c["published"] or c["published"] >= since]
    elif "sitemap" in publisher:
        found = from_sitemap(site.get(publisher["sitemap"]).content, since)
    else:
        response = site.get(publisher["page"])
        found = from_page(response.text, response.url)
    found = [{"url": u, "rolling": True} for u in publisher.get("rolling", [])] + [c for c in found if wanted(publisher, c["url"])]
    return list({c["url"]: c for c in reversed(found)}.values())[::-1]


# --- Reading one article -----------------------------------------------------------------

MONTHS = "January|February|March|April|May|June|July|August|September|October|November|December"
SHORT = "Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sept?|Oct|Nov|Dec"
DATE_TEXT = re.compile(rf"\b(?:(\d{{1,2}})(?:st|nd|rd|th)?\s+({MONTHS}|{SHORT})\.?,?\s+(20\d\d)"
                       rf"|({MONTHS}|{SHORT})\.?\s+(\d{{1,2}})(?:st|nd|rd|th)?,?\s+(20\d\d))\b", re.I)
DATE_META = re.compile(r"(?:^|[.:_-])(?:published(?:[_-]?(?:time|date|on|at))?|publi(?:sh|cation)[_-]?date|pubdate|datepublished"
                       r"|article[_-]?date|date|issued|created)$", re.I)
VISIBLE_DATE_CHARS = 1500


def parse_date(text: str) -> Optional[datetime]:
    """An ISO date at the start of `text`, or the first date written in words."""
    text = str(text or "").strip()
    try:
        m = re.match(r"(20\d\d)-(\d\d)-(\d\d)", text)
        if m:
            return datetime(int(m[1]), int(m[2]), int(m[3]), tzinfo=timezone.utc)
        m = DATE_TEXT.search(text)
        if m:
            day, month, year = (m[1], m[2], m[3]) if m[1] else (m[5], m[4], m[6])
            return datetime.strptime(f"{day} {month[:3].title()} {year}", "%d %b %Y").replace(tzinfo=timezone.utc)
    except ValueError:
        pass
    return None


def published_date(soup, text: str) -> Optional[datetime]:
    """The article's own publication date: structured data, then meta tags, then a date near the top."""
    for script in soup.find_all("script", type="application/ld+json"):
        m = re.search(r'"datePublished"\s*:\s*"([^"]+)"', script.string or "")
        if m and parse_date(m[1]):
            return parse_date(m[1])
    for meta in soup.find_all("meta", content=True):
        name = meta.get("property") or meta.get("name") or meta.get("itemprop") or ""
        if DATE_META.search(name) and parse_date(meta["content"]):
            return parse_date(meta["content"])
    return parse_date(text[:VISIBLE_DATE_CHARS])


def read_html(html: str, url: str) -> dict:
    """{title, abstract, text, published, pdf} from an article page."""
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(html, "html.parser")
    meta = {(m.get("property") or m.get("name") or "").lower(): m["content"].strip() for m in soup.find_all("meta", content=True)}
    heading = soup.find("h1")
    # og:title first (some sites use h1 for the section), without the "| Publisher" at its end.
    title = meta.get("og:title") or (heading.get_text(" ", strip=True) if heading else "") or (soup.title.get_text(strip=True) if soup.title else "")
    title = re.sub(r"\s+", " ", re.split(r"\s+[|]\s+", title)[0]).strip()
    links = [urljoin(url, a["href"]) for a in soup.find_all("a", href=re.compile(r"\.pdf(?:\?|$)", re.I))]
    body_soup = BeautifulSoup(html, "html.parser")
    for tag in body_soup(["script", "style", "noscript", "nav", "header", "footer", "aside", "form", "button", "svg"]):
        tag.decompose()
    blocks = [b for b in [*body_soup.find_all("article"), body_soup.find("main"), body_soup.body] if b]
    texts = [re.sub(r"\s+", " ", b.get_text(" ")).strip() for b in blocks]
    whole = texts[-1] if texts else ""
    # The smallest container holding most of the page's text, so menus are left out where possible.
    text = min((t for t in texts if len(t) >= 0.6 * len(whole)), key=len, default="")
    return {"title": title[:300], "abstract": (meta.get("description") or meta.get("og:description") or "")[:600], "text": text,
            "published": published_date(soup, text), "pdf": links[0] if links else None,
            "opening": opening(body_soup), "index": is_index(blocks[-1], whole) if blocks else False}


def opening(soup) -> str:
    """The first real paragraphs, without the menus some sites print above them."""
    paragraphs = [re.sub(r"\s+", " ", p.get_text(" ")).strip() for p in soup.find_all("p")]
    return " ".join(p for p in paragraphs if len(p) >= 80)[:SCREEN_CHARS]


def is_index(block, text: str) -> bool:
    """A page that lists other articles: mostly link text, or a filter above "read more" teasers."""
    linked = sum(len(a.get_text(" ", strip=True)) for a in block.find_all("a"))
    teasers = len(re.findall(r"\b(?:discover|read|learn|find out|see|view) more\b", text, re.I))
    return linked > 0.5 * max(len(text), 1) or (bool(re.search(r"\bfilter by\b", text, re.I)) and teasers >= 2)


def read_pdf(content: bytes) -> list:
    if content[:5] != b"%PDF-":
        raise RuntimeError("the download is not a PDF")
    with tempfile.NamedTemporaryFile(suffix=".pdf") as f:  # not kept: these are copyrighted
        f.write(content)
        f.flush()
        return reports.page_texts(Path(f.name))


def read(site: Site, candidate: dict) -> dict:
    """The article with its `pages`: one for a web page, or the PDF's own when the page only introduces one."""
    response = site.get(candidate["url"])
    if response.content[:5] == b"%PDF-":
        pages = read_pdf(response.content)
        name = re.sub(r"[-_]+", " ", urlparse(candidate["url"]).path.rsplit("/", 1)[-1].rsplit(".", 1)[0])
        article = {"title": name, "abstract": "", "text": "", "published": parse_date(" ".join(pages[:2])[:3000]), "pdf": candidate["url"]}
    else:
        response.encoding = response.encoding if "charset" in response.headers.get("content-type", "").lower() else "utf-8"
        article = read_html(response.text, response.url)
        pages = [article["text"]]
        if len(article["text"]) < 3 * MIN_TEXT and article["pdf"]:
            try:
                longer = read_pdf(site.get(article["pdf"]).content)
                if sum(map(len, longer)) > len(article["text"]):
                    pages, article["index"] = longer, False
            except Exception:  # noqa: BLE001 - the web page still stands
                pass
    article["title"] = candidate.get("title") or article["title"]
    from_address = parse_date(re.sub(r"[-_/]+", " ", urlparse(candidate["url"]).path))  # .../investment-weekly-18-december-2026
    article["published"] = candidate.get("published") or article["published"] or from_address
    article["abstract"] = f"{candidate.get('abstract') or article['abstract']} {article.get('opening') or ' '.join(pages)[:SCREEN_CHARS]}".strip()
    return dict(article, url=candidate["url"], pages=pages)


def why_not(article: dict, since: datetime, now: datetime, min_text: int = MIN_TEXT) -> Optional[str]:
    """Why an article is not kept, or None."""
    if not article["title"]:
        return "no title"
    if article.get("index"):
        return "an index page, not an article"
    if sum(map(len, article["pages"])) < min_text:
        return "too little text (a menu, video or interactive page)"
    if not article["published"]:
        return "no publication date"
    if article["published"] > now + timedelta(days=1):
        return f"dated in the future ({article['published']:%Y-%m-%d})"
    if article["published"] < since:
        return f"published {article['published']:%Y-%m-%d}, before the last {LOOKBACK_DAYS} days"
    return None


def look(publisher: dict, known: set, seen: Optional[set], since: datetime, now: datetime) -> dict:
    """{publisher, found: [(article, reason it is not kept or None)], errors, listed, seen}.

    `seen` is every undated or page address listed on earlier runs, None on the first."""
    site, out = Site(), {"publisher": publisher, "found": [], "errors": [], "listed": 0, "seen": seen}
    try:
        listed = candidates(site, publisher, since)
    except Exception as exc:  # noqa: BLE001 - one broken site must not stop the rest
        out["errors"].append(f"{type(exc).__name__}: {exc}"[:200])
        return out
    out["listed"] = len(listed)
    tracked = {c["url"] for c in listed if c.get("undated") or c.get("on_page")}
    opened = set()
    if publisher.get("feed_only"):
        out["found"] = [(dict(c, pages=[], feed_only=True), None if c["published"] and c["title"] and c["abstract"] else "incomplete feed entry")
                        for c in listed if c["url"] not in known]
        return out
    fresh = [c for c in listed if c.get("rolling") or (
        c["url"] not in known and not (c.get("undated") and (seen is None or c["url"] in seen)))]
    for candidate in fresh[:PAGES_PER_PUBLISHER]:
        try:
            article = read(site, candidate)
            if not article["published"] and seen is not None and candidate["url"] in tracked - seen:
                article.update(published=now, first_seen=True)
            out["found"].append((article, why_not(article, since, now, publisher.get("min_text", MIN_TEXT))))
            opened.add(candidate["url"])
        except requests.HTTPError as exc:
            code = exc.response.status_code
            if code in (403, 429):  # asked to stop: do not press on
                out["errors"].append(f"refused ({code}) at {candidate['url']}"[:200])
                break
            if code in (404, 410):
                out["found"].append(({"url": candidate["url"], "title": "", "published": None}, f"page gone ({code})"))
            else:
                out["errors"].append(f"{code} at {candidate['url']}"[:200])
        except Exception as exc:  # noqa: BLE001 - tried again next run
            out["errors"].append(f"{type(exc).__name__}: {exc}"[:200])
    if tracked:
        out["seen"] = tracked if seen is None else seen | (tracked & opened)
    return out


def load_seen() -> dict:
    return {k: set(v) for k, v in json.loads(SEEN_PATH.read_text()).items()} if SEEN_PATH.exists() else {}


def save_seen(results: list) -> None:
    SEEN_PATH.parent.mkdir(parents=True, exist_ok=True)
    seen = {**load_seen(), **{r["publisher"]["name"]: r["seen"] for r in results if r["seen"] is not None}}
    tmp = SEEN_PATH.with_suffix(".tmp")
    tmp.write_text(json.dumps({k: sorted(v) for k, v in seen.items()}, indent=0))
    tmp.replace(SEEN_PATH)


def look_everywhere(publishers: list, known: set, seen: dict, now: datetime) -> list:
    since = (now - timedelta(days=LOOKBACK_DAYS)).replace(hour=0, minute=0, second=0, microsecond=0)
    with ThreadPoolExecutor(max_workers=12) as pool:
        return list(pool.map(lambda p: look(p, known, seen.get(p["name"]), since, now), publishers))


# --- Storing ----------------------------------------------------------------------------------

def save_found(conn, results: list, now: datetime) -> int:
    added = 0
    with conn.cursor() as cur:
        cur.execute("SELECT source, title FROM documents WHERE kind = %s AND status <> 'skipped' AND published_at > %s;",
                    (KIND, now - timedelta(days=3 * LOOKBACK_DAYS)))
        titles = {(s, documents.normalise_title(t)) for s, t in cur.fetchall()}
        for result in results:
            p = result["publisher"]
            for article, reason in result["found"]:
                # A rolling page (same address, new article each week) is stored once for each date.
                day = f"{article['published']:%Y-%m-%d}" if article["published"] and not article.get("first_seen") else ""
                same = (p["name"], documents.normalise_title(article["title"]))
                if not reason and same in titles and article["url"] not in p.get("rolling", []):
                    reason = "already stored under another address"
                cur.execute("""
                    INSERT INTO documents (kind, source, title, url, published_at, dedupe_key, categories, status, error, metadata)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s) ON CONFLICT (dedupe_key) DO NOTHING;
                """, (KIND, p["name"], article["title"] or article["url"], article["url"], article["published"],
                      documents.dedupe_key(KIND, guid=f"{article['url']}|{day}"), p.get("categories", []),
                      "skipped" if reason else "new", f"Skipped: {reason}" if reason else None,
                      json.dumps({"private": True} if reason else {
                          "private": True, "abstract": article["abstract"][:1500],
                          **{k: True for k in ("first_seen", "feed_only") if article.get(k)}})))
                if cur.rowcount and not reason:
                    titles.add(same)
                    added += 1
    conn.commit()
    return added


# --- Screening -----------------------------------------------------------------------------------

PAGE_TYPES = ["research", "outlook", "market_recap", "index", "podcast_or_video", "event", "education", "marketing", "other"]
KEPT_TYPES = ("research", "outlook")


def screen_system(sectors: list) -> str:
    return "\n".join([
        "You screen pages from banks, asset managers and consultancies for an independent analyst.",
        "Be strict: most pages should not pass. For each page, from its title and opening, give:",
        "type: research = analysis with its own argument or data; outlook = a view of the year or quarter ahead;",
        "  market_recap = what markets did this day or week, with little analysis; index = a list of, or introduction to,",
        "  other articles or a series; podcast_or_video = presents an episode; event = a conference, gathering or visit;",
        "  education = explains investing or personal finance to clients; marketing = sells a product, service or the firm.",
        "sectors: the sectors below it is mainly about, at most three. None if it only mentions one in passing, or is about",
        "  another subject (travel, healthcare services, property, family wealth, regulation of funds, general management).",
        "score: 5 = new data or a clear, specific argument directly on a listed sector; 4 = clearly useful analysis of one;",
        "  3 = loosely related or thin; 2 = general business or investment advice; 1 = unrelated.",
        "", "Sectors:", *(f"- {s['slug']}: {s['about']}" for s in sectors)])


def screen_schema(sectors: list) -> dict:
    return {"type": "object", "additionalProperties": False, "required": ["items"], "properties": {"items": {"type": "array", "items": {
        "type": "object", "additionalProperties": False, "required": ["id", "type", "sectors", "score"],
        "properties": {"id": {"type": "string"}, "type": {"type": "string", "enum": PAGE_TYPES},
                       "sectors": {"type": "array", "maxItems": 3, "items": {"type": "string", "enum": [s["slug"] for s in sectors]}},
                       "score": {"type": "integer", "minimum": 1, "maximum": 5}}}}}}


def passes(entry: dict) -> bool:
    return entry["score"] >= RELEVANT and entry.get("type") in KEPT_TYPES and bool(entry.get("sectors"))


def score(rows: list, system: str, schema: dict, call) -> dict:
    """{document id: entry} for one batch of (id, source, title, abstract). Articles left out are tried next run."""
    from app.llm import untrusted
    prompt = ["Score each page. Return one entry per page, using its ID.", ""]
    for n, (_, source, title, abstract) in enumerate(rows, 1):
        prompt += [f"[r{n}] {source}", untrusted(f"r{n}", f"{title}\n{(abstract or '')[:SCREEN_CHARS]}")]
    answer = call("\n".join(prompt), system, schema=schema).data or {}
    entries = {e.get("id"): e for e in answer.get("items", [])}
    return {row[0]: entries[f"r{n}"] for n, row in enumerate(rows, 1)
            if isinstance(entries.get(f"r{n}", {}).get("score"), int)}


def screen(conn) -> tuple:
    """Two passes: the local model drops the obvious, then Claude (or Codex) reviews what it kept, because
    the small model scores generously and misjudges sectors. Returns (screened, kept)."""
    from app.llm import call_ollama, call_trusted
    from app.tagging import load_sectors

    sectors, _ = load_sectors()
    system, schema = screen_system(sectors), screen_schema(sectors)
    screened = kept = 0
    for mark, condition, call, size in (
            ("relevance", "NOT (metadata ? 'relevance')", call_ollama, SCREEN_BATCH),
            ("reviewed", "metadata ? 'relevance' AND NOT (metadata ? 'reviewed')", call_trusted, REVIEW_BATCH)):
        with conn.cursor() as cur:
            cur.execute(f"""SELECT id, source, title, metadata->>'abstract' FROM documents
                            WHERE kind = %s AND status = 'new' AND {condition} ORDER BY published_at DESC;""", (KIND,))
            waiting = cur.fetchall()
        conn.commit()  # no transaction held open while the models answer
        for start in range(0, len(waiting), size):
            try:
                entries = score(waiting[start:start + size], system, schema, call)
            except Exception as exc:  # noqa: BLE001 - screened again next run
                print(f"Warning: screening failed: {exc}", file=sys.stderr)
                break
            with conn.cursor() as cur:
                for doc_id, entry in entries.items():
                    keep = passes(entry)
                    screened, kept = screened + (mark == "relevance"), kept + (keep and mark == "reviewed")
                    cur.execute("""UPDATE documents SET metadata = metadata || %s, updated_at = NOW(),
                                       status = CASE WHEN %s THEN status ELSE 'skipped' END,
                                       error = CASE WHEN %s THEN NULL ELSE 'Skipped: screened as not relevant' END
                                   WHERE id = %s;""",
                                (json.dumps({"relevance": entry["score"], "page_type": entry.get("type"), "sectors": entry.get("sectors") or [],
                                             **({"reviewed": True} if mark == "reviewed" else {})}), keep, keep, doc_id))
            conn.commit()
    return screened, kept


# --- Order of reading ------------------------------------------------------------------------------

OUTLOOK = re.compile(r"outlook|year ahead|road ahead|look(?:ing)? ahead|forecast|predictions|themes|what to expect|navigating", re.I)


def is_outlook(title: str, page_type: str, now: datetime) -> bool:
    """About the year as a whole: this year's, and from October next year's."""
    years = [now.year] + ([now.year + 1] if now.month >= 10 else [])
    return any(str(y) in title for y in years) and (page_type == "outlook" or bool(OUTLOOK.search(title)))


def in_order(waiting: list, now: datetime) -> list:
    """Best first: the year's outlooks and sectors other than macro, then score, then newest."""
    def rank(doc):
        meta = doc["metadata"]
        first = is_outlook(doc["title"], meta.get("page_type", ""), now) + bool(set(meta.get("sectors") or []) - {"macro"})
        return first, meta.get("relevance") or 0, doc["published_at"]
    return sorted(waiting, key=rank, reverse=True)


# --- Summaries --------------------------------------------------------------------------------------

SYSTEM = reports.SYSTEM + """
- This is a house view from a firm that sells investment products or advice. Report what
  it argues as its view ("BlackRock expects ..."), not as fact, and say in the summary if
  the piece mainly promotes the firm's own products.
- An article without page markers is all page 1.
- page_type says what the page is: "article" (research, commentary or an outlook that makes its
  own argument), "index" (a list of, or teasers for, other pieces), "introduction" (a few lines
  presenting a podcast, video or report found elsewhere), "promotion" (mainly sells a product,
  service or event). Unless it is "article", leave findings and statistics empty."""
# The speaking framework comes with reports.SYSTEM (frameworks.GUIDE), reports.SCHEMA
# (frameworks.TALK_SCHEMA) and reports.check (frameworks.clean).
SCHEMA = {**reports.SCHEMA, "required": [*reports.SCHEMA["required"], "page_type"],
          "properties": {**reports.SCHEMA["properties"],
                         "page_type": {"type": "string", "enum": ["article", "index", "introduction", "promotion"]}}}


class NotAnArticle(Exception):
    """The page turned out to be an index, an introduction or an advertisement."""


def choose(waiting: list, limit: int = SUMMARIES) -> list:
    """The best `limit`, at most PER_PUBLISHER from each publisher. `waiting` is best first."""
    taken, out = {}, []
    for doc in waiting:
        if len(out) < limit and taken.get(doc["source"], 0) < PER_PUBLISHER:
            taken[doc["source"]] = taken.get(doc["source"], 0) + 1
            out.append(doc)
    return out


def summarise(title: str, source: str, pages: list) -> tuple:
    """(checked answer, what was dropped, model result)."""
    from app.llm import call_trusted, untrusted
    prompt = "\n".join([f"Publisher: {source}", "", "Article title and text, with page markers:",
                        untrusted("article", f"{title}\n{reports.text_for_model(pages)}"), "",
                        "Return the summary as JSON in the required format."])
    result = call_trusted(prompt, SYSTEM, schema=SCHEMA)  # private: Claude or Codex only, never Gemini
    kind = (result.data or {}).get("page_type")
    if kind and kind != "article":
        raise NotAnArticle(kind)
    answer, dropped = reports.check(result.data or {}, pages)  # drops any point, figure or talk the article doesn't support
    if not answer.get("summary"):
        raise RuntimeError("the model returned no summary")
    return answer, dropped, result


def keep_feed_summaries(conn) -> int:
    """Relevant articles from feed_only publishers keep the feed's own summary: no model, no findings."""
    with conn.cursor() as cur:
        cur.execute("""UPDATE documents SET status = 'summarised', summary = metadata->>'abstract', updated_at = NOW(),
                           categories = ARRAY(SELECT jsonb_array_elements_text(COALESCE(metadata->'sectors', '[]'))),
                           metadata = metadata || '{"summary": {"provider": "feed"}}'
                       WHERE kind = %s AND status = 'new' AND metadata ? 'feed_only' AND metadata ? 'reviewed';""", (KIND,))
        count = cur.rowcount
    conn.commit()
    return count


def process(conn, doc: dict) -> str:
    article = read(Site(), {"url": doc["url"]})
    pages = article["pages"]
    if article["published"] and abs(article["published"] - doc["published_at"]) > timedelta(days=2) and doc["url"] in doc["rolling"]:
        raise RuntimeError("the page now holds a newer article")
    answer, dropped, result = summarise(doc["title"], doc["source"], pages)
    # The publisher's own category (mostly macro) only when nothing better is known.
    categories = sorted(set(answer["categories"]) or set(doc["metadata"].get("sectors") or doc["categories"]))
    place = (lambda n: f"p. {n}") if len(pages) > 1 else (lambda n: None)
    with conn.cursor() as cur:
        cur.execute("DELETE FROM items WHERE document_id = %s;", (doc["id"],))
        rows = [("finding", f["point"], f["quote"], place(f["page"]), "none") for f in answer["findings"]]
        rows += [("statistic", s["statistic"], s["quote"], place(s["page"]), reports.VALUE_TYPES[s["kind"]]) for s in answer["statistics"]]
        # Its own kind: the drafting agent reads research_idea items from every document.
        rows += [("house_view_idea", idea, None, None, "none") for idea in answer.get("research_ideas", [])]
        for row in rows:
            cur.execute("INSERT INTO items (document_id, kind, text, quote, location, value_type, categories) VALUES (%s, %s, %s, %s, %s, %s, %s);",
                        (doc["id"], *row, categories))
        cur.execute("""UPDATE documents SET status = 'summarised', summary = %s, categories = %s, error = NULL,
                       metadata = metadata || %s, updated_at = NOW() WHERE id = %s;""",
                    (answer["summary"], categories, json.dumps({"pages": len(pages), "summary": {
                        "provider": result.provider, "model": result.model, "dropped": dropped, "talk": answer.get("talk"),
                        "cost_usd_equivalent": result.cost_usd_equivalent}}), doc["id"]))
    conn.commit()
    return f"{len(answer['findings'])} findings and {len(answer['statistics'])} statistics kept, {len(dropped)} dropped"


# --- Command line --------------------------------------------------------------------------------------

def check_sources(publishers: list, details: bool) -> None:
    for result in look_everywhere(publishers, set(), {}, datetime.now(timezone.utc)):
        kept = [a for a, reason in result["found"] if not reason]
        print(f"{result['publisher']['name']}: {result['listed']} listed, {len(result['found'])} opened, {len(kept)} recent"
              + "".join(f"\n  ! {e}" for e in result["errors"][:3]))
        for article, reason in result["found"] if details else [(a, None) for a in kept[:2]]:
            when = f"{article['published']:%Y-%m-%d}" if article["published"] else "no date"
            size = sum(map(len, article.get("pages", [])))
            print(f"    {when} {size:>6} chars  {article['title'][:80]}" + (f"  [{reason}]" if reason else "") + (f"\n      {article['url']}" if details else ""))


def main(argv: Optional[list] = None) -> None:
    from app.ingestion.agentic import connect
    from app.podcasts import record_failure

    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--limit", type=int, default=SUMMARIES)
    parser.add_argument("--check", nargs="?", const="", metavar="PUBLISHER")
    args = parser.parse_args(argv)
    publishers = load_publishers()
    if args.check is not None:
        check_sources([p for p in publishers if args.check.lower() in p["name"].lower()], bool(args.check))
        return

    started, now = time.monotonic(), datetime.now(timezone.utc)
    conn = connect()
    try:
        documents.ensure_schema(conn)
        with conn.cursor() as cur:
            cur.execute("SELECT url FROM documents WHERE kind = %s;", (KIND,))
            known = {r[0] for r in cur.fetchall()}
        conn.commit()  # no transaction held open while the sites are read
        results = look_everywhere(publishers, known, load_seen(), now)
        for r in results:
            for error in r["errors"][:2]:
                print(f"Warning: {r['publisher']['name']}: {error}", file=sys.stderr)
            if not r["errors"] and not r["listed"]:
                print(f"Note: {r['publisher']['name']}: no article addresses listed", file=sys.stderr)
        added = save_found(conn, results, now)
        save_seen(results)
        screened, kept = screen(conn)
        from_feeds = keep_feed_summaries(conn)
        print(f"Discovery: {added} new articles; screened {screened}, {kept} relevant ({from_feeds} kept with their feed's summary).")
        with conn.cursor() as cur:
            cur.execute("""SELECT id, source, title, url, published_at, categories, metadata FROM documents
                           WHERE kind = %s AND status = 'new' AND metadata ? 'reviewed' AND attempts < %s
                             AND published_at > %s;""",
                        (KIND, documents.MAX_ATTEMPTS, now - timedelta(days=LOOKBACK_DAYS + 7)))
            waiting = [dict(zip([c.name for c in cur.description], row)) for row in cur.fetchall()]
        conn.commit()
        rolling = {u for p in publishers for u in p.get("rolling", [])}
        done = failed = dropped = 0
        # A few spare, for pages that turn out not to be articles.
        for doc in choose(in_order(waiting, now), args.limit + SPARE):
            if done + failed >= args.limit:
                break
            if time.monotonic() - started > RUN_BUDGET_MINUTES * 60:
                print("Time budget used; the rest wait for the next run.")
                break
            try:
                print(f"{doc['source']}: {doc['title'][:70]} — {process(conn, dict(doc, rolling=rolling))}")
                done += 1
            except NotAnArticle as exc:
                conn.rollback()
                with conn.cursor() as cur:
                    cur.execute("UPDATE documents SET status = 'skipped', error = %s, updated_at = NOW() WHERE id = %s;",
                                (f"Skipped: not an article ({exc})", doc["id"]))
                conn.commit()
                dropped += 1
                print(f"{doc['source']}: {doc['title'][:70]} — skipped: not an article ({exc})")
            except Exception as exc:  # noqa: BLE001 - one bad article must not stop the rest
                conn.rollback()
                record_failure(conn, doc["id"], str(exc))
                failed += 1
                print(f"Warning: {doc['title'][:70]} failed: {exc}", file=sys.stderr)
        print(f"Done: {done} summarised, {failed} failed, {dropped} not articles, {len(waiting) - done - failed - dropped} waiting.")
        if (failed and not done) or all(r["errors"] and not r["found"] for r in results):
            sys.exit(1)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
