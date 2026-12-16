"""
V10 - Comando unico de reproducibilidad del protocolo v3 (protocolo_v3.md
Sec. 11): "Un solo comando (python run_all_v3.py) ejecuta ingesta,
particiones, entrenamiento, evaluacion, figuras y tablas LaTeX desde un
entorno limpio."

Ejecuta, en orden, los scripts de src/vX_*.py que producen el pipeline
completo V1 (ingesta) -> V2 (particiones) -> V3 (variables) -> V4 (busqueda
y congelamiento) -> V5-V9 (reevaluacion exploratoria del bloque final,
ablacion, detectores, umbral, perturbaciones) -> V10 (cierre dinamico y
LaTeX) -> V11-V13 (figuras y tablas de la tesis) -> V15 (analisis de OE1)
-> V18-V19 (firmas electricas y figuras adicionales de OE1, D-V3-048/049),
cada uno como un subproceso de Python independiente (mismo interprete que
ejecuta este script, via sys.executable), con cwd = raiz del repositorio
(igual que la ejecucion manual bloque por bloque documentada en
ops/INSTRUCCIONES_VSCODE.md).

Modo normal (sin argumentos): ejecuta el pipeline completo escribiendo en
outputs/v3/ y data/processed/dataset_v3.csv (las rutas reales del
repositorio). Pensado para una regeneracion real desde cero (p. ej. en un
repositorio clonado sin outputs/v3/ todavia).

Modo --verificar (D-V3-051: endurecida tras revision del director): ejecuta
el mismo pipeline completo, pero redirigido (via la variable de entorno
V3_OUTPUT_ROOT, ver src/config_v3.py) a un directorio temporal aislado, SIN
tocar los outputs/v3/ ya guardados y versionados. Al terminar, compara
automaticamente:
  - los hashes SHA-256 de los modelos congelados regenerados contra
    outputs/v3/tables/v4_modelos_hashes.csv (los hashes ya registrados en
    D-V3-023);
  - cada columna de cada tabla CSV regenerada (recorriendo subcarpetas)
    contra la tabla ya guardada con el mismo nombre: en columnas numericas,
    un NaN en un solo lado, un +-infinito en distinta posicion/signo, o una
    diferencia > 1e-9 entre valores finitos en ambos lados cuentan como
    discrepancia; una columna numerica en un lado y no en el otro cuenta
    como "tipo distinto"; en columnas de texto (tras normalizar rutas, ver
    abajo) el texto debe coincidir exactamente;
  - las tablas CSV que existen en la regeneracion pero no en
    outputs/v3/tables/ ("TABLA NUEVA no versionada");
  - cada figura PNG/PDF regenerada (recorriendo subcarpetas de
    outputs/v3/figures/) contra la ya guardada con el mismo nombre
    (D-V3-054): un PNG se compara por su arreglo de pixeles RGBA (via
    Pillow, metadatos embebidos ignorados); un PDF, por el SHA-256 de sus
    bytes. Las figuras que faltan en la regeneracion o que existen en la
    regeneracion pero no estan versionadas tambien cuentan como
    discrepancia;
  - data/processed/dataset_v3.csv regenerado contra el guardado, con las
    mismas reglas.
Las columnas de texto (no solo COLUMNAS_RUTA) se normalizan antes de
comparar: se sustituye el directorio temporal de la regeneracion por la
raiz del repositorio y "\\" por "/", para que una ruta absoluta que cambia
solo por V3_OUTPUT_ROOT no cuente como diferencia.

Cada subproceso se ejecuta con SOURCE_DATE_EPOCH=0 en su entorno (D-V3-054):
matplotlib usa esa variable, cuando esta definida, para la fecha de creacion
embebida en el PDF en vez de la hora real, de modo que una figura con el
mismo contenido grafico produce el mismo archivo PDF en cualquier momento
en que se regenere (reproducible builds, ver
https://reproducible-builds.org/specs/source-date-epoch/). Los PNG que
generan los scripts de este pipeline no embeben una fecha, asi que no
necesitan esta variable para ser reproducibles bit a bit (metadatos de
texto como "Software" se ignoran en la comparacion por pixeles).

D-V3-061: los scripts que SOLO predicen/puntuan con un modelo YA CONGELADO
(ver _SCRIPTS_PREDICCION_UN_HILO: V5 en adelante, close_f7_v3.py, V11/V12)
se ejecutan ademas con OMP_NUM_THREADS=1, MKL_NUM_THREADS=1 y
OPENBLAS_NUM_THREADS=1 (un solo hilo por proceso). HistGradientBoosting
paraleliza internamente (OpenMP) la suma de histogramas/reducciones al
predecir; el orden exacto de esa suma en punto flotante no esta
garantizado entre ejecuciones, y normalmente el error resultante (ultimo
bit) es insignificante. Pero v8_umbral_deriva.py aplica el umbral P2 del
competidor (HistGradientBoosting) a puntajes de la clase F0 casi nulos
(t ~ 1e-5): se encontro una muestra del bloque de prueba a solo ~2.7e-8 del
umbral, dentro del margen de ese ruido de ultimo bit, que en una ejecucion
(de ~3) quedo del lado equivocado de la comparacion estricta ">" y cambio
v8_politicas.csv/v8_puntos_operativos.{pdf,png} (FAR y precision del
competidor, bloque prueba) sin que ningun hash de modelo congelado
cambiara. Forzar un solo hilo SOLO en estos pasos de prediccion elimina
esa fuente de no determinismo sin tocar el ENTRENAMIENTO/CONGELAMIENTO
(V1-V4): se verifico que forzar un solo hilo tambien ahi deja bit a bit
identicos los arboles y umbrales de binning de HistGradientBoosting, pero
cambia el valor de un atributo propio del objeto fitted
(_bin_mapper.n_threads, el conteo de hilos usado al ajustar, sin efecto en
ninguna prediccion) -- y por lo tanto el hash SHA-256 del .joblib
congelado, que D-V3-023 fija como ancla del congelamiento. No se modifica
n_jobs=-1 de RandomForestClassifier (src/v4_comun.py): sus puntajes de
prediccion quedaron identicos en las pruebas de reproducibilidad de
D-V3-061 (ver ops/decision_log.md).

No se sobreescribe nada en outputs/v3/ en este modo: el reporte completo se
escribe SIEMPRE en el archivo --reporte (por defecto
outputs/v3/verificacion_entorno_limpio.txt), tanto si la verificacion
termina en "VERIFICACION SUPERADA: 0 discrepancias" como si un paso del
pipeline falla o hay discrepancias ("VERIFICACION FALLIDA: N
discrepancias"), y ademas se imprime por stdout. `main()` termina con
`sys.exit(1)` si N > 0 o si algun paso del pipeline fallo; con 0 y pipeline
completo, termina con codigo 0.

D-V3-059/060 (OE2/OE3): con la variable de entorno CONJUNTO_PRINCIPAL=
S_RAW_STD46 (ver src/config_v3.py), tanto el modo normal como --verificar
usan la lista filtrada PASOS_STD46 (V2-V12 y V21 unicamente; V1 nunca se
ejecuta, el dataset no depende del conjunto principal) y comparan/escriben
bajo outputs/v3_std46/ en vez de outputs/v3/ (ver _out_v3_dir_para). Sin la
variable (o con "S_RAW"), el comportamiento es EXACTAMENTE el descrito
arriba, sin cambios.

Pasos no deterministas conocidos, documentados explicitamente (no se
fuerza su coincidencia binaria):
  - Orden de recorrido de sistema de archivos / nombres de archivo
    temporales: no afecta ningun valor reportado, solo rutas (normalizadas,
    ver arriba).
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

# Orden de ejecucion: ingesta -> particiones -> V3 -> V4 -> V5-V9 -> V10 ->
# V11-V13 -> V15 -> V18-V19.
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
    ("V18 - firmas electricas de OE1", "v18_oe1_firmas.py"),
    ("V19 - figuras del capitulo 3 (OE1)", "v19_oe1_figuras_capitulo3.py"),
    ("V20 - alternativas a la dependencia termica (solo desarrollo)", "v20_alternativas_termicas.py"),
    ("V21 - verificacion de sobreajuste (solo desarrollo)", "v21_sobreajuste.py"),
    ("V22 - desviacion estandar movil como predictor (solo desarrollo)", "v22_std_movil.py"),
]

# D-V3-060 (OE3): con CONJUNTO_PRINCIPAL=S_RAW_STD46 solo se ejecutan los
# pasos V2-V12 y V21 (nunca V1 -- el dataset no depende del conjunto
# principal, ver _preparar_prerequisitos_std46 -- ni V13/V15/V18-V20/V22,
# que son analisis de OE1 o exploraciones de desarrollo independientes del
# conjunto principal vigente). El modo por defecto (S_RAW) sigue
# ejecutando la lista PASOS completa, sin cambios.
_SCRIPTS_STD46 = {
    "v2_particiones.py", "v2_acf_neff.py", "v3_variables.py",
    "v4_referencias.py", "v4_busqueda.py", "v4_seleccion.py", "v4_comparaciones.py",
    "v4_tareas.py", "v4_detectores.py", "v4_final.py",
    "v5_predicciones.py", "v5_metricas.py", "v5_eventos.py", "v5_incertidumbre.py", "v5_deriva.py",
    "v6_ablacion.py", "v6_importancia.py", "v6_historia_termica.py",
    "v7_detectores.py", "v8_umbral_deriva.py", "v9_perturbaciones.py",
    "close_f7_v3.py", "v10_cierre.py",
    "v11_figuras_tesis.py", "v12_figuras_tesis_complementarias.py",
    "v21_sobreajuste.py",
}
PASOS_STD46 = [p for p in PASOS if p[1] in _SCRIPTS_STD46]

# Columnas que dependen de la maquina/carga, no del algoritmo: se listan en
# el reporte pero no entran en la comparacion de tolerancia 1e-9.
COLUMNAS_NO_DETERMINISTAS = {
    "tiempo_entrenamiento_s", "tiempo_entrenamiento", "tiempo_s", "duracion_s",
    "fit_time_s",
}

# Columnas que guardan una RUTA de archivo (p. ej. v4_modelos_hashes.csv):
# bajo --verificar, V3_OUTPUT_ROOT cambia el directorio base, asi que la
# ruta absoluta difiere por diseno aunque el archivo (y su hash) sean
# identicos. Se comparan solo por nombre de archivo (basename, tras
# normalizar), no por texto completo.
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
# reportarlas como "faltantes" en cada verificacion futura. Confirmado con
# grep (D-V3-051) que ningun script de src/ ni run_all_v3.py las escribe.
TABLAS_HISTORICAS_SIN_REGENERAR = {
    "v14_neff_antes_despues.csv",
    "v16_auditoria_antes_despues.csv",
    "v17_auditoria_antes_despues.csv",
}

TOLERANCIA = 1e-9

DEFAULT_REPORTE = os.path.join(ROOT, "outputs", "v3", "verificacion_entorno_limpio.txt")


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


def _out_v3_dir_para(env):
    """Replica, en el proceso PADRE (sin importar config_v3, para no fijar
    su CONJUNTO_PRINCIPAL/V3_OUTPUT_ROOT por el resto de la ejecucion), la
    misma logica de rutas de src/config_v3.py para el `env` que va a recibir
    un subproceso."""
    raiz = env.get("V3_OUTPUT_ROOT", ROOT)
    subdir = "v3_std46" if env.get("CONJUNTO_PRINCIPAL", "S_RAW") == "S_RAW_STD46" else "v3"
    return os.path.join(raiz, "outputs", subdir)


def _dataset_v3_csv_para(env):
    raiz = env.get("V3_OUTPUT_ROOT", ROOT)
    return os.path.join(raiz, "data", "processed", "dataset_v3.csv")


def _preparar_prerequisitos_std46(env):
    """D-V3-059/060: el pipeline filtrado (V2-V12, V21) nunca ejecuta V1,
    que es quien normalmente produce data/processed/dataset_v3.csv y
    outputs/v3_std46/tables/v1_duplicados_previos.csv. Ambos son
    independientes del conjunto principal (mismo dataset, mismo protocolo
    de deduplicacion); si todavia no existen en el destino (p.ej. el
    directorio temporal aislado de --verificar), se copian de la version
    real outputs/v3/ ya versionada en vez de regenerarse."""
    out_std46 = _out_v3_dir_para(env)
    os.makedirs(os.path.join(out_std46, "tables"), exist_ok=True)
    # outputs/v3/figures/ la crea v1_auditoria_descriptiva.py (V1), que
    # PASOS_STD46 nunca ejecuta; sin esto, el primer script que guarda una
    # figura (v2_acf_neff.py) falla con FileNotFoundError en un destino
    # nuevo (p. ej. el directorio temporal aislado de --verificar).
    os.makedirs(os.path.join(out_std46, "figures"), exist_ok=True)
    destino_dup = os.path.join(out_std46, "tables", "v1_duplicados_previos.csv")
    if not os.path.exists(destino_dup):
        origen_dup = os.path.join(ROOT, "outputs", "v3", "tables", "v1_duplicados_previos.csv")
        shutil.copyfile(origen_dup, destino_dup)

    destino_dataset = _dataset_v3_csv_para(env)
    if not os.path.exists(destino_dataset):
        origen_dataset = os.path.join(ROOT, "data", "processed", "dataset_v3.csv")
        os.makedirs(os.path.dirname(destino_dataset), exist_ok=True)
        shutil.copyfile(origen_dataset, destino_dataset)


# D-V3-061: scripts que PREDICEN/puntuan con un modelo YA CONGELADO (V5 en
# adelante, mas close_f7_v3.py y las figuras V11/V12 que leen esas
# predicciones/umbrales) -- se ejecutan con OMP_NUM_THREADS=MKL_NUM_THREADS=
# OPENBLAS_NUM_THREADS=1 (un solo hilo por proceso). HistGradientBoosting
# paraleliza internamente (OpenMP) la suma de histogramas/reducciones al
# predecir; el orden exacto de esa suma en punto flotante no esta
# garantizado entre ejecuciones. En v8_umbral_deriva.py esto importaba:
# el umbral P2 del competidor cae en una zona de puntajes de F0 casi nulos
# (t ~ 1e-5), y se encontro una muestra del bloque de prueba a solo ~2.7e-8
# del umbral -- dentro de ese margen de ruido, suficiente para que en una
# ejecucion (de ~3) quedara del lado equivocado de la comparacion estricta
# ">" y cambiara v8_politicas.csv/v8_puntos_operativos.{pdf,png} (FAR y
# precision del competidor, bloque prueba), sin que cambiara ningun hash de
# modelo congelado. NO se aplica a V1-V4 (ingesta, particiones, variables,
# busqueda/seleccion/congelamiento): forzar un solo hilo ahi SI cambia el
# contenido serializado de los modelos congelados (se verifico que
# HistGradientBoostingClassifier guarda el conteo de hilos usado en el
# ajuste como atributo propio, _bin_mapper.n_threads, aunque los arboles y
# umbrales de binning resultantes sean bit a bit identicos) -- y D-V3-023
# fija esos hashes como el ancla del congelamiento; no se re-congela nada
# por esto.
_SCRIPTS_PREDICCION_UN_HILO = {
    "v5_predicciones.py", "v5_metricas.py", "v5_eventos.py", "v5_incertidumbre.py", "v5_deriva.py",
    "v6_ablacion.py", "v6_importancia.py", "v6_historia_termica.py",
    "v7_detectores.py", "v8_umbral_deriva.py", "v9_perturbaciones.py",
    "close_f7_v3.py",
    "v11_figuras_tesis.py", "v12_figuras_tesis_complementarias.py",
}


def ejecutar_pipeline(env):
    """D-V3-054: SOURCE_DATE_EPOCH=0 en el entorno de cada subproceso, para
    que matplotlib incruste una fecha de creacion fija en los PDF (misma
    figura -> mismo archivo, ver docstring del modulo). D-V3-060: con
    CONJUNTO_PRINCIPAL=S_RAW_STD46 (ya presente en `env`, heredado de
    dict(os.environ) por quien llama, y propagado a cada subproceso via
    subprocess.run(env=env) en ejecutar_paso) se usa la lista filtrada
    PASOS_STD46 en vez de la completa. D-V3-061: los scripts de
    _SCRIPTS_PREDICCION_UN_HILO reciben ademas OMP_NUM_THREADS=
    MKL_NUM_THREADS=OPENBLAS_NUM_THREADS=1 (ver comentario de esa
    constante); el resto del pipeline (entrenamiento/congelamiento) se
    ejecuta exactamente igual que antes de D-V3-061, en ambos modos."""
    env = dict(env)
    env["SOURCE_DATE_EPOCH"] = "0"
    env_un_hilo = dict(env)
    env_un_hilo["OMP_NUM_THREADS"] = "1"
    env_un_hilo["MKL_NUM_THREADS"] = "1"
    env_un_hilo["OPENBLAS_NUM_THREADS"] = "1"
    conjunto = env.get("CONJUNTO_PRINCIPAL", "S_RAW")
    if conjunto == "S_RAW_STD46":
        pasos = PASOS_STD46
        _preparar_prerequisitos_std46(env)
    else:
        pasos = PASOS
    tiempos = []
    for nombre, script in pasos:
        env_paso = env_un_hilo if script in _SCRIPTS_PREDICCION_UN_HILO else env
        dt = ejecutar_paso(nombre, script, env_paso)
        tiempos.append((nombre, script, dt))
    return tiempos


def _es_figura(nombre_archivo):
    return nombre_archivo.lower().endswith((".pdf", ".png", ".jpg", ".jpeg"))


def _normalizar_texto(valor, tmp_root):
    """D-V3-051: sustituye el directorio temporal de la regeneracion por la
    raiz del repositorio y "\\" por "/", para que una ruta que solo cambia
    por V3_OUTPUT_ROOT no cuente como diferencia de texto."""
    s = str(valor)
    if tmp_root:
        s = s.replace(tmp_root, ROOT)
    return s.replace("\\", "/")


def _diff_numerica(a, b):
    """Devuelve None si a y b (arrays float) coinciden, o una descripcion
    de la diferencia (D-V3-051): NaN en un solo lado, +-infinito en
    distinta posicion/signo, o diferencia > TOLERANCIA entre valores
    finitos en ambos lados."""
    import numpy as np

    nan_a, nan_b = np.isnan(a), np.isnan(b)
    if not np.array_equal(nan_a, nan_b):
        k = int(np.sum(nan_a != nan_b))
        return f"NaN en un solo lado ({k} filas)"
    inf_a, inf_b = np.isinf(a), np.isinf(b)
    if not np.array_equal(inf_a, inf_b):
        return "infinito en distinta posicion"
    if inf_a.any() and not np.array_equal(np.sign(a[inf_a]), np.sign(b[inf_a])):
        return "signo de infinito distinto"
    mask_finito = ~nan_a & ~inf_a
    if mask_finito.any():
        delta = float(np.max(np.abs(a[mask_finito] - b[mask_finito])))
        if delta > TOLERANCIA:
            return delta
    return None


def _comparar_columnas_df(df_real, df_nuevo, tmp_root):
    """Compara columna a columna (D-V3-051): numerica en ambos lados ->
    _diff_numerica; numerica en un solo lado -> "tipo distinto"; columna de
    ruta (COLUMNAS_RUTA) -> solo basename, normalizado; resto de texto ->
    comparacion exacta tras normalizar rutas. Devuelve lista (columna,
    descripcion) de las columnas con diferencia."""
    import pandas as pd

    diffs = []
    for col in df_real.columns:
        if col in COLUMNAS_NO_DETERMINISTAS:
            continue
        if col in COLUMNAS_RUTA:
            a_base = df_real[col].astype(str).map(lambda v: os.path.basename(_normalizar_texto(v, tmp_root)))
            b_base = df_nuevo[col].astype(str).map(lambda v: os.path.basename(_normalizar_texto(v, tmp_root)))
            if not a_base.equals(b_base):
                diffs.append((col, "nombre de archivo distinto"))
            continue
        a_num = pd.api.types.is_numeric_dtype(df_real[col])
        b_num = pd.api.types.is_numeric_dtype(df_nuevo[col])
        if a_num != b_num:
            diffs.append((col, "tipo distinto"))
            continue
        if a_num and b_num:
            a = df_real[col].to_numpy(dtype=float)
            b = df_nuevo[col].to_numpy(dtype=float)
            d = _diff_numerica(a, b)
            if d is not None:
                diffs.append((col, d))
        else:
            a_txt = df_real[col].astype(str).map(lambda v: _normalizar_texto(v, tmp_root))
            b_txt = df_nuevo[col].astype(str).map(lambda v: _normalizar_texto(v, tmp_root))
            if not a_txt.equals(b_txt):
                diffs.append((col, "texto distinto"))
    return diffs


def comparar_hashes_modelos(out_v3_real, out_v3_nuevo, reporte):
    import pandas as pd

    ruta_hashes = os.path.join(out_v3_real, "tables", "v4_modelos_hashes.csv")
    if not os.path.exists(ruta_hashes):
        reporte.append("AVISO: no existe v4_modelos_hashes.csv en outputs/v3/ real; no se comparan hashes de modelos.")
        return {"coincide": 0, "difiere": 0, "faltante": 0}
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
    return {"coincide": coincide, "difiere": difiere, "faltante": faltante}


def comparar_tablas(out_v3_real, out_v3_nuevo, reporte, tmp_root=None):
    import pandas as pd

    dir_real = os.path.join(out_v3_real, "tables")
    dir_nuevo = os.path.join(out_v3_nuevo, "tables")
    contadores = {"ok": 0, "dif": 0, "faltan": 0, "no_comparable": 0, "no_legible": 0, "nuevas": 0}
    if not os.path.isdir(dir_nuevo):
        reporte.append("AVISO: no se genero outputs/v3/tables/ en la ejecucion regenerada.")
        return contadores

    # os.walk (no os.listdir): tables/ tiene subcarpetas (p. ej. oe1/, desde
    # V13) que un listado de un solo nivel se saltaba por completo -- esas
    # tablas nunca se comparaban. Corregido junto con D-V3-040 (V15).
    nombres_real = sorted(
        os.path.relpath(os.path.join(raiz, f), dir_real).replace(os.sep, "/")
        for raiz, _, archivos in os.walk(dir_real)
        for f in archivos if f.endswith(".csv")
    )
    nombres_nuevo = sorted(
        os.path.relpath(os.path.join(raiz, f), dir_nuevo).replace(os.sep, "/")
        for raiz, _, archivos in os.walk(dir_nuevo)
        for f in archivos if f.endswith(".csv")
    )
    # D-V3-051: tablas que aparecen en la regeneracion pero no estan
    # versionadas en outputs/v3/tables/ (p. ej. un script nuevo que escribe
    # una tabla y nadie la agrego al repositorio todavia).
    for nombre in nombres_nuevo:
        if nombre not in nombres_real:
            reporte.append(f"  TABLA NUEVA no versionada: {nombre}")
            contadores["nuevas"] += 1

    for nombre in nombres_real:
        ruta_real = os.path.join(dir_real, nombre)
        ruta_nuevo = os.path.join(dir_nuevo, nombre)
        if not os.path.exists(ruta_nuevo):
            if nombre in TABLAS_HISTORICAS_SIN_REGENERAR:
                reporte.append(f"  (historica, no se regenera por el pipeline, ver docstring): {nombre}")
                contadores["no_comparable"] += 1
                continue
            reporte.append(f"  TABLA FALTANTE en la regeneracion: {nombre}")
            contadores["faltan"] += 1
            continue
        if nombre in TABLAS_SIN_COMPARACION_DE_FORMA:
            reporte.append(f"  (sin comparar fila a fila, ver docstring): {nombre}")
            contadores["no_comparable"] += 1
            continue
        try:
            df_real = pd.read_csv(ruta_real)
            df_nuevo = pd.read_csv(ruta_nuevo)
        except Exception as e:
            reporte.append(f"  NO SE PUDO LEER: {nombre} ({e})")
            contadores["no_legible"] += 1
            continue
        if df_real.shape != df_nuevo.shape or list(df_real.columns) != list(df_nuevo.columns):
            reporte.append(
                f"  FORMA/COLUMNAS DISTINTAS: {nombre} "
                f"(guardado={df_real.shape}, regenerado={df_nuevo.shape})"
            )
            contadores["dif"] += 1
            continue
        diffs = _comparar_columnas_df(df_real, df_nuevo, tmp_root)
        if diffs:
            contadores["dif"] += 1
            detalle = "; ".join(f"{c}:{d}" for c, d in diffs[:5])
            reporte.append(f"  DIFERENCIA en {nombre}: {detalle}")
        else:
            contadores["ok"] += 1
    reporte.append(
        f"Tablas CSV: {contadores['ok']} identicas (tolerancia {TOLERANCIA:g}), "
        f"{contadores['dif']} con diferencia, {contadores['faltan']} faltantes, "
        f"{contadores['no_comparable']} no comparables (historicas o manifiesto), "
        f"{contadores['no_legible']} no legibles, {contadores['nuevas']} nuevas "
        f"(de {len(nombres_real)} ya versionadas)."
    )
    return contadores


def _sha256_archivo(ruta):
    import hashlib

    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for bloque in iter(lambda: f.read(65536), b""):
            h.update(bloque)
    return h.hexdigest()


def comparar_figuras(out_v3_real, out_v3_nuevo, reporte):
    """D-V3-054: compara outputs/v3/figures/ (recorriendo subcarpetas, igual
    que comparar_tablas). PNG: arreglo de pixeles RGBA via Pillow (ignora
    metadatos de texto embebidos, p. ej. "Software"). PDF: SHA-256 de los
    bytes (reproducible gracias a SOURCE_DATE_EPOCH, ver ejecutar_pipeline).
    Figuras faltantes en la regeneracion o nuevas no versionadas tambien
    cuentan como discrepancia."""
    import numpy as np
    from PIL import Image

    dir_real = os.path.join(out_v3_real, "figures")
    dir_nuevo = os.path.join(out_v3_nuevo, "figures")
    contadores = {"ok": 0, "dif": 0, "faltan": 0, "nuevas": 0}
    if not os.path.isdir(dir_nuevo):
        reporte.append("AVISO: no se genero outputs/v3/figures/ en la ejecucion regenerada.")
        return contadores

    nombres_real = sorted(
        os.path.relpath(os.path.join(raiz, f), dir_real).replace(os.sep, "/")
        for raiz, _, archivos in os.walk(dir_real)
        for f in archivos if f.lower().endswith((".png", ".pdf"))
    )
    nombres_nuevo = sorted(
        os.path.relpath(os.path.join(raiz, f), dir_nuevo).replace(os.sep, "/")
        for raiz, _, archivos in os.walk(dir_nuevo)
        for f in archivos if f.lower().endswith((".png", ".pdf"))
    )

    for nombre in nombres_nuevo:
        if nombre not in nombres_real:
            reporte.append(f"  FIGURA NUEVA no versionada: {nombre}")
            contadores["nuevas"] += 1

    for nombre in nombres_real:
        ruta_real = os.path.join(dir_real, nombre)
        ruta_nuevo = os.path.join(dir_nuevo, nombre)
        if not os.path.exists(ruta_nuevo):
            reporte.append(f"  FIGURA FALTANTE en la regeneracion: {nombre}")
            contadores["faltan"] += 1
            continue
        if nombre.lower().endswith(".png"):
            with Image.open(ruta_real) as im_real, Image.open(ruta_nuevo) as im_nuevo:
                a = np.asarray(im_real.convert("RGBA"))
                b = np.asarray(im_nuevo.convert("RGBA"))
            if a.shape != b.shape:
                reporte.append(f"  FIGURA DISTINTA (dimensiones {a.shape} vs {b.shape}): {nombre}")
                contadores["dif"] += 1
                continue
            n_dif = int(np.sum(np.any(a != b, axis=-1)))
            if n_dif > 0:
                reporte.append(f"  FIGURA DISTINTA ({n_dif} pixeles distintos): {nombre}")
                contadores["dif"] += 1
            else:
                contadores["ok"] += 1
        else:
            if _sha256_archivo(ruta_real) != _sha256_archivo(ruta_nuevo):
                reporte.append(f"  PDF DISTINTO: {nombre}")
                contadores["dif"] += 1
            else:
                contadores["ok"] += 1

    reporte.append(
        f"Figuras: {contadores['ok']} identicas (PNG por pixeles, PDF por SHA-256), "
        f"{contadores['dif']} con diferencia, {contadores['faltan']} faltantes, "
        f"{contadores['nuevas']} nuevas (de {len(nombres_real)} ya versionadas)."
    )
    return contadores


def comparar_dataset(tmp_root, reporte):
    """D-V3-051 (punto 6): compara data/processed/dataset_v3.csv regenerado
    contra el guardado, con las mismas reglas de comparar_tablas (columnas,
    forma, NaN, infinitos, tipo, tolerancia). Devuelve 1 si hay diferencia
    (o no se pudo comparar), 0 si es identico."""
    import pandas as pd

    ruta_real = os.path.join(ROOT, "data", "processed", "dataset_v3.csv")
    ruta_nuevo = os.path.join(tmp_root, "data", "processed", "dataset_v3.csv")
    if not os.path.exists(ruta_real):
        reporte.append("AVISO: no existe data/processed/dataset_v3.csv guardado; no se compara el dataset.")
        return 0
    if not os.path.exists(ruta_nuevo):
        reporte.append("DATASET FALTANTE en la regeneracion: data/processed/dataset_v3.csv")
        return 1
    try:
        df_real = pd.read_csv(ruta_real)
        df_nuevo = pd.read_csv(ruta_nuevo)
    except Exception as e:
        reporte.append(f"DATASET: NO SE PUDO LEER ({e})")
        return 1
    if df_real.shape != df_nuevo.shape or list(df_real.columns) != list(df_nuevo.columns):
        reporte.append(
            f"DATASET: FORMA/COLUMNAS DISTINTAS (guardado={df_real.shape}, regenerado={df_nuevo.shape})"
        )
        return 1
    diffs = _comparar_columnas_df(df_real, df_nuevo, tmp_root)
    if diffs:
        detalle = "; ".join(f"{c}:{d}" for c, d in diffs[:5])
        reporte.append(f"DATASET: DIFERENCIA en dataset_v3.csv: {detalle}")
        return 1
    reporte.append(f"DATASET: data/processed/dataset_v3.csv identico (tolerancia {TOLERANCIA:g}), {df_real.shape[0]} filas.")
    return 0


def verificar(ruta_reporte):
    conjunto = os.environ.get("CONJUNTO_PRINCIPAL", "S_RAW")
    subdir = "v3_std46" if conjunto == "S_RAW_STD46" else "v3"
    tmp_root = tempfile.mkdtemp(prefix="pmsm_v3_verificacion_")
    print(f"Directorio temporal aislado para la regeneracion: {tmp_root}")
    env = dict(os.environ)
    env["V3_OUTPUT_ROOT"] = tmp_root
    os.makedirs(os.path.join(tmp_root, "data", "processed"), exist_ok=True)
    os.makedirs(os.path.join(tmp_root, "outputs", subdir), exist_ok=True)

    reporte = []
    reporte.append("Verificacion de reproducibilidad - run_all_v3.py --verificar")
    reporte.append(f"CONJUNTO_PRINCIPAL: {conjunto} (outputs/{subdir}/)")
    reporte.append(f"Interprete: {sys.executable}")
    reporte.append(f"Directorio temporal (regeneracion aislada, no se sube a git): {tmp_root}")
    reporte.append("")

    t0 = time.time()
    try:
        tiempos = ejecutar_pipeline(env)
    except RuntimeError as e:
        reporte.append(f"PIPELINE FALLIDO: {e}")
        reporte.append("")
        reporte.append("VERIFICACION FALLIDA: el pipeline no completo todos los pasos.")
        _escribir_reporte(reporte, ruta_reporte)
        shutil.rmtree(tmp_root, ignore_errors=True)
        raise
    dt_total = time.time() - t0
    reporte.append(f"Pipeline completo regenerado en {dt_total:.1f} s ({len(tiempos)} pasos).")
    reporte.append("")

    out_v3_real = os.path.join(ROOT, "outputs", subdir)
    out_v3_nuevo = os.path.join(tmp_root, "outputs", subdir)

    reporte.append("## Hashes de modelos (D-V3-023)")
    modelos = comparar_hashes_modelos(out_v3_real, out_v3_nuevo, reporte)
    reporte.append("")
    reporte.append(f"## Tablas CSV (tolerancia {TOLERANCIA:g} en columnas numericas)")
    tablas = comparar_tablas(out_v3_real, out_v3_nuevo, reporte, tmp_root)
    reporte.append("")
    reporte.append("## Figuras (PNG por pixeles, PDF por SHA-256)")
    figuras = comparar_figuras(out_v3_real, out_v3_nuevo, reporte)
    reporte.append("")
    reporte.append("## Conjunto de datos procesado (D-V3-051)")
    dataset_dif = comparar_dataset(tmp_root, reporte)
    reporte.append("")
    reporte.append(
        "## Pasos no deterministas documentados (no se comparan bit a bit)\n"
        "- Columnas de tiempo de entrenamiento / duracion: dependen de la maquina.\n"
    )

    n_total = (
        modelos["difiere"] + modelos["faltante"]
        + tablas["dif"] + tablas["faltan"] + tablas["nuevas"] + tablas["no_legible"]
        + figuras["dif"] + figuras["faltan"] + figuras["nuevas"]
        + dataset_dif
    )
    if n_total == 0:
        reporte.append("VERIFICACION SUPERADA: 0 discrepancias")
    else:
        reporte.append(f"VERIFICACION FALLIDA: {n_total} discrepancias")

    _escribir_reporte(reporte, ruta_reporte)
    shutil.rmtree(tmp_root, ignore_errors=True)
    print(f"\nDirectorio temporal eliminado: {tmp_root}")
    return n_total


def _escribir_reporte(lineas, ruta_reporte):
    """D-V3-051: el reporte se escribe SIEMPRE en archivo (incluso si el
    pipeline falla), ademas de imprimirse."""
    texto = "\n".join(lineas)
    print(texto)
    os.makedirs(os.path.dirname(os.path.abspath(ruta_reporte)), exist_ok=True)
    with open(ruta_reporte, "w", encoding="utf-8") as f:
        f.write(texto + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument(
        "--verificar", action="store_true",
        help="Regenera el pipeline completo en un directorio aislado y compara contra outputs/v3/ (sin sobreescribirlo).",
    )
    parser.add_argument(
        "--reporte", default=DEFAULT_REPORTE,
        help="Ruta del reporte de --verificar; se escribe siempre (tambien si falla un paso del pipeline o hay "
             "discrepancias), ademas de imprimirse. Por defecto outputs/v3/verificacion_entorno_limpio.txt.",
    )
    args = parser.parse_args()

    if args.verificar:
        try:
            n_total = verificar(args.reporte)
        except RuntimeError:
            sys.exit(1)
        if n_total > 0:
            sys.exit(1)
    else:
        env = dict(os.environ)
        ejecutar_pipeline(env)


if __name__ == "__main__":
    main()
