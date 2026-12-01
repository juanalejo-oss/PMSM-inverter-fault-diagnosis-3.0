"""
V8 PASO 3 - Pruebas unitarias del umbral empirico (protocolo_v3.md Sec.
6.2) con enfasis en empates artificiales y en el operador estricto ">".
Complementa (sin duplicar) tests/test_modelos_v3.py::
test_umbral_empirico_far_le_5_con_empates_artificiales.

Ejecucion: python -m pytest tests/test_umbral_v3.py -v
"""

import os
import sys
import json

import numpy as np
import pandas as pd
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from v4_detectores import umbral_empirico  # noqa: E402


def test_operador_estricto_mayor_no_igual_mayor_o_igual():
    """Con empates exactamente en t, el operador debe ser '>' (estricto):
    las filas EMPATADAS con t no cuentan como falsa alarma. Si la regla
    usara '>=' en este caso, la FAR resultante excederia el objetivo."""
    base = np.linspace(0, 1, 90)  # 90 valores distintos
    empates_en_t = np.full(10, 0.95)  # 10 empates justo en el percentil alto
    scores = np.concatenate([base, empates_en_t])
    N0 = len(scores)  # 100
    t, N0_out, m, n_empates, far = umbral_empirico(scores)
    assert N0_out == N0 and m == 5  # floor(0.05*100)
    assert n_empates == 10, "Los 10 empates artificiales no se contaron correctamente"
    far_con_mayor_estricto = float(np.sum(scores > t) / N0)
    far_con_mayor_o_igual = float(np.sum(scores >= t) / N0)
    assert far == pytest.approx(far_con_mayor_estricto)
    assert far <= 0.05 + 1e-9
    assert far_con_mayor_o_igual > far_con_mayor_estricto, (
        "El caso de prueba no distingue '>' de '>=': se esperaba que incluir "
        "los empates como falsa alarma diera una FAR mayor"
    )


def test_empates_mayoria_del_vector_no_rompe_el_estadistico_de_orden():
    """Caso extremo: la mayoria de los valores estan empatados en un unico
    numero. t debe seguir siendo ese valor, y el conteo de empates debe
    coincidir exactamente con las ocurrencias de ese valor."""
    scores = np.concatenate([np.full(95, 0.5), np.linspace(0.6, 1.0, 5)])
    t, N0, m, n_empates, far = umbral_empirico(scores)
    assert t == 0.5
    assert n_empates == 95
    assert far <= 0.05 + 1e-9


def test_umbral_a_precision_completa_sin_redondeo():
    """t debe ser EXACTAMENTE uno de los valores de entrada (estadistico de
    orden), a precision completa de punto flotante -- nunca redondeado."""
    rng = np.random.default_rng(7)
    scores = rng.random(237)  # floats de precision completa, sin redondear
    t, N0, m, n_empates, far = umbral_empirico(scores)
    assert t in scores, "t no corresponde exactamente a un valor de entrada (se redondeo o se interpolo)"
    assert far <= 0.05 + 1e-9


def test_p2_elegido_competidor_reproduce_v5_umbrales_p2():
    """El umbral P2 recalculado aqui (F0 de validacion-pliegue3) debe
    coincidir EXACTAMENTE con el ya fijado en V5 (v5_umbrales_p2.json),
    confirmando que no se recalibro nada nuevo en V8."""
    sys.path.insert(0, os.path.join(ROOT, "src"))
    from v4_comun import filas_de
    from config_v3 import OUT_V3_TABLES

    with open(os.path.join(OUT_V3_TABLES, "v5_umbrales_p2.json")) as f:
        umbrales_v5 = json.load(f)

    val3 = filas_de("val", "3")
    f0_mask = (val3["FDD"] == "F0").to_numpy()
    for modelo in ["elegido", "competidor"]:
        pred = pd.read_csv(os.path.join(ROOT, "outputs", "v3", "predicciones", f"{modelo}_P1_val_pliegue3.csv"))
        score = pred["score_fault"].to_numpy()
        t, *_ = umbral_empirico(score[f0_mask])
        assert t == pytest.approx(umbrales_v5[modelo], abs=1e-9), (
            f"El umbral P2 recalculado para {modelo} no coincide con el fijado en V5"
        )
