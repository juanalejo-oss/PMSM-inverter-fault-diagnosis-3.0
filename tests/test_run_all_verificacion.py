"""
D-V3-051 - Pruebas de la comparacion endurecida de run_all_v3.py --verificar
(revision del director): NaN en un solo lado, tolerancia numerica, tablas
nuevas no versionadas y normalizacion de rutas con el directorio temporal.
No ejecutan el pipeline: usan directorios temporales sinteticos con tablas
CSV escritas a mano.

Ejecucion: python -m pytest tests/test_run_all_verificacion.py -v
"""

import os
import sys

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import run_all_v3  # noqa: E402


def _preparar(tmp_path, nombre_tabla, df_real, df_nuevo=None, subcarpeta=""):
    """Crea out_v3_real/tables/[subcarpeta/]nombre_tabla con df_real y, si se
    da df_nuevo, el mismo archivo en out_v3_nuevo/tables/. Devuelve
    (out_v3_real, out_v3_nuevo)."""
    out_v3_real = tmp_path / "real" / "outputs" / "v3"
    out_v3_nuevo = tmp_path / "nuevo" / "outputs" / "v3"
    dir_real = out_v3_real / "tables" / subcarpeta
    dir_real.mkdir(parents=True, exist_ok=True)
    df_real.to_csv(dir_real / nombre_tabla, index=False)
    if df_nuevo is not None:
        dir_nuevo = out_v3_nuevo / "tables" / subcarpeta
        dir_nuevo.mkdir(parents=True, exist_ok=True)
        df_nuevo.to_csv(dir_nuevo / nombre_tabla, index=False)
    return str(out_v3_real), str(out_v3_nuevo)


def test_nan_en_un_solo_lado_se_detecta(tmp_path):
    df_real = pd.DataFrame({"x": [1.0, 2.0, float("nan")]})
    df_nuevo = pd.DataFrame({"x": [1.0, 2.0, 3.0]})
    out_real, out_nuevo = _preparar(tmp_path, "t.csv", df_real, df_nuevo)

    reporte = []
    contadores = run_all_v3.comparar_tablas(out_real, out_nuevo, reporte)

    assert contadores["dif"] == 1
    assert contadores["ok"] == 0
    assert any("NaN en un solo lado" in linea for linea in reporte)


def test_tolerancia_detecta_1e6_y_no_1e12(tmp_path):
    df_real = pd.DataFrame({"grande": [1.0, 2.0], "pequena": [1.0, 2.0]})
    df_nuevo = pd.DataFrame({"grande": [1.0 + 1e-6, 2.0], "pequena": [1.0 + 1e-12, 2.0]})
    out_real, out_nuevo = _preparar(tmp_path, "t.csv", df_real, df_nuevo)

    reporte = []
    contadores = run_all_v3.comparar_tablas(out_real, out_nuevo, reporte)

    assert contadores["dif"] == 1
    detalle = "\n".join(reporte)
    assert "grande" in detalle
    assert "pequena" not in detalle


def test_tabla_nueva_no_versionada_se_detecta(tmp_path):
    df_real = pd.DataFrame({"x": [1.0, 2.0]})
    out_real, out_nuevo = _preparar(tmp_path, "t_vieja.csv", df_real, df_real.copy())
    # Tabla adicional SOLO en la regeneracion, no versionada en outputs/v3/.
    dir_nuevo = os.path.join(out_nuevo, "tables")
    pd.DataFrame({"y": [1.0]}).to_csv(os.path.join(dir_nuevo, "t_nueva.csv"), index=False)

    reporte = []
    contadores = run_all_v3.comparar_tablas(out_real, out_nuevo, reporte)

    assert contadores["nuevas"] == 1
    assert any("TABLA NUEVA no versionada" in linea and "t_nueva.csv" in linea for linea in reporte)


def test_ruta_con_directorio_temporal_se_normaliza(tmp_path):
    tmp_root = str(tmp_path / "nuevo")
    ruta_real = os.path.join(run_all_v3.ROOT, "outputs", "v3", "models", "modelo.joblib")
    ruta_nuevo = os.path.join(tmp_root, "outputs", "v3", "models", "modelo.joblib")
    df_real = pd.DataFrame({"ruta_completa": [ruta_real]})
    df_nuevo = pd.DataFrame({"ruta_completa": [ruta_nuevo]})
    out_real, out_nuevo = _preparar(tmp_path, "t.csv", df_real, df_nuevo)

    reporte = []
    contadores = run_all_v3.comparar_tablas(out_real, out_nuevo, reporte, tmp_root=tmp_root)

    assert contadores["dif"] == 0
    assert contadores["ok"] == 1


def test_dos_tablas_identicas_dan_cero_discrepancias(tmp_path):
    df = pd.DataFrame({"clase": ["F0", "F1"], "valor": [1.2345, 6.789]})
    out_real, out_nuevo = _preparar(tmp_path, "t.csv", df, df.copy())

    reporte = []
    contadores = run_all_v3.comparar_tablas(out_real, out_nuevo, reporte)

    assert contadores == {"ok": 1, "dif": 0, "faltan": 0, "no_comparable": 0, "no_legible": 0, "nuevas": 0}
