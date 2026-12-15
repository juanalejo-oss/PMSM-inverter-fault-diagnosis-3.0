"""
V4 - Pruebas del conjunto principal del modelo (D-V3-059, OE2):
config_v3.CONJUNTO_PRINCIPAL y features_v3.columnas_modelo.

Ejecucion: python -m pytest tests/test_conjunto_principal.py -v
"""
import os
import sys

import pandas as pd
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

import config_v3  # noqa: E402
import features_v3  # noqa: E402
from config_v3 import PRED_COLS  # noqa: E402
from features_v3 import columnas_modelo  # noqa: E402


def test_columnas_modelo_s_raw_es_exactamente_pred_cols():
    """Con CONJUNTO_PRINCIPAL='S_RAW' (valor por defecto del proceso de
    pruebas), columnas_modelo(d) debe devolver exactamente PRED_COLS, sin
    agregar ninguna columna."""
    assert config_v3.CONJUNTO_PRINCIPAL == "S_RAW", (
        "Esta prueba asume que el proceso de pytest corre con el valor por "
        "defecto de CONJUNTO_PRINCIPAL (sin la variable de entorno)."
    )
    from v4_comun import filas_de

    d = filas_de("train", "1").head(50)
    out = columnas_modelo(d)
    assert list(out.columns) == PRED_COLS
    pd.testing.assert_frame_equal(out, d[PRED_COLS])


def test_columnas_modelo_s_raw_std46_agrega_std_ia_ib_coincide_con_v22(monkeypatch):
    """Con CONJUNTO_PRINCIPAL='S_RAW_STD46', columnas_modelo(d) debe agregar
    std_Ia_46 y std_Ib_46 (ademas de PRED_COLS), con los MISMOS valores que
    v22_std_movil.construir_std_lookup (D-V3-057), calculados sobre el
    dataset completo."""
    import v22_std_movil
    from v4_comun import filas_de

    monkeypatch.setattr(config_v3, "CONJUNTO_PRINCIPAL", "S_RAW_STD46")
    monkeypatch.setattr(features_v3, "_STD46_LOOKUP", None)

    d = filas_de("val", "1").head(50)
    out = columnas_modelo(d)

    assert list(out.columns) == PRED_COLS + ["std_Ia_46", "std_Ib_46"]
    pd.testing.assert_frame_equal(out[PRED_COLS], d[PRED_COLS])

    lookup_esperado = v22_std_movil.construir_std_lookup(v22_std_movil.df, [46])
    idx = pd.MultiIndex.from_frame(d[["FDD", "row_id"]])
    esperado = lookup_esperado.loc[idx, ["std_Ia_46", "std_Ib_46"]]
    esperado.index = d.index
    pd.testing.assert_frame_equal(out[["std_Ia_46", "std_Ib_46"]], esperado)


def test_columnas_modelo_rechaza_valor_desconocido(monkeypatch):
    monkeypatch.setattr(config_v3, "CONJUNTO_PRINCIPAL", "ALGO_INVALIDO")
    from v4_comun import filas_de

    d = filas_de("train", "1").head(5)
    with pytest.raises(AssertionError):
        columnas_modelo(d)


def test_b0_b4_y_detectores_no_usan_columnas_modelo():
    """Los metodos de referencia B0-B4 (src/v4_referencias.py) y los
    detectores de una clase IF/OCSVM/PCA (src/v4_detectores.py) NUNCA deben
    llamar a columnas_modelo: siguen con sus propias variables (PRED_COLS/
    THERMAL_COLS), identicos entre outputs/v3/ y outputs/v3_std46/."""
    for nombre in ("v4_referencias.py", "v4_detectores.py"):
        ruta = os.path.join(ROOT, "src", nombre)
        with open(ruta, encoding="utf-8") as f:
            codigo = f.read()
        assert "columnas_modelo" not in codigo, (
            f"{nombre} no debe usar columnas_modelo (D-V3-059): son referencias/"
            f"detectores, deben quedar identicos entre outputs/v3/ y outputs/v3_std46/."
        )
