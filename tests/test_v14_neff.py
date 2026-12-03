"""
V14 - Pruebas del estimador de tamano efectivo corregido (protocolo_v3.md,
D-V3-039): N_ef = N / (1 + 2*sum((1 - h/N) * rho(h))), sumando SOLO
mientras rho(h) > 0 desde h=1, con lo que N_ef <= N siempre.

La funcion bajo prueba (_n_efectivo_protocolo, en v13_oe1_tablas.py) es una
copia exacta de src/v2_acf_neff.py::n_efectivo_protocolo (ver docstring de
ambas); se prueba aqui la copia porque v13_oe1_tablas.py tiene guarda
`if __name__ == "__main__"` y se puede importar sin efectos secundarios,
mientras que v2_acf_neff.py es un script de nivel superior que recalcula y
guarda tablas completas al importarse.

Ejecucion: python -m pytest tests/test_v14_neff.py -v
"""

import os
import sys

import numpy as np
import pandas as pd
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from config_v3 import OUT_V3_TABLES  # noqa: E402
from v13_oe1_tablas import _n_efectivo_protocolo  # noqa: E402

TAB_OE1 = os.path.join(OUT_V3_TABLES, "oe1")


def test_n_ef_nunca_excede_n_en_v2_tamano_efectivo():
    tabla = pd.read_csv(os.path.join(OUT_V3_TABLES, "v2_tamano_efectivo.csv"))
    excede = tabla[tabla.n_efectivo > tabla.n_bruto + 1e-6]
    assert len(excede) == 0, (
        f"N_ef > N en {len(excede)} fila(s) de v2_tamano_efectivo.csv:\n"
        f"{excede[['particion', 'clase', 'canal', 'n_bruto', 'n_efectivo']]}"
    )


def test_n_ef_nunca_excede_n_en_oe1_t5_dependencia():
    t5 = pd.read_csv(os.path.join(TAB_OE1, "oe1_t5_dependencia.csv"))
    excede_desarrollo = t5[t5.N_ef_desarrollo > t5.N_desarrollo + 1e-6]
    excede_val = t5[t5.N_ef_val_pliegue3 > t5.N_val_pliegue3 + 1e-6]
    assert len(excede_desarrollo) == 0, f"N_ef_desarrollo > N_desarrollo en {len(excede_desarrollo)} fila(s)"
    assert len(excede_val) == 0, f"N_ef_val_pliegue3 > N_val_pliegue3 en {len(excede_val)} fila(s)"


def test_ruido_blanco_n_ef_cercano_a_n():
    rng = np.random.default_rng(42)
    n = 3000
    x = rng.normal(size=n)
    n_ef, _ = _n_efectivo_protocolo(x)
    assert n_ef <= n + 1e-6
    assert n_ef / n > 0.8, f"Con ruido blanco, N_ef deberia acercarse a N; N_ef/N = {n_ef / n:.3f}"


def test_ar1_phi_09_n_ef_cercano_a_formula_cerrada():
    rng = np.random.default_rng(42)
    n = 5000
    phi = 0.9
    eps = rng.normal(size=n)
    x = np.zeros(n)
    for t in range(1, n):
        x[t] = phi * x[t - 1] + eps[t]
    n_ef, _ = _n_efectivo_protocolo(x)
    cerrado = n * (1 - phi) / (1 + phi)
    assert n_ef <= n + 1e-6
    razon = n_ef / cerrado
    assert 0.7 < razon < 1.3, (
        f"Para AR(1) phi=0.9 y N grande, N_ef deberia acercarse a N(1-phi)/(1+phi)={cerrado:.1f}; "
        f"N_ef={n_ef:.1f} (razon={razon:.3f})"
    )


def test_rho1_no_positivo_da_n_ef_igual_a_n():
    """Caso borde explicito de la correccion: si rho(1) <= 0, la suma debe
    ser 0 y N_ef = N exactamente (antes de D-V3-039 esto podia dar N_ef > N)."""
    x = np.array([1.0, -1.0] * 50)  # rho(1) = -1 exactamente
    n_ef, _ = _n_efectivo_protocolo(x)
    assert n_ef == pytest.approx(len(x))
