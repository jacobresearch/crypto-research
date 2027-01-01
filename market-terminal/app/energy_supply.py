"""Rebuild the public operating snapshot from private issuer and CSO downloads."""
import argparse
import json
import re
from pathlib import Path

from bs4 import BeautifulSoup
from app import decks
from app.energy_decks import required

CSO = "https://www.cso.ie/en/releasesandpublications/ep/p-dcmec/datacentresmeteredelectricityconsumption2025/keyfindings/"
# PDF page with the uranium segment's three-month highlights, including Q4 only.
PAGES = {2023: (23, 23, 23, 67), 2024: (22, 23, 24, 62),
         2025: (22, 24, 26, 63), 2026: (24, 25, 27)}
WORDS = "no one two three four five six seven eight nine".split()


def nuclear(text, year, quarter):
    section = text.split("Nuclear Operations:")[1][:900]
    ordinal = ("first", "second", "third", "fourth")[quarter-1]
    output = required(r"produced ([\d,]+) gigawatt-hours \(GWhs\) in the " +
                      f"{ordinal} quarter of {year}", section)
    factor = required(r"Excluding Salem(?: and STP)?, our nuclear plants at ownership achieved a "
                      r"(?:capacity factor of )?([\d.]+)%(?: capacity factor| and [\d.]+%) for the "
                      + f"{ordinal} quarter of {year}", section)
    planned = required(r"There were (\d+) planned refueling outage days in the " +
                       f"{ordinal} quarter of {year}", section)
    other = required(r"There were (\w+) non-refueling outage day", section)[1]
    if not 0 < float(factor[1]) <= 100:
        raise ValueError("Check nuclear capacity factor")
    return {"gwh": int(output[1].replace(",", "")), "factor": float(factor[1]),
            "refuel": int(planned[1]), "other": int(other) if other.isdecimal() else WORDS.index(other)}


def uranium(text, year, quarter):
    end = ("MARCH 31", "JUNE 30", "SEPTEMBER 30", "DECEMBER 31")[quarter-1]
    section = required(r"Uranium THREE MONTHS.{0,20}ENDED " + end +
                       rf".{{0,30}}HIGHLIGHTS {year} {year-1} CHANGE(.{{0,240}})", text)[1]
    # Current quarter followed by the year-ago quarter. Never pick the YTD column.
    def pair(label):
        m = required(label + r" volume \(million lbs?\) (\d+\.\d+) (\d+\.\d+) ", section)
        return float(m[1]), float(m[2])
    return pair("Production"), pair("Sales")


def demand(html):
    soup = BeautifulSoup(html, "html.parser")
    tables = {}
    for table in soup.select("table"):
        label = " ".join(table.stripped_strings)
        if label.startswith(("Table 1 ", "Table 2 ")) and "(GWh)" in label:
            tables[label[6]] = {
                int(row[0]): [int(v.replace(",", "")) for v in row[1:]]
                for tr in table.select("tr")
                if (row := [cell.get_text(strip=True) for cell in tr.select("td,th")])
                and re.fullmatch(r"20\d\d", row[0])
            }
    if set(tables["1"]) != set(tables["2"]) or not tables["1"]:
        raise ValueError("Annual and quarterly coverage mismatch")
    rows = []
    for year, (dc, other, total, share) in sorted(tables["1"].items()):
        *quarters, annual = tables["2"][year]
        if (annual != dc or len(quarters) != 4 or abs(sum(quarters) - dc) > 2
                or abs(dc + other - total) > 1 or round(100 * dc / total) != share):
            raise ValueError(f"Reconcile CSO figures for {year}")
        rows.append(dict(year=year, centre_gwh=dc, other_gwh=other, total_gwh=total,
                         share_pct=share, quarter_gwh=quarters))
    return rows


def build(root):
    import pypdfium2 as pdfium

    rows = {}
    for year, pages in PAGES.items():
        for n, page in enumerate(pages, 1):
            q = f"{year}-Q{n}"
            release, = (root / "CEG" / q).glob("8-K_*991.htm")
            _, accession, file = release.name.split("_", 2)
            url = f"https://www.sec.gov/Archives/edgar/data/1868275/{accession.replace('-', '')}/{file}"
            fleet = nuclear(" ".join(decks.page_texts(release)), year, n)
            html = BeautifulSoup((root / f"CCJ-{q}.html").read_bytes(), "html.parser")
            path = next(a["href"].split("#")[0] for a in html.select("a[href]")
                        if re.search(r"/sites/default/files/.+MD.+\.pdf", a["href"], re.I)
                        and str(year) in a["href"] and f"Q{n}" in a["href"])
            if not path.startswith("/sites/default/files/"):
                raise ValueError(path)
            with pdfium.PdfDocument(root / f"CCJ-{q}.pdf") as doc:
                text = " ".join(doc[page-1].get_textpage().get_text_bounded().split())
            (produced, old_produced), (sold, old_sold) = uranium(text, year, n)
            prior = rows.get(f"{year-1}-Q{n}")
            if prior and (old_produced, old_sold) != (prior["production"], prior["sales"]):
                raise ValueError(f"Review prior-year revision in {q}")
            rows[q] = dict(q=q, **fleet, constellation=url, production=produced, sales=sold,
                           cameco=f"https://www.cameco.com{path}#page={page}")
    return dict(quarters=list(rows.values()), ireland=demand((root / "cso.html").read_bytes()), cso=CSO)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    print(json.dumps(build(parser.parse_args().folder), indent=2))
