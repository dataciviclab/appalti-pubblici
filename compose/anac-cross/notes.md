# Note tecniche — anac-cross

Compose **mart-only** sull'ecosistema ANAC: mette insieme bandi, aggiudicazioni,
esecuzione, anagrafica SA, quadro economico e fonti di finanziamento dei 15
dataset `anac-*` dello stesso repo.

## Support

I support `type: dataset` leggono l'`out/` del run corrente (clean o mart a
seconda del mart); `years: [2007..2026]` per i bandi, `2026` per gli snapshot.
I mart sono derivati dai support dichiarati in `dataset.yml`: niente raw/clean
proprio.

## Mart (9)

- `mart_panoramica` — KPI per anno × settore × regione (bandi attivi, senza
  importi sospetti).
- `mart_imprese` — profilo impresa per codice fiscale (aggiudicatari,
  partecipanti, subappalti, ruolo prevalente).
- `mart_ritardi_per_sa` — SAL in ritardo per stazione appaltante × settore ×
  regione.
- `mart_competitivita` — bandi vs aggiudicazioni per anno × regione.
- `mart_esecuzione` — tempi e ritardi di esecuzione per anno × regione ×
  settore.
- `mart_ritardi_contratto` — ritardi contrattuali per SA × settore × regione.
- `mart_collaudo_ritardo` — opere ultimate e copertura dei collaudi.
- `mart_sforamento` — scostamento base/consuntivo per CIG e aggiudicazione
  (682.233 righe; `plausibile`, `motivo_esclusione`, `doppio_esatto`).
- `mart_chi_paga` — rapporto finanziato/contratto e composizione delle fonti per
  anno × regione × settore × natura SA.

## Caveat

- Il perimetro dei bandi cambia nel tempo (2010-2014 e 2024-2025 includono
  affidamenti sotto soglia): la finestra confrontabile è 2015-2023.
- Gli importi `flag_importo_sospetto` sono esclusi dalle aggregazioni dei bandi;
  anche gli `importo_lotto < 0` restano nei conteggi ma fuori dalle somme dei
  mart cross. Le date con anno > 2026 non vengono filtrate automaticamente
  (`safe_date` copre solo 1800-2100) e restano avvisi dell'audit.
- `anac_aggiudicazioni.importo_aggiudicazione` dal 2024 è quasi sempre uguale
  alla base d'asta (issue #40): prezzi e ribassi recenti non sono confrontabili
  con il pre-2024. `mart_competitivita` usa l'**anno bando** come unità:
  `flag_ribasso_confrontabile = (anno bando <= 2023)` e `ribasso_medio` è NULL
  per i bandi dal 2024, calcolato per i bandi <= 2023 solo su aggiudicazioni
  valide (anno aggiudicazione <= 2023, ribasso `0 <= r < 100`), con `agg` a una
  riga per CIG prima del join (niente duplicazione di lotti/importi).
  `mart_sforamento` espone `flag_importo_confrontabile`.
- `mart_panoramica` legge il clean di `bandi_gara`; `mart_chi_paga` legge i mart
  `quadro_economico.mart` e `fonti_finanziamento.mart` e i clean di
  `bandi_gara` e `stazioni_appaltanti`.
