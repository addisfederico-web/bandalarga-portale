# bandalarga-portale

Copertura delle reti a banda ultralarga (rete fissa) e della rete mobile 4G e 5G per comune, dalla Broadband Map di AGCOM, con lo storico dei rilasci.

## File

| File | Contenuto |
|---|---|
| `dati/bandalarga_AAAA-MM-GG.csv` | Un file per trimestre di riferimento: per ogni comune (`codice_istat`) famiglie e unità immobiliari raggiunte da FTTH, FTTC e altre tecnologie, percentuali di copertura e indicatori di velocità, come pubblicati da AGCOM |
| `dati/stato.json` | Rilasci elaborati (rete fissa) |
| `dati/mobile/copertura_mobile_AAAA-MM-GG.csv` | Un file per rilascio della copertura mobile (data dei dati AGCOM): per ogni comune la superficie e, per 4G, 5G DSS e 5G nella banda 3,4-3,8 GHz, la percentuale di superficie coperta da almeno 1, 2, 3 e 4 operatori di rete e il numero massimo di operatori presenti |
| `dati/mobile/aree/<tecnologia>/<provincia>.geojson.gz` | Aree di copertura dell'ultimo rilascio (`4g`, `5g_dss`, `5g_3_5ghz`), un file per provincia (prime tre cifre del codice Istat), con il numero di operatori; semplificate a circa 20 m, coordinate WGS84 |
| `dati/mobile/stato.json` | Rilasci della copertura mobile elaborati |

Rete fissa: le colonne sono quelle del file AGCOM, con i nomi in minuscolo. Copertura mobile: le superfici sono calcolate sulla proiezione equivalente europea (EPSG:3035); la superficie dei comuni viene dai confini generalizzati Istat dell'anno i cui codici corrispondono a quelli usati da AGCOM nel rilascio (AGCOM può usare codici di anni precedenti, come le vecchie province sarde). Dal 2026 AGCOM usa i nuovi codici Istat delle province sarde.

## Aggiornamento

Il workflow gira ogni mese il giorno 10 e scarica solo i rilasci nuovi (rete fissa: AGCOM pubblica circa 30-45 giorni dopo la fine del trimestre). Fonte: AGCOM, dati pubblici ai sensi dell'art. 52 del Codice dell'amministrazione digitale (CC-BY 4.0).
