SELECT
    year(data_aggiudicazione_definitiva) AS anno_aggiudicazione,
    month(data_aggiudicazione_definitiva) AS mese_aggiudicazione,
    esito,
    criterio_aggiudicazione,
    flag_subappalto,
    asta_elettronica,
    CASE WHEN importo_aggiudicazione > 0 THEN TRUE ELSE FALSE END AS flag_importo_positivo,
    COUNT(*) AS n_aggiudicazioni,
    COUNT(DISTINCT cig) AS n_cig_distinti,
    COUNT(DISTINCT id_aggiudicazione) AS n_id_aggiudicazione_distinti,
    -- Metriche di importo e ribasso solo su valori validi: esclusi outlier
    -- (>= 1 mld) e importi <= 0; il valore pubblicato resta nel dettaglio.
    SUM(importo_aggiudicazione) FILTER (
        WHERE importo_aggiudicazione > 0
          AND importo_aggiudicazione < 1000000000) AS importo_totale,
    AVG(importo_aggiudicazione) FILTER (
        WHERE importo_aggiudicazione > 0
          AND importo_aggiudicazione < 1000000000) AS importo_medio,
    MEDIAN(importo_aggiudicazione) FILTER (
        WHERE importo_aggiudicazione > 0
          AND importo_aggiudicazione < 1000000000) AS importo_mediano,
    MAX(importo_aggiudicazione) FILTER (
        WHERE importo_aggiudicazione > 0
          AND importo_aggiudicazione < 1000000000) AS importo_massimo,
    MIN(importo_aggiudicazione) FILTER (
        WHERE importo_aggiudicazione > 0
          AND importo_aggiudicazione < 1000000000) AS importo_minimo,
    AVG(ribasso_aggiudicazione) FILTER (
        WHERE year(data_aggiudicazione_definitiva) <= 2023
          AND importo_aggiudicazione > 0
          AND importo_aggiudicazione < 1000000000
          AND ribasso_aggiudicazione >= 0
          AND ribasso_aggiudicazione < 100) AS ribasso_medio,
    MEDIAN(ribasso_aggiudicazione) FILTER (
        WHERE year(data_aggiudicazione_definitiva) <= 2023
          AND importo_aggiudicazione > 0
          AND importo_aggiudicazione < 1000000000
          AND ribasso_aggiudicazione >= 0
          AND ribasso_aggiudicazione < 100) AS ribasso_mediano,
    SUM(CASE WHEN year(data_aggiudicazione_definitiva) <= 2023
              AND importo_aggiudicazione > 0
              AND importo_aggiudicazione < 1000000000
              AND ribasso_aggiudicazione >= 0
              AND ribasso_aggiudicazione < 100
        THEN 1 ELSE 0 END) AS n_ribassi_validi,
    SUM(CASE WHEN year(data_aggiudicazione_definitiva) <= 2023
              AND importo_aggiudicazione > 0
              AND importo_aggiudicazione < 1000000000
              AND NOT COALESCE(ribasso_aggiudicazione >= 0
                               AND ribasso_aggiudicazione < 100, FALSE)
        THEN 1 ELSE 0 END) AS n_ribassi_esclusi,
    SUM(numero_offerte_ammesse) AS offerte_ammesse_totale,
    SUM(numero_offerte_escluse) AS offerte_escluse_totale,
    AVG(num_imprese_offerenti) AS imprese_offerenti_medie,
    AVG(num_imprese_invitate) AS imprese_invitate_medie,
    SUM(CASE WHEN importo_aggiudicazione >= 1000000000 THEN 1 ELSE 0 END) AS n_importi_sospetti,
    ROUND(SUM(CASE WHEN importo_aggiudicazione >= 1000000000
        THEN importo_aggiudicazione ELSE 0 END), 0) AS importo_sospetti,
    SUM(CASE WHEN importo_aggiudicazione <= 0 THEN 1 ELSE 0 END) AS n_importi_non_positivi,
    ROUND(SUM(CASE WHEN importo_aggiudicazione <= 0
        THEN importo_aggiudicazione ELSE 0 END), 0) AS importo_non_positivi,
    -- Dal 2024 importo_aggiudicazione coincide quasi sempre con la base d'asta:
    -- il flag isola gli anni in cui e' confrontabile come prezzo (issue #40).
    COALESCE(year(data_aggiudicazione_definitiva) <= 2023, FALSE) AS flag_importo_confrontabile
FROM clean_input
WHERE data_aggiudicazione_definitiva IS NOT NULL
  AND year(data_aggiudicazione_definitiva) BETWEEN 2005 AND 2026
GROUP BY
    year(data_aggiudicazione_definitiva),
    month(data_aggiudicazione_definitiva),
    esito,
    criterio_aggiudicazione,
    flag_subappalto,
    asta_elettronica,
    CASE WHEN importo_aggiudicazione > 0 THEN TRUE ELSE FALSE END,
    year(data_aggiudicazione_definitiva) <= 2023
