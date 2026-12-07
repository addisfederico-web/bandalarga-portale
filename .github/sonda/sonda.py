import json, requests
S = requests.Session(); S.headers["User-Agent"] = "Mozilla/5.0"
R = "https://geo.agcom.it/arcgis/sharing/rest"
SRV = "https://geo.agcom.it/server/rest/services"
def j(u, **p):
    p.setdefault("f", "json")
    try:
        return S.get(u, params=p, timeout=60).json()
    except Exception as e:
        return {"errore": str(e)}
root = j(SRV)
print("cartelle:", root.get("folders"), "servizi radice:", [s["name"] for s in root.get("services", [])])
for cart in root.get("folders", []):
    d = j(f"{SRV}/{cart}")
    nomi = [f"{s['name']}({s['type']})" for s in d.get("services", [])]
    if cart == "Hosted":
        nomi = [n for n in nomi if any(k in n.lower() for k in ("mob", "5g", "4g", "lte", "comun", "copert", "desi", "app"))]
    print(f"[{cart}] {len(d.get('services', []))}:", nomi[:80])
for wm in ("aecba72e6ad34c9587c0837097657c9d",):
    d = j(f"{R}/content/items/{wm}/data")
    for l in d.get("operationalLayers", []):
        print("webmap layer:", l.get("title"), l.get("url"))
d = j(f"{SRV}/grid20/AppMobile2602/MapServer")
print("AppMobile2602 layers:", [(l["id"], l["name"]) for l in d.get("layers", [])])
print(json.dumps({k: d.get(k) for k in ("description", "copyrightText", "spatialReference")}, ensure_ascii=False)[:800])
for lid in [l["id"] for l in d.get("layers", [])][:6]:
    L = j(f"{SRV}/grid20/AppMobile2602/MapServer/{lid}")
    print(lid, L.get("name"), L.get("geometryType"), [f["name"] for f in L.get("fields") or []], L.get("maxRecordCount"))
    c = j(f"{SRV}/grid20/AppMobile2602/MapServer/{lid}/query", where="1=1", returnCountOnly="true")
    print("   count", c)
    q = j(f"{SRV}/grid20/AppMobile2602/MapServer/{lid}/query", where="1=1", outFields="*", resultRecordCount=2, returnGeometry="false")
    print("   esempio", json.dumps(q.get("features", q), ensure_ascii=False)[:600])
