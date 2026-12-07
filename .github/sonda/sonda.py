import requests
R = "https://geo.agcom.it/arcgis/sharing/rest"
S = requests.Session(); S.headers["User-Agent"] = "Mozilla/5.0"
visti = {}
for q in ["mobile", "5G", "4G", "radiomobile", "copertura mobile", "Reportistica", "LTE", "FWA", "operatori mobili", "Mobile Comuni"]:
    start = 1
    while start > 0 and start < 400:
        r = S.get(f"{R}/search", params={"q": q, "f": "json", "num": 100, "start": start}, timeout=60).json()
        for it in r.get("results", []):
            visti[it["id"]] = (it.get("type"), it.get("title"), it.get("size"), it.get("modified"), it.get("url"))
        start = r.get("nextStart", -1)
    print(q, "->", len(visti), flush=True)
for i, (t, ti, sz, mo, u) in sorted(visti.items(), key=lambda kv: str(kv[1][1])):
    if "Reportistica" in str(ti) and "Comuni" in str(ti) and t == "CSV":
        continue
    print(f"{i} | {t} | {ti} | {sz} | {u}")
