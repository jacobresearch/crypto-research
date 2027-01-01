"""Resolve Substack profile and publication links to RSS feeds, and describe each feed.

    python resolve.py handles.txt out.json
"""
import json
import re
import sys
import time
from email.utils import parsedate_to_datetime

import requests

UA = {"User-Agent": "Mozilla/5.0 (compatible; research-briefing/0.1)"}


def get(url, **kw):
    for attempt in range(3):
        try:
            r = requests.get(url, headers=UA, timeout=30, **kw)
            if r.status_code == 429:
                time.sleep(10 * (attempt + 1))
                continue
            return r
        except requests.RequestException:
            time.sleep(3)
    return None


def host_of(pub):
    if pub.get("custom_domain") and not pub.get("custom_domain_optional"):
        return pub["custom_domain"]
    return f"{pub['subdomain']}.substack.com"


def profile(handle):
    r = get(f"https://substack.com/api/v1/user/{handle}/public_profile")
    if r is None or r.status_code != 200:
        return None, f"profile {getattr(r, 'status_code', 'error')}"
    data = r.json()
    pubs = []
    primary = data.get("primaryPublication")
    if primary:
        pubs.append(primary)
    for pu in data.get("publicationUsers") or []:
        p = pu.get("publication") or {}
        if p and pu.get("role") in ("admin", "contributor") and p.get("subdomain"):
            pubs.append(p)
    seen, out = set(), []
    for p in pubs:
        if p.get("subdomain") and p["subdomain"] not in seen:
            seen.add(p["subdomain"])
            out.append({"name": p.get("name"), "host": host_of(p), "subdomain": p["subdomain"]})
    return {"user": data.get("name"), "bio": (data.get("bio") or "")[:200], "publications": out}, None


def describe_feed(host):
    r = get(f"https://{host}/feed")
    if r is None or r.status_code != 200:
        return {"feed_ok": False, "status": getattr(r, "status_code", None)}
    import feedparser
    f = feedparser.parse(r.content)
    items = f.entries[:20]
    words = []
    for e in items:
        content = (e.get("content") or [{}])[0].get("value") or e.get("summary", "")
        words.append(len(re.sub(r"<[^>]+>", " ", content).split()))
    dates = []
    for e in items:
        try:
            dates.append(parsedate_to_datetime(e.get("published")).date().isoformat())
        except Exception:
            pass
    return {"feed_ok": True, "title": f.feed.get("title"), "description": (f.feed.get("subtitle") or "")[:240],
            "items": len(items), "full_posts": sum(1 for w in words if w >= 300), "latest": max(dates) if dates else None,
            "posts_last_90d": sum(1 for d in dates if d >= time.strftime("%Y-%m-%d", time.gmtime(time.time() - 90 * 86400)))}


def main(src, dst):
    out = []
    for line in open(src):
        url = line.strip()
        if not url:
            continue
        row = {"input": url}
        m = re.search(r"substack\.com/@([\w.-]+)", url)
        p = re.search(r"open\.substack\.com/pub/([\w-]+)", url)
        if m:
            info, err = profile(m.group(1))
            row.update(info or {"error": err})
            pubs = (info or {}).get("publications") or []
            row["feeds"] = [{**pub, **describe_feed(pub["host"])} for pub in pubs[:3]]
        elif p:
            host = f"{p.group(1)}.substack.com"
            row["feeds"] = [{"subdomain": p.group(1), "host": host, **describe_feed(host)}]
        out.append(row)
        print("ROW " + json.dumps(row), flush=True)
        time.sleep(1)
    json.dump(out, open(dst, "w"), indent=1)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
