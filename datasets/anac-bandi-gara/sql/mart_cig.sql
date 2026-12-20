-- mart_cig.sql — mart di riuso: 1 riga per CIG
--
-- Contratto per i consumer cross-repo (compose, dashboard, altri dataset):
-- grano CIG, colonne stabili e in snake_case. Non è un mart di prodotto: non
-- aggrega e non filtra (lo `stato` è esposto, decide il consumer).
--
-- I nomi delle colonne qui sono il contratto: rinominarli è un cambio di
-- contratto per chi legge via support layer: mart + table.

SELECT
    cig,
    cf_amministrazione_appaltante,
    denominazione_amministrazione_appaltante,
    provincia,
    sezione_regionale AS regione,
    anno_pubblicazione,
    importo_lotto,
    stato,
    TIPO_APPALTO_RISERVATO AS tipo_appalto_riservato,
    flag_pnrr
FROM clean_input
