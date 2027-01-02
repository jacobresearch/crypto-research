"""The company writer: drafts business analyses and sector profiles for the website with Gemini
(Antigravity) or Codex, for Claude to check and publish.

    python -m app.company_writer                  # tonight's batch (run by pipeline/scripts/run_backfill.sh)
    python -m app.company_writer --analyses 3 --sectors 0 --dry-run
    python -m app.company_writer --status

Each run:
1. Picks the next listed companies without a business analysis (website/lib/analysis/*.ts), in
   sector order, and the next sectors without company profiles (website/lib/sectorProfiles/).
2. Asks Gemini to research them from public sources and answer in the site's format, with a
   source link for every figure; Codex (with web search) if Gemini fails or is over its cap, and
   Claude (web search only) as the last resort. The local model never writes for the website.
3. Checks each draft (structure, sources, and none of the words the site doesn't use:
   valuation, price targets, buy/sell) and saves it to the company-drafts branch in a separate
   worktree (website/drafts/...), pushed to GitHub. Nothing reaches the live site from here:
   Claude reviews the branch, checks figures against the sources, and publishes.

Only public information goes to these models: company names, tickers and the format. No
knowledge-base reports, transcripts or private notes.
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path
from typing import Optional

from app import llm

REPO = Path(__file__).resolve().parents[2]
WEBSITE = REPO / "website"
LANDSCAPES = REPO / "market-terminal/app/config/landscape_companies.json"
WORKTREE = Path.home() / "Lab" / "crypto-drafts"
BRANCH = "company-drafts"
SECTOR_ORDER = ["crypto", "stablecoins", "tokenization", "ai", "energy", "fintech", "payments", "robotics",
                "quantum-computing", "cybersecurity", "space-economy", "biotech"]
SECTOR_NAMES = {"ai": "AI", "quantum-computing": "Quantum Computing", "space-economy": "Space Economy"}
CLIENTS = {"COIN", "BLSH"}  # flagged for a closer review
ANALYSES_PER_RUN = 8
SECTORS_PER_RUN = 1
RESEARCH_TIMEOUT = 1200

BANNED = re.compile(r"price target|target price|fair value|undervalued|overvalued|\bvaluation\b|\bP/E\b|"
                    r"\b(?:buy|sell|hold|overweight|underweight) rating|\bupside\b|we recommend|investors should|"
                    r"\bentry price\b|position siz", re.I)

RULES = """Rules (the draft is rejected otherwise):
- Public sources only, each figure traceable to a source in the sources list (https links to the
  company's own filings or releases first, then reputable press). Never invent a link.
- Latest reported quarter first; give the period for every figure ("Q3 2026").
- A business analysis, not an investment view: no valuation, no multiples, no price targets, no
  buy/sell/hold, no upside or entry prices, nothing telling anyone to invest. Forecasts only as a
  named firm's view.
- Plain, short British English sentences. No hype.
- Scores are whole numbers 1-10 with a few words of reason."""

ANALYSIS_FORMAT = {
    "ticker": "TICKER", "name": "Company name", "asOf": "2 January 2027",
    "summary": "Three or four sentences: what the business is, the latest quarter's key figures, the main strength and risk.",
    "stats": [{"label": "Revenue, Q3 2026", "value": "$1.74B", "note": "+13% year on year"}],
    "sections": [
        {"id": "business", "title": "Business model and revenue streams", "paras": ["..."],
         "table": {"caption": "optional", "head": ["Line", "Q3 2026"], "rows": [["Revenue", "1,740"]], "note": "source"}},
        {"id": "moat", "title": "Competitive advantages", "paras": ["..."]},
        {"id": "swot", "title": "SWOT", "swot": {"strengths": ["..."], "weaknesses": ["..."], "opportunities": ["..."], "threats": ["..."]}},
        {"id": "balance-sheet", "title": "Balance sheet and funding", "paras": ["..."]},
        {"id": "risks", "title": "The biggest risks", "bullets": ["..."]},
        {"id": "bear-thesis", "title": "The strongest case against the business", "paras": ["... and the counterpoint."]},
        {"id": "scores", "title": "Business scorecard", "scores": [["Business quality", 7, "reason"], ["Economic moat", 6, "reason"],
                                                                   ["Management", 7, "reason"], ["Financial health", 6, "reason"],
                                                                   ["Growth potential", 7, "reason"], ["Disruption resistance", 6, "reason"]]},
    ],
    "sources": [{"label": "Company Q3 2026 results (SEC 8-K)", "href": "https://www.sec.gov/..."}],
}
REQUIRED_SECTIONS = ["business", "moat", "swot", "balance-sheet", "risks", "bear-thesis", "scores"]

SECTOR_FORMAT = {
    "sector": "slug",
    "market": {"intro": "Two sentences on what the market covers.",
               "figures": [{"label": "Global X revenue, 2025", "value": "$XXbn", "note": "who measured it", "url": "https://...", "publisher": "Firm"}],
               "outlook": [{"text": "Firm expects ... by 2030.", "url": "https://...", "publisher": "Firm"}]},
    "companies": [{"slug": "kebab-case", "name": "Name", "group": "Landscape group", "ticker": "or empty", "hq": "Country",
                   "url": "https://official-site", "summary": "One or two factual sentences.", "aim": "One sentence.",
                   "product": "Main product", "strength": "", "weakness": "", "opportunity": "", "threat": "",
                   "sources": ["https://..."]}],
}


# --- What to write next -----------------------------------------------------------------

def done_analyses() -> set:
    names = {p.stem.upper() for p in (WEBSITE / "lib/analysis").glob("*.ts") if p.stem not in ("index", "types")}
    drafts = {p.stem.upper() for p in (WORKTREE / "website/drafts/analyses").glob("*.json")} if WORKTREE.exists() else set()
    return names | drafts


def listed_companies() -> list:
    """(ticker, name, sector) for every listed company on the site, in sector order, once each."""
    seen, out = set(), []
    landscapes = json.loads(LANDSCAPES.read_text())
    for sector in SECTOR_ORDER:
        rows = [(c.get("ticker"), c["name"]) for c in landscapes.get(sector, [])]
        profile = WEBSITE / f"lib/sectorProfiles/{sector}.json"
        if profile.exists():
            rows += [(c.get("ticker"), c["name"]) for c in json.loads(profile.read_text())["companies"]]
        for ticker, name in rows:
            if ticker and ticker.upper() not in seen:
                seen.add(ticker.upper())
                out.append((ticker.upper(), name, sector))
    return out


def next_analyses(n: int) -> list:
    done = done_analyses()
    return [c for c in listed_companies() if c[0] not in done][:n]


def next_sectors(n: int) -> list:
    drafted = {p.stem for p in (WORKTREE / "website/drafts/sectors").glob("*.json")} if WORKTREE.exists() else set()
    return [s for s in SECTOR_ORDER if not (WEBSITE / f"lib/sectorProfiles/{s}.json").exists() and s not in drafted][:n]


# --- Asking the models ------------------------------------------------------------------

def research(prompt: str) -> tuple:
    """(answer text, who wrote it): Gemini with its research tools, else Codex with web search, else
    Claude with web search and fetch only (the last resort, to keep Claude's allowance for review)."""
    errors = []
    try:
        return gemini_research(prompt), "gemini"
    except Exception as exc:  # noqa: BLE001
        errors.append(f"Gemini: {exc}")
    try:
        return codex_research(prompt), "codex"
    except Exception as exc:  # noqa: BLE001
        errors.append(f"Codex: {exc}")
    try:
        with tempfile.TemporaryDirectory(prefix="writer-") as empty:
            return llm.claude_agent(prompt, empty, "WebSearch,WebFetch", "WebSearch,WebFetch", RESEARCH_TIMEOUT), "claude"
    except Exception as exc:  # noqa: BLE001
        errors.append(f"Claude: {exc}")
    raise RuntimeError("; ".join(errors))


def gemini_research(prompt: str) -> str:
    """Antigravity in plan mode (it can search and read, never edit), in an empty folder."""
    if not Path(llm.GEMINI_BIN).exists():
        raise RuntimeError("Antigravity CLI not found")
    if llm._calls_today(llm.GEMINI_USAGE_FILE) >= llm.GEMINI_DAILY_CALL_CAP:
        raise RuntimeError("Gemini daily cap reached")
    with tempfile.TemporaryDirectory(prefix="writer-") as empty:
        done = subprocess.run([llm.GEMINI_BIN, "-p", prompt, "--output-format", "stream-json", "--mode", "plan", "--sandbox",
                               "--print-timeout", f"{RESEARCH_TIMEOUT}s"], capture_output=True, text=True,
                              timeout=RESEARCH_TIMEOUT + 60, cwd=empty, stdin=subprocess.DEVNULL)
    llm._calls_today(llm.GEMINI_USAGE_FILE, add=1)
    text, _tools, error = llm._gemini_events(done.stdout)
    if error or done.returncode != 0 or not text:
        raise RuntimeError(error or ((done.stderr or "").strip().splitlines() or ["no answer"])[-1][:200])
    llm.record_call("gemini")
    return text


def codex_research(prompt: str) -> str:
    """Codex with live web search and nothing else (no shell, no file changes), in an empty folder."""
    if not Path(llm.CODEX_BIN).exists():
        raise RuntimeError("Codex not found")
    if llm._codex_calls_today() >= llm.CODEX_DAILY_CALL_CAP:
        raise RuntimeError("Codex daily cap reached")
    settings = [s for s in llm.CODEX_LOCKDOWN if not s.startswith("web_search")] + ['web_search="live"']
    with tempfile.TemporaryDirectory(prefix="writer-") as empty:
        last = Path(empty) / "last.txt"
        command = [llm.CODEX_BIN, "exec", "--ephemeral", "--json", "--skip-git-repo-check", "--ignore-user-config",
                   "--ignore-rules", "--sandbox", "read-only", "--color", "never", "-C", empty, "-o", str(last)]
        for s in settings:
            command += ["-c", s]
        command.append("-")
        done = subprocess.run(command, input=prompt, capture_output=True, text=True, timeout=RESEARCH_TIMEOUT, cwd=empty)
        llm._codex_calls_today(add=1)
        text = last.read_text().strip() if last.exists() else ""
    used = set()
    for line in done.stdout.splitlines():
        try:
            item = (json.loads(line).get("item") or {})
        except ValueError:
            continue
        if item.get("type"):
            used.add(item["type"])
    if used - (llm.CODEX_SAFE_ITEMS | {"web_search"}):
        raise RuntimeError(f"Codex used a tool beyond web search ({', '.join(sorted(used))})")
    if done.returncode != 0 or not text:
        raise RuntimeError(((done.stderr or "").strip().splitlines() or ["no answer"])[-1][:200])
    llm.record_call("codex")
    return text


def analysis_prompt(ticker: str, name: str, sector: str, today: date) -> str:
    return (f"Research {name} (ticker {ticker}, {SECTOR_NAMES.get(sector, sector.title())} sector) from public sources: "
            f"its latest quarterly results, business model, competition, balance sheet and main risks, as of {today:%-d %B %Y}. "
            f"Then write a business analysis for jacobjoseph.net.\n\n{RULES}\n\n"
            f"Reply with one JSON object only, in exactly this shape (the example values show the style):\n"
            f"{json.dumps({**ANALYSIS_FORMAT, 'ticker': ticker, 'name': name, 'asOf': f'{today:%-d %B %Y}'}, indent=1)}")


def sector_prompt(sector: str, today: date) -> str:
    companies = json.loads(LANDSCAPES.read_text()).get(sector, [])
    listing = "\n".join(f"- {c['name']}" + (f" ({c['ticker']})" if c.get("ticker") else "") + f" — {c['group']}" for c in companies)
    return (f"Research the {SECTOR_NAMES.get(sector, sector.replace('-', ' ').title())} sector from public sources as of "
            f"{today:%-d %B %Y}: its market size (two or three figures from named firms or official bodies, with links) and "
            f"public forecasts, and a short factual profile of each company below. Use the group given for each.\n\n"
            f"{listing}\n\n{RULES}\n\nReply with one JSON object only, in exactly this shape:\n"
            f"{json.dumps({**SECTOR_FORMAT, 'sector': sector}, indent=1)}")


# --- Checking a draft -------------------------------------------------------------------

def json_from(text: str) -> dict:
    return llm._json_from(text)


def banned_words(obj) -> list:
    text = json.dumps(obj, ensure_ascii=False)
    return sorted({m.group(0) for m in BANNED.finditer(text)})


def check_analysis(d: dict, ticker: str) -> list:
    problems = []
    for key in ("ticker", "name", "asOf", "summary", "stats", "sections", "sources"):
        if key not in d:
            problems.append(f"missing {key}")
    if problems:
        return problems
    if d["ticker"].upper() != ticker:
        problems.append(f"ticker {d['ticker']} is not {ticker}")
    ids = [s.get("id") for s in d["sections"]]
    problems += [f"missing section {s}" for s in REQUIRED_SECTIONS if s not in ids]
    sources = [s for s in d["sources"] if str(s.get("href", "")).startswith("https://")]
    if len(sources) < 3:
        problems.append(f"only {len(sources)} https sources")
    for section in d["sections"]:
        for row in section.get("scores", []):
            if not (isinstance(row, list) and len(row) == 3 and isinstance(row[1], int) and 1 <= row[1] <= 10):
                problems.append(f"bad score row {row}")
    if not 2 <= len(d["stats"]) <= 4:
        problems.append(f"{len(d['stats'])} stats (want 2-4)")
    problems += [f"uses '{w}'" for w in banned_words(d)]
    return problems


def check_sector(d: dict, sector: str) -> list:
    problems = []
    market = d.get("market") or {}
    figures = [f for f in market.get("figures", []) if str(f.get("url", "")).startswith("https://")]
    if len(figures) < 2:
        problems.append("fewer than 2 sourced market figures")
    companies = d.get("companies") or []
    if len(companies) < 10:
        problems.append(f"only {len(companies)} companies")
    unsourced = [c.get("name") for c in companies if not any(str(u).startswith("https://") for u in c.get("sources", []) + [c.get("url", "")])]
    if unsourced:
        problems.append(f"{len(unsourced)} companies without a source")
    problems += [f"uses '{w}'" for w in banned_words(d)]
    return problems


# --- Saving to the drafts branch --------------------------------------------------------

def git(*args, cwd: Path) -> str:
    done = subprocess.run(["git", *args], cwd=str(cwd), capture_output=True, text=True, timeout=300)
    if done.returncode != 0:
        raise RuntimeError(f"git {args[0]}: {(done.stderr or done.stdout).strip()[-200:]}")
    return done.stdout.strip()


def ensure_worktree() -> Path:
    if not (WORKTREE / ".git").exists():
        git("fetch", "origin", cwd=REPO)
        remote = subprocess.run(["git", "ls-remote", "--heads", "origin", BRANCH], cwd=str(REPO), capture_output=True, text=True).stdout
        if remote.strip():
            git("worktree", "add", "-B", BRANCH, str(WORKTREE), f"origin/{BRANCH}", cwd=REPO)
        else:
            git("worktree", "add", "-b", BRANCH, str(WORKTREE), "origin/main", cwd=REPO)
    else:
        has_remote = subprocess.run(["git", "ls-remote", "--heads", "origin", BRANCH], cwd=str(WORKTREE),
                                    capture_output=True, text=True).stdout.strip()
        if has_remote:
            git("pull", "--rebase", "--autostash", "origin", BRANCH, cwd=WORKTREE)
    return WORKTREE


def save_draft(kind: str, key: str, data: dict, meta: dict) -> Path:
    folder = WORKTREE / "website/drafts" / kind
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{key}.json"
    path.write_text(json.dumps({"_draft": meta, **data}, indent=1, ensure_ascii=False))
    return path


def push(paths: list, message: str) -> None:
    for p in paths:
        git("add", str(p.relative_to(WORKTREE)), cwd=WORKTREE)
    git("-c", "user.name=Jacob Research", "-c", "user.email=273613235+jacobresearch@users.noreply.github.com",
        "commit", "-m", message, cwd=WORKTREE)
    git("push", "-u", "origin", BRANCH, cwd=WORKTREE)


# --- Run ----------------------------------------------------------------------------------

def run(analyses: int, sectors: int, dry_run: bool = False, minutes: Optional[int] = None) -> list:
    import time
    today = date.today()
    deadline = time.monotonic() + minutes * 60 if minutes else None
    if not dry_run:
        ensure_worktree()
    saved, report = [], []
    jobs = [("analyses", t, analysis_prompt(t, n, s, today), lambda d, t=t: check_analysis(d, t), {"ticker": t, "name": n, "sector": s})
            for t, n, s in next_analyses(analyses)]
    jobs += [("sectors", s, sector_prompt(s, today), lambda d, s=s: check_sector(d, s), {"sector": s}) for s in next_sectors(sectors)]
    for kind, key, prompt, check, info in jobs:
        if deadline and time.monotonic() > deadline:
            report.append(f"time budget of {minutes} minutes used; the rest waits for the next run")
            break
        if dry_run:
            report.append(f"would draft {'analysis' if kind == 'analyses' else 'sector'} {key}")
            continue
        try:
            text, writer = research(prompt)
            data = json_from(text)
            problems = check(data)
        except Exception as exc:  # noqa: BLE001 - one failure must not stop the batch
            report.append(f"{key}: not drafted ({str(exc)[:160]})")
            if "cap reached" in str(exc) and "Codex" in str(exc):
                break
            continue
        meta = {**info, "written_by": writer, "drafted": today.isoformat(), "problems": problems,
                "client": info.get("ticker") in CLIENTS, "status": "needs review"}
        saved.append(save_draft(kind, key, data, meta))
        report.append(f"{key}: drafted by {writer}" + (f" with {len(problems)} problems ({'; '.join(problems[:3])})" if problems else ""))
    if saved and not dry_run:
        push(saved, f"Drafts: {', '.join(p.stem for p in saved)} (company writer, needs Claude's review)")
    return report


def status() -> str:
    left = [c for c in listed_companies() if c[0] not in done_analyses()]
    sectors = next_sectors(99)
    return f"{len(left)} listed companies still without an analysis or draft; sectors without profiles: {', '.join(sectors) or 'none'}."


def main(argv: Optional[list] = None) -> None:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--analyses", type=int, default=ANALYSES_PER_RUN)
    p.add_argument("--sectors", type=int, default=SECTORS_PER_RUN)
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--status", action="store_true")
    p.add_argument("--minutes", type=int, help="start no new draft after this many minutes")
    a = p.parse_args(argv)
    if a.status:
        print(status())
        return
    for line in run(a.analyses, a.sectors, a.dry_run, a.minutes):
        print(line)
    print(status())


if __name__ == "__main__":
    main(sys.argv[1:])
