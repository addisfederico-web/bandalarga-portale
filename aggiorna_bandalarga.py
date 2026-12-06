"""Copertura della banda ultralarga per comune (AGCOM - Broadband Map, reportistica trimestrale).

AGCOM pubblica ogni trimestre un CSV nazionale a livello comunale ("Reportistica AAMMGG Comuni")
come elemento del suo portale ArcGIS. Lo script cerca tutti i rilasci, scarica quelli che mancano
e li salva in formato uniforme (UTF-8, separatore virgola, nomi delle colonne in minuscolo).

Uscita:
  dati/bandalarga_AAAA-MM-GG.csv   un file per trimestre di riferimento (data del dato)
  dati/stato.json                  elementi ArcGIS elaborati
"""
from __future__ import annotations

import csv
import io
import json
import re
import sys
import time
from datetime import datetime
from pathlib import Path

import requests

REST = "https://geo.agcom.it/arcgis/sharing/rest"
DATI = Path("dati")
STATO = DATI / "stato.json"
S = requests.Session()
S.headers["User-Agent"] = "Mozilla/5.0 (X11; Linux x86_64) dati-bandalarga/1.0"


def rilasci() -> list[dict]:
    out, start = [], 1
    while start > 0:
        r = S.get(f"{REST}/search", params={"q": 'title:"Reportistica" AND title:"Comuni" AND type:"CSV"', "f": "json",
                                            "num": 100, "start": start, "sortField": "modified", "sortOrder": "desc"},
                  timeout=60).json()
        for it in r.get("results", []):
            m = re.search(r"Reportistica (\d{6}) Comuni", it.get("title", ""))
            if m and it.get("type") == "CSV":
                out.append({"id": it["id"], "data": datetime.strptime(m.group(1), "%y%m%d").strftime("%Y-%m-%d")})
        start = r.get("nextStart", -1)
    uniche = {}
    for x in out:
        uniche.setdefault(x["data"], x)
    return sorted(uniche.values(), key=lambda x: x["data"])


def decodifica(b: bytes) -> str:
    if b.startswith(b"\xef\xbb\xbf"):
        return b.decode("utf-8-sig")
    try:
        return b.decode("utf-8")
    except UnicodeDecodeError:
        return b.decode("cp1252")


def main() -> int:
    DATI.mkdir(exist_ok=True)
    stato = json.loads(STATO.read_text(encoding="utf-8")) if STATO.exists() else {}
    elenco = rilasci()
    print(f"rilasci trovati: {len(elenco)} ({elenco[0]['data']} .. {elenco[-1]['data']})" if elenco else "nessun rilascio")
    for x in elenco:
        out = DATI / f"bandalarga_{x['data']}.csv"
        if out.exists() and stato.get(x["data"]) == x["id"]:
            continue
        r = S.get(f"{REST}/content/items/{x['id']}/data", timeout=300)
        r.raise_for_status()
        testo = decodifica(r.content)
        sep = ";" if testo.count(";") > testo.count(",") else ","
        righe = list(csv.reader(io.StringIO(testo), delimiter=sep))
        head = [re.sub(r"[^a-z0-9]+", "_", h.strip().lower()).strip("_") for h in righe[0]]
        i_com = next((i for i, h in enumerate(head) if h in ("pro_com", "pro_com_t", "codice_istat", "istat")), None)
        corpo = []
        for rr in righe[1:]:
            if not any(c.strip() for c in rr):
                continue
            rr = [c.strip() for c in rr]
            if i_com is not None and rr[i_com].isdigit():
                rr[i_com] = rr[i_com].zfill(6)
            corpo.append(rr)
        with out.open("w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow(["codice_istat" if i == i_com else h for i, h in enumerate(head)])
            w.writerows(corpo)
        stato[x["data"]] = x["id"]
        print(f"  {x['data']}: {len(corpo)} comuni, {len(head)} colonne")
        time.sleep(2)
    STATO.write_text(json.dumps(stato, indent=1, ensure_ascii=False), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
