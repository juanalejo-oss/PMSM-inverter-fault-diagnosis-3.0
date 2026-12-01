"""
V2 PASO 4 - Pruebas del manifiesto de particiones (protocolo_v3.md Sec. 3.2).

Ejecucion: python -m pytest tests/test_particiones_v3.py -v
"""

import os
import sys

import pandas as pd
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from config_v3 import OUT_V3, DATASET_V3_CSV, CLASS_ORDER  # noqa: E402

with open(os.path.join(OUT_V3, "tables", "v2_g_elegido.txt")) as _f:
    G_ELEGIDO = int(_f.readline().strip())


@pytest.fixture(scope="module")
def manifiesto():
    m = pd.read_csv(os.path.join(OUT_V3, "manifiesto_particiones.csv"))
    m["pliegue"] = m["pliegue"].astype(str)
    return m


@pytest.fixture(scope="module")
def dataset_v3():
    return pd.read_csv(DATASET_V3_CSV)


def test_ningun_row_id_en_dos_particiones_del_mismo_pliegue(manifiesto):
    for (cls, pliegue), g in manifiesto.groupby(["clase", "pliegue"]):
        assert not g["row_id"].duplicated().any(), (
            f"{cls} pliegue {pliegue}: row_id repetido dentro del mismo pliegue"
        )


@pytest.mark.parametrize("pliegue", ["1", "2", "3"])
def test_validacion_posterior_al_entrenamiento_en_t_s(manifiesto, dataset_v3, pliegue):
    t_s_por_row = dataset_v3.set_index(["FDD", "row_id"])["t_s"]
    for cls in CLASS_ORDER:
        m_cls = manifiesto[(manifiesto["clase"] == cls) & (manifiesto["pliegue"] == pliegue)]
        train_ids = m_cls[m_cls["particion"] == "train"]["row_id"]
        val_ids = m_cls[m_cls["particion"] == "val"]["row_id"]
        if len(train_ids) == 0 or len(val_ids) == 0:
            continue
        t_train_max = t_s_por_row.loc[[(cls, r) for r in train_ids]].max()
        t_val_min = t_s_por_row.loc[[(cls, r) for r in val_ids]].min()
        assert t_val_min > t_train_max, (
            f"{cls} pliegue {pliegue}: validation (t_s_min={t_val_min}) no es posterior "
            f"a train (t_s_max={t_train_max})"
        )


@pytest.mark.parametrize("pliegue", ["1", "2", "3"])
def test_brecha_tiene_exactamente_G_filas(manifiesto, pliegue):
    for cls in CLASS_ORDER:
        n_gap = int(((manifiesto["clase"] == cls) & (manifiesto["pliegue"] == pliegue)
                      & (manifiesto["particion"] == "gap")).sum())
        assert n_gap == G_ELEGIDO, f"{cls} pliegue {pliegue}: gap tiene {n_gap} filas, se esperaban {G_ELEGIDO}"


def test_brecha_final_tiene_exactamente_G_filas(manifiesto):
    for cls in CLASS_ORDER:
        n_gap = int(((manifiesto["clase"] == cls) & (manifiesto["pliegue"] == "final")
                      & (manifiesto["particion"] == "dev_gap")).sum())
        assert n_gap == G_ELEGIDO, f"{cls}: dev_gap final tiene {n_gap} filas, se esperaban {G_ELEGIDO}"


def test_bloque_de_prueba_unico_y_no_varia_por_pliegue(manifiesto):
    """El bloque de prueba se guarda una sola vez (pliegue='final'), no uno
    por pliegue: por construccion es identico para los 3 pliegues."""
    for cls in CLASS_ORDER:
        n_test_entries = int(((manifiesto["clase"] == cls) & (manifiesto["particion"] == "test")).sum())
        n_test_pliegues = manifiesto[(manifiesto["clase"] == cls) & (manifiesto["particion"] == "test")]["pliegue"].nunique()
        assert n_test_pliegues == 1, f"{cls}: el bloque de prueba aparece en mas de un pliegue"
        assert n_test_entries > 0


def test_sumas_cuadran_por_clase(manifiesto, dataset_v3):
    for cls in CLASS_ORDER:
        n_total = int((dataset_v3["FDD"] == cls).sum())
        m_cls = manifiesto[manifiesto["clase"] == cls]
        n_pliegue3 = int((m_cls["pliegue"] == "3").sum())
        n_final = int((m_cls["pliegue"] == "final").sum())
        assert n_pliegue3 + n_final == n_total, (
            f"{cls}: pliegue3({n_pliegue3}) + final({n_final}) != total({n_total})"
        )
