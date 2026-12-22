-- mart_cig.sql — mart di riuso: dettaglio bandi
--
-- Contratto per i consumer cross-repo (compose, dashboard, altri dataset):
-- colonne stabili in snake_case. Non aggrega e non filtra: lo `stato` è
-- esposto, decide il consumer.
--
-- GRANO: (cig, anno_pubblicazione), non cig da solo. Il clean è unico per CIG
-- DENTRO l'anno, ma cross-anno un CIG può ricomparire (6 CIG su 12.080.809,
-- tutti con il 2026: es. B456C65019 nel 2025 e 2026). Con layout glob i
-- consumer vedono tutti gli anni: la coppia è unica (12.080.809 coppie
-- distinte) e va usata come chiave nei join.
--
-- flag_importo_sospetto: separatori degli importi appiattiti dalla fonte (vedi
-- notes.md del dataset). Va escluso dalle aggregazioni di importo.

SELECT
    cig,
    anno_pubblicazione,
    cf_amministrazione_appaltante,
    denominazione_amministrazione_appaltante,
    provincia,
    sezione_regionale AS regione,
    importo_lotto,
    flag_importo_sospetto,
    stato,
    TIPO_APPALTO_RISERVATO AS tipo_appalto_riservato,
    flag_pnrr,
    COALESCE(importo_lotto < 0, FALSE) AS flag_importo_negativo
FROM clean_input
