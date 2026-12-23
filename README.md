# Appalti Pubblici ANAC

**Come funzionano gli appalti pubblici in Italia, dove ci sono ritardi, e quali imprese partecipano?**

Sistema di intelligence sugli appalti pubblici: raccoglie i dati ufficiali ANAC (dati.anticorruzione.it),
li trasforma in mart analitici e li rende interrogabili via dashboard Streamlit.

- **Fonte**: [ANAC Open Data](https://dati.anticorruzione.it/opendata)
- **Copertura**: 2007-2026, Italia (tutte le regioni)
- **Unità di analisi**: CIG (Codice Identificativo Gara)
- **Output pubblico**: Dashboard Streamlit + Discussion

## Cosa risponde

1. **Quanto si spende negli appalti e come varia nel tempo?** → trend bandi e importi 2007-2026
2. **Dove si concentra la spesa?** → top regioni, SA, settori per importo
3. **Quanti affidamenti sono diretti vs gara?** → distribuzione tipo scelta contraente
4. **Dove ci sono ritardi nell'esecuzione?** → scostamento dal termine contrattuale, sospensioni e varianti per SA e settore
5. **Quali imprese dominano il mercato?** → concentrazione, ruolo (aggiudicatario/partecipante/subappaltante)
6. **Come si organizzano i raggruppamenti?** → RTI (mandataria + mandanti), catene di subappalto

> **Nota esecuzione**: i ritardi contrattuali sono calcolati sui contratti con
> date di avvio/fine utilizzabili (~14,5% dei CIG, ~5,9% degli importi). I mart
> filtrano le celle con almeno 3 contratti; il 2024-2025 è censurato (contratti
> non ancora conclusi), quindi il trend recente non è confrontabile con il
> 2016-2022.

> **Nota bandi**: `flag_importo_sospetto` raccoglie **due** firme di errore, non
> una: importo del lotto `>= 1 mld` (290 righe) **e** importo del lotto `>= 10×`
> l'importo della gara (1.538 righe, l'84% del totale). Le righe flaggate restano
> nel clean col valore pubblicato ed escono dalle aggregazioni; il peso escluso è
> in `n_importi_sospetti` / `importo_sospetti` di `mart_annuale`. Insieme valgono
> 1.828 righe su 12,1 milioni = **19,2%** del valore 2007-2026 (35,7% nel 2024) e
> **58,5% del 2007**: nella serie lunga ci sono anni in cui il totale è dominato
> dalle esclusioni. Inoltre **12.862 righe** con `importo_lotto < 0` restano nei
> conteggi ma sono escluse dalle somme (`n_importi_negativi` / `importo_negativi`
> in `mart_annuale`; `flag_importo_negativo` in `mart_cig`). Difetti della fonte
> e dettagli: `datasets/anac-bandi-gara/notes.md`.

> **Nota aggiudicazioni**: dal 2024 `importo_aggiudicazione` coincide quasi
> sempre con la base d'asta (92,9-94,6% delle gare a lotto unico contro il
> 41-61% del 2011-2023; issue #40): prezzi e ribassi sono confrontabili solo
> fino al 2023. I mart espongono `flag_importo_confrontabile` (e
> `flag_ribasso_confrontabile` in `mart_competitivita`, `flag_ribasso_valido` in
> `mart_dettaglio`); il ribasso è valido solo con `0 <= r < 100`. La semantica
> dal 2024 non è ancora confermata da ANAC. Gli importi `>= 1 mld` (315 righe,
> €1.388,4 Mld) e quelli `<= 0` (20.840 righe) restano nel dettaglio con
> `flag_importo_sospetto` / `flag_importo_non_positivo` ed escono dalle
> aggregazioni di `mart_annuale` (`n_importi_sospetti`, `importo_sospetti`,
> `n_importi_non_positivi`, `importo_non_positivi`).

> **Nota copertura**: la serie parte dal 2007, ma il perimetro cambia due volte.
> **2010-2014** e **2024-2025** includono molti affidamenti sotto soglia (mediana
> per lotto €1,5k-16,8k contro €37k-74k del 2015-2023). La finestra confrontabile
> è **2015-2023**.

## Dataset

| Dataset | Cosa contiene | Anni | Mart |
|---|---|---|---|
| `anac-bandi-gara` | Bandi di gara e lotti (CIG) | 2007-2026 | 7 |
| `anac-aggiudicazioni` | Esiti e importi delle aggiudicazioni | 2005-2026 | 2 |
| `anac-aggiudicatari` | Imprese aggiudicatarie | 2005-2026 | 1 |
| `anac-partecipanti` | Imprese partecipanti alle gare | 2005-2026 | 1 |
| `anac-subappalti` | Subappalti | 2005-2026 | 1 |
| `anac-stati-avanzamento` | Stati di avanzamento (SAL) | 2008-2026 | 2 |
| `anac-collaudo` | Collaudo dei lavori | 2005-2026 | 1 |
| `anac-cup` | CUP associati ai CIG | 2005-2026 | 1 |
| `anac-avvio-contratto` | Date di avvio esecuzione | 2000-2026 | 1 |
| `anac-fine-contratto` | Conclusione e motivi di interruzione | 2000-2026 | 2 |
| `anac-sospensioni` | Sospensioni e motivi | 2000-2026 | 1 |
| `anac-varianti` | Varianti contrattuali | 2000-2026 | 1 |
| `anac-stazioni-appaltanti` | Anagrafica SA (natura giuridica, AUSA, territorio) | 2026 | 2 |
| `anac-quadro-economico` | Importi per CIG: base d'asta, varianti, consuntivo | 2026 | 2 |
| `anac-fonti-finanziamento` | Come è finanziato ogni CIG (bilancio SA, UE, Stato, mutuo, privati) | 2026 | 1 |
| `compose/anac-cross` | Viste incrociate (bandi × aggiudicazioni × esecuzione) | 2026 | 9 |

### Mart analitici (35 totali)

**Bandi** (7): mart_annuale, mart_trend_pnrr, mart_top_stazioni, mart_esiti_per_procedura, mart_trend_settore, mart_sa_profilo, mart_cig

**Aggiudicazioni** (2): mart_annuale, mart_dettaglio

**Support** (5): mart_top_aggiudicatari, mart_top_partecipanti, mart_top_subappalti, mart_sal, mart_cig_sal

**Esecuzione** (5): mart_avvio_contratto, mart_fine_contratto, mart_motivi_fine, mart_sospensioni, mart_varianti

**Anagrafica** (2): mart_natura, mart_territorio

**Compose** (9): mart_panoramica, mart_imprese, mart_ritardi_per_sa, mart_competitivita, mart_esecuzione, mart_ritardi_contratto, mart_collaudo_ritardo, mart_sforamento, mart_chi_paga

**Quadro economico** (2): mart_cig, mart_eventi

**Fonti finanziamento** (1): mart_fonti

**Altri** (2): mart_collaudo, mart_cup

## Dashboard

Dashboard Streamlit con 3 livelli:

| Livello | Pagina | Contenuto |
|---|---|---|
| **Monitoraggio** | Panoramica | KPI principali, trend 2007-2026, affidamenti diretti vs gara |
| | Trend Territorio | Heatmap regioni x anni, top 5 trend |
| **Intelligence** | Trasparenza | Concentrazione mercato, top imprese, tipo scelta contraente |
| | Esecuzione | Funnel bando→SAL, ritardi per SA e settore |
| | Imprese | Profilo imprese, RTI, catene subappalto |
| **Esplorazione** | Scheda CIG | Ricerca cross-dataset per CIG |
| | Scheda SA | Profilo stazione appaltante |
| | Query SQL | Query libera su tutti i dataset |

## Come si usa

```bash
# Setup
pip install -e ".[dev,pipeline]"

# Validare config
make check

# Eseguire tutte le pipeline
make run

# Eseguire compose (dopo i singoli)
make compose

# Dashboard
cd dashboard && streamlit run app.py

# Test
python -m pytest tests/

# Quadratura: chiavi (entro e fra le partizioni), date, schema per anno, freschezza
python scripts/audit_datasets.py
# oggi esce 0: restano avvisi (6 CIG cross-anno sui bandi, date > 2026)
```

## Struttura

```
appalti-pubblici/
├── datasets/                   # 15 dataset singoli (toolkit pipeline)
│   ├── anac-bandi-gara/
│   ├── anac-aggiudicazioni/
│   ├── anac-aggiudicatari/
│   ├── anac-partecipanti/
│   ├── anac-subappalti/
│   ├── anac-stati-avanzamento/
│   ├── anac-collaudo/
│   ├── anac-cup/
│   ├── anac-avvio-contratto/
│   ├── anac-fine-contratto/
│   ├── anac-sospensioni/
│   ├── anac-varianti/
│   ├── anac-stazioni-appaltanti/
│   ├── anac-quadro-economico/
│   └── anac-fonti-finanziamento/
├── compose/
│   └── anac-cross/             # 9 viste incrociate (bandi × aggiudicazioni × esecuzione)
├── dashboard/                  # Streamlit (3 livelli, 8 pagine)
├── out/                        # output pipeline (raw/clean/mart)
├── registry/                   # artifact catalog
├── tests/                      # contract test
├── Makefile
└── requirements.txt
```

## CI/CD

- **check.yml**: Valida i config YAML e i test Python su ogni PR/push
- **pipeline.yml**: Esegue le pipeline, sync GCS, aggiorna registry

## Perché fidarsi

- Fonti ufficiali ANAC (`dati.anticorruzione.it`)
- Trasformazioni documentate in SQL
- Controlli automatici prima della pubblicazione (CI + contract test)
- Standard condivisi del DataCivicLab (`.github`)

## Partecipa

- **Discussions** → domande civiche, interpretazioni, proposte di metriche
- **Issues** → bug, problemi tecnici, miglioramenti della pipeline

## Confine con il toolkit

Il motore della pipeline vive nel repository `toolkit`. Questa repo non replica
la logica di esecuzione: definisce input, regole e output attesi per ogni dataset.

- bug o feature di CLI, runner, validazioni runtime → repo `toolkit`
- bug o modifiche a fonti, mapping, SQL, mart, docs → questa repo

## Licenza

- **Dati ANAC**: CC BY 4.0
- **Codice**: MIT
