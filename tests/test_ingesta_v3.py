"""
V1 PASO 6 - Pruebas de la ingesta v3 (protocolo_v3.md Sec. 1, 4.1, 11).

Ejecucion: python -m pytest tests/test_ingesta_v3.py -v
"""

import os
import sys

import numpy as np
import pandas as pd
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from config_v3 import (  # noqa: E402
    DATASET_V3_CSV, OUT_V3_TABLES, RAW_DATA_DIR, PRED_COLS, METADATA_COLS, CLASS_ORDER,
)
from hash_utils import hash_estable  # noqa: E402


@pytest.fixture(scope="module")
def dataset_v3():
    return pd.read_csv(DATASET_V3_CSV)


@pytest.fixture(scope="module")
def correspondencia():
    return pd.read_csv(os.path.join(OUT_V3_TABLES, "v1_correspondencia_por_clase.csv"))


@pytest.fixture(scope="module")
def manifiesto():
    return pd.read_csv(os.path.join(OUT_V3_TABLES, "v1_manifiesto_archivos.csv"))


def test_filas_por_clase_coinciden_con_correspondencia(dataset_v3, correspondencia):
    conteo_real = dataset_v3["FDD"].value_counts()
    for _, fila in correspondencia.iterrows():
        assert conteo_real[fila["clase"]] == fila["n_filas_v3"], (
            f"{fila['clase']}: conteo real {conteo_real[fila['clase']]} != "
            f"reportado {fila['n_filas_v3']}"
        )
        assert bool(fila["identico_en_orden_y_valores"]), (
            f"{fila['clase']} no es identica en orden/valores a dataset_CSV.csv"
        )


def test_hashes_raw_data_sin_cambios(manifiesto):
    """hash_estable (D-V3-038/039): los .csv crudos en data/raw/ son texto
    tambien sujeto a conversion CRLF/LF por Git entre sistemas operativos;
    se acepta coincidencia con cualquiera de las 3 variantes (crudo/lf/crlf)
    en vez de un SHA-256 crudo unico."""
    for _, fila in manifiesto.iterrows():
        ruta = os.path.join(RAW_DATA_DIR, fila["archivo"])
        assert fila["sha256"] in hash_estable(ruta).values(), (
            f"{fila['archivo']}: hash cambio desde el manifiesto"
        )


def test_ningun_metadato_es_predictor():
    assert set(METADATA_COLS).isdisjoint(set(PRED_COLS)), (
        "Algun metadato de procedencia/calidad temporal aparece en la lista de predictores"
    )


def test_dataset_v3_sin_temp_diff_max(dataset_v3):
    assert "Temp_Diff_Max" not in dataset_v3.columns, (
        "dataset_v3.csv no debe contener Temp_Diff_Max (protocolo v3 Sec. 4.1)"
    )


def test_sin_row_id_repetidos_por_run_id(dataset_v3):
    repetidos = dataset_v3.groupby("run_id")["row_id"].apply(lambda s: s.duplicated().sum()).sum()
    assert repetidos == 0, f"Se encontraron {repetidos} row_id repetidos dentro de un mismo run_id"


def test_t_s_no_decreciente_salvo_filas_con_bandera(dataset_v3):
    for run_id, sub in dataset_v3.groupby("run_id"):
        sub = sub.sort_values("row_id")
        t_s = sub["t_s"].to_numpy()
        dt_negativo = sub["dt_negativo"].to_numpy()
        diffs = np.diff(t_s)
        # diffs[i] corresponde a la fila i+1; si esa fila NO tiene bandera
        # dt_negativo, t_s no debe decrecer respecto a la fila anterior.
        viola = (diffs < 0) & (~dt_negativo[1:])
        assert not viola.any(), (
            f"{run_id}: t_s decrece sin bandera dt_negativo en "
            f"{int(viola.sum())} fila(s)"
        )


def test_manifiesto_tiene_las_9_corridas(manifiesto):
    assert len(manifiesto) == 9
    assert set(manifiesto["clase"]) == set(CLASS_ORDER)


def test_sin_lineas_no_interpretables():
    malas = pd.read_csv(os.path.join(OUT_V3_TABLES, "v1_filas_no_interpretables.csv"))
    assert len(malas) == 0, f"Se encontraron {len(malas)} lineas no interpretables"
