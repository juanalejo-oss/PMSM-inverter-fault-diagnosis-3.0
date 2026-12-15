"""
V18 - Pruebas del bootstrap de bloques circular para la banda de control
de la firma electrica (D-V3-058, corrige D-V3-056).

Ejecucion: python -m pytest tests/test_v18_firmas.py -v
"""
import os
import sys

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from v18_oe1_firmas import bootstrap_mediana_ic  # noqa: E402


def test_bootstrap_circular_mediana_dentro_del_ic_serie_300():
    """D-V3-058: para una serie sintetica de 300 valores, la mediana
    muestral debe quedar DENTRO del IC95% de 2000 replicas del bootstrap de
    bloques circular (bloque=92, semilla 42). El bootstrap de bloques
    moviles NO circular de D-V3-056 podia fallar esta condicion en series
    cortas (caso real: F4/Ib en oe1_firmas_electricas.csv)."""
    rng = np.random.default_rng(7)
    x = rng.normal(loc=50.0, scale=5.0, size=300)
    mediana = float(np.median(x))

    mediana_boot, ic_inf, ic_sup = bootstrap_mediana_ic(x, bloque=92, n_rep=2000, seed=42)

    assert mediana_boot == pytest.approx(mediana)
    assert not np.isnan(ic_inf) and not np.isnan(ic_sup)
    assert ic_inf <= mediana <= ic_sup, (
        f"La mediana muestral ({mediana:.4f}) deberia quedar dentro de su propio "
        f"IC95% [{ic_inf:.4f}, {ic_sup:.4f}]"
    )
