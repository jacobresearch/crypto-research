"""Turns reviewed drafts from the company-drafts branch into website files (Claude runs this
after checking each draft against its sources).

    python3 scripts/publish_drafts.py analysis path/to/RIOT.json
    python3 scripts/publish_drafts.py sector path/to/robotics.json
    python3 scripts/publish_drafts.py charters path/to/2027-01-11.json

analysis -> website/lib/analysis/<ticker>.ts, registered in index.ts
sector   -> website/lib/sectorProfiles/<sector>.json, registered in index.ts
charters -> website/content/charters/charters.json (the whole tracker, from app.charter_check)
"""
import json
import re
import sys
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).parent / "sector_profiles"))
from common import finish, mk_env  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
ANALYSIS = ROOT / "website/lib/analysis"
PROFILES = ROOT / "website/lib/sectorProfiles"
SECTOR_NAMES = {"ai": "AI", "quantum-computing": "Quantum Computing", "space-economy": "Space Economy"}


def publish_analysis(path: Path) -> None:
    d = json.loads(path.read_text())
    d.pop("_draft", None)
    t = d["ticker"].upper()
    const = re.sub(r"[^A-Z0-9_]", "_", t)
    if const[0].isdigit():
        const = "T" + const
    name = t.lower().replace(".", "_")
    (ANALYSIS / f"{name}.ts").write_text(
        f'// {d["name"]} business analysis, as of {d["asOf"]}. No valuation or buy/sell view.\n'
        f'// Drafted by the company writer, checked by Claude against its sources.\n'
        f'import type {{ StockAnalysis }} from "./types";\n\nexport const {const}: StockAnalysis = '
        f'{json.dumps(d, indent=2, ensure_ascii=False)};\n')
    idx = ANALYSIS / "index.ts"
    s = idx.read_text()
    if f'from "./{name}"' not in s:
        last_import = [m.end() for m in re.finditer(r'^import \{ [A-Z0-9_]+ \} from "\./[a-z0-9_]+";$', s, re.M)][-1]
        s = s[:last_import] + f'\nimport {{ {const} }} from "./{name}";' + s[last_import:]
        s = re.sub(r"(ANALYSES[^=]*=\s*\{)([^}]*)\}", lambda m: m.group(1) + m.group(2).rstrip().rstrip(",") + f", {const} }}", s, count=1)
        idx.write_text(s)
    print(f"{t} -> {ANALYSIS / (name + '.ts')}")


def publish_sector(path: Path) -> None:
    d = json.loads(path.read_text())
    sector = d.get("sector") or path.stem
    S, src, site, C = mk_env()
    cs, slugs = [], set()
    for c in d["companies"]:
        slug = re.sub(r"[^a-z0-9]+", "-", (c.get("slug") or c["name"]).lower()).strip("-")
        if slug in slugs:
            continue
        slugs.add(slug)
        ids = []
        if str(c.get("url", "")).startswith("https://"):
            ids.append(site(slug, c["url"], re.sub(r"\s*\(.*\)", "", c["name"])))
        for n, u in enumerate(u for u in c.get("sources", []) if str(u).startswith("https://")):
            host = urlparse(u).netloc.replace("www.", "")
            ids.append(src(f"{slug}_{n}", u, host, "", f"{c['name']}: source {n + 1}"))
        swot = ([c.get("strength") or ""], [c.get("weakness") or ""], [c.get("opportunity") or ""], [c.get("threat") or ""])
        swot = tuple([x for x in part if x] for part in swot)
        item = C(slug, c["name"], c.get("group") or "", c.get("hq") or "Global", [c.get("group") or ""], c["summary"], c.get("aim") or "",
                 [(c.get("product") or c["name"], "Live", c.get("aim") or "")] , swot, ids, ticker=(c.get("ticker") or None), aliases=[c["name"]])
        cs.append(item)
    market = d["market"]
    market.setdefault("outlook", [])
    out = PROFILES / f"{sector}.json"
    finish(S, cs, market, str(out))
    data = json.loads(out.read_text())
    data["as_of"] = date.today().isoformat()
    out.write_text(json.dumps(data, indent=1, ensure_ascii=False))
    idx = PROFILES / "index.ts"
    s = idx.read_text()
    var = re.sub(r"[^a-zA-Z0-9]", "_", sector)
    if f'from "./{sector}.json"' not in s:
        last = [m.end() for m in re.finditer(r'^import [a-zA-Z0-9_]+ from "\./[a-z0-9-]+\.json";$', s, re.M)][-1]
        s = s[:last] + f'\nimport {var} from "./{sector}.json";' + s[last:]
        s = re.sub(r"(const FILES: Record<string, SectorFile> = \{[^}]*?)(\n\};)",
                   lambda m: m.group(1).rstrip().rstrip(",") + f',\n  "{sector}": {var} as SectorFile,' + m.group(2), s, count=1)
        idx.write_text(s)
    print(f"{sector}: {len(cs)} profiles -> {out}")


def publish_charters(path: Path) -> None:
    d = json.loads(path.read_text())
    d.pop("_draft", None)
    assert d.get("charters") and d.get("as_of"), "not a charter tracker"
    (ROOT / "website/content/charters/charters.json").write_text(json.dumps(d, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    kind, path = sys.argv[1], Path(sys.argv[2])
    {"analysis": publish_analysis, "sector": publish_sector, "charters": publish_charters}[kind](path)
