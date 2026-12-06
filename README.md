# bandalarga-portale-immobiliare

Copertura delle reti a banda ultralarga per comune, dalla Broadband Map di AGCOM (reportistica trimestrale), con lo storico dei rilasci.

## File

| File | Contenuto |
|---|---|
| `dati/bandalarga_AAAA-MM-GG.csv` | Un file per trimestre di riferimento: per ogni comune (`codice_istat`) famiglie e unità immobiliari raggiunte da FTTH, FTTC e altre tecnologie, percentuali di copertura e indicatori di velocità, come pubblicati da AGCOM |
| `dati/stato.json` | Rilasci elaborati |

Le colonne sono quelle del file AGCOM, con i nomi in minuscolo. Dal 2026 AGCOM usa i nuovi codici Istat delle province sarde.

## Aggiornamento

Il workflow gira ogni mese il giorno 10 e scarica solo i rilasci nuovi (AGCOM pubblica circa 30-45 giorni dopo la fine del trimestre). Fonte: AGCOM, dati pubblici ai sensi dell'art. 52 del Codice dell'amministrazione digitale (CC-BY 4.0).
