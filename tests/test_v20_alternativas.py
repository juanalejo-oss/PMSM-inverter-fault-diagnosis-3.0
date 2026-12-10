"""
V20 - Pruebas de las alternativas a la dependencia del nivel termico
absoluto (decision D-V3-052).

Ejecucion: python -m pytest tests/test_v20_alternativas.py -v
"""

import os
import sys

import pandas as pd
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from v4_comun import filas_de, manifiesto  # noqa: E402
import v20_alternativas_termicas as v20  # noqa: E402


def test_b_calculado_solo_con_primeras_b_filas_y_en_entrenamiento():
    """b_i se calcula solo con las primeras B filas de la corrida (row_id<=B,
    train del pliegue 1), y esas filas estan en el entrenamiento de los 3
    pliegues (verificado de forma independiente al assert interno de V20)."""
    B = v20.B
    b_por_clase = v20.calcular_b_por_clase(B)

    train1 = filas_de("train", "1")
    primeras = train1[train1["row_id"] <= B]
    for canal in v20.THERMAL_COLS:
        esperado = primeras.groupby(primeras["FDD"].to_numpy())[canal].median()
        for clase, valor in esperado.items():
            assert abs(b_por_clase[canal][clase] - valor) < 1e-12

    for p in ["1", "2", "3"]:
        train_p = filas_de("train", p)
        for clase in esperado.index:
            presentes = set(train_p.loc[train_p["FDD"] == clase, "row_id"])
            assert set(range(1, B + 1)) <= presentes, (
                f"Las primeras {B} filas de {clase} no estan todas en el entrenamiento del pliegue {p}"
            )


def test_toda_la_corrida_deja_deltaT_igual_bajo_desplazamiento_comun():
    """Con aplicacion='toda_la_corrida', un desplazamiento termico comun
    (mismo delta en T1,T2,T3, val y referencia) deja DeltaT_i exactamente
    igual, porque b_i se desplaza en la misma cantidad que T_i (salvo que
    el recorte a [0,1023] intervenga)."""
    B = v20.B
    b_por_clase = v20.calcular_b_por_clase(B)
    train3 = filas_de("train", "3")
    val3 = filas_de("val", "3")
    primeras_train3 = train3[train3["row_id"] <= B]

    delta = 5  # pequeno, para no saturar en [0,1023] y poder comparar exacto
    canales = v20.THERMAL_COLS
    perturbar_fn = lambda X: v20._perturbar_comun(X, delta)  # noqa: E731

    X_val_original = val3[["Ia", "Ib", "VDC", "IDC", "VD"] + v20.THERMAL_COLS].copy()
    X_val_original["FDD"] = val3["FDD"].to_numpy()
    deltaT_original = v20._construir_x_tbase(X_val_original, b_por_clase)

    X_val_pert = perturbar_fn(val3[["Ia", "Ib", "VDC", "IDC", "VD"] + v20.THERMAL_COLS])
    X_val_pert_c, n_sat = v20.recortar(X_val_pert, canales)
    assert n_sat == 0, "delta=5 no deberia saturar; ajustar el delta de la prueba"
    X_val_pert_c["FDD"] = val3["FDD"].to_numpy()

    b_toda_la_corrida = v20._recalcular_b_referencia(primeras_train3, canales, perturbar_fn, b_por_clase)
    deltaT_toda_la_corrida = v20._construir_x_tbase(X_val_pert_c, b_toda_la_corrida)

    for i in range(1, 4):
        col = f"DeltaT{i}"
        assert (deltaT_original[col] - deltaT_toda_la_corrida[col]).abs().max() < 1e-9


def test_no_se_leen_filas_del_bloque_final():
    """El script nunca usa filas del bloque final (pliegue == 'final' en
    manifiesto_particiones.csv): se verifica contra la particion real de
    cada fila que V20 usa en desarrollo (train/val de los 3 pliegues)."""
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

    with pytest.raises(AssertionError):
        df_falso = filas_de("test", "final")
        v20.assert_no_bloque_final(df_falso)
