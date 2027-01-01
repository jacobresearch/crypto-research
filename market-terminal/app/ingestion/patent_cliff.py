"""The patent cliff: brand-name drugs whose last patent or exclusivity ends each year.

From the FDA's Orange Book data files (products, patents and exclusivities for approved
drugs). For each active ingredient sold under a brand-name application (NDA type N, still
marketed), the last date any listed patent or exclusivity protects it. After that date
generic versions can usually be approved. Counted by year, with the drugs listed.

Limits, shown with the chart: the Orange Book covers chemical drugs only (antibodies and other
biologics are in the Purple Book, which lists few patents); a listed patent can be
challenged and fall earlier, or a settlement can delay generics later; sales aren't in the
data, so drugs are counted, not their revenue.

    python -m app.ingestion.patent_cliff                     # update the signal
    python -m app.ingestion.patent_cliff --preview out.json  # no database
"""
import io
import zipfile
from datetime import date, datetime
from typing import Optional

import requests

from app.ingestion.agentic import run

SIGNAL_NAME = "patent_cliff"
DATA = "https://www.fda.gov/media/76860/download?attachment"
SOURCE = "https://www.fda.gov/drugs/drug-approvals-and-databases/orange-book-data-files"
HEADERS = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"}
YEARS_AHEAD = 8
LIST_PER_YEAR = 40


def when(text: str) -> Optional[date]:
    text = (text or "").strip()
    for fmt in ("%b %d, %Y", "%b %d,%Y"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    return None


def table(z: zipfile.ZipFile, stem: str) -> list:
    name = next(n for n in z.namelist() if n.lower().startswith(stem))
    lines = z.read(name).decode("latin-1").splitlines()
    head = [h.strip() for h in lines[0].split("~")]
    return [dict(zip(head, (c.strip() for c in line.split("~")))) for line in lines[1:] if line.strip()]


def pick(row: dict, *names) -> str:
    for n in names:
        if n in row:
            return row[n]
    return ""


def protection(content: bytes, today: date) -> dict:
    """{ingredient: {"ends", "brands", "applicants", "basis"}} for marketed brand-name drugs."""
    z = zipfile.ZipFile(io.BytesIO(content))
    products, patents, excl = table(z, "products"), table(z, "patent"), table(z, "exclusivity")
    app = {}
    for p in products:
        if pick(p, "Appl_Type") != "N" or pick(p, "Type") == "DISCN":
            continue
        key = pick(p, "Appl_No")
        a = app.setdefault(key, {"ingredient": pick(p, "Ingredient").upper(), "brands": set(), "applicant": pick(p, "Applicant_Full_Name", "Applicant")})
        a["brands"].add(pick(p, "Trade_Name").title())
    ends: dict = {}
    for p in patents:
        if pick(p, "Appl_Type") != "N" or pick(p, "Delist_Flag", "Patent_Delist_Flag") == "Y":
            continue
        d = when(pick(p, "Patent_Expire_Date_Text", "Patent_Expire_Date"))
        k = pick(p, "Appl_No")
        if d and k in app and (k not in ends or d > ends[k][0]):
            ends[k] = (d, "patent")
    for e in excl:
        if pick(e, "Appl_Type") != "N":
            continue
        d = when(pick(e, "Exclusivity_Date"))
        k = pick(e, "Appl_No")
        if d and k in app and (k not in ends or d > ends[k][0]):
            ends[k] = (d, "exclusivity")
    by_ingredient: dict = {}
    for k, (d, basis) in ends.items():
        a = app[k]
        cur = by_ingredient.get(a["ingredient"])
        if cur is None or d > cur["ends"]:
            by_ingredient[a["ingredient"]] = {"ends": d, "basis": basis, "brands": set(a["brands"]), "applicants": {a["applicant"]}}
        else:
            cur["brands"] |= a["brands"]
            cur["applicants"].add(a["applicant"])
    return {i: v for i, v in by_ingredient.items() if v["ends"] >= date(today.year, 1, 1)}


def build(today: date, stored: Optional[dict], conn, get=requests.get) -> tuple:
    r = get(DATA, headers=HEADERS, timeout=180)
    r.raise_for_status()
    found = protection(r.content, today)
    years = {}
    for y in range(today.year, today.year + YEARS_AHEAD):
        drugs = sorted(((i, v) for i, v in found.items() if v["ends"].year == y), key=lambda x: x[1]["ends"])
        years[str(y)] = {
            "count": len(drugs),
            "drugs": [{"ingredient": i.title(), "brands": sorted(v["brands"])[:3], "company": sorted(v["applicants"])[0],
                       "ends": v["ends"].isoformat(), "basis": v["basis"]} for i, v in drugs[:LIST_PER_YEAR]],
        }
    metadata = {"as_of": today.isoformat(), "years": years, "ingredients_protected": len(found),
                "confidence": "A", "source": SOURCE,
                "notes": "Chemical drugs in the FDA Orange Book: the last listed patent or exclusivity for each active ingredient "
                         "sold under a marketed brand-name application. Biologics and sales are not included."}
    through = [str(y) for y in range(today.year, min(today.year + 5, 2031))]
    return float(sum(years[y]["count"] for y in through if y in years)), metadata


def find_problems(metadata: dict, stored: Optional[dict]) -> list:
    n = metadata["ingredients_protected"]
    return [] if 200 <= n <= 5000 else [f"{n} protected ingredients looks wrong: check the Orange Book columns"]


def describe(m: dict) -> str:
    return f"{SIGNAL_NAME}: " + ", ".join(f"{y}: {v['count']}" for y, v in list(m["years"].items())[:5])


if __name__ == "__main__":
    run(SIGNAL_NAME, build, find_problems, describe)
