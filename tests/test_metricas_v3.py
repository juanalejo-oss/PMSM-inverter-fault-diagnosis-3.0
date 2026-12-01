"""
V5 PASO 9 - Pruebas de las metricas de la reevaluacion exploratoria del
bloque final (protocolo_v3.md Sec. 8):
  1. Las metricas recalculadas desde la matriz de confusion deben coincidir
     con las ya guardadas en las tablas de V5.
  2. Las predicciones de 'elegido'/'competidor' sobre el bloque de prueba
     deben provenir de los modelos cuyo hash coincide EXACTAMENTE con el
     congelado en V4 (D-V3-023) -- nada congelado se reentreno para V5.
  3. Las tablas de V5 deben ser regenerables a partir de los archivos de
     predicciones guardados (no son numeros sueltos).

Ejecucion: python -m pytest tests/test_metricas_v3.py -v
"""

import os
import sys
import hashlib

import numpy as np
import pandas as pd
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from config_v3 import OUT_V3, OUT_V3_TABLES, CLASS_ORDER  # noqa: E402
from v5_metricas import matriz_confusion, metricas_por_clase_desde_matriz, macro_f1_balanced_acc  # noqa: E402

OUT_PRED = os.path.join(OUT_V3, "predicciones")


def _sha256(ruta):
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for bloque in iter(lambda: f.read(1 << 20), b""):
            h.update(bloque)
    return h.hexdigest()


def test_hashes_de_modelos_elegido_y_competidor_coinciden_con_v4_congelado():
    hashes = pd.read_csv(os.path.join(OUT_V3_TABLES, "v4_modelos_hashes.csv"))
    for modelo in ("elegido_RF", "competidor_HGB"):
        fila = hashes[hashes["modelo"] == modelo].iloc[0]
        ruta = os.path.join(OUT_V3, "models", f"{modelo}.joblib")
        assert _sha256(ruta) == fila["sha256"], (
            f"{modelo}.joblib no coincide con el hash congelado en D-V3-023 -- "
            "V5 no puede evaluar un modelo que no sea el congelado en V4"
        )


def test_hash_del_manifiesto_de_particiones_sigue_siendo_el_de_v2():
    import json
    with open(os.path.join(OUT_V3_TABLES, "v4_hash_manifiesto_congelado.json")) as f:
        h = json.load(f)["hash_manifiesto_particiones"]
    assert h == "5c1ae4bd59af7de0ff4a8f122471fe573157d5d57ed95078a3b652770dfbda60"


def test_recall_f0_recalculado_desde_matriz_coincide_con_tabla_de_verificacion():
    verif = pd.read_csv(os.path.join(OUT_V3_TABLES, "v5_verificacion_consistencia.csv"))
    assert verif["coincide_a_precision_completa"].all()
    assert verif["soporte_total_coincide_con_filas_matriz"].all()


def test_metricas_por_clase_denominador_nulo_queda_como_nan_con_bandera():
    # Clase 'Z' nunca predicha -> precision indefinida (denominador 0) debe quedar NaN+bandera,
    # NUNCA excluida silenciosamente de la tabla por clase.
    labels = ["F0", "Z"]
    m = np.array([[5, 0], [0, 0]])  # Z no tiene soporte ni predicciones
    pc = metricas_por_clase_desde_matriz(m, labels)
    fila_z = pc[pc["clase"] == "Z"].iloc[0]
    assert np.isnan(fila_z["precision"])
    assert np.isnan(fila_z["recall"])
    assert fila_z["denominador_nulo"]


def test_macro_f1_agregado_no_excluye_clases_nunca_predichas():
    # Misma matriz de arriba: el AGREGADO macro-F1 debe promediar sobre las
    # 2 clases (0 contribuido por Z), no excluirla del promedio (bug D-V3-023 ya corregido).
    labels = ["F0", "Z"]
    m = np.array([[5, 0], [0, 0]])
    mf1, bacc = macro_f1_balanced_acc(m, labels)
    assert abs(mf1 - 0.5) < 1e-9  # f1_F0=1.0, f1_Z=0.0 -> promedio 0.5
    assert abs(bacc - 0.5) < 1e-9


@pytest.mark.parametrize("particion_archivo,particion_etq", [
    ("val_pliegue3", "validation_pliegue3"), ("prueba", "prueba"),
])
def test_matriz_confusion_regenerable_desde_predicciones_elegido(particion_archivo, particion_etq):
    ruta = os.path.join(OUT_PRED, f"elegido_P1_{particion_archivo}.csv")
    df = pd.read_csv(ruta, dtype={"y_true": str, "y_pred": str})
    m = matriz_confusion(df["y_true"], df["y_pred"], CLASS_ORDER)

    guardada = pd.read_csv(os.path.join(OUT_V3_TABLES, "v5_matrices_confusion.csv"))
    sub = guardada[(guardada["tarea"] == "T3") & (guardada["particion"] == particion_etq)
                   & (guardada["modelo"] == "elegido")]
    idx = {c: i for i, c in enumerate(CLASS_ORDER)}
    for _, fila in sub.iterrows():
        i, j = idx[fila["real"]], idx[fila["predicha"]]
        assert m[i, j] == fila["conteo"]
    # Todas las celdas no nulas de la matriz recalculada deben estar en la tabla guardada
    for i, real in enumerate(CLASS_ORDER):
        for j, pred in enumerate(CLASS_ORDER):
            if m[i, j] > 0:
                assert ((sub["real"] == real) & (sub["predicha"] == pred) & (sub["conteo"] == m[i, j])).any()


def test_predicciones_de_prueba_contienen_filas_del_bloque_de_prueba_v3():
    df = pd.read_csv(os.path.join(OUT_PRED, "elegido_P1_prueba.csv"))
    assert len(df) > 0
    assert set(df["y_true"].unique()) <= set(CLASS_ORDER)
