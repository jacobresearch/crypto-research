"""Weekly check of the website's bank charter tracker (website/content/charters/charters.json).

    python -m app.charter_check            # research changes and save a draft for review
    python -m app.charter_check --dry-run  # research and print the changes; nothing saved

Antigravity (Gemini, with Google search) looks for OCC decisions, new applications and
company announcements since the tracker's as_of date; Codex, then Claude, if it is
unavailable (company_writer.research). Each change must give a date and a link, and a new
status must be one the tracker knows. The updated tracker is saved as a draft on the
company-drafts branch (website/drafts/charters/<date>.json), where the Tuesday Claude review
checks it against the links and publishes it. Nothing goes on the website unchecked.
Run on Mondays by run_backfill.sh.
"""
import argparse
import copy
import json
import re
import sys
from datetime import date, timedelta
from pathlib import Path

from app import company_writer as writer

TRACKER = Path(__file__).resolve().parents[2] / "website/content/charters/charters.json"
STATUSES = ("approved", "conditional", "filed", "denied", "withdrawn")
CHARTERS = ("trust", "conversion", "full-service")
SECTORS = ("crypto", "stablecoins", "fintech", "payments")


def prompt(tracker: dict, today: date) -> str:
    current = "\n".join(f"- {c['firm']} | {c['entity']} | {c['status']} | last: {c['events'][-1]['date']} {c['events'][-1]['what']}"
                        for c in tracker["charters"])
    return f"""You are checking a tracker of US bank charter applications by crypto and fintech firms to the OCC.
Today is {today.isoformat()}. The tracker was last checked on {tracker['as_of']}.

Search the web for anything since {tracker['as_of']}:
1. The OCC's corporate decisions list: https://www.occ.gov/topics/charters-and-licensing/interpretations-and-decisions/index-interpretations-and-decisions.html
2. The OCC's digital-asset charter applications list: https://www.occ.gov/topics/charters-and-licensing/digital-assets-licensing-applications/index-digital-assets-licensing-applications.html
3. OCC news releases, and announcements by the firms below (final approvals are often announced by the firm first).

Report only real changes: a new decision (conditional approval, final approval, denial), an application withdrawn or
returned, a bank that opened, or a new application by a crypto, stablecoin, fintech or payments firm. Ignore ordinary
community banks, mergers and branches.

Current tracker:
{current}

Answer with JSON only, no other text:
{{"changes": [{{"entity": "exact entity name (from the tracker, or the new one)", "firm": "parent firm",
  "charter": "trust | conversion | full-service", "status": "approved | conditional | filed | denied | withdrawn",
  "sector": "crypto | stablecoins | fintech | payments", "date": "YYYY-MM-DD", "what": "what happened, one short sentence",
  "url": "link to the OCC letter, OCC page or the firm's announcement"}}]}}
If nothing changed, answer {{"changes": []}}. Never guess a date or a link."""


def check(change: dict, as_of: str) -> list:
    problems = []
    if change.get("status") not in STATUSES:
        problems.append(f"unknown status {change.get('status')!r}")
    if change.get("charter") not in CHARTERS:
        problems.append(f"unknown charter {change.get('charter')!r}")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(change.get("date", ""))):
        problems.append("no date")
    elif change["date"] < (date.fromisoformat(as_of) - timedelta(days=14)).isoformat():
        problems.append(f"date {change['date']} is before the last check")
    elif change["date"] > date.today().isoformat():
        problems.append("date in the future")
    if not re.match(r"https://\S+\.\S+", str(change.get("url", ""))):
        problems.append("no link")
    if not str(change.get("entity", "")).strip() or not str(change.get("what", "")).strip():
        problems.append("no entity or description")
    return problems


def apply(tracker: dict, changes: list, today: date) -> tuple:
    """(updated tracker, applied, rejected)."""
    out = copy.deepcopy(tracker)
    by_entity = {c["entity"].lower(): c for c in out["charters"]}
    applied, rejected = [], []
    for change in changes:
        problems = check(change, tracker["as_of"])
        if problems:
            rejected.append({**change, "problems": problems})
            continue
        event = {"date": change["date"], "what": change["what"].strip(), "url": change["url"]}
        row = by_entity.get(change["entity"].lower())
        if row:
            if any(e["date"] == event["date"] and e["url"] == event["url"] for e in row["events"]):
                continue
            row["events"] = sorted(row["events"] + [event], key=lambda e: e["date"])
            row["status"] = change["status"]
        else:
            row = {"firm": change.get("firm") or change["entity"], "entity": change["entity"], "charter": change["charter"],
                   "status": change["status"], "sector": change.get("sector") if change.get("sector") in SECTORS else "crypto",
                   "events": [event], "note": ""}
            out["charters"].append(row)
            by_entity[row["entity"].lower()] = row
        applied.append(change)
    out["as_of"] = today.isoformat()
    return out, applied, rejected


def run(dry_run: bool = False) -> str:
    today = date.today()
    tracker = json.loads(TRACKER.read_text())
    text, who = writer.research(prompt(tracker, today))
    changes = (writer.json_from(text) or {}).get("changes") or []
    updated, applied, rejected = apply(tracker, [c for c in changes if isinstance(c, dict)], today)
    summary = f"{len(applied)} changes, {len(rejected)} rejected (researched by {who})"
    if dry_run:
        print(json.dumps({"applied": applied, "rejected": rejected}, indent=1))
        return summary
    if not applied:
        return summary + "; tracker unchanged"
    writer.ensure_worktree()
    path = writer.save_draft("charters", today.isoformat(), updated,
                             {"kind": "charters", "researched_by": who, "changes": applied, "rejected": rejected,
                              "publish_to": "website/content/charters/charters.json"})
    writer.push([path], f"Draft: bank charter tracker update {today.isoformat()} ({len(applied)} changes, by {who})")
    return summary + f"; draft saved to {path.relative_to(writer.WORKTREE)}"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    try:
        print(run(args.dry_run))
    except Exception as exc:  # noqa: BLE001
        print(f"Charter check failed: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
