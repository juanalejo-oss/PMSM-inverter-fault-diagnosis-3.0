"""
V15 - Pruebas del analisis de OE1 (separabilidad, correlacion, tramos, ACF,
aliasing), protocolo_v3.md, D-V3-040.

Ejecucion: python -m pytest tests/test_v15.py -v
"""

import os
import sys

import numpy as np
import pandas as pd
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from config_v3 import CLASS_ORDER, OUT_V3, OUT_V3_TABLES, PRED_COLS  # noqa: E402

TAB_OE1 = os.path.join(OUT_V3_TABLES, "oe1")

# Conteos de la region de desarrollo (filas con row_id sin pliegue "final"
# en manifiesto_particiones.csv), registrados en D-V3-038 y reverificados
# aqui de forma independiente a partir del manifiesto.
_DEV_ESPERADO = {"F0": 3386, "F1": 503, "F2": 847, "F3": 275, "F4": 222,
                 "F5": 279, "F6": 633, "F7": 1338, "F8": 777}


@pytest.fixture(scope="module")
def manifiesto():
    m = pd.read_csv(os.path.join(OUT_V3, "manifiesto_particiones.csv"))
    m["pliegue"] = m["pliegue"].astype(str)
    return m


@pytest.fixture(scope="module")
def dev_por_clase_manifiesto(manifiesto):
    dev_ids = manifiesto.loc[manifiesto.pliegue != "final", ["clase", "row_id"]].drop_duplicates()
    return dev_ids.groupby("clase").size().to_dict()


@pytest.fixture(scope="module")
def auc():
    return pd.read_csv(os.path.join(TAB_OE1, "oe1_auc_pares.csv"))


@pytest.fixture(scope="module")
def correlaciones():
    return pd.read_csv(os.path.join(TAB_OE1, "oe1_correlaciones_pearson_spearman.csv"))


@pytest.fixture(scope="module")
def tramos():
    return pd.read_csv(os.path.join(TAB_OE1, "oe1_tramos_electricos.csv"))


@pytest.fixture(scope="module")
def aliasing():
    return pd.read_csv(os.path.join(TAB_OE1, "oe1_aliasing.csv"))


@pytest.fixture(scope="module")
def aliasing_mejor():
    return pd.read_csv(os.path.join(TAB_OE1, "oe1_aliasing_mejor_ajuste.csv"))


def test_dev_esperado_coincide_con_manifiesto(dev_por_clase_manifiesto):
    """Comprobacion independiente del diccionario fijo usado por las demas
    pruebas: debe coincidir con lo que el manifiesto dice hoy."""
    assert dev_por_clase_manifiesto == _DEV_ESPERADO


def test_auc_288_filas_y_valores_en_0_5_1(auc):
    assert len(auc) == 288, f"oe1_auc_pares deberia tener 288 filas (36 pares x 8 canales), tiene {len(auc)}"
    assert auc.auc_sim.between(0.5, 1.0 + 1e-9).all(), "Hay valores de auc_sim fuera de [0,5, 1]"
    assert set(auc.canal.unique()) == set(PRED_COLS)
    n_pares = len(set(zip(auc.clase_i, auc.clase_j)))
    assert n_pares == 36, f"Deberian ser 36 pares de clases distintos, hay {n_pares}"


def test_auc_ninguna_fila_del_bloque_final(auc, dev_por_clase_manifiesto):
    """n_i / n_j de cada fila deben coincidir con el tamano de la region de
    desarrollo de esa clase (no con el total de la clase, que incluiria el
    bloque final)."""
    for _, fila in auc.iterrows():
        assert fila.n_i == dev_por_clase_manifiesto[fila.clase_i], (
            f"{fila.clase_i}-{fila.clase_j} ({fila.canal}): n_i={fila.n_i}, "
            f"esperado {dev_por_clase_manifiesto[fila.clase_i]} (region de desarrollo)"
        )
        assert fila.n_j == dev_por_clase_manifiesto[fila.clase_j], (
            f"{fila.clase_i}-{fila.clase_j} ({fila.canal}): n_j={fila.n_j}, "
            f"esperado {dev_por_clase_manifiesto[fila.clase_j]} (region de desarrollo)"
        )


def test_correlaciones_20_matrices_simetricas_con_diagonal_1(correlaciones):
    grupos = correlaciones.groupby(["tipo", "alcance"])
    assert len(grupos) == 20, f"Deberian ser 20 matrices (2 tipos x 10 alcances), hay {len(grupos)}"
    for (tipo, alcance), g in grupos:
        mat = g.pivot(index="canal_a", columns="canal_b", values="r").reindex(index=PRED_COLS, columns=PRED_COLS)
        assert mat.shape == (8, 8), f"{tipo}/{alcance}: forma {mat.shape}, esperado (8, 8)"
        np.testing.assert_allclose(mat.to_numpy(), mat.to_numpy().T, atol=1e-9,
                                    err_msg=f"{tipo}/{alcance}: matriz no simetrica")
        np.testing.assert_allclose(np.diag(mat.to_numpy()), 1.0, atol=1e-9,
                                    err_msg=f"{tipo}/{alcance}: diagonal distinta de 1")


def test_correlaciones_ninguna_fila_del_bloque_final(correlaciones, dev_por_clase_manifiesto):
    n_total_dev = sum(dev_por_clase_manifiesto.values())
    n_global = correlaciones.loc[correlaciones.alcance == "global", "n_filas"].unique()
    assert list(n_global) == [n_total_dev], (
        f"n_filas de alcance='global' deberia ser {n_total_dev} (suma de la region de "
        f"desarrollo de las 9 clases), es {list(n_global)}"
    )
    for clase in CLASS_ORDER:
        n_clase = correlaciones.loc[correlaciones.alcance == clase, "n_filas"].unique()
        assert list(n_clase) == [dev_por_clase_manifiesto[clase]], (
            f"n_filas de alcance='{clase}' deberia ser {dev_por_clase_manifiesto[clase]}, es {list(n_clase)}"
        )


def test_tramos_135_filas(tramos):
    assert len(tramos) == 9 * 3 * 5, f"oe1_tramos_electricos deberia tener 135 filas, tiene {len(tramos)}"
    assert set(tramos.tercio.unique()) == {"inicial", "intermedio", "final"}
    assert set(tramos.clase.unique()) == set(CLASS_ORDER)


def test_aliasing_rejilla_225_filas(aliasing):
    """oe1_aliasing.csv (rejilla) se conserva solo como referencia desde
    D-V3-041; ya no elige una 'mejor' velocidad (no tiene es_mejor_ajuste)."""
    assert len(aliasing) == 225, f"oe1_aliasing deberia tener 225 filas (9 clases x 25 omegas), tiene {len(aliasing)}"
    assert "es_mejor_ajuste" not in aliasing.columns


def test_aliasing_dos_soluciones_analiticas_por_clase(aliasing_mejor):
    """D-V3-041: oe1_aliasing_mejor_ajuste.csv reporta las DOS soluciones
    analiticas (omega_menor, omega_mayor) por clase, sin elegir entre
    ellas, con una nota explicita; F0 lleva una nota distinta (periodo no
    representativo)."""
    assert len(aliasing_mejor) == 9, f"deberia tener 9 filas (una por clase), tiene {len(aliasing_mejor)}"
    assert set(aliasing_mejor.clase) == set(CLASS_ORDER)
    con_solucion = aliasing_mejor.dropna(subset=["omega_menor_rad_s", "omega_mayor_rad_s"])
    assert (con_solucion.omega_mayor_rad_s > con_solucion.omega_menor_rad_s).all(), (
        "omega_mayor deberia ser siempre mayor que omega_menor donde ambas existen"
    )
    nota_f0 = aliasing_mejor.loc[aliasing_mejor.clase == "F0", "nota"].iloc[0]
    assert "no representativo" in nota_f0
    otras_notas = aliasing_mejor.loc[aliasing_mejor.clase != "F0", "nota"].unique()
    assert list(otras_notas) == ["los datos no permiten elegir entre las dos; no se atribuye causa"]
