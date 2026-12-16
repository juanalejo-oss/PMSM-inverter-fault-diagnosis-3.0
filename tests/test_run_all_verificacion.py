"""
D-V3-051 - Pruebas de la comparacion endurecida de run_all_v3.py --verificar
(revision del director): NaN en un solo lado, tolerancia numerica, tablas
nuevas no versionadas y normalizacion de rutas con el directorio temporal.
D-V3-054 - Pruebas de la comparacion de figuras (PNG por pixeles, PDF por
SHA-256): pixel distinto, metadatos distintos (no debe contar), PDF
distinto, figura faltante y figura nueva no versionada.
No ejecutan el pipeline: usan directorios temporales sinteticos con tablas
CSV y figuras PNG/PDF escritas a mano.

Ejecucion: python -m pytest tests/test_run_all_verificacion.py -v
"""

import os
import sys

import pandas as pd
from PIL import Image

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


def _preparar_figuras(tmp_path):
    """Crea out_v3_real/figures/ y out_v3_nuevo/figures/ vacios. Devuelve
    (out_v3_real, out_v3_nuevo, dir_real, dir_nuevo) con los directorios de
    figuras ya creados."""
    out_v3_real = tmp_path / "real" / "outputs" / "v3"
    out_v3_nuevo = tmp_path / "nuevo" / "outputs" / "v3"
    dir_real = out_v3_real / "figures"
    dir_nuevo = out_v3_nuevo / "figures"
    dir_real.mkdir(parents=True, exist_ok=True)
    dir_nuevo.mkdir(parents=True, exist_ok=True)
    return str(out_v3_real), str(out_v3_nuevo), dir_real, dir_nuevo


def _png(ruta, pixeles=(255, 0, 0), extra_metadata=None):
    im = Image.new("RGB", (4, 4), color=pixeles)
    im.save(ruta, pnginfo=extra_metadata)


def test_figura_png_con_un_pixel_distinto_se_detecta(tmp_path):
    out_real, out_nuevo, dir_real, dir_nuevo = _preparar_figuras(tmp_path)
    _png(dir_real / "f.png")
    im = Image.new("RGB", (4, 4), color=(255, 0, 0))
    im.putpixel((0, 0), (0, 255, 0))
    im.save(dir_nuevo / "f.png")

    reporte = []
    contadores = run_all_v3.comparar_figuras(out_real, out_nuevo, reporte)

    assert contadores["dif"] == 1
    assert contadores["ok"] == 0
    assert any("FIGURA DISTINTA" in linea and "1 pixeles distintos" in linea for linea in reporte)


def test_figura_png_identica_con_metadatos_distintos_no_cuenta_como_diferencia(tmp_path):
    from PIL import PngImagePlugin

    out_real, out_nuevo, dir_real, dir_nuevo = _preparar_figuras(tmp_path)
    meta_a = PngImagePlugin.PngInfo()
    meta_a.add_text("Software", "matplotlib v1")
    meta_b = PngImagePlugin.PngInfo()
    meta_b.add_text("Software", "matplotlib v2 (distinto)")
    _png(dir_real / "f.png", extra_metadata=meta_a)
    _png(dir_nuevo / "f.png", extra_metadata=meta_b)

    reporte = []
    contadores = run_all_v3.comparar_figuras(out_real, out_nuevo, reporte)

    assert contadores == {"ok": 1, "dif": 0, "faltan": 0, "nuevas": 0}


def test_figura_pdf_distinto_se_detecta(tmp_path):
    out_real, out_nuevo, dir_real, dir_nuevo = _preparar_figuras(tmp_path)
    (dir_real / "f.pdf").write_bytes(b"%PDF-1.4 contenido A")
    (dir_nuevo / "f.pdf").write_bytes(b"%PDF-1.4 contenido B")

    reporte = []
    contadores = run_all_v3.comparar_figuras(out_real, out_nuevo, reporte)

    assert contadores["dif"] == 1
    assert any("PDF DISTINTO" in linea and "f.pdf" in linea for linea in reporte)


def test_figura_faltante_en_regeneracion_se_detecta(tmp_path):
    out_real, out_nuevo, dir_real, dir_nuevo = _preparar_figuras(tmp_path)
    _png(dir_real / "f.png")

    reporte = []
    contadores = run_all_v3.comparar_figuras(out_real, out_nuevo, reporte)

    assert contadores["faltan"] == 1
    assert any("FIGURA FALTANTE" in linea and "f.png" in linea for linea in reporte)


def test_figura_nueva_no_versionada_se_detecta(tmp_path):
    out_real, out_nuevo, dir_real, dir_nuevo = _preparar_figuras(tmp_path)
    _png(dir_nuevo / "f_nueva.png")

    reporte = []
    contadores = run_all_v3.comparar_figuras(out_real, out_nuevo, reporte)

    assert contadores["nuevas"] == 1
    assert any("FIGURA NUEVA no versionada" in linea and "f_nueva.png" in linea for linea in reporte)


def test_un_solo_hilo_solo_en_pasos_de_prediccion(monkeypatch):
    """D-V3-061: OMP_NUM_THREADS/MKL_NUM_THREADS/OPENBLAS_NUM_THREADS=1 solo
    en los scripts que predicen/puntuan con un modelo ya congelado (V5 en
    adelante, close_f7_v3.py, V11/V12); los de entrenamiento y
    congelamiento (V1-V4) deben recibir el entorno sin esas variables, para
    no alterar el hash de los modelos congelados (D-V3-023)."""
    llamadas = []

    def _fake_ejecutar_paso(nombre, script, env):
        llamadas.append((script, env))
        return 0.0

    monkeypatch.setattr(run_all_v3, "ejecutar_paso", _fake_ejecutar_paso)
    env = dict(os.environ)
    env.pop("CONJUNTO_PRINCIPAL", None)
    env.pop("V3_OUTPUT_ROOT", None)
    run_all_v3.ejecutar_pipeline(env)

    hilos_vars = ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS")
    entrenamiento = {
        "v2_particiones.py", "v2_acf_neff.py", "v3_variables.py",
        "v4_referencias.py", "v4_busqueda.py", "v4_seleccion.py",
        "v4_comparaciones.py", "v4_tareas.py", "v4_detectores.py", "v4_final.py",
    }
    vistos = {script for script, _ in llamadas}
    assert entrenamiento <= vistos
    assert run_all_v3._SCRIPTS_PREDICCION_UN_HILO <= vistos
    for script, env_paso in llamadas:
        if script in entrenamiento:
            assert not any(v in env_paso for v in hilos_vars), script
        elif script in run_all_v3._SCRIPTS_PREDICCION_UN_HILO:
            assert all(env_paso.get(v) == "1" for v in hilos_vars), script
