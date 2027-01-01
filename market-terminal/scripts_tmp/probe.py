import json, re, requests
H = {"User-Agent": "Mozilla/5.0 (research data import)", "accept": "*/*"}
def get(u, **kw):
    r = requests.get(u, headers=H, timeout=60, **kw); return r
def around(t, key, n=3, w=400):
    idx = [m.start() for m in re.finditer(re.escape(key), t)][:n]
    for i in idx: print("   ...", t[max(0,i-150):i+w].replace("\n"," "))
# Surplus history params
for q in ["?from=2026-10-01&to=2026-12-31", "?range=90d", "?days=120"]:
    j = get("https://api.surplusintelligence.ai/api/analytics/usage"+q).json()
    print("surplus", q, j["range"], len(j["daily"]))
# AntSeed history params
for q in ["?from=2026-10-01&to=2026-12-31", "?days=120"]:
    r = get("https://antseedstats.com/api/v1/network/daily"+q); j = r.json()
    print("antseed", q, r.status_code, j.get("data", {}).get("from"), len(j.get("data", {}).get("days", [])))
# NEAR
t = get("https://near.ai/stats").text
for k in ["2026-12-2", "tokens_served", "tokensServed", "teeTokens", "\\\"tokens"]:
    print("NEAR key", k, t.count(k)); around(t, k, 2)
# Engy
t = get("https://engy.ai/usage").text
around(t, '\\"date\\":\\"2026-12-28\\"', 1, 700)
# Orbio
t = get("https://www.orbio.so/analytics").text
around(t, '\\"day\\":\\"2026-12-28\\"', 1, 700)
# OpenRouter provider pages
for slug in ["venice", "pearl-research", "darkbloom", "akashml", "io-net", "ionet", "chutes", "phala", "near-ai"]:
    r = get(f"https://openrouter.ai/provider/{slug}"); t = r.text
    print("\nOR", slug, r.status_code, len(t))
    for k in ["2026-12-2", "total_tokens", "tokens\\\":", "Tokens processed"]:
        c = t.count(k); print("  key", k, c)
        if c and k != "Tokens processed": around(t, k, 1, 300)
