"""Reconcile Space Economy operating KPIs from the private SEC exhibit archive."""
import argparse
import json
import re
from datetime import datetime
from pathlib import Path

from app import decks

CIK = {"IRDM": 1418819, "RKLB": 1819994, "PL": 1836833, "SPCX": 1181412}
S1 = "https://www.sec.gov/Archives/edgar/data/1181412/000162828026039276/spaceexplorationtechnologi.htm"


def match(pattern, text):
    found = re.search(pattern, text, re.I)
    if not found:
        raise ValueError(f"Check operating disclosure: {pattern}")
    return found


def number(value):
    return float(value.replace(",", ""))


def extract(path):
    return " ".join(decks.page_texts(path))


def source(ticker, path):
    _, accession, name = path.name.split("_", 2)
    return f"https://www.sec.gov/Archives/edgar/data/{CIK[ticker]}/{accession.replace('-', '')}/{name}"


def quarter_date(q):
    return ("March 31", "June 30", "September 30", "December 31")[int(q[-1])-1] + ", " + q[:4]


def rocket(text, q):
    # The company reversed its segment order in 2024. Read labels, not positions.
    date = quarter_date(q)
    m = match(r"\$([\d,.]+) million(?: as of " + date + r")?, of which "
              r"\$([\d,.]+) million is related to (Launch(?: Services)?|Space Systems) and "
              r"\$([\d,.]+) million is related to (Launch(?: Services)?|Space Systems)", text)
    if date not in text[max(0, m.start()-56):m.end()]:
        raise ValueError(q)
    parts = {m[i].lower().split()[0]: number(m[i-1]) for i in (3, 5)}
    if set(parts) != {"launch", "space"} or abs(parts["launch"] + parts["space"] - number(m[1])) > 0.11:
        raise ValueError(f"Rocket Lab segment mismatch {q}")
    return dict(q=q, launch=parts["launch"], systems=parts["space"], total=number(m[1]))


def iridium(text, q):
    header = match(r"In thousands, except ARPU\) As of " + quarter_date(q) + r" \d{4} % Change Billable Subscribers", text)
    table = text[header.end():header.end()+2200]
    commercial = table.split(" Government ")[0]
    voice = number(match(r"service Voice and data ([\d,]+) ", commercial)[1])
    iot = number(match(r"IoT data ([\d,]+) ", commercial)[1])
    total = number(match(r"Total billable subscribers ([\d,]+) ", table)[1])
    arpu = number(match(r"IoT data \$ ([\d.]+) \$", table)[1])
    if voice + iot > total or not 0 < arpu < 100:
        raise ValueError(q)
    return dict(q=q, voice_k=voice, iot_k=iot, total_k=total, iot_arpu=arpu)


def planet(text):
    date = match(r"period ended ((?:January 31|April 30|July 31|October 31), \d{4})", text)[1]
    end = datetime.strptime(date, "%B %d, %Y").date()
    acv = int(match(r"Percent of recurring annual contract value \(ACV\)(?: for the \w+ quarter)? was (\d+)%", text)[1])
    row = dict(end=end.isoformat(), acv_pct=acv)
    if end.year < 2024:
        return row
    table = match(r"\(in thousands\) [^$]{0,115}Remaining performance obligations (\$ [\d,$ ]+) "
                  r"Cancell?able amount of contract value ([\d, ]+) Backlog (\$ [\d,$ ]+) "
                  r"For remaining performance obligations(?: and Backlog)? as of " + date +
                  r", the Company expects to recognize approximately (\d+)% (?:over|within) the next 12 months, "
                  r"approximately (\d+)% (?:over|within) the next 24 months", text)
    def amounts(i):
        rpo, cancel, total = [int(re.findall(r"[\d,]+", col)[i].replace(",", "")) for col in table.groups()[:3]]
        if rpo + cancel != total:
            raise ValueError(f"Planet reconciliation failed {date}")
        return dict(rpo_k=rpo, cancel_k=cancel, backlog_k=total)
    row.update(amounts(0), within12=int(table[4]), within24=int(table[5]))
    if not 0 <= row["within12"] <= row["within24"] <= 100:
        raise ValueError(date)
    if date == "April 30, 2025":
        if "April 30, 2025 January 31, 2025" not in table[0]:
            raise ValueError("Check January 2025 revision")
        row["january_comparison"] = amounts(1)
    return row


def spacex_report(text, q, url):
    """Require labelled three-month, sequential and prior-year columns, even at year end."""
    year, quarter = int(q[:4]), int(q[-1])
    prior = f"{year}-Q{quarter-1}" if quarter > 1 else f"{year-1}-Q4"
    month, previous, comparable = quarter_date(q), quarter_date(prior), quarter_date(f"{year-1}-Q{quarter}")
    header = f"{month} {previous} {comparable}"
    if quarter > 1:
        header += f" {month} {comparable}"
    size = 3 if quarter == 1 else 5
    for label in ("Customer launches", "Starlink"):
        match(r"in millions \(except where noted\) Three Months Ended [^0-9]{0,45}" + header + " " + label, text)

    def read(label):
        return [number(x) for x in match(label + r"(?: \$?([\d,.]+))" * size, text).groups()]

    r = dict(q=q, url=url,
             customer=read(r"Customer launches \(#\)"), internal=read(r"Internal launches \(#\)"),
             launches=read(r"Total launches \(#\)"), mass=read(r"Mass to orbit \(in metric tons ?\)"),
             subscribers=read(r"Starlink (?:consumer )?Subscribers \(#,? in millions, as of period end\)"),
             arpu=read(r"Starlink (?:consumer )?ARPU \(\$ per month\)"),
             consumer=read("Consumer revenues"), enterprise=read("Enterprise & government revenues"),
             connectivity=read("Connectivity revenues"))
    for i in range(size):
        if r["launches"][i] != r["customer"][i]+r["internal"][i]:
            raise ValueError("SpaceX launch counts")
        if abs(r["consumer"][i]+r["enterprise"][i]-r["connectivity"][i]) > 1:
            raise ValueError("SpaceX revenue reconciliation")
    return r


def spacex(root):
    s = extract(root / "SPCX/S1_spaceexplorationtechnologi.htm")
    falcon = match(r"With respect to Falcon launches, .{0,100}2023, 2024, and 2025 totaled (\d+) , (\d+) , and (\d+) , "
                   r"respectively, of which customer launches totaled (\d+) , (\d+) , and (\d+) , respectively, "
                   r"and internal launches totaled (\d+) , (\d+) , and (\d+)", s)
    subscribers = match(r"2026 2025 2025 2024 2023 Starlink Subscribers \(in millions\) \(1\) \.+ "
                        r"([\d.]+) ([\d.]+) ([\d.]+) ([\d.]+) ([\d.]+)", s)
    annual = []
    for i in range(3):
        annual.append(dict(year=2023+i, falcon=int(falcon[i+1]), customer=int(falcon[i+4]),
                           internal=int(falcon[i+7]), subscribers_m=float(subscribers[5-i])))
    reports = []
    for q in ["2026-Q2", "2026-Q3"]:
        p, = (root/"SPCX"/q).glob("8-K_*.htm")
        text = extract(p)
        reports.append(spacex_report(text, q, source("SPCX", p)))
    second, third = reports
    for key in ("customer", "internal", "launches", "mass", "subscribers", "arpu", "consumer", "enterprise", "connectivity"):
        if second[key][0] != third[key][1]:
            raise ValueError(f"Check SpaceX Q2 revision: {key}")
    if any(r["customer"] + r["internal"] != r["falcon"] for r in annual):
        raise ValueError("Falcon counts")
    if second["subscribers"][1] != float(subscribers[1]):
        raise ValueError("Q1 2026 subscribers")
    starlink = [dict(q="2025-Q1", subscribers=float(subscribers[2]), url=S1),
                dict(q="2025-Q2", subscribers=second["subscribers"][2], url=second["url"]),
                dict(q="2025-Q3", subscribers=third["subscribers"][2], url=third["url"]),
                dict(q="2025-Q4", subscribers=annual[-1]["subscribers_m"], url=S1)]
    for q, report, i in [("2026-Q1", second, 1), ("2026-Q2", second, 0), ("2026-Q3", third, 0)]:
        starlink.append(dict(q=q, url=report["url"], **{k:report[k][i] for k in
                            ("subscribers", "arpu", "consumer", "enterprise", "connectivity")}))
    nine = [dict(year=y, **{k:third[k][i] for k in ("customer", "internal", "launches", "mass")})
            for y, i in [(2025, 4), (2026, 3)]]
    return dict(s1=S1, annual=annual, nine=nine, starlink=starlink)


def build(root):
    data = spacex(root)
    for ticker, parser, pattern in [("RKLB", rocket, "10-*.htm"), ("IRDM", iridium, "8-K_*.htm"), ("PL", planet, "8-K_*.htm")]:
        rows = []
        for p in sorted((root/ticker).glob("*/"+pattern)):
            q = p.parent.name
            if q < "2023-Q1" and ticker != "PL":
                continue
            text = extract(p)
            if ticker == "PL" and "recurring annual contract value" not in text.lower():
                continue
            row = planet(text) if ticker == "PL" else parser(text, q)
            rows.append(dict(**row, url=source(ticker, p)))
        dates = [r.get("end", r.get("q")) for r in rows]
        if not dates or dates != sorted(set(dates)):
            raise ValueError(f"Check {ticker} coverage")
        data[ticker] = rows
    jan = next(r for r in data["PL"] if r["end"] == "2025-01-31")
    apr = next(r for r in data["PL"] if r["end"] == "2025-04-30")
    jan["original"] = {k:jan[k] for k in apr["january_comparison"]}
    jan.update(apr.pop("january_comparison"), revised_source=apr["url"])
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    print(json.dumps(build(parser.parse_args().folder), indent=2))
