import re, requests
H = {"User-Agent": "Mozilla/5.0 (research data import)", "accept": "*/*"}
t = requests.get("https://near.ai/stats", headers=H, timeout=60).text
u = t.replace('\\"', '"')
print("NEAR urls", sorted(set(re.findall(r'(?:https://[a-z0-9.\-]*near[a-z0-9.\-]*)?/api/[A-Za-z0-9_/\-?=&.]+', u)))[:30])
for k in ['"days"', '"daily"', 'lastCompleteDay', '"day"', 'completeDay', '"tokens"']:
    for m in list(re.finditer(re.escape(k), u))[:3]:
        print("NEAR", k, "::", u[max(0, m.start()-120):m.start()+250].replace("\n", " "))
for cand in ["https://near.ai/api/stats", "https://near.ai/api/stats/daily", "https://near.ai/stats.json", "https://near.ai/models.md"]:
    r = requests.get(cand, headers=H, timeout=60); print("TRY", cand, r.status_code, r.headers.get("content-type"), r.text[:300].replace("\n", " "))
