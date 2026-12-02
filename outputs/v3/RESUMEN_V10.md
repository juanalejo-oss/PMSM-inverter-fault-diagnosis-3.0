# RESUMEN V10 — Reproducibilidad y cierre (protocolo v3, alcance completo §11-12)

**Rama:** `rev-gm2` · **Fecha:** 2026-12-02 · **Sigue:** `ops/protocolo_v3.md` §11-12.

**Historial de esta tarea:** una primera entrega de V10 (D-V3-032) ejecutó solo una parte de lo que pide el protocolo §11 (entorno, hashes, `close_f7` dinámico, LaTeX, tag), por una instrucción propia que acotó el alcance, no por una decisión del autor. Esta entrega **completa** el alcance íntegro del protocolo §11: `run_all_v3.py` con modo `--verificar`, ejecución en entorno virtual limpio, actualización de `README.md`, reapertura formal de los gates G2–G4, y corrección de la atribución de D-V3-032. Registrado como **D-V3-033**. **No se hace merge a `master`** en esta tarea (instrucción explícita del autor); el tag se mueve, pero permanece sobre `rev-gm2`.

## 1. Comando único de reproducibilidad

`run_all_v3.py` (raíz del repositorio) ejecuta en orden los 26 scripts de V1 (ingesta) a V10 (cierre), cada uno como subproceso independiente:

```bash
python run_all_v3.py              # regenera outputs/v3/ desde cero
python run_all_v3.py --verificar  # regenera en un directorio AISLADO (no toca lo guardado) y compara con tolerancia 1e-9
```

`--verificar` usa una variable de entorno nueva (`V3_OUTPUT_ROOT`, `src/config_v3.py`) para redirigir todas las salidas a un directorio temporal, sin modificar `outputs/v3/` ni `data/processed/dataset_v3.csv`; al terminar, compara automáticamente los hashes de los 10 modelos congelados y cada tabla CSV, y borra el directorio temporal.

**Bugs encontrados y corregidos al construir esta verificación** (ninguno afecta ningún resultado ya reportado; son errores de **ruta**, no de cálculo):
- `src/v7_detectores.py` leía `f5_pca_limits.csv` (referencia histórica pre-v3) con una ruta derivada de `OUT_V3`, que se rompía al redirigir las salidas. Se agregó `LEGACY_OUT_TABLES` en `config_v3.py`, siempre anclada a la raíz real del repositorio.
- `outputs/v3/tables/v6_ctrl_predicciones.csv` (agregada en D-V3-029) no tenía ningún script que la regenerara — se calculó una sola vez a mano. Se agregó su cálculo a `src/v6_ablacion.py` (derivado de `v6_matrices/S_CTRL.csv`, ya existente); el resultado regenerado es **idéntico** al archivo que ya estaba guardado.

## 2. Ejecución en entorno limpio (`outputs/v3/verificacion_entorno_limpio.txt`)

Entorno virtual nuevo, creado desde `requirements-lock.txt` (mismas versiones exactas: Python 3.14.4, scikit-learn 1.9.0, pandas 3.0.3, numpy 2.4.4, scipy 1.18.0), en un directorio fuera del repositorio. `run_all_v3.py --verificar` ejecutado con el intérprete de ese entorno:

```
Pipeline completo regenerado en 780,7 s (26 pasos).

## Hashes de modelos (D-V3-023)
Modelos: 10 con hash identico, 0 con hash distinto, 0 faltantes (de 10).

## Tablas CSV (tolerancia 1e-9 en columnas numericas)
  (sin comparar fila a fila, ver docstring): v10_manifiesto_resultados.csv
Tablas CSV: 58 identicas (tolerancia 1e-9), 0 con diferencia, 0 faltantes, 1 no comparables (de 59).
```

**Los 10 modelos congelados y 58 de las 59 tablas comparables se reproducen exactamente** (tolerancia 1e-9) en un entorno limpio. La única tabla no comparada es `v10_manifiesto_resultados.csv` mismo, por diseño: enumera recursivamente **todos** los archivos de `outputs/v3/`, incluidos los Markdown de autoría humana (`RESUMEN_Vx.md`, `ENTORNO.md`, `gates_v3.md`, este mismo archivo) que ningún script de este pipeline genera — no es una falla de reproducibilidad, es una limitación declarada del propio manifiesto (documentada en el docstring de `run_all_v3.py`).

**Pasos no deterministas documentados (no se fuerza su coincidencia):**
- Figuras PDF/PNG: matplotlib incrusta metadatos de fecha de creación; el contenido gráfico es el mismo, el hash de bytes no.
- Columnas de tiempo de entrenamiento (`fit_time_s`): dependen de la máquina y su carga, no del algoritmo; excluidas explícitamente de la comparación de tolerancia.
- Columnas de ruta absoluta (`archivo` en `v4_modelos_hashes.csv`): cambian porque `V3_OUTPUT_ROOT` cambia el directorio base; se comparan por nombre de archivo, no por texto completo.

## 3. Entorno y hashes

`outputs/v3/ENTORNO.md` + `requirements-lock.txt` (raíz del repositorio): Python 3.14.4, Windows-11-10.0.26200-SP0, scikit-learn 1.9.0, pandas 3.0.3, numpy 2.4.4, scipy 1.18.0, matplotlib 3.11.0, joblib 1.5.3. Semillas: `RANDOM_STATE=42` (modelos/pipelines, V3-V9); 10 semillas {0..9} (variabilidad algorítmica, V4/V5); semillas 0-29 (permutación V6, perturbaciones estocásticas V9); `np.random.default_rng(42)` (bootstrap por bloques, V5).

`outputs/v3/tables/v10_manifiesto_resultados.csv`: SHA-256 de los **181 archivos** existentes en `outputs/v3/` al cierre de esta entrega (incluye `gates_v3.md` y `verificacion_entorno_limpio.txt`, nuevos en esta tarea).

## 4. `close_f7` dinámico

`src/close_f7_v3.py` genera, leyendo todos los números de los CSV/JSON vigentes (sin ninguna cifra ni nombre de modelo escrito a mano): `outputs/v3/tables/v10_limitations.csv` (10 limitaciones) y `v10_objective_evidence_map.csv` (OE1-OE3).

## 5. Exportación LaTeX

`src/v10_cierre.py` → `outputs/v3/latex/*.tex` (booktabs, coma decimal, 3 decimales): `v4_modelos_hashes` (10 filas), `v5_resumen_global` (14), `v5_metricas_t1` (14), `v6_ablacion` (36), `v7_comparacion_T1` (20), `v8_politicas` (8), `v9_perturbaciones` (186).

## 6. README.md

Sección nueva "Protocolo v3 (revisión del director)": cómo reproducir todo con `run_all_v3.py`, estructura de `outputs/v3/`, qué se reporta como exploratorio, enlaces a `ops/protocolo_v3.md` y `ops/decision_log.md`.

## 7. Gates G2–G4

Reabiertos y re-evaluados con los criterios del protocolo v3 en `outputs/v3/gates_v3.md`: **G2 (protocolo válido) PASA, G3 (modelo candidato) PASA, G4 (cierre científico) PASA** — con la nota explícita de que el capítulo de resultados del manuscrito queda como tarea posterior, sin que eso condicione la evidencia ya cerrada (mismo criterio que la aprobación original de G4). No reemplaza la aprobación histórica bajo el protocolo anterior (`Plan_Maestro_Ejecutar.md` §18.4), que permanece registrada.

**Corrección posterior (D-V3-034):** la fila "ML vs. reglas físicas" de G3 decía que el elegido supera a B0–B4 en FAR(T1), lo cual no es exacto — B4 tiene FAR menor en prueba (6,87% frente a 11,76%, con recall 99,24% frente a 99,85%); B0 tiene FAR=0 de forma trivial. Corregido en `gates_v3.md` (la fila sigue PASA: el criterio es documentar la comparación, no que el ML supere en toda métrica). Se agregó **L11-v3** a `v10_limitations.csv` (ahora 11 limitaciones) con el mismo hecho, generada por `close_f7_v3.py` sin cifras escritas a mano.

## 8. Pruebas y registro

```
55 passed
```

Sin pruebas nuevas (consolidación de resultados ya calculados; los bugs de ruta corregidos no cambian ningún número ya reportado — se verificó que `v6_ctrl_predicciones.csv` regenerado es idéntico al existente, y los 10 hashes de modelos coinciden exactamente antes y después). `ops/decision_log.md`: **D-V3-033** (completa el alcance de V10, corrige la atribución de D-V3-032, sin merge a master).

## 9. Tag de entrega

`entrega-v3` se elimina y se vuelve a crear sobre el commit de este cierre, en `rev-gm2` (no en `master`). SHA final: ver D-V3-033.
