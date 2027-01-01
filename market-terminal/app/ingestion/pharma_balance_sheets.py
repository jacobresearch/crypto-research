"""Big pharma's buying power: cash, investments and debt of the largest US-listed drug makers.

Large drug makers buy much of their pipeline from biotechs, and more so as patents expire.
What they can spend starts with the cash and short-term investments on their balance sheets
and the debt already carried. From each company's latest 10-Q or 10-K (SEC XBRL data).

Figures are as reported on each company's latest balance-sheet date; dates differ by a few
weeks between companies and are shown. Nothing is estimated: a figure a company doesn't
tag is left out, and its net cash is not worked out.

    python -m app.ingestion.pharma_balance_sheets                     # update the signal
    python -m app.ingestion.pharma_balance_sheets --preview out.json  # no database
"""
from datetime import date
from typing import Optional

from app.ingestion.agentic import run
from app.ingestion.pharma_rd import PHARMA
from app.ingestion.sec_common import fetch_company_facts

SIGNAL_NAME = "pharma_balance_sheets"
SOURCE = "https://www.sec.gov/edgar/search/"
CASH = ("CashAndCashEquivalentsAtCarryingValue",)
# Used only when a company has stopped tagging the line above (Gilead, for one): includes restricted cash.
CASH_FALLBACK = ("CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents",)
STALE_DAYS = 200
INVESTMENTS = ("ShortTermInvestments", "MarketableSecuritiesCurrent", "AvailableForSaleSecuritiesDebtSecuritiesCurrent")
DEBT_TOTAL = ("LongTermDebt", "LongTermDebtAndCapitalLeaseObligationsIncludingCurrentMaturities",
              "DebtLongtermAndShorttermCombinedAmount", "DebtAndCapitalLeaseObligations", "DebtInstrumentCarryingAmount")
DEBT_LONG = ("LongTermDebtNoncurrent", "LongTermDebtAndCapitalLeaseObligations")
DEBT_SHORT = ("LongTermDebtCurrent", "LongTermDebtAndCapitalLeaseObligationsCurrent", "DebtCurrent",
              "ShortTermBorrowings", "CommercialPaper")
FORMS = ("10-Q", "10-K")


def latest(gaap: dict, concepts: tuple, on: Optional[str] = None) -> Optional[tuple]:
    """(end date, value) of the newest balance-sheet value among `concepts` (or on date `on`)."""
    best = None
    for concept in concepts:
        for v in ((gaap.get(concept) or {}).get("units") or {}).get("USD", []):
            if v.get("form") not in FORMS or "start" in v or not v.get("end"):
                continue
            if on and v["end"] != on:
                continue
            if best is None or v["end"] > best[0] or (v["end"] == best[0] and v.get("filed", "") > best[2]):
                best = (v["end"], v["val"], v.get("filed", ""))
        if best and on:
            break
    return (best[0], best[1]) if best else None


def balance(facts: dict, today: Optional[date] = None) -> dict:
    gaap = (facts.get("facts") or {}).get("us-gaap") or {}
    today = today or date.today()
    fresh = lambda found: found and (today - date.fromisoformat(found[0])).days <= STALE_DAYS  # noqa: E731
    cash = latest(gaap, CASH)
    includes_restricted = False
    if not fresh(cash):
        other = latest(gaap, CASH_FALLBACK)
        if fresh(other):
            cash, includes_restricted = other, True
    if not fresh(cash):
        return {}
    on = cash[0]
    inv = latest(gaap, INVESTMENTS, on)
    total = latest(gaap, DEBT_TOTAL, on)
    long_ = latest(gaap, DEBT_LONG, on)
    short = latest(gaap, DEBT_SHORT, on)
    debt = total[1] if total else (long_[1] + (short[1] if short else 0) if long_ else None)
    cash_inv = cash[1] + (inv[1] if inv else 0)
    bn = lambda v: None if v is None else round(v / 1e9, 2)  # noqa: E731
    return {"as_of": on, "cash_includes_restricted": includes_restricted, "cash_bn": bn(cash[1]), "short_term_investments_bn": bn(inv[1]) if inv else None,
            "cash_and_investments_bn": bn(cash_inv), "debt_bn": bn(debt),
            "net_cash_bn": bn(cash_inv - debt) if debt is not None else None}


def build(today: date, stored: Optional[dict], conn, facts_for=fetch_company_facts) -> tuple:
    rows, failures = [], []
    for ticker, (name, cik) in PHARMA.items():
        try:
            facts = facts_for(cik)
            b = balance(facts, today)
            if b:
                rows.append({"ticker": ticker, "name": name, **b})
            else:
                failures.append(f"{ticker}: no cash figure from the last {STALE_DAYS} days")
        except Exception as exc:  # noqa: BLE001
            failures.append(f"{ticker}: {type(exc).__name__}"[:120])
    rows.sort(key=lambda r: -(r["cash_and_investments_bn"] or 0))
    total_cash = round(sum(r["cash_and_investments_bn"] or 0 for r in rows), 1)
    metadata = {"as_of": today.isoformat(), "companies": rows, "total_cash_and_investments_bn": total_cash,
                "failures": failures, "confidence": "A", "source": SOURCE,
                "notes": "Cash and equivalents plus short-term investments, and total debt, from each company's latest SEC filing."}
    return total_cash, metadata


def find_problems(metadata: dict, stored: Optional[dict]) -> list:
    n = len(metadata["companies"])
    return [] if n >= 7 else [f"only {n} companies read: " + "; ".join(metadata["failures"][:3])]


def describe(m: dict) -> str:
    return f"{SIGNAL_NAME}: {len(m['companies'])} companies hold ${m['total_cash_and_investments_bn']}B in cash and short-term investments"


if __name__ == "__main__":
    run(SIGNAL_NAME, build, find_problems, describe)
