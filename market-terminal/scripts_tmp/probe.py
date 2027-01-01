import json, re, requests
H = {"User-Agent": "Mozilla/5.0 (research data import)", "accept": "*/*"}
t = requests.get("https://near.ai/stats", headers=H, timeout=60).text
u = t.replace('\\"', '"')
for m in re.finditer(r'"(\w+)":\[("20\d\d-\d\d-\d\d"(?:,"20\d\d-\d\d-\d\d")*)\]', u):
    dates = json.loads("[" + m.group(2) + "]")
    print("NEAR date array key", m.group(1), len(dates), dates[0], dates[-1])
    print("   next:", u[m.end():m.end()+300])
for m in re.finditer(r'"(date|day)":"(20\d\d-\d\d-\d\d)"', u):
    pass
ds = re.findall(r'"(?:date|day)":"(20\d\d-\d\d-\d\d)"', u)
print("NEAR date/day objects", len(ds), ds[:2], ds[-2:])
i = u.find('"date":"2026-12-29"'); print("NEAR obj:", u[i-50:i+400])
for slug in ["venice", "pearl-research", "darkbloom", "akashml", "io-net"]:
    u = requests.get(f"https://openrouter.ai/provider/{slug}", headers=H, timeout=60).text.replace('\\"', '"')
    xs = re.findall(r'\{"x":"(20\d\d-\d\d-\d\d) 00:00:00","ys":\{', u)
    print("OR", slug, len(xs), xs[:1], xs[-1:], "distinct", len(set(xs)))
