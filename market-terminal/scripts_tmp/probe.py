import json, re, requests
H = {"User-Agent": "Mozilla/5.0 (research data import)", "accept": "*/*"}
URLS = [
    "https://api.surplusintelligence.ai/api/analytics/usage",
    "https://antseedstats.com/api/v1/network/daily",
    "https://api.chutes.ai/invocations/stats/llm",
    "https://near.ai/stats",
    "https://engy.ai/usage",
    "https://www.orbio.so/analytics",
    "https://openrouter.ai/provider/venice",
    "https://openrouter.ai/provider/pearl-research",
    "https://openrouter.ai/api/frontend/v1/public/stats/rankings/models?view=day",
]
for u in URLS:
    print("\n=====", u)
    try:
        r = requests.get(u, headers=H, timeout=60)
        ct = r.headers.get("content-type", "")
        print("status", r.status_code, ct, "bytes", len(r.content))
        t = r.text
        if "json" in ct:
            j = r.json()
            if isinstance(j, dict):
                print("keys", list(j)[:20])
                for k, v in list(j.items())[:6]:
                    s = json.dumps(v)[:500]; print(" ", k, "=>", s)
            elif isinstance(j, list):
                print("list len", len(j)); print(json.dumps(j[:2])[:900]); print(json.dumps(j[-2:])[:900])
        else:
            for pat in [r"[Tt]okens?[^<]{0,80}", r'"(?:date|day)"\s*:\s*"[^"]+"[^{}]{0,200}', r'\\"(?:date|day)\\":\\"[^\\]+\\"[^{}]{0,250}']:
                hits = re.findall(pat, t)
                print("pattern", pat[:25], "hits", len(hits))
                for h in hits[:4]: print("   ", h[:300])
    except Exception as e:
        print("ERR", repr(e)[:300])
