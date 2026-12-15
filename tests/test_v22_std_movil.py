"""
V22 - Pruebas de la desviacion estandar movil causal de las corrientes
(D-V3-057): no cruza discontinuidades, es causal, y no usa el bloque final.

Ejecucion: python -m pytest tests/test_v22_std_movil.py -v
"""
import os
import sys

import numpy as np
import pandas as pd
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from v22_std_movil import std_movil_causal  # noqa: E402


def _dataset_sintetico(valores, discontinuidad=None, row_id=None, run_id="X"):
    n = len(valores)
    row_id = row_id if row_id is not None else list(range(1, n + 1))
    discontinuidad = discontinuidad if discontinuidad is not None else [False] * n
    return pd.DataFrame({
        "run_id": [run_id] * n, "row_id": row_id,
        "Ia": valores, "discontinuidad": discontinuidad,
    })


def test_std_movil_no_cruza_discontinuidad():
    """Una discontinuidad marcada a mitad de una corrida (sin salto de
    row_id) debe abrir un sub-segmento nuevo: la ventana no debe mezclar
    datos de antes y despues de ella."""
    w = 5
    antes = [1.0, 1.0, 1.0, 1.0, 1.0, 1.0]
    despues = [100.0, 100.0, 100.0, 100.0, 100.0, 100.0]
    valores = antes + despues
    disc = [False] * len(antes) + [False] * len(despues)
    disc[len(antes)] = True  # primera fila de "despues" marca la discontinuidad
    d = _dataset_sintetico(valores, discontinuidad=disc)

    out = std_movil_causal(d, "Ia", w)

    # Las primeras w-1 filas de CADA sub-segmento (antes y despues) deben
    # quedar en NaN; si la ventana cruzara la discontinuidad, la fila justo
    # despues de ella (indice len(antes)+w-1 en una ventana que NO respeta
    # el corte) tendria un valor de std distinto de 0 por mezclar 1.0 y 100.0
    # ya desde antes; aqui, en el sub-segmento "despues" (todo 100.0), el
    # valor valido debe ser std=0 (sin mezcla con "antes").
    idx_primera_valida_despues = len(antes) + (w - 1)
    assert out.iloc[idx_primera_valida_despues] == pytest.approx(0.0, abs=1e-9)
    # Las primeras w-1 filas de "despues" (su propio sub-segmento) son NaN.
    for i in range(len(antes), len(antes) + w - 1):
        assert np.isnan(out.iloc[i])


def test_std_movil_es_causal():
    """Cambiar valores FUTUROS (filas posteriores) no debe cambiar el valor
    ya calculado en una fila anterior: la ventana solo mira hacia atras."""
    w = 4
    base = [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0]
    d1 = _dataset_sintetico(base)
    modificado = base.copy()
    modificado[-1] = 999.0  # cambia solo la ULTIMA fila
    d2 = _dataset_sintetico(modificado)

    out1 = std_movil_causal(d1, "Ia", w)
    out2 = std_movil_causal(d2, "Ia", w)

    # Todas las filas EXCEPTO la ultima (cuya ventana [fila-w+1 .. fila]
    # ahora incluye el valor modificado) deben ser identicas.
    pd.testing.assert_series_equal(
        out1.iloc[:-1].reset_index(drop=True), out2.iloc[:-1].reset_index(drop=True),
    )
    assert out1.iloc[-1] != out2.iloc[-1]


def test_no_se_usan_filas_del_bloque_final():
    """filas_de("train"/"val", pliegue) -- usadas por V22 para entrenar y
    evaluar -- nunca devuelven una fila cuyo pliegue en el manifiesto sea
    "final" (el bloque de prueba nunca se carga)."""
    from v4_comun import filas_de, manifiesto

    manifiesto_final_idx = set(
        zip(manifiesto.loc[manifiesto.pliegue == "final", "clase"],
            manifiesto.loc[manifiesto.pliegue == "final", "row_id"])
    )
    for p in ("1", "2", "3"):
        train = filas_de("train", p)
        val = filas_de("val", p)
        usados = set(train.index) | set(val.index)
        interseccion = usados & manifiesto_final_idx
        assert not interseccion, (
            f"filas_de(pliegue={p}) devolvio filas del bloque final: {interseccion}"
        )
