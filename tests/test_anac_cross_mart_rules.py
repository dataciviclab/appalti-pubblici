"""Regression test: regole di esecuzione e collaudo nei mart del compose.

Le regole che il vecchio clean CIG-level applicava una volta sola ora vivono
inline nei mart. Questi test le tengono ferme:

- `mart_esecuzione`: un CIG con una riga di avvio ma **senza stipula** non e'
  un contratto (il clean lo escludeva: `stipula IS NOT NULL OR ultimazione IS
  NOT NULL`). Senza il filtro `n_contratti` cresce del 22,5%;
- `mart_collaudo_ritardo`: "senza record di collaudo" e "record senza data di
  certificato" sono due cose diverse e non vanno sommate in una quota sola.
"""

from __future__ import annotations

from pathlib import Path

import duckdb
import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
SQL_DIR = REPO_ROOT / "compose" / "anac-cross" / "sql"


def _scrivi(con: duckdb.DuckDBPyConnection, path: Path, sql: str) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    con.execute(f"COPY ({sql}) TO '{path.as_posix()}' (FORMAT PARQUET)")
    return path.as_posix()


def _bandi(con: duckdb.DuckDBPyConnection, tmp_path: Path, cigs: list[str]) -> str:
    values = ", ".join(f"('{cig}', 2025, 'Lazio', 'Lavori', 'CFX', FALSE)" for cig in cigs)
    return _scrivi(
        con,
        tmp_path / "bandi" / "anac_bandi_gara_2026_clean.parquet",
        f"""
        SELECT * FROM (VALUES {values}) AS t(
            cig, anno_pubblicazione, sezione_regionale, oggetto_principale_contratto,
            cf_amministrazione_appaltante, flag_importo_sospetto)
        """,
    )


@pytest.mark.regression
def test_mart_esecuzione_non_conta_avvii_senza_stipula(tmp_path: Path) -> None:
    con = duckdb.connect()
    # 3 CIG contano (stipula o ultimazione), 1 no (avvio con stipula NULL).
    cigs = ["CIG_A", "CIG_B", "CIG_C", "CIG_SENZA_STIPULA"]
    bandi = _bandi(con, tmp_path, cigs)

    avvio = _scrivi(
        con,
        tmp_path / "avvio" / "anac_avvio_contratto_2026_clean.parquet",
        """
        SELECT * FROM (VALUES
            ('CIG_A', 1, DATE '2025-01-10', DATE '2025-02-01', DATE '2025-12-31'),
            ('CIG_B', 2, DATE '2025-03-10', DATE '2025-04-01', DATE '2025-12-31'),
            ('CIG_C', 3, DATE '2025-05-10', DATE '2025-06-01', DATE '2025-12-31'),
            ('CIG_SENZA_STIPULA', 4, CAST(NULL AS DATE), CAST(NULL AS DATE), CAST(NULL AS DATE))
        ) AS t(cig, id_aggiudicazione, data_stipula_contratto, data_inizio_effettiva,
               data_termine_contrattuale)
        """,
    )
    vuoto = _scrivi(
        con,
        tmp_path / "vuoto" / "vuoto_2026_clean.parquet",
        "SELECT CAST(NULL AS VARCHAR) AS cig, CAST(NULL AS DATE) AS data_effettiva_ultimazione",
    )
    agg = _scrivi(
        con,
        tmp_path / "agg" / "anac_aggiudicazioni_2026_clean.parquet",
        """
        SELECT * FROM (VALUES
            ('CIG_A', 1, 100.0, DATE '2024-11-01'),
            ('CIG_B', 2, 200.0, DATE '2025-01-01'),
            ('CIG_C', 3, 300.0, DATE '2025-03-01')
        ) AS t(cig, id_aggiudicazione, importo_aggiudicazione, data_aggiudicazione_definitiva)
        """,
    )
    sosp = _scrivi(
        con,
        tmp_path / "sosp" / "anac_sospensioni_2026_clean.parquet",
        "SELECT CAST(NULL AS VARCHAR) AS cig, CAST(NULL AS DATE) AS data_sospensione, "
        "CAST(NULL AS DATE) AS data_ripresa",
    )
    var = _scrivi(
        con,
        tmp_path / "var" / "anac_varianti_2026_clean.parquet",
        "SELECT CAST(NULL AS VARCHAR) AS cig",
    )

    sql = (SQL_DIR / "mart_esecuzione.sql").read_text(encoding="utf-8")
    for name, path in [
        ("bandi_gara", bandi),
        ("avvio_contratto", avvio),
        ("fine_contratto", vuoto),
        ("aggiudicazioni", agg),
        ("sospensioni", sosp),
        ("varianti", var),
    ]:
        sql = sql.replace(f"{{support.{name}.clean}}", path)

    righe = con.execute(sql).fetchall()
    assert len(righe) == 1
    anno, regione, settore, n_contratti, n_con_stipula, *_ = righe[0]
    assert n_contratti == 3, (
        "il CIG con avvio a stipula NULL non e' un contratto: attesi 3, "
        f"trovati {n_contratti}"
    )
    assert n_con_stipula == 3


@pytest.mark.regression
def test_mart_collaudo_separa_senza_record_da_senza_data(tmp_path: Path) -> None:
    con = duckdb.connect()
    cigs = ["CIG_NO_RECORD", "CIG_RECORD_NO_DATA", "CIG_CON_DATA"]
    bandi = _bandi(con, tmp_path, cigs)
    fine = _scrivi(
        con,
        tmp_path / "fine" / "anac_fine_contratto_2026_clean.parquet",
        """
        SELECT * FROM (VALUES
            ('CIG_NO_RECORD',      1, DATE '2026-01-10'),
            ('CIG_RECORD_NO_DATA', 2, DATE '2026-01-10'),
            ('CIG_CON_DATA',       3, DATE '2026-01-10')
        ) AS t(cig, id_aggiudicazione, data_effettiva_ultimazione)
        """,
    )
    collaudo = _scrivi(
        con,
        tmp_path / "collaudo" / "anac_collaudo_2026_clean.parquet",
        """
        SELECT * FROM (VALUES
            ('CIG_RECORD_NO_DATA', 2, CAST(NULL AS DATE), 'POSITIVO'),
            ('CIG_CON_DATA',       3, DATE '2026-03-01', 'POSITIVO')
        ) AS t(cig, id_aggiudicazione, data_cert_collaudo, esito_collaudo)
        """,
    )

    sql = (SQL_DIR / "mart_collaudo_ritardo.sql").read_text(encoding="utf-8")
    sql = sql.replace("{support.bandi_gara.clean}", bandi)
    sql = sql.replace("{support.fine_contratto.clean}", fine)
    sql = sql.replace("{support.collaudo.clean}", collaudo)

    righe = con.execute(sql).fetchall()
    assert len(righe) == 1
    (anno, regione, settore, n_opere, n_con_record, n_senza_record,
     n_record_senza_data, n_con_data, quota_record, quota_data, mediana, media) = righe[0]

    assert n_opere == 3
    assert n_con_record == 2
    assert n_senza_record == 1, "solo il CIG senza righe di collaudo"
    assert n_record_senza_data == 1, "il CIG con riga ma senza data di certificato"
    assert n_con_data == 1
    assert quota_record == pytest.approx(33.3, abs=0.1)
    assert quota_data == pytest.approx(66.7, abs=0.1)
    assert mediana == 50, "10/01 -> 01/03 sono 50 giorni"


# ── mart_sforamento: due misure, e il ribasso che manca non e' zero ─────────

MART_SFORAMENTO = SQL_DIR / "mart_sforamento.sql"


@pytest.mark.regression
def test_mart_sforamento_espone_la_base_scontata_e_non_inventa_il_ribasso(tmp_path: Path) -> None:
    con = duckdb.connect()

    qe = _scrivi(
        con,
        tmp_path / "qe" / "mart_cig.parquet",
        """
        SELECT * FROM (VALUES
            ('CIG_A', 1, 1000.0,  950.0, TRUE, FALSE),
            ('CIG_B', 2, 1000.0, 1000.0, TRUE, FALSE),
            ('CIG_C', 3, 12e9,    12e9,  TRUE, TRUE)
        ) AS t(cig, id_aggiudicazione, importo_base, importo_finale,
               ha_consuntivo, flag_base_sospetta)
        """,
    )
    agg = _scrivi(
        con,
        tmp_path / "agg" / "a.parquet",
        """
        SELECT * FROM (VALUES
            ('CIG_A', 1, 900.0,  10.0, DATE '2020-01-01'),
            ('CIG_B', 2, 1000.0, NULL, DATE '2019-01-01'),
            ('CIG_C', 3, 12e9,    0.0, DATE '2025-01-01')
        ) AS t(cig, id_aggiudicazione, importo_aggiudicazione, ribasso_aggiudicazione,
               data_aggiudicazione_definitiva)
        """,
    )
    varianti = _scrivi(
        con,
        tmp_path / "var" / "v.parquet",
        "SELECT * FROM (VALUES ('CIG_A', 'per maggiori oneri')) AS t(cig, motivo_variante)",
    )
    bandi = _scrivi(
        con,
        tmp_path / "bandi" / "b.parquet",
        """
        SELECT * FROM (VALUES
            ('CIG_A', 2019, 'Lazio', 'Lavori', 'SA', 'CFX', FALSE),
            ('CIG_B', 2019, 'Lazio', 'Lavori', 'SA', 'CFX', FALSE),
            ('CIG_C', 2019, 'Lazio', 'Lavori', 'SA', 'CFX', FALSE)
        ) AS t(cig, anno_pubblicazione, sezione_regionale, oggetto_principale_contratto,
               denominazione_amministrazione_appaltante, cf_amministrazione_appaltante,
               flag_importo_sospetto)
        """,
    )

    sql = MART_SFORAMENTO.read_text(encoding="utf-8")
    for nome, path in [("quadro_economico.mart", qe), ("aggiudicazioni.clean", agg),
                       ("varianti.clean", varianti), ("bandi_gara.clean", bandi)]:
        sql = sql.replace("{" + f"support.{nome}" + "}", path)

    cur = con.execute(sql)
    colonne = [c[0] for c in cur.description]
    righe = {r[colonne.index("cig")]: dict(zip(colonne, r)) for r in cur.fetchall()}

    a = righe["CIG_A"]
    assert a["ribasso_pct"] == 10.0
    assert a["base_scontata"] == 900.0, "la base si sconta del ribasso"
    assert a["sforamento"] == -50.0, "grezzo: consuntivo meno base piena"
    assert a["sforamento_scontato"] == 50.0, "scontato: il ribasso non e' uno sforamento"
    assert a["plausibile"] is True
    assert a["flag_importo_confrontabile"] is True

    b = righe["CIG_B"]
    assert b["flag_importo_confrontabile"] is True
    assert b["base_scontata"] is None, "ribasso ignoto: NULL, non 0"
    assert b["sforamento_scontato"] is None, (
        "senza ribasso lo sconto non esiste: fingere 0 direbbe 'nessuno sconto' "
        "invece di 'non lo so'"
    )

    c = righe["CIG_C"]
    assert c["plausibile"] is False
    assert c["motivo_esclusione"] == "base oltre 10 mld", (
        "la coda va esclusa dal confronto, non solo segnalata"
    )
    assert c["flag_importo_confrontabile"] is False, (
        "dal 2024 importo_aggiudicazione non e' confrontabile come prezzo"
    )


@pytest.mark.regression
def test_mart_competitivita_esclude_il_ribasso_dal_2024(tmp_path: Path) -> None:
    con = duckdb.connect()
    bandi = _scrivi(
        con,
        tmp_path / "bandi" / "b.parquet",
        """
        SELECT * FROM (VALUES
            ('CIG_1', 2021, 'Lazio', 'Lavori', 100.0, 'AGGIUDICATA', FALSE, 'ATTIVO'),
            ('CIG_2', 2021, 'Lazio', 'Lavori', 200.0, 'AGGIUDICATA', FALSE, 'ATTIVO'),
            ('CIG_3', 2025, 'Lazio', 'Lavori', 300.0, 'AGGIUDICATA', FALSE, 'ATTIVO')
        ) AS t(cig, anno_pubblicazione, sezione_regionale, oggetto_principale_contratto,
               importo_lotto, esito, flag_importo_sospetto, stato)
        """,
    )
    agg = _scrivi(
        con,
        tmp_path / "agg" / "a.parquet",
        """
        SELECT * FROM (VALUES
            ('CIG_1', 3, 100.0, 10.0, DATE '2021-06-01'),
            ('CIG_2', 5, 200.0, 20.0, DATE '2021-07-01'),
            ('CIG_3', 4, 300.0,  0.0, DATE '2025-02-01')
        ) AS t(cig, num_imprese_offerenti, importo_aggiudicazione, ribasso_aggiudicazione,
               data_aggiudicazione_definitiva)
        """,
    )
    sql = (SQL_DIR / "mart_competitivita.sql").read_text(encoding="utf-8")
    sql = sql.replace("{support.bandi_gara.clean}", bandi)
    sql = sql.replace("{support.aggiudicazioni.clean}", agg)

    cur = con.execute(sql)
    colonne = [c[0] for c in cur.description]
    righe = {r[colonne.index("anno")]: dict(zip(colonne, r)) for r in cur.fetchall()}

    assert righe[2021]["ribasso_medio"] == 15.0
    assert righe[2021]["flag_ribasso_confrontabile"] is True
    assert righe[2025]["ribasso_medio"] is None
    assert righe[2025]["flag_ribasso_confrontabile"] is False


@pytest.mark.regression
def test_mart_competitivita_aggrega_per_cig_prima_del_join(tmp_path: Path) -> None:
    con = duckdb.connect()
    bandi = _scrivi(
        con,
        tmp_path / "bandi" / "b.parquet",
        """
        SELECT * FROM (VALUES
            ('CIG_M', 2021, 'Lazio', 'Lavori', 100.0, 'AGGIUDICATA', FALSE, 'ATTIVO'),
            ('CIG_I', 2021, 'Lazio', 'Lavori', 200.0, 'AGGIUDICATA', FALSE, 'ATTIVO'),
            ('CIG_L', 2022, 'Lazio', 'Lavori', 300.0, 'AGGIUDICATA', FALSE, 'ATTIVO'),
            ('CIG_N', 2025, 'Lazio', 'Lavori', 400.0, 'AGGIUDICATA', FALSE, 'ATTIVO')
        ) AS t(cig, anno_pubblicazione, sezione_regionale, oggetto_principale_contratto,
               importo_lotto, esito, flag_importo_sospetto, stato)
        """,
    )
    agg = _scrivi(
        con,
        tmp_path / "agg" / "a.parquet",
        """
        SELECT * FROM (VALUES
            ('CIG_M', 2, 50.0, 10.0, DATE '2021-06-01'),
            ('CIG_M', 4, 60.0, 30.0, DATE '2022-06-01'),
            ('CIG_M', 8, 40.0, 100.0, DATE '2022-07-01'),
            ('CIG_I', 3, 100.0, 10.0, DATE '2021-06-01'),
            ('CIG_I', 5, 100.0, 150.0, DATE '2022-06-01'),
            ('CIG_L', 7, 200.0, 20.0, DATE '2024-06-01'),
            ('CIG_N', 4, 300.0, 0.0, DATE '2025-02-01')
        ) AS t(cig, num_imprese_offerenti, importo_aggiudicazione, ribasso_aggiudicazione,
               data_aggiudicazione_definitiva)
        """,
    )
    sql = (SQL_DIR / "mart_competitivita.sql").read_text(encoding="utf-8")
    sql = sql.replace("{support.bandi_gara.clean}", bandi)
    sql = sql.replace("{support.aggiudicazioni.clean}", agg)

    cur = con.execute(sql)
    colonne = [c[0] for c in cur.description]
    righe = {
        (r[colonne.index("anno")], r[colonne.index("regione")]): dict(zip(colonne, r))
        for r in cur.fetchall()
    }

    r2021 = righe[(2021, "Lazio")]
    assert r2021["n_bandi"] == 2, "2 CIG, non 5 righe dopo il join"
    assert r2021["n_cig"] == 2
    assert r2021["importo_totale"] == 300.0
    assert r2021["importo_aggiudicati"] == 300.0
    assert r2021["n_aggiudicati"] == 2
    assert r2021["offerenti_medi"] == pytest.approx(4.3, abs=0.1), (
        "media per CIG: M=(2+4+8)/3, I=(3+5)/2 -> 4.33"
    )
    assert r2021["ribasso_medio"] == pytest.approx(15.0), (
        "CIG_M media validi (10,30)=20, CIG_I valido=10 -> media 15"
    )
    assert r2021["flag_ribasso_confrontabile"] is True

    r2022 = righe[(2022, "Lazio")]
    assert r2022["n_bandi"] == 1
    assert r2022["importo_totale"] == 300.0
    assert r2022["ribasso_medio"] is None, (
        "bando 2022 ma aggiudicazione 2024: l'aggiudicazione non e' confrontabile"
    )
    assert r2022["flag_ribasso_confrontabile"] is True, (
        "il flag segue l'anno bando, unita' del mart"
    )

    r2025 = righe[(2025, "Lazio")]
    assert r2025["n_bandi"] == 1
    assert r2025["importo_totale"] == 400.0
    assert r2025["ribasso_medio"] is None
    assert r2025["flag_ribasso_confrontabile"] is False
