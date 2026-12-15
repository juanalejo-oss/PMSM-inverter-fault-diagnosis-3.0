"""
D-V3-022 - Prueba de la regla de seleccion (protocolo_v3.md Sec. 5.3):
comparacion LIDER contra SEGUNDA unicamente, nunca una cascada/banda sobre
todo el universo de configuraciones.

Ejecucion: python -m pytest tests/test_seleccion_v3.py -v
"""

import os
import sys

import pandas as pd
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from v4_seleccion import aplicar_regla_seleccion  # noqa: E402


def _config(modelo, macro_f1_T3, std_macro_f1_T3, FAR_T1, fit_time_s, recall_falla_T1=0.99, complejidad=1.0):
    return {"modelo": modelo, "parametros": "{}", "macro_f1_T3": macro_f1_T3,
            "std_macro_f1_T3": std_macro_f1_T3, "FAR_T1": FAR_T1, "fit_time_s": fit_time_s,
            "recall_falla_T1": recall_falla_T1, "complejidad": complejidad}


def test_lider_gana_cuando_la_diferencia_con_la_segunda_supera_el_margen():
    # Lider: macro_f1=0.90, std=0.01. Segunda: macro_f1=0.85 (diff=0.05 > 0.01 -> NO empatan)
    df = pd.DataFrame([
        _config("A", 0.90, 0.01, FAR_T1=0.05, fit_time_s=1.0),
        _config("B", 0.85, 0.02, FAR_T1=0.01, fit_time_s=0.5),  # menor FAR, pero NO esta dentro del margen
        _config("C", 0.40, 0.01, FAR_T1=0.09, fit_time_s=0.1),  # muy lejos, nunca deberia importar
    ])
    campeon, ordenado, _ = aplicar_regla_seleccion(df)
    assert campeon["modelo"] == "A", "El lider debe ganar cuando la diferencia con la segunda supera su margen"


def test_segunda_gana_por_menor_far_dentro_del_margen():
    # Lider: macro_f1=0.900, std=0.01. Segunda: macro_f1=0.895 (diff=0.005 < 0.01 -> empatan)
    # Segunda tiene menor FAR -> debe ganar la segunda.
    df = pd.DataFrame([
        _config("A", 0.900, 0.01, FAR_T1=0.05, fit_time_s=1.0),
        _config("B", 0.895, 0.02, FAR_T1=0.02, fit_time_s=0.5),
    ])
    campeon, ordenado, _ = aplicar_regla_seleccion(df)
    assert campeon["modelo"] == "B", "Dentro del margen, debe ganar la de menor FAR (la segunda en este caso)"


def test_lider_gana_el_empate_si_su_far_ya_es_menor():
    # Mismo margen que arriba, pero ahora el LIDER tiene menor FAR: debe quedarse como campeon.
    df = pd.DataFrame([
        _config("A", 0.900, 0.01, FAR_T1=0.02, fit_time_s=1.0),
        _config("B", 0.895, 0.02, FAR_T1=0.05, fit_time_s=0.5),
    ])
    campeon, ordenado, _ = aplicar_regla_seleccion(df)
    assert campeon["modelo"] == "A"


def test_desempate_por_complejidad_si_far_empata():
    """D-V3-059 (bis): el ultimo desempate ya no es fit_time_s (no
    reproducible entre maquinas), sino la de menor complejidad (numero
    medio de hojas/coeficientes/vectores de soporte)."""
    df = pd.DataFrame([
        _config("A", 0.900, 0.01, FAR_T1=0.03, fit_time_s=0.1, complejidad=50.0),
        _config("B", 0.895, 0.02, FAR_T1=0.03, fit_time_s=9.0, complejidad=10.0),  # mismo FAR, menos compleja
    ])
    campeon, ordenado, _ = aplicar_regla_seleccion(df)
    assert campeon["modelo"] == "B"


def test_una_tercera_configuracion_lejana_nunca_participa_en_el_desempate():
    """La regla compara SOLO lider vs segunda; una tercera configuracion con
    FAR aun menor que ambas NUNCA debe ganar (a diferencia de la cascada
    anterior, que si la dejaba competir)."""
    df = pd.DataFrame([
        _config("A", 0.900, 0.01, FAR_T1=0.05, fit_time_s=1.0),
        _config("B", 0.895, 0.02, FAR_T1=0.04, fit_time_s=0.5),
        _config("C", 0.890, 0.01, FAR_T1=0.001, fit_time_s=0.1),  # FAR minimo de los 3
    ])
    campeon, ordenado, _ = aplicar_regla_seleccion(df)
    assert campeon["modelo"] in ("A", "B"), (
        "C nunca deberia poder ganar: la regla solo compara lider vs segunda, no toda la lista"
    )


def test_resultado_real_randomforest_gana_a_histgradientboosting():
    """Reproduce el caso real de v4_busqueda_completa.csv: RF lider
    (0.9811, FAR 1.77%) vs su segunda (RF, 0.9807, FAR 1.83%) -> RF gana
    porque ya tiene menor FAR dentro del margen."""
    import os
    from config_v3 import OUT_V3_TABLES
    df = pd.read_csv(os.path.join(OUT_V3_TABLES, "v4_busqueda_completa.csv"))
    campeon, ordenado, restriccion_cumplida = aplicar_regla_seleccion(df)
    assert restriccion_cumplida
    assert campeon["modelo"] == "RF"
    assert campeon["parametros"] == "{'max_depth': None, 'min_samples_leaf': 1, 'max_features': 'sqrt'}"
