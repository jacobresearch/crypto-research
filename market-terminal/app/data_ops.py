"""Data operations: coverage and the validation queue for company onboarding.

Built from what the pipeline already records, for the terminal's Data page:
- coverage per company: documents in its folder, quarters with deck figures and with
  SEC figures since COVERAGE_START, and quarters missing from either;
- the exception queue, which is what a person checks instead of every figure:
  deck figures that differ from the SEC's, figures a later document restated,
  documents the deck agent could not read, and figures it dropped.

Nothing here changes data; it only reads the two signals, the configs and the folders.
"""
from pathlib import Path
from typing import Optional

COVERAGE_START = "2023-Q1"


def quarter_range(first: str, last: str) -> list:
    """Every calendar quarter from first to last: quarter_range("2025-Q3", "2026-Q1") has three."""
    y, q = int(first[:4]), int(first[-1])
    out = []
    while f"{y}-Q{q}" <= last:
        out.append(f"{y}-Q{q}")
        y, q = (y + 1, 1) if q == 4 else (y, q + 1)
    return out


def folder_counts(root: Path, ticker: str) -> dict:
    folder = root / ticker
    if not folder.exists():
        return {"documents": 0, "releases": 0, "transcripts": 0}
    count = lambda p: sum(1 for f in p.glob("*") if f.suffix.lower() in (".pdf", ".pptx")) if p.exists() else 0  # noqa: E731
    return {"documents": count(folder), "releases": count(folder / "releases"), "transcripts": count(folder / "transcripts")}


def build(deck_meta: Optional[dict], sec_meta: Optional[dict], config: dict, root: Optional[Path] = None) -> dict:
    """{"companies": [...coverage rows], "exceptions": [...]} for the companies in deck_metrics.yaml."""
    decks = (deck_meta or {}).get("companies", {})
    sec = (sec_meta or {}).get("companies", {})
    recon = (sec_meta or {}).get("reconciliation", {})
    rows, exceptions = [], []
    for ticker, company in config.items():
        deck_q = sorted(q for q in decks.get(ticker, {}).get("quarters", {}) if q >= COVERAGE_START)
        sec_q = sorted(q for q in sec.get(ticker, {}).get("quarters", {}) if q >= COVERAGE_START)
        latest = max(deck_q[-1:] + sec_q[-1:], default=None)
        expected = quarter_range(COVERAGE_START, latest) if latest else []
        row = {
            "ticker": ticker, "name": company.get("name", ticker),
            "status": {True: "extracting", "sample": "sampling", False: "off"}.get(company.get("enabled", True), "off"),
            "deck_quarters": len(deck_q), "sec_quarters": len(sec_q),
            "missing_deck": [q for q in expected if q not in deck_q] if company.get("enabled", True) is not False else [],
            "missing_sec": [q for q in expected if q not in sec_q] if sec_q else [],
            "sec_matched": recon.get(ticker, {}).get("matched", 0),
            "sec_differences": len(recon.get(ticker, {}).get("differences", [])),
            "latest": latest,
        }
        if root is not None:
            row.update(folder_counts(root, ticker))
        rows.append(row)

        for d in recon.get(ticker, {}).get("differences", []):
            exceptions.append({"ticker": ticker, "type": "SEC difference", "quarter": d["quarter"],
                               "detail": f"{d['metric']}: deck {d['deck']:.3f} vs SEC {d['sec']:.3f} ({d.get('sec_kind')})",
                               "file": d.get("deck_file")})
        for q, figures in decks.get(ticker, {}).get("quarters", {}).items():
            for metric, f in figures.items():
                for h in f.get("history", []):
                    exceptions.append({"ticker": ticker, "type": "Restated", "quarter": q,
                                       "detail": f"{metric}: {h.get('value')} in {h.get('file')} became {f.get('value')}",
                                       "file": f.get("file")})
        for deck in decks.get(ticker, {}).get("decks", []):
            if deck.get("dropped"):
                exceptions.append({"ticker": ticker, "type": "Dropped figures", "quarter": deck.get("quarter"),
                                   "detail": f"{len(deck['dropped'])} dropped: " + "; ".join(deck["dropped"][:3]),
                                   "file": deck.get("file")})
    for failure in (deck_meta or {}).get("last_run_failures", []):
        exceptions.append({"ticker": failure.split("/")[0], "type": "Unreadable document", "quarter": None,
                           "detail": failure, "file": None})
    order = {"SEC difference": 0, "Unreadable document": 1, "Restated": 2, "Dropped figures": 3}
    exceptions.sort(key=lambda e: (order[e["type"]], e["ticker"], e["quarter"] or ""))
    return {"companies": rows, "exceptions": exceptions}
