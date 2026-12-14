"""
V21 - Pruebas de la verificacion de sobreajuste en desarrollo (decision
D-V3-055).

Ejecucion: python -m pytest tests/test_v21_sobreajuste.py -v
"""

import os
import sys

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from v4_comun import filas_de, manifiesto  # noqa: E402
import v21_sobreajuste as v21  # noqa: E402


def test_no_se_usan_filas_del_bloque_final():
    """El bloque final (pliegue == 'final' en manifiesto_particiones.csv)
    nunca se usa: ni el train/val real de los 3 pliegues, ni el helper
    assert_no_bloque_final del propio script lo deja pasar."""
    final_ids = set(zip(
        manifiesto.loc[manifiesto["pliegue"] == "final", "clase"],
        manifiesto.loc[manifiesto["pliegue"] == "final", "row_id"],
    ))
    assert len(final_ids) > 0

    for p in ["1", "2", "3"]:
        for particion in ("train", "val"):
            df_part = filas_de(particion, p)
            usados = set(zip(df_part["FDD"], df_part["row_id"]))
            assert not (usados & final_ids)
            v21.assert_no_bloque_final(df_part)

    df_final = filas_de("test", "final")
    import pytest
    with pytest.raises(AssertionError):
        v21.assert_no_bloque_final(df_final)


def test_brecha_es_exactamente_train_menos_val():
    """brecha_T3 = macro_f1_T3_train - macro_f1_T3_val, en cada fila de
    v21_sobreajuste_pliegues.csv (se construye con una sola configuracion
    pequena, sin leer el CSV de 58 configuraciones completo, para que la
    prueba sea rapida)."""
    configuraciones = pd.DataFrame([
        {"modelo": "RF", "parametros": "{'max_depth': 5, 'min_samples_leaf': 20, 'max_features': 'sqrt'}"},
    ])
    df_pliegues, df_resumen = v21.evaluar_sobreajuste(configuraciones)

    assert len(df_pliegues) == 3
    diferencia = df_pliegues["brecha_T3"] - (df_pliegues["macro_f1_T3_train"] - df_pliegues["macro_f1_T3_val"])
    assert (diferencia.abs() < 1e-12).all()

    assert len(df_resumen) == 1
    fila = df_resumen.iloc[0]
    assert abs(fila["brecha_T3_prom"] - df_pliegues["brecha_T3"].mean()) < 1e-12
    assert abs(fila["brecha_T3_min"] - df_pliegues["brecha_T3"].min()) < 1e-12
    assert abs(fila["brecha_T3_max"] - df_pliegues["brecha_T3"].max()) < 1e-12
