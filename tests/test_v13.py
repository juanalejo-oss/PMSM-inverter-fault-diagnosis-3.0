"""
V13 - Pruebas de las tablas y figuras de OE1 (protocolo_v3.md, D-V3-037).

Ejecucion: python -m pytest tests/test_v13.py -v
"""

import hashlib
import os
import sys

import pandas as pd
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from config_v3 import OUT_V3, OUT_V3_TABLES  # noqa: E402

TAB_OE1 = os.path.join(OUT_V3_TABLES, "oe1")


@pytest.fixture(scope="module")
def t3():
    return pd.read_csv(os.path.join(TAB_OE1, "oe1_t3_auditoria_corridas.csv"))


@pytest.fixture(scope="module")
def t4():
    return pd.read_csv(os.path.join(TAB_OE1, "oe1_t4_descriptivos_72.csv"))


@pytest.fixture(scope="module")
def t5():
    return pd.read_csv(os.path.join(TAB_OE1, "oe1_t5_dependencia.csv"))


@pytest.fixture(scope="module")
def t5b():
    return pd.read_csv(os.path.join(TAB_OE1, "oe1_t5b_termica_por_corrida.csv"))


@pytest.fixture(scope="module")
def manifiesto_previo():
    """Manifiesto de hashes de outputs/v3/ registrado ANTES de V13 (D-V3-036):
    ninguno de esos 198 archivos debe cambiar al agregar V13."""
    return pd.read_csv(os.path.join(OUT_V3_TABLES, "v10_manifiesto_resultados.csv"))


def test_t3_nueve_corridas_10892_filas(t3):
    assert len(t3) == 9, f"oe1_t3 deberia tener 9 filas (una por corrida), tiene {len(t3)}"
    assert int(t3.filas_retenidas.sum()) == 10892, (
        f"filas_retenidas deberia sumar 10892, suma {int(t3.filas_retenidas.sum())}"
    )
    assert (t3.filas_retenidas == t3.lineas_archivo_original).all()


def test_t4_72_combinaciones_canal_clase(t4):
    assert len(t4) == 72, f"oe1_t4 deberia tener 72 filas (9 clases x 8 canales), tiene {len(t4)}"
    for canal, grupo in t4.groupby("canal"):
        assert int(grupo.N.sum()) == 10892, (
            f"Para el canal {canal}, la suma de N por clase deberia ser 10892, es {int(grupo.N.sum())}"
        )


def test_t5_72_combinaciones_canal_clase(t5):
    assert len(t5) == 72, f"oe1_t5 deberia tener 72 filas (9 clases x 8 canales), tiene {len(t5)}"
    assert set(t5.decorrelado_en_G50.unique()) <= {"si", "no"}


def test_t5b_nueve_corridas(t5b):
    assert len(t5b) == 9, f"oe1_t5b deberia tener 9 filas (una por corrida), tiene {len(t5b)}"
    # La primera corrida en orden cronologico no tiene corrida anterior.
    assert t5b.pausa_desde_corrida_anterior_s.isna().sum() == 1
    assert t5b.pausa_desde_corrida_anterior_s.dropna().gt(0).all()


def test_salidas_previas_de_outputs_v3_sin_cambios(manifiesto_previo):
    """V13 solo agrega archivos nuevos (tables/figures/latex/oe1/, RESUMEN_V13.md);
    ningun archivo ya presente en el manifiesto de D-V3-036 debe cambiar de hash.

    tables/v10_manifiesto_resultados.csv se excluye por ser autorreferente: el
    hash que guarda de si mismo es el que tenia ANTES de escribirse esa misma
    fila, asi que nunca puede coincidir con su propio contenido en disco; esto
    no indica ningun cambio real y es independiente de V13.
    """
    AUTORREFERENTE = {"tables/v10_manifiesto_resultados.csv"}
    cambiados, faltantes = [], []
    for _, fila in manifiesto_previo.iterrows():
        if fila["archivo"] in AUTORREFERENTE:
            continue
        ruta = os.path.join(OUT_V3, fila["archivo"])
        if not os.path.exists(ruta):
            faltantes.append(fila["archivo"])
            continue
        h = hashlib.sha256()
        with open(ruta, "rb") as f:
            for bloque in iter(lambda: f.read(1 << 20), b""):
                h.update(bloque)
        if h.hexdigest() != fila["sha256"]:
            cambiados.append(fila["archivo"])
    assert not faltantes, f"Archivos del manifiesto previo que ya no existen: {faltantes}"
    assert not cambiados, f"Archivos del manifiesto previo con hash distinto: {cambiados}"
