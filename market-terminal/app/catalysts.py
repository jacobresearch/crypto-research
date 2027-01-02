"""The catalyst calendar: confirmed dates that can move the sectors we cover.

    python -m app.run app.catalysts                     # update the signal (on the Mac)
    python -m app.catalysts --preview out.json          # no database
    python -m app.catalysts --offline --preview out.json  # the hand-checked dates only

Only dates an official source has published, each with the page it came from:
- app/config/catalysts.yaml: central bank decisions (Fed, ECB, Bank of England, Bank of Japan),
  US data releases (CPI, jobs, GDP, PCE) and dates set in law or by a regulator, checked by hand;
- earnings dates from each company's own investor relations site, where it runs on the Q4
  platform and lists the results call as an upcoming event (companies in deck_sources.yaml);
- US SEC decision deadlines for crypto ETF applications, from the notices in the Federal Register
  that designate the date by which the Commission will approve or disapprove;
- FDA advisory committee meetings, from the FDA's notices of meeting in the Federal Register.

Nothing is estimated: a company that has not announced its results date has no entry. A source that
fails is noted and the rest still publish. Stored as the signal "catalysts" for the website.
"""
import re
import sys
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Optional

import yaml

SIGNAL_NAME = "catalysts"
CONFIG = Path(__file__).resolve().parent / "config" / "catalysts.yaml"
COMPANIES = Path(__file__).resolve().parent / "config" / "companies.yaml"
DECK_SOURCES = Path(__file__).resolve().parent / "config" / "deck_sources.yaml"
KINDS = {"central_bank": "Central bank", "macro": "Data release", "earnings": "Earnings", "crypto": "Crypto",
         "regulation": "Regulation", "biotech": "Biotech", "launch": "Launch"}
KEEP_PAST_DAYS = 14
HORIZON_DAYS = 400
TIMEOUT = 30
USER_AGENT = "Mozilla/5.0 (research calendar; jacobjoseph.net)"
MONTHS = "January|February|March|April|May|June|July|August|September|October|November|December"
CRYPTO_WORDS = re.compile(r"\b(bitcoin|ether(?:eum)?|solana|xrp|litecoin|dogecoin|cardano|avalanche|polkadot|hedera|"
                          r"sui|crypto|digital asset|staking|chainlink|stellar|tron)\b", re.I)


def check(event: dict) -> list:
    """Problems with one entry; an entry with any problem is left out."""
    out = []
    for key in ("date", "title", "kind", "source", "url"):
        if not event.get(key):
            out.append(f"missing {key}")
    if event.get("kind") and event["kind"] not in KINDS:
        out.append(f"unknown kind {event['kind']}")
    if event.get("url") and not str(event["url"]).startswith("https://"):
        out.append("source needs an https address")
    try:
        date.fromisoformat(str(event.get("date")))
    except ValueError:
        out.append("date must be YYYY-MM-DD")
    return out


def curated(path: Path = CONFIG) -> tuple:
    events, problems = [], []
    for i, raw in enumerate((yaml.safe_load(path.read_text()) or {}).get("events") or []):
        event = {k: (str(v) if k == "date" else v) for k, v in raw.items()}
        issues = check(event)
        if issues:
            problems.append(f"catalysts.yaml entry {i + 1} ({event.get('title')}): {', '.join(issues)}")
            continue
        events.append({**event, "sectors": list(event.get("sectors") or []), "origin": "checked by hand"})
    return events, problems


# --- Earnings: each company's own investor site -----------------------------------------------------

def company_info() -> dict:
    """{ticker: {"name", "sectors"}} from the registry."""
    data = yaml.safe_load(COMPANIES.read_text()) or {}
    rows = data.get("companies") if isinstance(data, dict) else data
    return {str(c["ticker"]).upper(): {"name": c.get("name", c["ticker"]), "sectors": list(c.get("categories") or [])}
            for c in rows or [] if c.get("ticker")}


def earnings_from_q4(payload: dict, ticker: str, info: dict, ir: str, today: date) -> list:
    """Upcoming results events from a Q4 investor site's event list."""
    out = []
    for item in (payload or {}).get("GetEventListResult") or []:
        title = str(item.get("Title") or "")
        if not re.search(r"\b(earnings|results|quarter)\b", title, re.I) or re.search(r"annual (general )?meeting", title, re.I):
            continue
        m = re.match(r"(\d{2})/(\d{2})/(\d{4})", str(item.get("StartDate") or ""))
        if not m:
            continue
        day = date(int(m.group(3)), int(m.group(1)), int(m.group(2)))
        if day < today - timedelta(days=KEEP_PAST_DAYS) or day > today + timedelta(days=HORIZON_DAYS):
            continue
        link = str(item.get("LinkToDetailPage") or "")
        url = link if link.startswith("https://") else f"{ir}{link}" if link.startswith("/") else ir
        out.append({"date": day.isoformat(), "title": f"{info.get('name', ticker)} results", "kind": "earnings",
                    "sectors": info.get("sectors", []), "company": ticker, "source": f"{info.get('name', ticker)} investor relations",
                    "url": url, "note": title, "origin": "company investor site"})
    return out


def earnings(today: date, get) -> tuple:
    sources = (yaml.safe_load(DECK_SOURCES.read_text()) or {}).get("companies") or {}
    info = company_info()
    events, notes = [], []
    for ticker, company in sources.items():
        ir = str(company.get("ir") or "").rstrip("/")
        if not ir.startswith("https://") or company.get("pages") or company.get("files") or company.get("page_template"):
            continue  # only Q4 sites list their events in a form we can read reliably
        try:
            # Newest first (sortOperator=1): the upcoming results call, once announced, is at the top.
            r = get(f"{ir}/feed/Event.svc/GetEventList", params={"LanguageId": 1, "sortOperator": 1, "pageSize": 20,
                                                                  "pageNumber": 0},
                    headers={"User-Agent": USER_AGENT}, timeout=TIMEOUT)
            if r.status_code != 200 or "json" not in r.headers.get("content-type", "") and not r.text.lstrip().startswith("{"):
                notes.append(f"{ticker}: no event list ({r.status_code})")
                continue
            events += earnings_from_q4(r.json(), ticker.upper(), info.get(ticker.upper(), {}), ir, today)
        except Exception as exc:  # noqa: BLE001 - one site must not stop the rest
            notes.append(f"{ticker}: {type(exc).__name__}")
    return events, notes


# --- SEC deadlines for crypto ETF applications (Federal Register) --------------------------------

def deadline_in(text: str) -> Optional[date]:
    m = re.search(rf"designates\s+((?:{MONTHS})\s+\d{{1,2}},\s+20\d\d),?\s+as the date by which the Commission", text)
    if not m:
        return None
    return datetime.strptime(re.sub(r"\s+", " ", m.group(1)), "%B %d, %Y").date()


def fund_in(title: str) -> str:
    m = re.search(r"(?:List and Trade Shares of|Shares of)\s+(?:the\s+)?(.+?)(?:\s+under\b|,|$)", title)
    return (m.group(1) if m else title).strip().rstrip(".")


def sec_deadlines(today: date, get) -> tuple:
    api = "https://www.federalregister.gov/api/v1/documents.json"
    params = {"conditions[agencies][]": "securities-and-exchange-commission", "conditions[type][]": "NOTICE",
              "conditions[term]": '"Longer Period for Commission Action"', "order": "newest", "per_page": 100,
              "conditions[publication_date][gte]": (today - timedelta(days=270)).isoformat(),
              "fields[]": ["title", "publication_date", "html_url", "raw_text_url"]}
    events, notes = [], []
    r = get(api, params=params, headers={"User-Agent": USER_AGENT}, timeout=TIMEOUT)
    r.raise_for_status()
    for doc in r.json().get("results") or []:
        title = str(doc.get("title") or "")
        if not CRYPTO_WORDS.search(title):
            continue
        try:
            body = get(doc["raw_text_url"], headers={"User-Agent": USER_AGENT}, timeout=TIMEOUT).text
        except Exception as exc:  # noqa: BLE001
            notes.append(f"Federal Register text: {type(exc).__name__}")
            continue
        day = deadline_in(body)
        if not day or day < today - timedelta(days=KEEP_PAST_DAYS):
            continue
        events.append({"date": day.isoformat(), "title": f"SEC deadline: {fund_in(title)}", "kind": "crypto",
                       "sectors": ["crypto"], "source": "US SEC notice in the Federal Register", "url": doc["html_url"],
                       "note": "The date by which the SEC must approve or disapprove the listing", "origin": "Federal Register"})
    seen, unique = set(), []
    for e in sorted(events, key=lambda e: e["date"], reverse=True):  # the latest notice per fund wins
        if e["title"] not in seen:
            seen.add(e["title"])
            unique.append(e)
    return unique, notes


# --- FDA advisory committee meetings (their notices in the Federal Register) --------------------------
# The FDA's own calendar page loads its table with JavaScript, so the notices of meeting the FDA
# publishes in the Federal Register are read instead: the same meetings, with the date in "dates".

SKIP_COMMITTEES = re.compile(r"tobacco|food|veterinary|science board|pediatric ethics", re.I)


def fda_meeting_date(dates_text: str) -> Optional[date]:
    m = re.search(rf"held on ((?:{MONTHS})\s+\d{{1,2}},\s+20\d\d)", dates_text or "")
    return datetime.strptime(re.sub(r"\s+", " ", m.group(1)), "%B %d, %Y").date() if m else None


def fda(today: date, get) -> tuple:
    params = {"conditions[agencies][]": "food-and-drug-administration", "conditions[type][]": "NOTICE",
              "conditions[term]": '"Advisory Committee" "Notice of Meeting"', "order": "newest", "per_page": 100,
              "conditions[publication_date][gte]": (today - timedelta(days=150)).isoformat(),
              "fields[]": ["title", "dates", "html_url"]}
    r = get("https://www.federalregister.gov/api/v1/documents.json", params=params,
            headers={"User-Agent": USER_AGENT}, timeout=TIMEOUT)
    r.raise_for_status()
    out, seen = [], set()
    for doc in r.json().get("results") or []:
        title = str(doc.get("title") or "")
        name = title.split(";")[0].strip()
        if "advisory committee" not in title.lower() and "panel" not in title.lower() or SKIP_COMMITTEES.search(name):
            continue
        day = fda_meeting_date(str(doc.get("dates") or ""))
        if not day or day < today - timedelta(days=KEEP_PAST_DAYS) or (day, name) in seen:
            continue
        seen.add((day, name))
        topic = title.split("Request for Comments-", 1)[1].strip() if "Request for Comments-" in title else ""
        out.append({"date": day.isoformat(), "title": f"FDA: {name} meeting", "kind": "biotech", "sectors": ["biotech"],
                    "source": "FDA notice in the Federal Register", "url": doc["html_url"], "origin": "Federal Register",
                    **({"note": topic[:160]} if topic else {})})
    return out, []


# --- The signal ---------------------------------------------------------------------------------------

def build(today: date, stored: Optional[dict], conn, offline: bool = False, get=None) -> tuple:
    events, problems = curated()
    status = {"checked by hand": f"{len(events)} dates"}
    if not offline:
        import requests
        get = get or requests.get
        for name, collect in (("earnings", earnings), ("SEC crypto ETF deadlines", sec_deadlines),
                              ("FDA advisory committees", fda)):
            try:
                found, notes = collect(today, get)
                status[name] = f"{len(found)} dates" + (f" ({'; '.join(notes[:4])})" if notes else "")
                events += found
            except Exception as exc:  # noqa: BLE001 - one failing source leaves the rest standing
                status[name] = f"failed: {type(exc).__name__}: {exc}"[:200]
                print(f"Warning: catalysts source {name} failed: {exc}", file=sys.stderr)
    window = [e for e in events
              if today - timedelta(days=KEEP_PAST_DAYS) <= date.fromisoformat(e["date"]) <= today + timedelta(days=HORIZON_DAYS)]
    window.sort(key=lambda e: (e["date"], e.get("time") or "", e["title"]))
    upcoming = sum(1 for e in window if e["date"] >= today.isoformat())
    metadata = {"as_of": today.isoformat(), "events": window, "kinds": KINDS, "sources": status, "problems": problems,
                "notes": "Confirmed dates only, each linked to the official page that announced it. No estimates."}
    return float(upcoming), metadata


def find_problems(metadata: dict, stored: Optional[dict]) -> list:
    problems = list(metadata["problems"])
    if not any(e["kind"] == "central_bank" for e in metadata["events"]):
        problems.append("no central bank dates: catalysts.yaml needs next year's schedules")
    return problems


def describe(m: dict) -> str:
    upcoming = [e for e in m["events"] if e["date"] >= m["as_of"]]
    return f"{SIGNAL_NAME}: {len(upcoming)} upcoming dates; " + "; ".join(f"{k}: {v}" for k, v in m["sources"].items())


if __name__ == "__main__":
    from app.ingestion.agentic import run
    offline = "--offline" in sys.argv
    if offline:
        sys.argv.remove("--offline")
    run(SIGNAL_NAME, lambda today, stored, conn: build(today, stored, conn, offline=offline), find_problems, describe)
