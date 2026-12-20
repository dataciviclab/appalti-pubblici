-- mart_cig_sal.sql — mart di riuso: dettaglio SAL
--
-- Contratto per i consumer cross-repo (compose, dashboard, altri dataset):
-- grano (cig, id_aggiudicazione, progressivo_sal), colonne stabili in
-- snake_case. Non aggrega e non filtra: lo decide il consumer.
--
-- Attenzione alle due misure:
--   importo_sal   è CUMULATIVO (scheda SA1 ANAC): non va sommato tra SAL
--                 della stessa serie.
--   importo_quota è la quota calcolata in clean.sql (MAX della serie): è la
--                 colonna da usare per i totali (#15).

SELECT
    cig,
    id_aggiudicazione,
    progressivo_sal,
    data_emissione_sal,
    importo_sal,
    importo_quota,
    flag_ritardo,
    n_giorni_scostamento,
    tipo_serie
FROM clean_input
