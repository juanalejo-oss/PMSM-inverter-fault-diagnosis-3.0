"""
V4 PASO 9 - Pruebas de modelos, umbral empirico y ponderacion
(protocolo_v3.md Sec. 5, 6.2).

Ejecucion: python -m pytest tests/test_modelos_v3.py -v
"""

import os
import sys

import numpy as np
import pandas as pd
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from config_v3 import OUT_V3, OUT_V3_TABLES  # noqa: E402
from v4_comun import pesos_clase, obtener_factory  # noqa: E402
from v4_detectores import umbral_empirico  # noqa: E402


@pytest.fixture(scope="module")
def manifiesto():
    m = pd.read_csv(os.path.join(OUT_V3, "manifiesto_particiones.csv"))
    m["pliegue"] = m["pliegue"].astype(str)
    return m


def test_ningun_row_id_de_prueba_usado_en_desarrollo(manifiesto):
    test_ids = set(zip(
        manifiesto.loc[manifiesto["particion"] == "test", "clase"],
        manifiesto.loc[manifiesto["particion"] == "test", "row_id"],
    ))
    desarrollo = manifiesto[manifiesto["particion"].isin(["train", "val", "gap"])]
    desarrollo_ids = set(zip(desarrollo["clase"], desarrollo["row_id"]))
    interseccion = test_ids & desarrollo_ids
    assert not interseccion, (
        f"{len(interseccion)} fila(s) del bloque de prueba aparecen tambien en "
        "train/val/gap de desarrollo"
    )


def test_umbral_empirico_far_le_5_en_caso_normal():
    rng = np.random.default_rng(0)
    scores = rng.normal(size=1000)
    t, N0, m, empates, far = umbral_empirico(scores)
    assert far <= 0.05 + 1e-9
    assert N0 == 1000
    assert m == 50


def test_umbral_empirico_far_le_5_con_empates_artificiales():
    # 500 valores distintos + 40 EMPATES exactamente en el percentil 95
    base = np.linspace(0, 1, 460)
    empates = np.full(40, 0.95)
    scores = np.concatenate([base, empates])
    t, N0, m, n_empates, far = umbral_empirico(scores)
    assert n_empates >= 1, "El caso de prueba no genero empates en el umbral"
    assert far <= 0.05 + 1e-9, (
        f"FAR={far} > 5% con empates artificiales: la regla de desigualdad "
        "estricta (#{s_F0 > t} <= m) debe seguir cumpliendose"
    )


def test_pesos_clase_suman_n_train():
    y = pd.Series(["F0"] * 100 + ["F1"] * 20 + ["F2"] * 5)
    w = pesos_clase(y)
    total = sum((y == c).sum() * w[c] for c in w)
    assert total == pytest.approx(len(y), rel=1e-6)


@pytest.mark.parametrize("familia,params", [
    ("LR", {"C": 1}), ("RF", {"max_depth": None, "min_samples_leaf": 1, "max_features": "sqrt"}),
    ("HGB", {"learning_rate": 0.1, "max_leaf_nodes": 31, "min_samples_leaf": 20,
              "l2_regularization": 0, "max_iter": 300}),
    ("SVM", {"C": 10, "gamma": 0.1}),
])
def test_sin_doble_ponderacion_class_weight_no_configurado(familia, params):
    estimador = obtener_factory(familia, params)()
    parametros_estimador = estimador.get_params()
    if "class_weight" in parametros_estimador:
        assert parametros_estimador["class_weight"] is None, (
            f"{familia}: class_weight configurado ademas de sample_weight "
            "(doble ponderacion)"
        )


def test_hgb_sin_parada_temprana():
    estimador = obtener_factory("HGB", {"learning_rate": 0.1, "max_leaf_nodes": 31,
                                          "min_samples_leaf": 20, "l2_regularization": 0, "max_iter": 300})()
    assert estimador.get_params()["early_stopping"] is False

    n_iter_df = pd.read_csv(os.path.join(OUT_V3_TABLES, "v4_hgb_n_iter.csv"))
    assert n_iter_df["sin_particion_interna"].all(), (
        "Algun HGB tuvo n_iter_ distinto de max_iter: hubo particion interna pese a early_stopping=False"
    )
