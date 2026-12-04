"""
V10 - Comando unico de reproducibilidad del protocolo v3 (protocolo_v3.md
Sec. 11): "Un solo comando (python run_all_v3.py) ejecuta ingesta,
particiones, entrenamiento, evaluacion, figuras y tablas LaTeX desde un
entorno limpio."

Ejecuta, en orden, los scripts de src/vX_*.py que producen el pipeline
completo V1 (ingesta) -> V2 (particiones) -> V3 (variables) -> V4 (busqueda
y congelamiento) -> V5-V9 (reevaluacion exploratoria del bloque final,
ablacion, detectores, umbral, perturbaciones) -> V10 (cierre dinamico y
LaTeX), cada uno como un subproceso de Python independiente (mismo
interprete que ejecuta este script, via sys.executable), con cwd = raiz del
repositorio (igual que la ejecucion manual bloque por bloque documentada en
ops/INSTRUCCIONES_VSCODE.md).

Modo normal (sin argumentos): ejecuta el pipeline completo escribiendo en
outputs/v3/ y data/processed/dataset_v3.csv (las rutas reales del
repositorio). Pensado para una regeneracion real desde cero (p. ej. en un
repositorio clonado sin outputs/v3/ todavia).

Modo --verificar: ejecuta el mismo pipeline completo, pero redirigido (via
la variable de entorno V3_OUTPUT_ROOT, ver src/config_v3.py) a un directorio
temporal aislado, SIN tocar los outputs/v3/ ya guardados y versionados.
Al terminar, compara automaticamente:
  - los hashes SHA-256 de los modelos congelados regenerados contra
    outputs/v3/tables/v4_modelos_hashes.csv (los hashes ya registrados en
    D-V3-023);
  - cada valor numerico de las tablas CSV regeneradas contra la tabla ya
    guardada con el mismo nombre, con tolerancia 1e-9.
No se sobreescribe nada en outputs/v3/ en este modo: solo se escribe el
reporte de comparacion (ruta dada por --reporte).

Pasos no deterministas conocidos, documentados explicitamente (no se
fuerza su coincidencia binaria):
  - Figuras (PDF/PNG): matplotlib incrusta metadatos de fecha de creacion
    en el PDF salvo que se fije `metadata={"CreationDate": None}`; dos
    ejecuciones en instantes distintos producen archivos PDF con hash
    distinto aunque el contenido grafico sea identico. No se comparan
    bytes de figuras; solo se comparan los CSV/JSON numericos de los que
    se derivan.
  - Orden de recorrido de sistema de archivos / nombres de archivo
    temporales: no afecta ningun valor reportado, solo rutas.
  - Tiempos de entrenamiento (columna `tiempo_entrenamiento_s` en
    v4_busqueda_completa.csv y otras): dependen de la maquina y la carga
    del sistema, no del algoritmo; se excluyen explicitamente de la
    comparacion de tolerancia 1e-9 (se listan, no se comparan).
"""

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ROOT, "src")
sys.path.insert(0, SRC)
from hash_utils import hash_estable  # noqa: E402

# Orden de ejecucion: ingesta -> particiones -> V3 -> V4 -> V5-V9 -> V10.
PASOS = [
    ("V1 - ingesta", "ingest_raw.py"),
    ("V1 - calidad temporal y duplicados", "v1_calidad_duplicados.py"),
    ("V1 - auditoria descriptiva", "v1_auditoria_descriptiva.py"),
    ("V2 - particiones (bloque de prueba, G, manifiesto)", "v2_particiones.py"),
    ("V2 - ACF y tamano efectivo", "v2_acf_neff.py"),
    ("V3 - variables", "v3_variables.py"),
    ("V4 - referencias B0-B4", "v4_referencias.py"),
    ("V4 - busqueda en rejilla y seleccion", "v4_busqueda.py"),
    ("V4 - regla de seleccion (5.3)", "v4_seleccion.py"),
    ("V4 - comparaciones en desarrollo", "v4_comparaciones.py"),
    ("V4 - tareas T1/T2/T4/T5 en desarrollo", "v4_tareas.py"),
    ("V4 - detectores de una clase y umbral", "v4_detectores.py"),
    ("V4 - modelos finales CONGELADOS", "v4_final.py"),
    ("V5 - predicciones (apertura unica del bloque de prueba)", "v5_predicciones.py"),
    ("V5 - metricas", "v5_metricas.py"),
    ("V5 - eventos y descomposicion de errores", "v5_eventos.py"),
    ("V5 - incertidumbre condicional intra-corrida", "v5_incertidumbre.py"),
    ("V5 - deriva", "v5_deriva.py"),
    ("V6 - ablacion de conjuntos de variables", "v6_ablacion.py"),
    ("V6 - importancia por permutacion", "v6_importancia.py"),
    ("V6 - historia termica por corrida", "v6_historia_termica.py"),
    ("V7 - detectores de una clase", "v7_detectores.py"),
    ("V8 - umbral y deriva de scores", "v8_umbral_deriva.py"),
    ("V9 - sensibilidad a perturbaciones sinteticas", "v9_perturbaciones.py"),
    ("V10 - close_f7 dinamico", "close_f7_v3.py"),
    ("V10 - manifiesto de hashes y exportacion LaTeX", "v10_cierre.py"),
    ("V11 - figuras de la tesis", "v11_figuras_tesis.py"),
    ("V12 - figuras complementarias de la tesis", "v12_figuras_tesis_complementarias.py"),
    ("V13 - tablas y figuras de OE1", "v13_oe1_tablas.py"),
    ("V15 - analisis de OE1 (AUC, correlacion, tramos, ACF, aliasing)", "v15_oe1_analisis.py"),
]

# Columnas que dependen de la maquina/carga, no del algoritmo: se listan en
# el reporte pero no entran en la comparacion de tolerancia 1e-9.
COLUMNAS_NO_DETERMINISTAS = {
    "tiempo_entrenamiento_s", "tiempo_entrenamiento", "tiempo_s", "duracion_s",
    "fit_time_s",
}

# Columnas que guardan una RUTA de archivo (p. ej. v4_modelos_hashes.csv):
# bajo --verificar, V3_OUTPUT_ROOT cambia el directorio base, asi que la
# ruta absoluta difiere por diseno aunque el archivo (y su hash) sean
# identicos. Se comparan solo por nombre de archivo (basename), no por
# texto completo.
COLUMNAS_RUTA = {"archivo"}

# Tablas que por construccion NO tienen la misma forma entre una ejecucion
# real y una regenerada de --verificar, y no se comparan fila a fila:
# v10_manifiesto_resultados.csv enumera TODOS los archivos de outputs/v3/,
# incluidos los Markdown de autoria humana (RESUMEN_Vx.md, ENTORNO.md,
# gates_v3.md, etc.) que ningun script de este pipeline genera.
TABLAS_SIN_COMPARACION_DE_FORMA = {"v10_manifiesto_resultados.csv"}

# Tablas historicas que documentan un cambio de codigo puntual (p. ej. el
# antes/despues de una correccion), no un artefacto que el pipeline
# reproduzca en cada ejecucion: no tienen "antes" en una corrida nueva, asi
# que --verificar nunca las encontrara regeneradas. Se listan para no
# reportarlas como "faltantes" en cada verificacion futura.
TABLAS_HISTORICAS_SIN_REGENERAR = {"v14_neff_antes_despues.csv"}

TOLERANCIA = 1e-9


def ejecutar_paso(nombre, script, env):
    ruta = os.path.join(SRC, script)
    print(f"\n=== {nombre} ({script}) ===", flush=True)
    t0 = time.time()
    resultado = subprocess.run(
        [sys.executable, ruta], cwd=ROOT, env=env,
        capture_output=True, text=True,
    )
    dt = time.time() - t0
    print(resultado.stdout)
    if resultado.stderr:
        print(resultado.stderr, file=sys.stderr)
    print(f"--- {nombre}: {dt:.1f} s, codigo de salida {resultado.returncode} ---")
    if resultado.returncode != 0:
        raise RuntimeError(f"Paso '{nombre}' ({script}) fallo con codigo {resultado.returncode}")
    return dt


def ejecutar_pipeline(env):
    tiempos = []
    for nombre, script in PASOS:
        dt = ejecutar_paso(nombre, script, env)
        tiempos.append((nombre, script, dt))
    return tiempos


def _es_figura(nombre_archivo):
    return nombre_archivo.lower().endswith((".pdf", ".png", ".jpg", ".jpeg"))


def comparar_hashes_modelos(out_v3_real, out_v3_nuevo, reporte):
    import pandas as pd

    ruta_hashes = os.path.join(out_v3_real, "tables", "v4_modelos_hashes.csv")
    if not os.path.exists(ruta_hashes):
        reporte.append("AVISO: no existe v4_modelos_hashes.csv en outputs/v3/ real; no se comparan hashes de modelos.")
        return
    df = pd.read_csv(ruta_hashes)
    col_archivo = "archivo" if "archivo" in df.columns else df.columns[0]
    col_hash = "sha256" if "sha256" in df.columns else [c for c in df.columns if "hash" in c.lower()][0]
    coincide, difiere, faltante = 0, 0, 0
    for _, fila in df.iterrows():
        nombre = os.path.basename(str(fila[col_archivo]))
        ruta_nueva = os.path.join(out_v3_nuevo, "models", nombre)
        if not os.path.exists(ruta_nueva):
            reporte.append(f"  MODELO FALTANTE en la regeneracion: {nombre}")
            faltante += 1
            continue
        # hash_estable (D-V3-038): para archivos binarios (modelos .joblib)
        # las 3 variantes coinciden con el hash crudo, asi que esto se
        # comporta igual que un SHA-256 simple; para un archivo de texto que
        # alguna vez se compare aqui, tolera la diferencia de fin de linea
        # CRLF/LF entre sistemas operativos.
        variantes_nuevo = hash_estable(ruta_nueva)
        if str(fila[col_hash]) in variantes_nuevo.values():
            coincide += 1
        else:
            difiere += 1
            reporte.append(f"  HASH DISTINTO: {nombre} (guardado={fila[col_hash][:16]}..., regenerado={variantes_nuevo['crudo'][:16]}...)")
    reporte.append(f"Modelos: {coincide} con hash identico, {difiere} con hash distinto, {faltante} faltantes (de {len(df)}).")


def comparar_tablas(out_v3_real, out_v3_nuevo, reporte):
    import pandas as pd
    import numpy as np

    dir_real = os.path.join(out_v3_real, "tables")
    dir_nuevo = os.path.join(out_v3_nuevo, "tables")
    if not os.path.isdir(dir_nuevo):
        reporte.append("AVISO: no se genero outputs/v3/tables/ en la ejecucion regenerada.")
        return
    # os.walk (no os.listdir): tables/ tiene subcarpetas (p. ej. oe1/, desde
    # V13) que un listado de un solo nivel se saltaba por completo -- esas
    # tablas nunca se comparaban. Corregido junto con D-V3-040 (V15).
    nombres = sorted(
        os.path.relpath(os.path.join(raiz, f), dir_real).replace(os.sep, "/")
        for raiz, _, archivos in os.walk(dir_real)
        for f in archivos if f.endswith(".csv")
    )
    n_ok, n_dif, n_faltan, n_no_comparable = 0, 0, 0, 0
    for nombre in nombres:
        ruta_real = os.path.join(dir_real, nombre)
        ruta_nuevo = os.path.join(dir_nuevo, nombre)
        if not os.path.exists(ruta_nuevo):
            if nombre in TABLAS_HISTORICAS_SIN_REGENERAR:
                reporte.append(f"  (historica, no se regenera por el pipeline, ver docstring): {nombre}")
                n_no_comparable += 1
                continue
            reporte.append(f"  TABLA FALTANTE en la regeneracion: {nombre}")
            n_faltan += 1
            continue
        if nombre in TABLAS_SIN_COMPARACION_DE_FORMA:
            reporte.append(f"  (sin comparar fila a fila, ver docstring): {nombre}")
            n_no_comparable += 1
            continue
        try:
            df_real = pd.read_csv(ruta_real)
            df_nuevo = pd.read_csv(ruta_nuevo)
        except Exception as e:
            reporte.append(f"  NO SE PUDO LEER: {nombre} ({e})")
            n_no_comparable += 1
            continue
        if df_real.shape != df_nuevo.shape or list(df_real.columns) != list(df_nuevo.columns):
            reporte.append(
                f"  FORMA/COLUMNAS DISTINTAS: {nombre} "
                f"(guardado={df_real.shape}, regenerado={df_nuevo.shape})"
            )
            n_dif += 1
            continue
        diffs = []
        for col in df_real.columns:
            if col in COLUMNAS_NO_DETERMINISTAS:
                continue
            if col in COLUMNAS_RUTA:
                a_base = df_real[col].astype(str).map(os.path.basename)
                b_base = df_nuevo[col].astype(str).map(os.path.basename)
                if not a_base.equals(b_base):
                    diffs.append((col, "nombre de archivo distinto"))
                continue
            if pd.api.types.is_numeric_dtype(df_real[col]) and pd.api.types.is_numeric_dtype(df_nuevo[col]):
                a = df_real[col].to_numpy(dtype=float)
                b = df_nuevo[col].to_numpy(dtype=float)
                mask = ~(np.isnan(a) & np.isnan(b))
                if mask.any():
                    delta = np.nanmax(np.abs(a[mask] - b[mask])) if mask.any() else 0.0
                    if not np.isnan(delta) and delta > TOLERANCIA:
                        diffs.append((col, delta))
            else:
                if not df_real[col].astype(str).equals(df_nuevo[col].astype(str)):
                    diffs.append((col, "texto distinto"))
        if diffs:
            n_dif += 1
            detalle = "; ".join(f"{c}:{d}" for c, d in diffs[:5])
            reporte.append(f"  DIFERENCIA > 1e-9 en {nombre}: {detalle}")
        else:
            n_ok += 1
    reporte.append(
        f"Tablas CSV: {n_ok} identicas (tolerancia 1e-9), {n_dif} con diferencia, "
        f"{n_faltan} faltantes, {n_no_comparable} no comparables (de {len(nombres)})."
    )


def verificar():
    tmp_root = tempfile.mkdtemp(prefix="pmsm_v3_verificacion_")
    print(f"Directorio temporal aislado para la regeneracion: {tmp_root}")
    env = dict(os.environ)
    env["V3_OUTPUT_ROOT"] = tmp_root
    os.makedirs(os.path.join(tmp_root, "data", "processed"), exist_ok=True)
    os.makedirs(os.path.join(tmp_root, "outputs", "v3"), exist_ok=True)

    reporte = []
    reporte.append("Verificacion de reproducibilidad - run_all_v3.py --verificar")
    reporte.append(f"Interprete: {sys.executable}")
    reporte.append(f"Directorio temporal (regeneracion aislada, no se sube a git): {tmp_root}")
    reporte.append("")

    t0 = time.time()
    try:
        tiempos = ejecutar_pipeline(env)
    except RuntimeError as e:
        reporte.append(f"PIPELINE FALLIDO: {e}")
        _escribir_reporte(reporte)
        shutil.rmtree(tmp_root, ignore_errors=True)
        raise
    dt_total = time.time() - t0
    reporte.append(f"Pipeline completo regenerado en {dt_total:.1f} s ({len(tiempos)} pasos).")
    reporte.append("")

    out_v3_real = os.path.join(ROOT, "outputs", "v3")
    out_v3_nuevo = os.path.join(tmp_root, "outputs", "v3")

    reporte.append("## Hashes de modelos (D-V3-023)")
    comparar_hashes_modelos(out_v3_real, out_v3_nuevo, reporte)
    reporte.append("")
    reporte.append("## Tablas CSV (tolerancia 1e-9 en columnas numericas)")
    comparar_tablas(out_v3_real, out_v3_nuevo, reporte)
    reporte.append("")
    reporte.append(
        "## Pasos no deterministas documentados (no se comparan bit a bit)\n"
        "- Figuras PDF/PNG: metadatos de fecha de creacion embebidos por matplotlib.\n"
        "- Columnas de tiempo de entrenamiento / duracion: dependen de la maquina.\n"
    )

    _escribir_reporte(reporte)
    shutil.rmtree(tmp_root, ignore_errors=True)
    print(f"\nDirectorio temporal eliminado: {tmp_root}")


def _escribir_reporte(lineas):
    print("\n".join(lineas))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--verificar", action="store_true",
        help="Regenera el pipeline completo en un directorio aislado y compara contra outputs/v3/ (sin sobreescribirlo).",
    )
    args = parser.parse_args()

    if args.verificar:
        verificar()
    else:
        env = dict(os.environ)
        ejecutar_pipeline(env)


if __name__ == "__main__":
    main()
