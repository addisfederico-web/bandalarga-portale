"""Copertura della rete mobile (4G, 5G DSS, 5G 3,4-3,8 GHz) per comune, dalla Broadband Map di AGCOM.

AGCOM pubblica la copertura mobile come servizio ArcGIS "AppMobileAAMM" (cartella grid20): per ogni
tecnologia, aree del comune con il numero di operatori di rete che le coprono. Lo script trova i rilasci
pubblicati, scarica quelli nuovi e calcola per ogni comune la percentuale di superficie coperta da almeno
1, 2, 3 e 4 operatori.

Uscite:
  dati/mobile/copertura_mobile_AAAA-MM-GG.csv   un file per rilascio (data dei dati AGCOM)
  dati/mobile/aree/<tecnologia>/<provincia>.geojson.gz   aree di copertura dell'ultimo rilascio (semplificate)
  dati/mobile/stato.json                        rilasci elaborati
"""
from __future__ import annotations

import csv
import gzip
import io
import json
import re
import sys
import tempfile
import zipfile
from collections import defaultdict
from datetime import date, datetime
from pathlib import Path

import requests
import shapefile
from pyproj import Transformer
import numpy as np
import shapely
from shapely.geometry import Polygon, mapping, shape
from shapely.ops import unary_union

SERVIZI = "https://geo.agcom.it/server/rest/services/grid20"
CONFINI = "https://www.istat.it/storage/cartografia/confini_amministrativi/generalizzati/{anno}/Limiti0101{anno}_g.zip"
DATI = Path("dati/mobile")
STATO = DATI / "stato.json"
TECNOLOGIE = {"4G": "4g", "5G DSS": "5g_dss", "5G Banda 3.4 - 3.8 GHz": "5g_3_5ghz"}
SEMPLIFICAZIONE_GRADI = 0.0002  # circa 20 m: solo per i file delle aree, le superfici usano la geometria intera
S = requests.Session()
S.headers["User-Agent"] = "Mozilla/5.0 (X11; Linux x86_64) dati-bandalarga/1.0"
_LAEA = Transformer.from_crs(4326, 3035, always_xy=True)  # proiezione equivalente europea


def km2(g) -> float:
    return shapely.transform(g, lambda c: np.column_stack(_LAEA.transform(c[:, 0], c[:, 1]))).area / 1e6


def j(url: str, **params) -> dict:
    params.setdefault("f", "json")
    for tentativo in range(4):
        try:
            r = S.get(url, params=params, timeout=180)
            r.raise_for_status()
            d = r.json()
            if "error" not in d:
                return d
            print(f"  errore ArcGIS: {d['error']}", flush=True)
        except (requests.RequestException, ValueError) as e:
            print(f"  tentativo {tentativo + 1}: {e}", flush=True)
    raise RuntimeError(f"servizio non raggiungibile: {url}")


def rilasci() -> list[str]:
    return sorted(s["name"].split("/")[-1] for s in j(SERVIZI).get("services", [])
                  if re.fullmatch(r"grid20/AppMobile\d{4}", s["name"]) and s["type"] == "MapServer")


def anelli_in_poligono(rings: list) -> Polygon | None:
    """Anelli ArcGIS (esterni in senso orario, buchi antiorario) -> geometria shapely."""
    esterni, buchi = [], []
    for r in rings:
        if len(r) < 4:
            continue
        (esterni if Polygon(r).exterior.is_ccw is False else buchi).append(r)
    poligoni = [Polygon(e) for e in esterni]
    for b in buchi:
        pb = Polygon(b)
        for i, p in enumerate(poligoni):
            if p.contains(pb.representative_point()):
                poligoni[i] = Polygon(p.exterior.coords, list(p.interiors) + [pb.exterior.coords])
                break
    geom = unary_union([p.buffer(0) for p in poligoni])
    return None if geom.is_empty else geom


def scarica_layer(servizio: str, layer: int) -> list[tuple[str, int, object]]:
    base = f"{SERVIZI}/{servizio}/MapServer/{layer}"
    ids = sorted(j(f"{base}/query", where="1=1", returnIdsOnly="true").get("objectIds") or [])
    out = []
    for i in range(0, len(ids), 200):
        blocco = ids[i:i + 200]
        d = j(f"{base}/query", objectIds=",".join(map(str, blocco)), outFields="pro_com_t,n_infrastrutture_totali",
              returnGeometry="true", outSR=4326, geometryPrecision=6)
        for f in d.get("features", []):
            a = f["attributes"]
            g = anelli_in_poligono((f.get("geometry") or {}).get("rings") or [])
            if g is not None and a.get("pro_com_t"):
                out.append((str(a["pro_com_t"]).zfill(6), int(a.get("n_infrastrutture_totali") or 0), g))
        if i % 4000 == 0:
            print(f"    {len(out)}/{len(ids)} aree", flush=True)
    return out


_SUPERFICI: dict[int, dict[str, float]] = {}


def superfici_anno(anno: int) -> dict[str, float]:
    """Superficie (km²) di ogni comune dai confini generalizzati Istat al 1° gennaio dell'anno ({} se mancano)."""
    if anno not in _SUPERFICI:
        aree: dict[str, float] = {}
        r = S.get(CONFINI.format(anno=anno), timeout=300)
        if r.status_code == 200 and r.content.startswith(b"PK"):
            cartella = Path(tempfile.mkdtemp())
            zipfile.ZipFile(io.BytesIO(r.content)).extractall(cartella)
            shp = next(p for p in cartella.rglob("*.shp") if re.match(r"Com\d", p.name))
            sf = shapefile.Reader(str(shp))
            i_cod = [f[0] for f in sf.fields[1:]].index("PRO_COM_T")
            for rec, geo in zip(sf.iterRecords(), sf.iterShapes()):
                aree[str(rec[i_cod]).zfill(6)] = shape(geo.__geo_interface__).area / 1e6  # confini Istat in metri
        _SUPERFICI[anno] = aree
    return _SUPERFICI[anno]


def superfici_per(codici: set[str]) -> dict[str, float]:
    """Confini Istat con i codici dei comuni usati da AGCOM nel rilascio (AGCOM può usare codici di anni
    precedenti, es. le vecchie province sarde): si sceglie l'anno che ne trova di più."""
    migliore, trovati, scelto = {}, -1, None
    for anno in range(date.today().year, date.today().year - 6, -1):
        aree = superfici_anno(anno)
        n = len(codici & set(aree))
        if n > trovati:
            migliore, trovati, scelto = aree, n, anno
    print(f"  confini Istat {scelto}: {trovati}/{len(codici)} comuni del rilascio", flush=True)
    return migliore


def _arrotonda(c):
    return [_arrotonda(x) for x in c] if isinstance(c[0], (list, tuple)) else [round(c[0], 4), round(c[1], 4)]


def scrivi_aree(cartella: Path, aree: list[tuple[str, int, object]]) -> None:
    """Un file per provincia (prime tre cifre del codice Istat): i file nazionali superano i 100 MB di GitHub."""
    per_prov: dict[str, list] = defaultdict(list)
    for cod, n, g in aree:
        gs = g.simplify(SEMPLIFICAZIONE_GRADI, preserve_topology=True)
        if gs.is_empty:
            continue
        m = mapping(gs)
        per_prov[cod[:3]].append({"type": "Feature", "properties": {"codice_istat": cod, "operatori": n},
                                  "geometry": {"type": m["type"], "coordinates": _arrotonda(m["coordinates"])}})
    if cartella.exists():
        for vecchio in cartella.glob("*.geojson.gz"):
            vecchio.unlink()
    cartella.mkdir(parents=True, exist_ok=True)
    totale = 0
    for prov, feat in per_prov.items():
        feat.sort(key=lambda f: (f["properties"]["codice_istat"], f["properties"]["operatori"]))
        dati = gzip.compress(json.dumps({"type": "FeatureCollection", "features": feat}, separators=(",", ":")).encode(), mtime=0)
        (cartella / f"{prov}.geojson.gz").write_bytes(dati)
        totale += len(dati)
    print(f"  {cartella}: {len(per_prov)} province, {totale // 2**20} MB", flush=True)


def main() -> int:
    DATI.mkdir(parents=True, exist_ok=True)
    stato = json.loads(STATO.read_text(encoding="utf-8")) if STATO.exists() else {}
    elenco = rilasci()
    print(f"Rilasci copertura mobile: {elenco}", flush=True)
    nuovi = [s for s in elenco if s not in stato]
    if not nuovi:
        print("Nessun rilascio nuovo")
        return 0
    for servizio in nuovi:
        info = j(f"{SERVIZI}/{servizio}/MapServer")
        layer = {l["name"]: l["id"] for l in info.get("layers", [])}
        nota = j(f"{SERVIZI}/{servizio}/MapServer/{layer['note']}/query", where="1=1", outFields="*",
                 returnGeometry="false")["features"][0]["attributes"]
        data = datetime.strptime(nota["dati"], "%d/%m/%Y").strftime("%Y-%m-%d")
        print(f"{servizio}: dati del {data} ({nota.get('commento')})", flush=True)
        per_comune: dict[str, dict[str, dict[int, float]]] = defaultdict(lambda: defaultdict(lambda: defaultdict(float)))
        ultimo = servizio == elenco[-1]
        for nome, sigla in TECNOLOGIE.items():
            print(f"  {nome}", flush=True)
            aree = scarica_layer(servizio, layer[nome])
            for cod, n, g in aree:
                per_comune[cod][sigla][n] += km2(g)
            if ultimo:
                scrivi_aree(DATI / "aree" / sigla, aree)
            del aree
        superfici = superfici_per(set(per_comune))
        colonne = ["codice_istat", "superficie_km2"]
        for sigla in TECNOLOGIE.values():
            colonne += [f"{sigla}_perc_almeno_{k}_operatori" for k in range(1, 5)] + [f"{sigla}_max_operatori"]
        with (DATI / f"copertura_mobile_{data}.csv").open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(colonne)
            for cod in sorted(set(superfici) | set(per_comune)):
                sup = superfici.get(cod)
                riga = [cod, round(sup, 3) if sup else ""]
                for sigla in TECNOLOGIE.values():
                    per_n = per_comune.get(cod, {}).get(sigla, {})
                    for k in range(1, 5):
                        coperta = sum(a for n, a in per_n.items() if n >= k)
                        riga.append(round(min(100.0, 100 * coperta / sup), 1) if sup else "")
                    riga.append(max((n for n, a in per_n.items() if a > 0), default=0))
                w.writerow(riga)
        stato[servizio] = {"dati": data, "pubblicazione": nota.get("pubblicazione", "")}
        STATO.write_text(json.dumps(stato, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"  {len(per_comune)} comuni con copertura", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
