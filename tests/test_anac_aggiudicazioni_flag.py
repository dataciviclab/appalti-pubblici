"""Flag semantica importo: prezzo confrontabile solo fino al 2023 (issue #40).

Dal 2024 `importo_aggiudicazione` coincide quasi sempre con la base d'asta:
i mart espongono `flag_importo_confrontabile` e il valore resta quello
pubblicato dalla fonte.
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
     'OFFERTA_PIU_BASSA', 2, FALSE, FALSE, 2000.0, 0.0, 3, 3, 2, 2)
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
    assert righe == {"CIG_OLD": True, "CIG_NEW": False}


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
