"""Flag semantica importo e solidità degli importi delle aggiudicazioni.

Dal 2024 `importo_aggiudicazione` coincide quasi sempre con la base d'asta
(issue #40): `flag_importo_confrontabile` isola gli anni confrontabili come
prezzo. Outlier (>= 1 mld) e importi non positivi sono flaggati nel dettaglio
ed esclusi dalle metriche di `mart_annuale`.
"""

from __future__ import annotations

from pathlib import Path

import duckdb
import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
SQL_DIR = REPO_ROOT / "datasets" / "anac-aggiudicazioni" / "sql"

CLEAN = """
SELECT * FROM (VALUES
    ('CIG_OLD', 1, DATE '2022-06-01', DATE '2022-06-10', 'AGGIUDICATA',
     'OFFERTA_PIU_BASSA', 1, FALSE, FALSE, 1000.0, 0.10, 2, 2, 1, 1),
    ('CIG_NEW', 2, DATE '2025-02-01', DATE '2025-02-10', 'AGGIUDICATA',
     'OFFERTA_PIU_BASSA', 2, FALSE, FALSE, 2000.0, 0.0, 3, 3, 2, 2),
    ('CIG_BIG', 3, DATE '2022-07-01', DATE '2022-07-10', 'AGGIUDICATA',
     'OFFERTA_PIU_BASSA', 1, FALSE, FALSE, 2e9, 0.0, 2, 2, 1, 1),
    ('CIG_NEG', 4, DATE '2022-08-01', DATE '2022-08-10', 'AGGIUDICATA',
     'OFFERTA_PIU_BASSA', 1, FALSE, FALSE, -50.0, 0.0, 2, 2, 1, 1)
) AS t(cig, id_aggiudicazione, data_aggiudicazione_definitiva,
       data_comunicazione_esito, esito, criterio_aggiudicazione, cod_esito,
       flag_subappalto, asta_elettronica, importo_aggiudicazione,
       ribasso_aggiudicazione, numero_offerte_ammesse, numero_offerte_escluse,
       num_imprese_offerenti, num_imprese_invitate)
"""


def _conn() -> duckdb.DuckDBPyConnection:
    con = duckdb.connect()
    con.execute(f"CREATE VIEW clean_input AS {CLEAN}")
    return con


@pytest.mark.regression
def test_mart_dettaglio_flag_importo_confrontabile() -> None:
    sql = (SQL_DIR / "mart_dettaglio.sql").read_text(encoding="utf-8")
    righe = {
        r[0]: r[1]
        for r in _conn().execute(
            f"SELECT cig, flag_importo_confrontabile FROM ({sql})"
        ).fetchall()
    }
    assert righe == {
        "CIG_OLD": True, "CIG_NEW": False, "CIG_BIG": True, "CIG_NEG": True
    }


@pytest.mark.regression
def test_mart_dettaglio_flag_importi_fuori_scala() -> None:
    sql = (SQL_DIR / "mart_dettaglio.sql").read_text(encoding="utf-8")
    righe = {
        r[0]: (r[1], r[2])
        for r in _conn().execute(
            f"SELECT cig, flag_importo_sospetto, flag_importo_non_positivo FROM ({sql})"
        ).fetchall()
    }
    assert righe["CIG_OLD"] == (False, False)
    assert righe["CIG_BIG"] == (True, False)
    assert righe["CIG_NEG"] == (False, True)


@pytest.mark.regression
def test_mart_annuale_flag_importo_confrontabile() -> None:
    sql = (SQL_DIR / "mart.sql").read_text(encoding="utf-8")
    righe = {
        r[0]: r[1]
        for r in _conn().execute(
            f"SELECT anno_aggiudicazione, flag_importo_confrontabile FROM ({sql})"
        ).fetchall()
    }
    assert righe == {2022: True, 2025: False}


@pytest.mark.regression
def test_mart_annuale_esclude_outlier_e_non_positivi_dalle_metriche() -> None:
    sql = (SQL_DIR / "mart.sql").read_text(encoding="utf-8")
    cur = _conn().execute(
        f"""
        SELECT anno_aggiudicazione,
               sum(n_aggiudicazioni) AS n_aggiudicazioni,
               sum(importo_totale) AS importo_totale,
               sum(n_importi_sospetti) AS n_importi_sospetti,
               sum(importo_sospetti) AS importo_sospetti,
               sum(n_importi_non_positivi) AS n_importi_non_positivi,
               sum(importo_non_positivi) AS importo_non_positivi
        FROM ({sql}) GROUP BY 1
        """
    )
    colonne = [c[0] for c in cur.description]
    righe = {
        r[colonne.index("anno_aggiudicazione")]: dict(zip(colonne, r))
        for r in cur.fetchall()
    }

    r2022 = righe[2022]
    assert r2022["importo_totale"] == 1000.0
    assert r2022["n_importi_sospetti"] == 1
    assert r2022["importo_sospetti"] == 2e9
    assert r2022["n_importi_non_positivi"] == 1
    assert r2022["importo_non_positivi"] == -50.0
    assert r2022["n_aggiudicazioni"] == 3, "le righe escluse restano nel conteggio"

    r2025 = righe[2025]
    assert r2025["importo_totale"] == 2000.0
    assert r2025["n_importi_sospetti"] == 0
    assert r2025["n_importi_non_positivi"] == 0
