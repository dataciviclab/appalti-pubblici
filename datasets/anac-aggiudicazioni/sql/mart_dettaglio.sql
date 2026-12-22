-- Mart dettaglio: preserva righe e chiavi per join con anac_bandi_gara
SELECT
    cig,
    id_aggiudicazione,
    data_aggiudicazione_definitiva,
    data_comunicazione_esito,
    esito,
    criterio_aggiudicazione,
    importo_aggiudicazione,
    ribasso_aggiudicazione,
    numero_offerte_ammesse,
    numero_offerte_escluse,
    num_imprese_offerenti,
    num_imprese_invitate,
    flag_subappalto,
    asta_elettronica,
    cod_esito,
    -- Dal 2024 importo_aggiudicazione coincide quasi sempre con la base d'asta:
    -- TRUE solo per gli anni in cui il campo e' confrontabile come prezzo (issue #40).
    COALESCE(year(data_aggiudicazione_definitiva) <= 2023, FALSE) AS flag_importo_confrontabile,
    -- Outlier di importo (>= 1 mld, 315 righe valgono il 33% del totale) e
    -- importi non positivi: il valore pubblicato resta, vanno esclusi dalle somme.
    COALESCE(importo_aggiudicazione >= 1000000000, FALSE) AS flag_importo_sospetto,
    COALESCE(importo_aggiudicazione <= 0, FALSE) AS flag_importo_non_positivo
FROM clean_input
WHERE cig IS NOT NULL
