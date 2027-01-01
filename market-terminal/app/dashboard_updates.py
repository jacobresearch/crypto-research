"""Prepares quarterly Energy and Space Economy figures for review. Never publishes.

    python -m app.dashboard_updates             # look for new results and write a review
    python -m app.dashboard_updates --offline   # the same, from files already on this Mac
    python -m app.dashboard_updates --apply     # copy the reviewed figures into website/lib

Runs each night with the filings job. A quarter is offered only when its figures pass
the issuer's checks and agree with what was published before; anything else is listed
for a person. The review is in data/review/quarterly/ and on the terminal's Data page.

--apply changes files in this checkout and nothing else: no commit, no push. It then
lists the chart captions written for the old quarter, which need rewriting by hand.
"""
import argparse
import copy
from contextlib import closing
import hashlib
import json
import re
from datetime import date
from pathlib import Path

from app import deck_collector as dc, decks, energy_decks, energy_supply, space_decks
from app.dashboard_sources import Archive, close, shift, quarter_for_end, GEV_NAME

LIB = dc.ROOT.parent / "website" / "lib"
FILES = {"power": "energy/history.json", "nuclear": "energy/supply.json", "space": "space/history.json"}
GROUPS = {"power": ("GEV", "TSLA"), "nuclear": ("CEG", "CCJ"),
          "space": ("RKLB", "IRDM", "PL", "SPCX")}
REVIEW = dc.ROOT / "data" / "review" / "quarterly"
# Issuers also file trading updates and other news as 8-Ks (Tesla's delivery counts, for
# one). The quarterly results are the release holding this table or paragraph.
RESULTS = {"TSLA": r"Storage deployed \([GM]Wh\)", "CEG": r"Nuclear Operations:",
           "IRDM": r"% Change Billable Subscribers", "PL": r"Percent of recurring annual contract value",
           "SPCX": r"Customer launches \(#\)"}
SECTORS = LIB.parent / "app" / "dashboards" / "_sectors"
PAGES = {"GEV": ["energy/page.tsx"], "TSLA": ["energy/page.tsx"], "CEG": ["energy/Nuclear.tsx"], "CCJ": ["energy/Nuclear.tsx"],
         "RKLB": ["space/Launch.tsx"], "IRDM": ["space/Connectivity.tsx"], "PL": ["space/Earth.tsx"],
         "SPCX": ["space/Connectivity.tsx", "space/Launch.tsx"]}
STAR = ("subscribers", "arpu", "consumer", "enterprise", "connectivity")


def load(folder=LIB):
    return {key: json.loads((folder / filename).read_text()) for key, filename in FILES.items()}


def fingerprint(snapshot):
    return hashlib.sha256(json.dumps(snapshot, sort_keys=True).encode()).hexdigest()


def results_only(ticker, docs):
    """The documents that hold the quarterly results, without the issuer's other news."""
    if ticker not in RESULTS or not docs:
        return docs
    found = [d for d in docs if re.search(RESULTS[ticker], space_decks.extract(d[0]), re.I)]
    if not found:
        raise ValueError(f"No results table in {len(docs)} filing(s): not out yet, or the layout changed")
    return found


def previous(snapshot, ticker):
    if "quarters" in snapshot:
        return snapshot["quarters"][-1]["q"]
    if ticker == "PL":
        return quarter_for_end(snapshot["PL"][-1]["end"])
    return snapshot["starlink" if ticker == "SPCX" else ticker][-1]["q"]


def matching_page(pages, label):
    matches = [(i, text) for i, text in enumerate(pages, 1) if label in text]
    if len(matches) != 1:
        raise ValueError(f"Expected one page containing {label}")
    return matches[0]


def gev(path, url, q, rows):
    pages = decks.page_texts(path)
    u, units = matching_page(pages, "Unit metrics: orders and sales")
    g, grid = matching_page(pages, "Electrification: key performance metrics")
    (old_q, prior), (new_q, values) = energy_decks.gev_rows(units, grid)
    if old_q != shift(q, -4) or new_q != q or min(values.values()) < 0:
        raise ValueError("Check GE Vernova quarter and units")
    if any(rows[old_q].get(k) != v for k, v in prior.items()):
        raise ValueError(f"GE Vernova revised {old_q}")
    key = re.search(GEV_NAME, path.name, re.I)[1]
    return dict(**values, deck=key, wind_deck=key), dict(url=url, turbines=u, grid=g)


def cameco(path, url, q, rows):
    import pypdfium2 as pdfium
    year, quarter = int(q[:4]), int(q[-1])
    found = []
    with pdfium.PdfDocument(path) as doc:
        for i in range(len(doc)):
            with closing(doc[i]) as page:
                text = " ".join(page.get_textpage().get_text_bounded().split())
            if "Uranium THREE MONTHS" in text:
                try:
                    found.append((i+1, energy_supply.uranium(text, year, quarter)))
                except ValueError:
                    continue
    if len(found) != 1:
        raise ValueError("Check three-month uranium highlights")
    page, ((production, old_p), (sales, old_s)) = found[0]
    baseline = rows[shift(q, -4)]
    if (old_p, old_s) != (baseline["production"], baseline["sales"]):
        raise ValueError(f"Cameco revised {baseline['q']}")
    return dict(production=production, sales=sales, cameco=f"{url}#page={page}")


def tesla(text, url, q, rows):
    for period, value, unit in energy_decks.storage_rows(text, q):
        if value < 0:
            raise ValueError("Negative storage volume")
        if period != q:
            old = rows[period]["storage"]
            tolerance = 0 if unit == old["unit"] else 0.05
            if abs(value-old["gwh"]) > tolerance + 1e-9:
                raise ValueError(f"Tesla revised {period}")
    return dict(storage=dict(gwh=value, unit=unit, url=url)), energy_decks.capacity_sites(text)


def parse(ticker, q, path, url, snapshot):
    rows = {row["q"]: row for row in snapshot.get("quarters", [])}
    if ticker == "GEV":
        return gev(path, url, q, rows)
    if ticker == "CCJ":
        return cameco(path, url, q, rows)
    text = space_decks.extract(path)
    if ticker == "TSLA":
        return tesla(text, url, q, rows)
    if ticker == "CEG":
        return dict(**energy_supply.nuclear(text, int(q[:4]), int(q[-1])), constellation=url)
    if ticker == "RKLB":
        row = space_decks.rocket(text, q)
        if min(row["systems"], row["launch"]) < 0 or not row["total"]:
            raise ValueError("Check Rocket Lab amounts")
        return dict(**row, url=url)
    if ticker == "IRDM":
        return dict(**space_decks.iridium(text, q), url=url)
    if ticker == "PL":
        row = space_decks.planet(text)
        if (row["end"] != close(q, ticker).isoformat() or not 0 <= row["acv_pct"] <= 100
                or row["backlog_k"] <= 0):
            raise ValueError("Check Planet fiscal close, units or backlog")
        return dict(**row, url=url)
    if ticker == "SPCX":
        report = space_decks.spacex_report(text, q, url)
        history = {r["q"]: r for r in snapshot["starlink"]}
        for i, period in [(1, shift(q, -1)), (2, shift(q, -4))]:
            for key in STAR:
                if key in history[period] and history[period][key] != report[key][i]:
                    raise ValueError(f"SpaceX revised {period} {key}")
        if report["connectivity"][0] <= 0:
            raise ValueError("Check SpaceX connectivity units")
        return report
    raise ValueError(ticker)


def append(snapshot, q, batch):
    if "GEV" in batch:
        (units, source), (storage, sites) = batch["GEV"], batch["TSLA"]
        if units["deck"] in snapshot["sources"]:
            raise ValueError("Repeated GE Vernova presentation")
        snapshot["sources"][units["deck"]] = source
        snapshot["megapack"] = dict(period=q, annual_gwh=sites)
        snapshot["quarters"].append(dict(q=q, **units, **storage))
    elif "CEG" in batch:
        snapshot["quarters"].append(dict(q=q, **batch["CEG"], **batch["CCJ"]))
    elif "SPCX" in batch:
        report = batch["SPCX"]
        snapshot["starlink"].append(dict(q=q, url=report["url"], **{k:report[k][0] for k in STAR}))
        # The published comparison covers January–September only. Never mix in Q4 or annual totals.
        if q.endswith("Q3"):
            snapshot["nine"] = [dict(year=int(q[:4])-i, **{k:report[k][3+i] for k in
                                ("customer", "internal", "launches", "mass")}) for i in range(2)][::-1]
    else:
        for ticker, row in batch.items():
            snapshot[ticker].append(row)


def check(archive, baseline, today):
    candidates = copy.deepcopy(baseline)
    details = []
    for group, tickers in GROUPS.items():
        snapshot = candidates[group]
        # Energy charts store two issuers in one row. Space series close independently.
        batches = [(t,) for t in tickers] if group == "space" else [tickers]
        for batch in batches:
            q = shift(previous(snapshot, batch[0]))
            while True:
                parsed, statuses = {}, []
                for ticker in batch:
                    end = close(q, ticker)
                    entry = dict(ticker=ticker, end=end.isoformat(), status="period open")
                    details.append(entry)
                    statuses.append(entry)
                    if today <= end:
                        continue
                    try:
                        docs = archive.documents(ticker, q)
                        if not docs:
                            entry["status"] = "overdue" if (today-end).days > 90 else "awaiting release"
                            continue
                        docs = results_only(ticker, docs)
                        if len(docs) != 1:
                            raise ValueError("Multiple disclosures for the same period")
                        path, url = docs[0]
                        entry.update(url=url, sha256=dc.sha256(path.read_bytes()))
                        parsed[ticker] = parse(ticker, q, path, url, snapshot)
                        entry.update(status="waiting for paired issuer", values=parsed[ticker])
                    except Exception as exc:  # One issuer must not block other sectors.
                        entry.update(status="review required", reason=f"{type(exc).__name__}: {exc}"[:250])
                if len(parsed) != len(batch):
                    break
                try:
                    append(snapshot, q, parsed)
                except ValueError as exc:
                    for entry in statuses:
                        entry.update(status="review required", reason=str(exc))
                    break
                for entry in statuses:
                    entry["status"] = "ready for review"
                q = shift(q)
    changed = {FILES[k]: v for k, v in candidates.items() if v != baseline[k]}
    return dict(checked=today.isoformat(), sources=details, candidates=changed,
                baseline={FILES[k]: fingerprint(v) for k, v in baseline.items()})


def write_review(result, directory):
    directory.mkdir(parents=True, exist_ok=True)
    lines = ["# Quarterly dashboard review", "", "Checked " + result["checked"] + ". No website changes published.", ""]
    for item in result["sources"]:
        label = item["ticker"]
        if item.get("url"):
            label = f"[{label}]({item['url']})"
        lines.append(f"- {label} · {item['end']} · {item['status']} {item.get('reason','')}".rstrip())
    if result["candidates"]:
        lines += ["", "## Candidate snapshots", "", *["- " + f for f in result["candidates"]],
                  "", "Check the values against the linked documents, then run `python -m app.dashboard_updates --apply`."]
    for name, text in [("review.json", json.dumps(result, indent=2)), ("review.md", "\n".join(lines))]:
        path = directory / name
        data = (text+"\n").encode()
        if not path.exists() or path.read_bytes() != data:
            dc.save(data, path)
    print("\n".join(lines))


def latest_review(directory=REVIEW):
    """The last review written, or None."""
    try:
        return json.loads((directory / "review.json").read_text())
    except (OSError, ValueError):
        return None


def captions(tickers):
    """Page text that describes one particular quarter, as (file:line, text)."""
    found = []
    for page in sorted({p for t in tickers for p in PAGES[t]}):
        for n, line in enumerate((SECTORS / page).read_text().splitlines(), 1):
            if re.search(r"\bwhat=|\bQ[1-4]\b|\bslide \d|title=\"[^\"]+\?\"", line):
                found.append((f"{page}:{n}", line.strip()[:200]))
    return found


def apply(directory=REVIEW, folder=LIB):
    """Writes the reviewed candidates into the website's data files. Returns the issuers updated."""
    review = latest_review(directory)
    if not review or not review["candidates"]:
        raise SystemExit("Nothing to apply: the last review has no new figures.")
    current = load(folder)
    for key, filename in FILES.items():
        if filename in review["candidates"] and review.get("baseline", {}).get(filename) != fingerprint(current[key]):
            raise SystemExit(f"{filename} has changed since the review. Run the check again first.")
    for filename, snapshot in review["candidates"].items():
        dc.save((json.dumps(snapshot, indent=2, ensure_ascii=False) + "\n").encode(), folder / filename)
    return sorted({r["ticker"] for r in review["sources"] if r["status"] == "ready for review"})


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--offline", action="store_true", help="Use local archives only")
    parser.add_argument("--apply", action="store_true", help="Copy the reviewed figures into website/lib")
    args = parser.parse_args()
    directory = REVIEW / "offline" if args.offline else REVIEW
    if args.apply:
        tickers = apply(directory)
        print(f"Updated website/lib for {', '.join(tickers)}. Nothing is committed or published.")
        print("\nRewrite these for the new quarter, then build the site:")
        for place, text in captions(tickers):
            print(f"- {place}  {text}")
        return
    result = check(Archive(dc.ROOT / "data", not args.offline), load(), date.today())
    write_review(result, directory)
    stuck = [f"{r['ticker']} ({r.get('reason', r['status'])})" for r in result["sources"]
             if r["status"] in ("overdue", "review required")]
    if stuck:  # the last line of the traceback is what the terminal's Health page shows
        raise RuntimeError("Quarterly figures need a person: " + "; ".join(stuck))


if __name__ == "__main__":
    main()
