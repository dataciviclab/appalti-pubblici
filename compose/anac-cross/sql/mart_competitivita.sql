-- mart_competitivita.sql — anno × regione: competitivita del mercato
-- Legge direttamente i clean originali (non lo snapshot CIG).
-- bandi_gara per trend/importi, aggiudicazioni per offerenti/ribassi.

-- `agg` ha una riga per CIG, stessa granularita' di `bandi`: piu' aggiudicazioni
-- dello stesso CIG vengono aggregate PRIMA del join (altrimenti lo stesso lotto
-- viene contato/sommato piu' volte). `ribasso_aggiudicazione` per CIG e' la media
-- delle sole aggiudicazioni valide (anno <= 2023 e ribasso 0 <= r < 100).
WITH bandi AS (
    SELECT
        cig,
        anno_pubblicazione AS anno,
        sezione_regionale AS regione,
        oggetto_principale_contratto AS settore,
        importo_lotto,
        esito
    FROM read_parquet('{support.bandi_gara.clean}')
    WHERE stato = 'ATTIVO'
      AND NOT flag_importo_sospetto
      AND sezione_regionale IS NOT NULL
      AND sezione_regionale != ''
),
agg AS (
    SELECT
        cig,
        AVG(num_imprese_offerenti) AS num_imprese_offerenti,
        AVG(ribasso_aggiudicazione) FILTER (
            WHERE anno_aggiudicazione <= 2023
              AND ribasso_aggiudicazione >= 0
              AND ribasso_aggiudicazione < 100
        ) AS ribasso_aggiudicazione
    FROM (
        SELECT
            cig,
            num_imprese_offerenti,
            ribasso_aggiudicazione,
            year(data_aggiudicazione_definitiva) AS anno_aggiudicazione
        FROM read_parquet('{support.aggiudicazioni.clean}')
        WHERE importo_aggiudicazione > 0
          AND importo_aggiudicazione < 1000000000
    ) AS a0
    GROUP BY cig
)
SELECT
    b.anno,
    b.regione,
    COUNT(*) AS n_bandi,
    COUNT(DISTINCT b.cig) AS n_cig,
    ROUND(SUM(b.importo_lotto) FILTER (WHERE b.importo_lotto >= 0), 0) AS importo_totale,
    SUM(CASE WHEN b.esito = 'AGGIUDICATA' THEN 1 ELSE 0 END) AS n_aggiudicati,
    ROUND(SUM(CASE WHEN b.esito = 'AGGIUDICATA' AND b.importo_lotto >= 0
        THEN b.importo_lotto ELSE 0 END), 0) AS importo_aggiudicati,
    ROUND(AVG(a.num_imprese_offerenti), 1) AS offerenti_medi,
    -- Unita' di confrontabilita' = anno bando (grain del mart): ribasso solo per
    -- bandi <= 2023; dentro il CIG restano solo le aggiudicazioni <= 2023 valide.
    ROUND(AVG(a.ribasso_aggiudicazione) FILTER (WHERE b.anno <= 2023), 2)
        AS ribasso_medio,
    ROUND(SUM(CASE WHEN b.esito = 'AGGIUDICATA' THEN 1 ELSE 0 END) * 100.0
        / NULLIF(COUNT(*), 0), 1) AS tasso_aggiudicazione_pct,
    (b.anno <= 2023) AS flag_ribasso_confrontabile
FROM bandi b
LEFT JOIN agg a ON b.cig = a.cig
GROUP BY b.anno, b.regione
ORDER BY b.anno DESC, importo_totale DESC
