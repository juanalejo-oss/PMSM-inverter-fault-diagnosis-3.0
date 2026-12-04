"""
D-V3-045 - Pruebas del estimador SESGADO estandar de la ACF: numerador y
denominador normalizados por el mismo n (antes se dividia la suma cruzada
entre (n - h) y la varianza entre n, normalizacion distinta que podia dar
|rho(h)| > 1, imposible para una correlacion).

src/v2_acf_neff.py y src/v2_particiones.py son scripts de nivel superior
sin guarda `if __name__ == "__main__"` (recalculan y guardan tablas
completas al importarse, igual que documenta tests/test_v14_neff.py); se
prueban aqui a traves de sus copias guardadas -- src/v13_oe1_tablas.py
(_n_efectivo_protocolo) y src/v15_oe1_analisis.py (acf_curva), ambas
documentadas como "copiadas sin cambios"/"corregidas junto con el
original" -- y, para acf_sesgado (v2_particiones.py, sin copia guardada en
otro script), una copia local verbatim de la formula ya corregida.

Ejecucion: python -m pytest tests/test_v17_acf_sesgada.py -v
"""

import os
import sys

import numpy as np
import pandas as pd
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from v5_incertidumbre import acf_h1, longitud_bloque_por_clase  # noqa: E402
from v13_oe1_tablas import _n_efectivo_protocolo  # noqa: E402
from v15_oe1_analisis import acf_curva as acf_curva_v15  # noqa: E402

acf_curva = acf_curva_v15  # v2_acf_neff.py no se puede importar sin efectos secundarios
n_efectivo_protocolo = _n_efectivo_protocolo


def acf_sesgado(x, h):
    """Copia local verbatim de src/v2_particiones.py::acf_sesgado (D-V3-045),
    import directo no disponible por lo mismo que v2_acf_neff.py."""
    x = np.asarray(x, dtype=float)
    x = x - x.mean()
    n = len(x)
    if h >= n:
        return np.nan
    var0 = np.dot(x, x) / n
    if var0 == 0:
        return np.nan
    return float(np.dot(x[:-h], x[h:]) / (n * var0))

try:
    from statsmodels.tsa.stattools import acf as acf_statsmodels
    TIENE_STATSMODELS = True
except ImportError:
    TIENE_STATSMODELS = False


def rho_directa(x, h):
    """Formula directa del estimador sesgado estandar, independiente del
    codigo bajo prueba: ambas sumas normalizadas por n (equivalente a
    dividir la suma cruzada entre dot(x, x))."""
    x = np.asarray(x, dtype=float)
    x = x - x.mean()
    n = len(x)
    return float(np.dot(x[:-h], x[h:]) / np.dot(x, x))


RNG = np.random.default_rng(42)
SERIES_ALEATORIAS = [RNG.normal(size=n) for n in (20, 50, 137, 311)]


def _series_reales():
    from config_v3 import DATASET_V3_CSV, CLASS_ORDER, PRED_COLS
    df = pd.read_csv(DATASET_V3_CSV)
    series = []
    for cls in CLASS_ORDER[:3]:
        sub = df[df["FDD"] == cls].sort_values("row_id")
        for var in PRED_COLS[:2]:
            series.append(sub[var].to_numpy(dtype=float)[:400])
    return series


# ══════════════════════════════════════════════════════════════════════════
# |rho(h)| <= 1 para todo h, en series aleatorias y reales
# ══════════════════════════════════════════════════════════════════════════
@pytest.mark.parametrize("x", SERIES_ALEATORIAS)
def test_acf_curva_nunca_excede_1_en_aleatorias(x):
    rhos = acf_curva(x, h_max=min(50, len(x) - 2))
    validos = rhos[~np.isnan(rhos)]
    assert len(validos) > 0
    assert np.all(np.abs(validos) <= 1.0 + 1e-9), f"max |rho| = {np.abs(validos).max()}"


def test_acf_curva_nunca_excede_1_en_series_reales():
    for x in _series_reales():
        rhos = acf_curva(x, h_max=150)
        validos = rhos[~np.isnan(rhos)]
        assert len(validos) > 0
        assert np.all(np.abs(validos) <= 1.0 + 1e-9), f"max |rho| = {np.abs(validos).max()}"


def test_acf_sesgado_particiones_nunca_excede_1():
    for x in SERIES_ALEATORIAS + _series_reales():
        for h in [1, 5, 10, 25, 50]:
            if h >= len(x):
                continue
            rho = acf_sesgado(x, h)
            if not np.isnan(rho):
                assert abs(rho) <= 1.0 + 1e-9, f"h={h}: |rho|={abs(rho)}"


def test_acf_h1_y_longitud_bloque_nunca_exceden_1():
    for x in SERIES_ALEATORIAS + _series_reales():
        rho1 = acf_h1(x)
        if not np.isnan(rho1):
            assert abs(rho1) <= 1.0 + 1e-9
    # longitud_bloque_por_clase no devuelve rho directamente, pero no debe
    # lanzar error y debe quedar en [min_l, max_l]
    serie = pd.Series(SERIES_ALEATORIAS[2])
    l_bloque = longitud_bloque_por_clase(serie, min_l=10, max_l=100)
    assert 10 <= l_bloque <= 100


# ══════════════════════════════════════════════════════════════════════════
# Coincide con la formula directa (y con statsmodels si esta instalado)
# ══════════════════════════════════════════════════════════════════════════
@pytest.mark.parametrize("x", SERIES_ALEATORIAS)
def test_acf_curva_coincide_con_formula_directa(x):
    h_max = min(20, len(x) - 2)
    rhos = acf_curva(x, h_max=h_max)
    for h in range(1, h_max + 1):
        esperado = rho_directa(x, h)
        assert abs(rhos[h - 1] - esperado) < 1e-9, f"h={h}: {rhos[h - 1]} vs {esperado}"


@pytest.mark.skipif(not TIENE_STATSMODELS, reason="statsmodels no esta instalado")
@pytest.mark.parametrize("x", SERIES_ALEATORIAS)
def test_acf_curva_coincide_con_statsmodels(x):
    h_max = min(20, len(x) - 2)
    rhos = acf_curva(x, h_max=h_max)
    rhos_sm = acf_statsmodels(x, nlags=h_max, adjusted=False, fft=False)[1:]
    np.testing.assert_allclose(rhos, rhos_sm, atol=1e-9)


# ══════════════════════════════════════════════════════════════════════════
# N_ef sigue acotado por N (invariante de D-V3-039, debe seguir valiendo
# tras corregir el sesgo del estimador de rho)
# ══════════════════════════════════════════════════════════════════════════
def test_n_efectivo_protocolo_sigue_acotado_por_n():
    for x in SERIES_ALEATORIAS + _series_reales():
        n_ef, n_ef_ar1 = n_efectivo_protocolo(x)
        if not np.isnan(n_ef):
            assert n_ef <= len(x) + 1e-9
