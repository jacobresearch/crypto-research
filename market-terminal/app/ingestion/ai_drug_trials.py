"""AI drug discovery in the clinic: trials run by companies that design drugs with AI.

From ClinicalTrials.gov's public API (the US National Library of Medicine's registry of
clinical studies): every study whose lead sponsor is one of the companies below, with its
phase and status. Each run compares with the last one and records what changed: a new
trial, a move to a later phase, or a trial completed, stopped or withdrawn. That log is
the record of whether AI-designed drugs are succeeding.

A trial's phase and status are as the sponsor registered them; ClinicalTrials.gov does not
check results. Only trials the company leads are counted, not those of partners who licensed
its drugs.

    python -m app.ingestion.ai_drug_trials                     # update the signal
    python -m app.ingestion.ai_drug_trials --preview out.json  # no database
"""
import time
from datetime import date
from typing import Optional

import requests

from app.ingestion.agentic import run

SIGNAL_NAME = "ai_drug_trials"
API = "https://clinicaltrials.gov/api/v2/studies"
SOURCE = "https://clinicaltrials.gov/"
FIELDS = "NCTId,BriefTitle,OverallStatus,StartDate,Phase,LeadSponsorName,Condition,LastUpdatePostDate"
# (display name, sponsor names searched, words the lead sponsor's name must contain). Each trial
# counts once: Exscientia, bought by Recursion in November 2024, is counted with Recursion.
COMPANIES = [
    ("Insilico Medicine", "Insilico Medicine", ("insilico",)),
    ("Recursion", ("Recursion Pharmaceuticals", "Exscientia"), ("recursion", "exscientia")),
    ("Schrödinger", "Schrodinger", ("schr",)),
    ("Relay Therapeutics", "Relay Therapeutics", ("relay therapeutics",)),
    ("BenevolentAI", "BenevolentAI", ("benevolent",)),
    ("Iambic Therapeutics", "Iambic Therapeutics", ("iambic",)),
    ("Generate Biomedicines", "Generate Biomedicines", ("generate biomedicines",)),
    ("Absci", "Absci", ("absci",)),
    ("Isomorphic Labs", "Isomorphic Labs", ("isomorphic",)),
    ("Verge Genomics", "Verge Genomics", ("verge genomics",)),
    ("BioAge Labs", "BioAge Labs", ("bioage",)),
]
PHASE_ORDER = {"EARLY_PHASE1": 0.5, "PHASE1": 1, "PHASE2": 2, "PHASE3": 3, "PHASE4": 4, "NA": 0}
STOPPED = {"TERMINATED", "WITHDRAWN", "SUSPENDED"}
ACTIVE = {"RECRUITING", "ACTIVE_NOT_RECRUITING", "ENROLLING_BY_INVITATION", "NOT_YET_RECRUITING"}
MAX_EVENTS = 400


def phase_of(phases: list) -> float:
    return max((PHASE_ORDER.get(p, 0) for p in phases or []), default=0)


def label(p: float) -> str:
    return {0: "Not applicable", 0.5: "Early phase 1", 1: "Phase 1", 2: "Phase 2", 3: "Phase 3", 4: "Phase 4"}.get(p, str(p))


def studies(search: str, get=requests.get) -> list:
    out, token = [], None
    for _ in range(10):
        params = {"query.spons": search, "fields": FIELDS, "pageSize": 100}
        if token:
            params["pageToken"] = token
        r = get(API, params=params, timeout=60)
        r.raise_for_status()
        data = r.json()
        out += data.get("studies") or []
        token = data.get("nextPageToken")
        if not token:
            break
        time.sleep(0.3)
    return out


def trial(study: dict) -> dict:
    p = study.get("protocolSection") or {}
    ident, status = p.get("identificationModule") or {}, p.get("statusModule") or {}
    return {
        "nct": ident.get("nctId"),
        "title": ident.get("briefTitle"),
        "status": status.get("overallStatus"),
        "start": (status.get("startDateStruct") or {}).get("date"),
        "updated": (status.get("lastUpdatePostDateStruct") or {}).get("date"),
        "phase": phase_of((p.get("designModule") or {}).get("phases")),
        "sponsor": ((p.get("sponsorCollaboratorsModule") or {}).get("leadSponsor") or {}).get("name"),
        "conditions": ((p.get("conditionsModule") or {}).get("conditions") or [])[:3],
    }


def changes(before: dict, after: dict, company: str, today: str) -> list:
    events = []
    for nct, t in after.items():
        old = before.get(nct)
        if old is None:
            events.append({"date": today, "company": company, "nct": nct, "change": "new trial", "to": label(t["phase"])})
        elif t["phase"] > old["phase"]:
            events.append({"date": today, "company": company, "nct": nct, "change": "later phase", "from": label(old["phase"]), "to": label(t["phase"])})
        elif t["status"] != old["status"] and (t["status"] in STOPPED or t["status"] == "COMPLETED"):
            events.append({"date": today, "company": company, "nct": nct, "change": t["status"].lower().replace("_", " "), "from": old["status"].lower().replace("_", " ")})
    return events


def build(today: date, stored: Optional[dict], conn, get=requests.get) -> tuple:
    stored = stored or {}
    first_run = not stored.get("companies")
    events = list(stored.get("events") or [])
    companies, failures = {}, []
    for name, search, must in COMPANIES:
        try:
            found = [trial(s) for term in ((search,) if isinstance(search, str) else search) for s in studies(term, get)]
        except Exception as exc:  # noqa: BLE001
            failures.append(f"{name}: {type(exc).__name__}"[:120])
            if name in (stored.get("companies") or {}):
                companies[name] = stored["companies"][name]
            continue
        mine = {t["nct"]: t for t in found if t["nct"] and any(w in (t["sponsor"] or "").lower() for w in must)}
        # Every trial seen last time, whichever company it was listed under, so regrouping isn't news.
        before = {t["nct"]: t for c in (stored.get("companies") or {}).values() for t in c.get("trials", [])}
        if not first_run:
            events += changes(before, mine, name, today.isoformat())
        trials = sorted(mine.values(), key=lambda t: (-t["phase"], t["start"] or ""))
        companies[name] = {
            "trials": trials,
            "count": len(trials),
            "active": sum(1 for t in trials if t["status"] in ACTIVE),
            "stopped": sum(1 for t in trials if t["status"] in STOPPED),
            "completed": sum(1 for t in trials if t["status"] == "COMPLETED"),
            "highest_phase": label(max((t["phase"] for t in trials if t["status"] not in STOPPED), default=0)) if trials else None,
            "by_phase": {label(p): sum(1 for t in trials if t["phase"] == p) for p in sorted({t["phase"] for t in trials})},
        }
    all_trials = [t for c in companies.values() for t in c["trials"]]
    metadata = {
        "as_of": today.isoformat(),
        "companies": companies,
        "totals": {"trials": len(all_trials), "active": sum(1 for t in all_trials if t["status"] in ACTIVE),
                   "phase2_or_later": sum(1 for t in all_trials if t["phase"] >= 2 and t["status"] not in STOPPED),
                   "phase3": sum(1 for t in all_trials if t["phase"] >= 3 and t["status"] not in STOPPED),
                   "stopped": sum(1 for t in all_trials if t["status"] in STOPPED)},
        "events": events[-MAX_EVENTS:],
        "events_since": stored.get("events_since") or today.isoformat(),
        "failures": failures,
        "confidence": "A",
        "notes": "Trials led by each company, as registered on ClinicalTrials.gov; changes recorded from the first run onwards.",
        "source": SOURCE,
    }
    return float(metadata["totals"]["trials"]), metadata


def find_problems(metadata: dict, stored: Optional[dict]) -> list:
    problems = []
    if metadata["totals"]["trials"] < 10:
        problems.append(f"only {metadata['totals']['trials']} trials found")
    if len(metadata["failures"]) > 3:
        problems.append("; ".join(metadata["failures"][:3]))
    return problems


def describe(m: dict) -> str:
    t = m["totals"]
    return f"{SIGNAL_NAME}: {t['trials']} trials, {t['active']} active, {t['phase2_or_later']} at phase 2 or later"


if __name__ == "__main__":
    run(SIGNAL_NAME, build, find_problems, describe)
