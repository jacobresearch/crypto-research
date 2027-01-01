import io
import zipfile
from datetime import date

from app.ingestion import ai_drug_trials as trials
from app.ingestion import desci_markets as desci
from app.ingestion import drug_approvals as approvals
from app.ingestion import nih_funding as nih
from app.ingestion import patent_cliff as cliff
from app.ingestion import pharma_balance_sheets as sheets
from app.ingestion import pharma_rd


class R:
    def __init__(self, data=None, content=b"", text=""):
        self.data, self.content, self.text = data, content, text

    def raise_for_status(self):
        pass

    def json(self):
        return self.data


# --- NIH ---------------------------------------------------------------------------------

def test_nih_years_months_and_check():
    def post(url, json, timeout):
        if json["group"] == "fiscal_year":
            return R({"results": [{"time_period": {"fiscal_year": "2025"}, "aggregated_amount": 36e9},
                                  {"time_period": {"fiscal_year": "2026"}, "aggregated_amount": 35e9},
                                  {"time_period": {"fiscal_year": "2027"}, "aggregated_amount": 6e9}]})
        rows = [{"time_period": {"fiscal_year": str(fy), "month": str(m)}, "aggregated_amount": a}
                for fy, a in ((2026, 35e9 / 12),) for m in range(1, 13)]
        rows += [{"time_period": {"fiscal_year": "2027", "month": str(m)}, "aggregated_amount": 3e9} for m in (1, 2, 3, 4)]
        rows += [{"time_period": {"fiscal_year": "2025", "month": "1"}, "aggregated_amount": 2.8e9},
                 {"time_period": {"fiscal_year": "2025", "month": "2"}, "aggregated_amount": 2.9e9}]
        return R({"results": rows})
    value, m = nih.build(date(2027, 1, 1), None, None, post=post)
    assert value == 35.0 and m["latest_full_year"] == "2026"
    assert m["yearly"]["2027"]["complete"] is False
    assert "2026-10" in m["monthly"] and "2027-01" not in m["monthly"]   # January 2027 is not over
    assert m["current_fy_months"] == 3 and m["month_check"] == 1.0
    assert nih.find_problems(m, None) == []


# --- FDA approvals and R&D ------------------------------------------------------------------

CSV = ("Proprietary Name,Active Ingredient,NDA/BLA,FDA Approval Date\n"
       "A,a,NDA,1/10/2024\nB,b,BLA,03/02/2024\nC,c,NDA,12/30/2023\nD,d,NDA,not a date\n").encode()


def facts(rows, name="ELI LILLY & Co"):
    return {"entityName": name, "facts": {"us-gaap": {"ResearchAndDevelopmentExpense": {"units": {"USD": rows}}}}}


def test_compilation_and_year_page():
    years = approvals.from_compilation(CSV)
    assert years["2024"] == {"total": 2, "nda": 1, "bla": 1} and years["2023"]["total"] == 1
    html = "<table><tr><td>2.</td><td>Adquey</td><td>difamilast</td><td>2/12/2026</td></tr>" \
           "<tr><td>1.</td><td>Zycubo</td><td>copper</td><td>1/12/2026</td></tr></table>"
    assert approvals.from_year_page(html, 2026) == {"total": 2, "latest": "2026-02-12"}


def test_annual_rd_keeps_full_years_and_merges_concepts():
    rows = [{"form": "10-K", "fp": "FY", "start": "2024-01-01", "end": "2024-12-31", "val": 11e9},
            {"form": "10-Q", "fp": "Q1", "start": "2024-01-01", "end": "2024-03-31", "val": 2e9},
            {"form": "10-K", "fp": "FY", "start": "2024-10-01", "end": "2024-12-31", "val": 3e9},
            {"form": "10-K", "fp": "FY", "start": "2022-01-03", "end": "2023-01-01", "val": 9e9}]   # 52-week year
    f = facts(rows)
    f["facts"]["us-gaap"]["ResearchAndDevelopmentExpenseExcludingAcquiredInProcessCost"] = {"units": {"USD": [
        {"form": "10-K", "start": "2023-01-02", "end": "2023-12-31", "val": 10e9}]}}
    assert pharma_rd.annual_rd(f) == {"2024": 11e9, "2022": 9e9, "2023": 10e9}


def test_rd_group_uses_companies_in_every_year(monkeypatch):
    monkeypatch.setattr(pharma_rd, "PHARMA", {k: (n, k) for k, n in [("A", "Alpha"), ("B", "Beta"), ("C", "Gamma")]})
    monkeypatch.setattr(pharma_rd, "MIN_COMPANIES", 2)
    yr = lambda y, v: {"form": "10-K", "start": f"{y}-01-01", "end": f"{y}-12-31", "val": v}  # noqa: E731
    data = {"A": [yr(y, 1e9) for y in range(2019, 2026)], "B": [yr(y, 2e9) for y in range(2019, 2026)], "C": [yr(y, 5e9) for y in range(2023, 2026)]}
    names = {"A": "ALPHA INC", "B": "BETA CORP", "C": "GAMMA PLC"}
    _, m = pharma_rd.build(date(2026, 6, 1), None, None, facts_for=lambda k: facts(data[k], names[k]))
    assert m["group_members"] == ["Alpha", "Beta"] and m["group_rd_bn"]["2019"] == 3.0 and len(m["group_rd_bn"]) == 7


def test_approvals_build():
    pages = {approvals.COMPILATION: R(content=CSV)}
    _, m = approvals.build(date(2026, 6, 1), None, None, get=lambda url, headers, timeout: pages.get(url, R(text="<table></table>")))
    assert m["approvals"]["2024"]["total"] == 2 and m["approvals"]["2024"]["complete"]


def test_wrong_cik_is_caught(monkeypatch):
    monkeypatch.setattr(pharma_rd, "PHARMA", {"LLY": ("Eli Lilly", "1")})
    _, m = pharma_rd.build(date(2026, 6, 1), None, None, facts_for=lambda cik: facts([], "SOMEONE ELSE INC"))
    assert "belongs to SOMEONE ELSE" in m["failures"][0] and "LLY" not in m["by_company"]


# --- Balance sheets --------------------------------------------------------------------------

def test_balance_sheet_uses_one_date():
    usd = lambda rows: {"units": {"USD": rows}}  # noqa: E731
    f = {"facts": {"us-gaap": {
        "CashAndCashEquivalentsAtCarryingValue": usd([{"form": "10-Q", "end": "2026-09-30", "val": 5e9, "filed": "2026-11-01"},
                                                      {"form": "10-K", "end": "2025-12-31", "val": 4e9, "filed": "2026-02-01"}]),
        "ShortTermInvestments": usd([{"form": "10-Q", "end": "2026-09-30", "val": 1e9}]),
        "LongTermDebt": usd([{"form": "10-Q", "end": "2025-12-31", "val": 30e9}]),
        "LongTermDebtNoncurrent": usd([{"form": "10-Q", "end": "2026-09-30", "val": 20e9}]),
        "LongTermDebtCurrent": usd([{"form": "10-Q", "end": "2026-09-30", "val": 2e9}]),
    }}}
    b = sheets.balance(f, date(2026, 12, 1))
    assert b == {"as_of": "2026-09-30", "cash_includes_restricted": False, "cash_bn": 5.0, "short_term_investments_bn": 1.0,
                 "cash_and_investments_bn": 6.0, "debt_bn": 22.0, "net_cash_bn": -16.0}


# --- AI drug trials ---------------------------------------------------------------------------

def study(nct, phase, status, sponsor="Insilico Medicine Hong Kong Limited"):
    return {"protocolSection": {"identificationModule": {"nctId": nct, "briefTitle": "t"},
                                "statusModule": {"overallStatus": status, "startDateStruct": {"date": "2025-01"}},
                                "designModule": {"phases": [phase]},
                                "sponsorCollaboratorsModule": {"leadSponsor": {"name": sponsor}}}}


def test_trials_record_changes_after_first_run(monkeypatch):
    monkeypatch.setattr(trials, "COMPANIES", [("Insilico Medicine", "Insilico Medicine", ("insilico",))])
    first = [study("N1", "PHASE1", "RECRUITING"), study("N2", "PHASE2", "RECRUITING"),
             study("N9", "PHASE3", "RECRUITING", sponsor="Big Pharma Inc")]
    _, m1 = trials.build(date(2027, 1, 1), None, None, get=lambda *a, **k: R({"studies": first}))
    c = m1["companies"]["Insilico Medicine"]
    assert c["count"] == 2 and c["highest_phase"] == "Phase 2" and m1["events"] == []   # partner-led N9 left out
    second = [study("N1", "PHASE2", "RECRUITING"), study("N2", "PHASE2", "TERMINATED"), study("N3", "PHASE1", "NOT_YET_RECRUITING")]
    _, m2 = trials.build(date(2027, 2, 1), m1, None, get=lambda *a, **k: R({"studies": second}))
    changes = {(e["nct"], e["change"]) for e in m2["events"]}
    assert changes == {("N1", "later phase"), ("N2", "terminated"), ("N3", "new trial")}
    assert m2["totals"]["stopped"] == 1


# --- Patent cliff -----------------------------------------------------------------------------

def orange_zip():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("products.txt", "Ingredient~DF;Route~Trade_Name~Applicant~Strength~Appl_Type~Appl_No~Product_No~TE_Code~Approval_Date~RLD~RS~Type~Applicant_Full_Name\n"
                   "APIXABAN~TABLET;ORAL~ELIQUIS~BMS~5MG~N~202155~001~~Dec 28, 2012~Yes~Yes~RX~BRISTOL MYERS SQUIBB\n"
                   "OLDDRUG~TABLET;ORAL~OLD~X~1MG~N~100001~001~~Jan 1, 1990~Yes~Yes~DISCN~X INC\n"
                   "GENERIC~TABLET;ORAL~GEN~Y~1MG~A~200001~001~AB~Jan 1, 2020~No~No~RX~Y INC\n")
        z.writestr("patent.txt", "Appl_Type~Appl_No~Product_No~Patent_No~Patent_Expire_Date_Text~Drug_Substance_Flag~Drug_Product_Flag~Patent_Use_Code~Delist_Flag~Submission_Date\n"
                   "N~202155~001~111~Nov 21, 2026~Y~~~~\nN~202155~001~222~Apr 1, 2028~~Y~~~\nN~202155~001~333~Apr 1, 2031~~Y~~Y~\n"
                   "N~100001~001~444~Jan 1, 2029~Y~~~~\n")
        z.writestr("exclusivity.txt", "Appl_Type~Appl_No~Product_No~Exclusivity_Code~Exclusivity_Date\nN~202155~001~NCE~Dec 28, 2017\n")
    return buf.getvalue()


def test_patent_cliff_takes_last_listed_protection():
    found = cliff.protection(orange_zip(), date(2027, 1, 1))
    assert list(found) == ["APIXABAN"]                       # discontinued and generic products left out
    assert found["APIXABAN"]["ends"] == date(2028, 4, 1)     # the delisted 2031 patent doesn't count
    _, m = cliff.build(date(2027, 1, 1), None, None, get=lambda *a, **k: R(content=orange_zip()))
    assert m["years"]["2028"]["count"] == 1 and m["years"]["2028"]["drugs"][0]["brands"] == ["Eliquis"]


# --- DeSci -------------------------------------------------------------------------------------

def test_desci_markets_keep_history_and_thin_trading():
    coins = [{"id": "bio", "symbol": "bio", "name": "BIO", "market_cap": 200e6, "total_volume": 20e6, "fully_diluted_valuation": 500e6},
             {"id": "vita", "symbol": "vita", "name": "VitaDAO", "market_cap": 20e6, "total_volume": 0.1e6},
             {"id": "dust", "symbol": "dust", "name": "Dust", "market_cap": 0.2e6, "total_volume": 0}]
    _, m = desci.build(date(2027, 1, 1), {"history_market_cap_musd": {"2026-12-31": 210.0}}, None, fetch=lambda *a: coins)
    assert [t["symbol"] for t in m["tokens"]] == ["BIO", "VITA"]
    assert m["small_cap_share_of_tokens"] == 0.5 and m["median_turnover"] == 0.0525
    assert m["history_market_cap_musd"] == {"2026-12-31": 210.0, "2027-01-01": 220.0}


def test_desci_disclosure_set():
    from app import depin_disclosures as d
    config = d.load_config(d.SETS["desci"]["config"])
    assert {"BIO", "VITA", "RSC"} <= set(config["projects"])
    assert d.wanted("https://www.bio.xyz/blog/2026-in-the-biosphere-bio-s-year-in-review", config["projects"]["BIO"])
    assert not d.wanted("https://www.bio.xyz/blog/tag/desci", config["projects"]["BIO"])


def test_stale_cash_uses_fallback_or_is_left_out():
    usd = lambda rows: {"units": {"USD": rows}}  # noqa: E731
    old = {"CashAndCashEquivalentsAtCarryingValue": usd([{"form": "10-K", "end": "2022-12-31", "val": 5e9}])}
    assert sheets.balance({"facts": {"us-gaap": old}}, date(2027, 1, 1)) == {}
    newer = dict(old, CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents=usd([{"form": "10-Q", "end": "2026-09-30", "val": 7e9}]))
    b = sheets.balance({"facts": {"us-gaap": newer}}, date(2027, 1, 1))
    assert b["as_of"] == "2026-09-30" and b["cash_bn"] == 7.0 and b["cash_includes_restricted"]


def test_rd_mis_tagged_years_left_blank():
    from app.ingestion.pharma_rd import build, PHARMA
    def fake(cik):
        name = [n for n, c in PHARMA.values() if c == cik][0]
        vals = ({"2019": 11e9, "2020": 12e9, "2021": 0.0, "2022": 0.0, "2023": 0.48e9}
                if name == "Johnson & Johnson" else {str(y): 5e9 for y in range(2012, 2024)})
        rows = [{"form": "10-K", "start": f"{y}-01-01", "end": f"{y}-12-31", "val": v, "filed": f"{int(y) + 1}-02-01"}
                for y, v in vals.items()]
        return {"entityName": name, "facts": {"us-gaap": {"ResearchAndDevelopmentExpense": {"units": {"USD": rows}}}}}
    _, m = build(date(2027, 1, 1), None, None, fake)
    assert m["by_company"]["JNJ"]["rd_bn"] == {"2019": 11.0, "2020": 12.0}
    assert "Johnson & Johnson" not in m["group_members"]
