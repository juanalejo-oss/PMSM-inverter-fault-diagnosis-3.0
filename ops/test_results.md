# Resultados de Pruebas de Integridad y Validación
## PMSM Inverter Fault Diagnosis — Bacha et al. (2025)

**Proyecto:** Trabajo de grado Juan Pablo Alejo Lima — Universidad del Valle  
**Protocolo de pruebas:** 8 pruebas obligatorias definidas en Plan_Maestro_Ejecutar.md sección 8

---

## Resumen de Estado

| ID | Prueba | Estado | Fase | Fecha |
|----|--------|--------|------|-------|
| T1 | Integridad de datos | PASS (confirmado sobre dataset_canonical.csv) | F2–F3 | 2026-09-06 |
| T2 | Procedencia | PASS | F2–F3 | 2026-09-06 |
| T3 | Antífuga | PASS | F3–F4 | 2026-09-06 |
| T4 | Split | PASS (limitación N efectivo F4 declarada) | F4 | 2026-09-06 |
| T-DEP | Dependencia temporal y unidad experimental | PASS | F4-REV | 2026-09-07 |
| T5 | Pipeline | PASS | F4–F5 | 2026-09-06 |
| T6 | Reproducibilidad | PASS (F3–F6 confirmado, dos corridas independientes) | F5–F6 | 2026-09-07 |
| T7 | Equidad de comparación | PASS (validation, incl. Rama B one-class; test en F6) | F5–F6 | 2026-09-07 |
| T8 | Coherencia de claims | PASS | F6–F7 | 2026-10-16 |
| REV-GM | Correcciones del director (GAP, umbrales one-class, split-sensitivity, umbral de decisión, robustez/Wilson CI) | PASS (ver sección REV-GM) | post-G4 | 2026-11-25 |

---

## T1 — Integridad de Datos

**Criterio de aceptación:** No hay infinitos ni faltantes no tratados en predictores del dataset canónico.

**Verificaciones requeridas:**
- [ ] Conteo de NaN por columna en `dataset_canonical.csv`
- [ ] Conteo de inf/-inf por columna
- [ ] Conteo de duplicados exactos
- [ ] Columnas constantes (varianza = 0)
- [ ] Rango físicamente plausible por variable (0–1023 para ADC)

**Resultado F2 (sobre raw_data/dataset_CSV.csv — 2026-07-08):**
- [x] Nulos por columna: **0** en todas (Ia, Ib, VDC, IDC, T1, T2, T3, VD, FDD)
- [x] Infinitos por columna: **0** en todas
- [x] Duplicados exactos (todas las columnas): **17 filas** (0.16% de 10 892) → se eliminarán en `build_dataset.py` (ver D-F2-004)
- [x] Columnas constantes: **ninguna** — varianza mínima = 1.4 (VD), todas tienen varianza > 0
- [x] Rango ADC plausible (0–1023): Ia 350–651, Ib 355–647, VDC 494–518, IDC 488–517, T1 281–554, T2 357–542, T3 317–533, VD 494–523

**Resultado F3 (sobre data/processed/dataset_canonical.csv — 2026-09-06, `src/build_dataset.py`):**
- [x] Nulos por columna: **0**
- [x] Infinitos por columna: **0**
- [x] Duplicados exactos (Ia,Ib,VDC,IDC,T1,T2,T3,VD,FDD): **0** (17 eliminados respecto al raw, ver D-F3-004)
- [x] Columnas constantes: **ninguna**
- [x] Total muestras tras deduplicación: **10 875**

**Estado:** PASS — confirmado sobre `dataset_canonical.csv` en F3 (D-F3-005)

---

## T2 — Procedencia

**Criterio de aceptación:** Cada fila del dataset canónico tiene columnas `source_file` y `run_id` derivadas de los archivos raw. Estas columnas no aparecen entre predictores.

**Verificaciones requeridas:**
- [x] `source_file` presente en dataset canónico (no nula)
- [x] `run_id` presente en dataset canónico (no nulo)
- [x] `source_file` y `run_id` ausentes de la lista de features de cualquier modelo
- [x] Trazabilidad: cada valor de `source_file` corresponde a un archivo en `raw_data/`

**Resultado (2026-09-06, `src/build_dataset.py`):** `source_file` y `run_id` derivados del mapeo clase→archivo auditado en D-F2-001, sin nulos, marcados como `metadato_no_predictivo` en `outputs/tables/data_summary.csv` (D-F3-005).

**Estado:** PASS

---

## T3 — Antífuga

**Criterio de aceptación:** `Timestamp`, índice de fila, `source_file`, `run_id` y etiqueta (`FDD`) no aparecen en predictores. Las features `*_MovingAvg` y `*_RateOfChange` se recalcularon estrictamente dentro de cada partición del split, no sobre la serie completa.

**Verificaciones requeridas:**
- [x] Lista de predictores no contiene: Timestamp, source_file, run_id, FDD, índice de fila
- [x] No existen features de ventana (`*_MovingAvg`, `*_RateOfChange`) en el dataset canónico de F3 — el legado `processed_data/converted_dataset.csv` que sí las contenía queda excluido del pipeline (D-F3-003)
- [x] `Temp_Diff_Max` recalculado en `data/processed/dataset_split.csv` usando SOLO la mediana de F0 del train (D-F4-005), resolviendo la advertencia de fuga registrada en D-F3-002
- [x] Inspección del pipeline: `build_preprocessing_pipeline()` (`src/train_models.py`) se ajusta solo con train; ningún cálculo de F4 (pesos de clase, Temp_Diff_Max) usa validation ni test

**Resultado (2026-09-06, `src/train_models.py`):** Antifuga confirmada de extremo a extremo para el protocolo definido en F4. La verificación de que el pipeline de F5 (escalamiento, selección, tuning) efectivamente se ajusta solo con train queda pendiente de confirmarse cuando F5 lo implemente concretamente (ver T5).

**Estado:** PASS

---

## T4 — Split

**Criterio de aceptación:** No hay solapamiento temporal entre train, validation y test.

**Verificaciones requeridas:**
- [x] Índices o timestamps de train, val y test son disjuntos
- [x] El orden temporal es respetado: train < val < test (por clase/corrida)
- [x] Tamaño de cada partición documentado por clase con N efectivo

**Resultado (2026-09-06, `src/train_models.py::temporal_split`):** Verificación automática de disjunción y orden cronológico (máx índice train < mín índice validation < mín índice test) para las 9 clases: PASS. Tamaños por clase en `outputs/tables/split_sizes.csv`. Split 60/20/20 (D-F4-002). Única clase con N efectivo de test < 80: **F4 (68 muestras)**, declarada como limitación (D-F4-007).

**Advertencia metodológica añadida (revisión del tutor, 2026-09-07):** el "N efectivo" de D-F4-007 cuenta filas brutas, no observaciones estadísticamente independientes. La cuantificación de dependencia temporal (D-F4-REV-003, `outputs/tables/f4_temporal_dependence.csv`) muestra que el N efectivo real, tras corregir por autocorrelación, es mucho menor (p. ej. F1: N=415 filas de train, N efectivo≈2 bajo AR(1)). Ver **T-DEP** más abajo.

**Estado:** PASS (con limitación declarada de N efectivo en F4, ver D-F4-007, y de dependencia temporal, ver T-DEP)

---

## T-DEP — Dependencia Temporal y Unidad Experimental (prueba añadida por revisión del tutor, 2026-09-07)

**Criterio de aceptación:** la unidad experimental real debe quedar documentada sin ambigüedad, y debe cuantificarse que las muestras consecutivas no son observaciones independientes.

**Verificaciones requeridas:**
- [x] Tabla clase–source_file–run_id–n_corridas_independientes–n_muestras–train–validation–test
- [x] Autocorrelación (o medida equivalente) para variables representativas de cada familia de falla
- [x] N efectivo estimado o declaración explícita de que N sobreestima observaciones independientes
- [x] Terminología estandarizada ("validación temporal intra-corrida") en vez de "validación independiente"/"generalización"

**Resultado (2026-09-07, `src/train_models.py::build_experimental_unit_table`, `build_temporal_dependence_table`):**
- `outputs/tables/f4_experimental_unit.csv`: las 9 clases tienen `n_corridas_independientes = 1`; train/validation/test son segmentos de la misma corrida.
- `outputs/tables/f4_temporal_dependence.csv`: autocorrelación lag-1 entre 0.93 y 0.99 en todas las clases de falla (0.42 en F0); N efectivo (AR(1)) entre 2 y 24 observaciones independientes por clase de falla en train, frente a cientos de filas brutas.
- **Declaración formal incorporada** (D-F4-REV-006) en `Plan_Maestro_Ejecutar.md`, este documento y el manuscrito: *"...las métricas obtenidas cuantifican desempeño intra-corrida y no constituyen evidencia de generalización a nuevas realizaciones experimentales."*

**Estado:** PASS

---

## T5 — Pipeline

**Criterio de aceptación:** Escalamiento, imputación, selección y tuning se ajustan solo con train. Los pesos de clase y el umbral de clasificación se fijan antes de abrir el test. Las features de ventana no se recalculan con datos de validation ni del test.

**Verificaciones requeridas:**
- [x] Scaler/imputer se ajusta con `.fit()` solo sobre X_train — pipeline `build_preprocessing_pipeline()` definido en F4; F5 debe instanciarlo y ajustarlo solo con train
- [ ] Hiperparámetros seleccionados usando métricas de validation, no de test — pendiente, se ejecuta en F5
- [x] Pesos de clase fijados antes de abrir test — calculados en F4 solo con train (D-F4-004), test no se toca para esto
- [x] Ningún paso del pipeline accede a X_test durante el ajuste

**Resultado (2026-09-06, F5, `src/train_models.py`):** El `Pipeline` (`StandardScaler` + clasificador) se ajusta con `.fit(X_train, y_train, sample_weight=...)`; toda la comparación y selección de candidato usa exclusivamente `X_val`/`y_val`. No se realizó búsqueda de hiperparámetros (grid/random search): se usaron configuraciones fijas y documentadas por modelo (`outputs/tables/f5_candidate_hyperparams.csv`), y la selección del candidato se hizo por macro-F1 en validation entre esas configuraciones fijas (D-F5-004). Se declara como alcance de tuning limitado, no como incumplimiento antifuga: el test permaneció sin tocar en todo momento.

**Estado:** PASS

---

## T6 — Reproducibilidad

**Criterio de aceptación:** Los scripts regeneran el dataset canónico y las tablas/figuras críticas con los mismos resultados.

**Verificaciones requeridas:**
- [x] `src/build_dataset.py` regenera `dataset_canonical.csv` idénticamente desde `raw_data/`
- [x] `src/train_models.py` con semilla fija (`RANDOM_STATE=42`) produce el mismo modelo candidato
- [x] `src/evaluate_models.py` produce las mismas métricas finales
- [x] `src/make_figures.py` produce las mismas figuras

**Resultado (2026-09-07):** `build_dataset.py` y `train_models.py` se ejecutaron dos veces de forma independiente durante F3–F5, reproduciendo exactamente el mismo dataset (10 875 filas) y las mismas métricas de validation (macro-F1 HistGradientBoosting = 0.9842327829405831 en ambas corridas). `evaluate_models.py` se ejecutó dos veces sobre el test ya congelado (D-F6-001): las métricas fueron numéricamente idénticas en ambas corridas (macro-F1 test = 0.9020032… en ambas; solo se modificó texto descriptivo de `top_confusions.csv`, sin recalcular números). `make_figures.py` regenera las 4 figuras finales leyendo exclusivamente `outputs/tables/` (sin reentrenar ni volver a tocar el modelo o el test), lo que desacopla la generación de figuras del pipeline de entrenamiento.

**Secuencia de reproducción documentada (versión de Python 3.14, dependencias en `requirements.txt`, semilla 42):**
```
python src/build_dataset.py     # -> data/processed/dataset_canonical.csv
python src/analyze_data.py      # -> outputs/tables|figures/f2_*, series_temporales.png, correlacion.png
python src/train_models.py      # -> data/processed/dataset_split.csv, modelos F5 (Rama A y B)
python src/evaluate_models.py   # -> métricas finales de test (apertura unica, D-F6-001)
python src/make_figures.py      # -> confusion_matrix.png, f1_per_class.png, thermal_ablation.png, robustness.png
```

**Corrección de estado (F7, D-F7-004, 2026-10-16):** el resumen de cabecera de este documento marcaba T6 como "PARCIAL (F6 pendiente)" pese a que esta sección ya documentaba la verificación completa de F3–F6 con dos corridas independientes y resultados numéricamente idénticos. Se corrige el resumen a **PASS**; no se encontró ninguna discrepancia en el contenido de esta sección.

**Estado:** PASS

---

## T7 — Equidad de Comparación

**Criterio de aceptación:** Baseline y modelo candidato usan exactamente el mismo protocolo de evaluación (mismo split, mismas métricas, mismos datos de test).

**Verificaciones requeridas:**
- [x] Baseline y candidatos evaluados sobre el mismo conjunto (validation en F5; test se abre en F6)
- [x] Mismas métricas calculadas para todos (`binary_metrics`, `multiclass_metrics`, `outputs/tables/validation_comparison.csv`)
- [x] Ningún baseline ni modelo recibió ajuste posterior al ver datos de test (test sin abrir en F5)

**Resultado (2026-09-06, F5):** El baseline físico, el baseline supervisado (LR), los dos candidatos supervisados (RandomForest, HistGradientBoosting) y los tres detectores one-class (Isolation Forest, One-Class SVM, PCA_monitoring) se evaluaron con idéntico protocolo sobre `validation` en la tarea binaria común, produciendo `outputs/tables/f5_unsupervised_validation_comparison.csv`.

**Resultado (2026-09-07, F6):** el modelo candidato congelado se evaluó una única vez sobre `test`, con el mismo protocolo y las mismas métricas fijadas desde F4 (`outputs/tables/final_binary_metrics.csv`, `final_multiclass_metrics.csv`).

**Estado:** PASS

---

## T8 — Coherencia de Claims

**Criterio de aceptación:** Cada claim principal tiene evidencia y limitación asociada en el informe final.

**Verificaciones requeridas:**
- [x] Claim 1 (clasifica F0–F8): respaldado por métricas en test
- [x] Claim 2 (variables son pertinentes): respaldado por análisis F3 y baseline comparativo (Rama A y B)
- [x] Claim 3 (protocolo sin fuga): respaldado por T3, T4, T5
- [x] Claim 4 (validación interna, no generalización): declarado explícitamente en conclusiones
- [x] Limitación de sobretemperatura (F6–F8): declarada explícitamente y cuantificada (ablación térmica)
- [x] No hay claims prohibidos en el texto final (verificado por búsqueda de texto, ver abajo)

**Búsqueda de expresiones prohibidas (2026-09-07):** se buscó "generaliza", "mantenimiento predictivo (industrial) validado", "detección temprana", "confiabilidad operacional mejorada", "desempeño industrial" en `manuscript/`, `Plan_Maestro_Ejecutar.md` y `ops/`. Todas las coincidencias son: (a) parte de la lista de claims prohibidos declarados (Plan Maestro §1.3/§1.2), (b) formulaciones correctamente negadas ("sin generalización", "no demostrada", "requeriría módulo VEX"), o (c) referencias al módulo VEX opcional, claramente marcado como no activado. **No se encontró ningún claim que exceda la evidencia disponible.**

**Matriz de coherencia de claims (2026-09-07):**

| Claim | Evidencia | Limitación | Estado |
|---|---|---|---|
| Clasifica F0–F8 en las condiciones del dataset | `final_multiclass_metrics.csv`, `final_per_class_metrics.csv` (test): macro-F1=0.902 | Validación temporal intra-corrida (D-F4-REV-006); F4 con N test bajo (68) | **SUPPORTED** |
| ML supera al baseline físico y al baseline supervisado simple | `validation_comparison.csv`, `f5_unsupervised_validation_comparison.csv`: macro-F1 0.222 (físico) → 0.984 (validation) / 0.902 (test) | Comparación válida solo dentro de este dataset y banco experimental | **SUPPORTED** |
| Las variables eléctricas/térmicas contienen información discriminante | Rama A (supervisada) + Rama B (one-class, F1>0.93 sin ver etiquetas de falla) | Resolución limitada para distinguir rama exacta en fallas OC/SC (solo 2 sensores de corriente, D-F6-006) | **SUPPORTED** |
| Generaliza a nuevas corridas o a otros sistemas PMSM | Ninguna (no existen corridas independientes; módulo VEX no activado) | No hay corridas independientes para evaluar (D-F1-003, D-F4-REV-001) | **UNSUPPORTED** |
| Detecta fallas incipientes / el inicio de una falla | Ninguna | El dataset captura régimen permanente, no la transición normal→falla (D-F1-007, §1.3 del Plan Maestro) | **UNSUPPORTED** |
| F6–F8 se clasifican por firma térmica diferencial (dinámica de falla) | Ablación térmica (D-F6-004): "Solo_T" preserva recall=1.0, "Sin_T" colapsa a 0.20–0.28 | El modelo depende del **nivel** térmico absoluto, no de una dinámica diferencial (D-F5-005, D-F6-004) | **UNSUPPORTED** (reformulado como "por nivel térmico absoluto": **SUPPORTED**) |
| Mantenimiento predictivo industrial validado / confiabilidad operacional mejorada | Ninguna | Alcance es clasificación diagnóstica offline con validación interna; no se ha desplegado ni evaluado en planta | **UNSUPPORTED (prohibido)** |

**Estado:** PASS

---

## REV-GM — Verificaciones añadidas por la revisión del director (2026-11-25)

Tras el cierre de G4, el director de tesis pidió 5 correcciones metodológicas (ver `ops/decision_log.md`, sección "REV-GM", D-REVGM-001 a D-REVGM-005, y `outputs/RESUMEN_CAMBIOS_GM.md`). Estas verificaciones no reabren G1–G4; corrigen el protocolo bajo el cual ya fueron aprobados.

### T-GAP — Brecha antifuga entre particiones (D-REVGM-001)

**Criterio de aceptación:** entre train y validation, y entre validation y test, debe haber al menos GAP=50 muestras de separación por clase, para evitar que muestras casi idénticas por autocorrelación queden en particiones distintas.

**Resultado (2026-11-25, `src/train_models.py::main`):** verificación automática (estilo T4) para las 9 clases: **PASS**. `outputs/tables/split_sizes.csv` incluye la columna `n_gap`.

**Estado:** PASS

### T7 (actualización) — Equidad de comparación de la Rama B sin fuga de etiquetas

**Resultado (2026-11-25):** antes de esta revisión, el umbral (y el `nu` de One-Class SVM) de los detectores one-class se elegía maximizando F1 con las etiquetas de falla — una fuga de supervisión que T7 no detectaba porque evaluaba "mismo protocolo para todos", no "protocolo verdaderamente no supervisado para los one-class". Corregido en D-REVGM-002: umbral = percentil 95 sobre F0-validation (IF, OCSVM) o F0-train (PCA); `nu` fijo. Ningún hiperparámetro de la Rama B se elige ya usando F1–F8.

**Estado:** PASS (con la corrección incorporada; el Estado del T7 original no cambia, se fortalece su evidencia)

### T6 (actualización) — Reproducibilidad con campeón dinámico

**Resultado (2026-11-25):** `src/evaluate_models.py` ya no asume `CHAMPION_NAME` fijo; lee `outputs/models/champion.json` (escrito por `train_models.py` tras D-F5-004). Se ejecutó el flujo completo desde cero (`build_dataset.py` → `analyze_data.py` → `train_models.py` → `evaluate_models.py` → `make_figures.py`) sin errores; el único cambio frente al estado ya comprometido en `outputs/` fueron las figuras regeneradas (deterministas) — confirma reproducibilidad end-to-end bajo el protocolo corregido.

**Estado:** PASS

### T8 (corrección de cifra, no de estado) — Claim 1 con el protocolo corregido

La fila "Clasifica F0–F8..." de la matriz de T8 citaba macro-F1=0.902 (HistGradientBoosting, protocolo anterior a D-REVGM-001). Con el protocolo corregido, el modelo congelado es **RandomForest** y macro-F1 (test) = **0.9319** (mejor que antes, ver `outputs/RESUMEN_CAMBIOS_GM.md` §2). El estado del claim **no cambia** (sigue **SUPPORTED**); solo se actualiza la cifra y el nombre del modelo. Las demás filas de la matriz de T8 (generalización, detección temprana, firma térmica, mantenimiento predictivo) no dependen del valor exacto de macro-F1 y permanecen sin cambios.

**Estado:** PASS

---

## Pruebas QA de F2 — COMPLETADAS (reproducibles por src/analyze_data.py)

*Todas reproducibles ejecutando: `python src/analyze_data.py`*

### QA-F2-03 — Integridad del dataset raw

**Criterio:** 0 nulos, 0 infinitos, 0 columnas constantes, todos los valores en rango ADC 0–1023. Total de muestras = 10 892.

**Resultado (2026-07-13) — COMPLETADO (reproducible):**

| Verificación | Resultado | Estado |
|---|---|---|
| Nulos | 0 | PASS |
| Infinitos | 0 | PASS |
| Columnas constantes | 0 | PASS |
| Valores fuera de 0–1023 | 0 | PASS |
| Duplicados exactos | 17 (0.16%) | ACCION → eliminar en build_dataset.py |
| Total muestras | 10 892 | PASS |

Script: `src/analyze_data.py` → `outputs/tables/f2_data_quality.csv`

### QA-F2-04 — Distribución de clases y desbalance

**Criterio:** Documentar distribución completa F0–F8. Si razón máxima de desbalance > 5:1, se requieren pesos de clase en entrenamiento.

**Resultado (2026-07-13) — COMPLETADO:**

Razón máxima de desbalance: F0/F4 = 4295/341 = **12.6:1** → pesos de clase **obligatorios** en F5.

Script: `src/analyze_data.py` → `outputs/tables/f2_class_distribution.csv` · `outputs/figures/f2_class_distribution.png`

### QA-F2-01 — Diagnóstico de confound F6–F8 (temperatura absoluta)

**Criterio:** AUC > 0.85 → declarar limitación y considerar feature diferencial `Temp_Diff_Max`.

**Resultado (2026-07-08) — CONFIRMADO, AUC CRÍTICO:**

| Clase | Sensor | AUC (vs otras clases OT) | AUC (vs F0) |
|-------|--------|--------------------------|-------------|
| F6 | T1 | **0.998** | **1.000** |
| F6 | T2 | 0.968 | 0.975 |
| F6 | T3 | 0.905 | 0.639 |
| F7 | T1 | 0.549 | **1.000** |
| F7 | T2 | 0.867 | **0.998** |
| F7 | T3 | 0.616 | 0.696 |
| F8 | T1 | **1.000** | 0.986 |
| F8 | T2 | 0.535 | **1.000** |
| F8 | T3 | **1.000** | **1.000** |

**Interpretación física:** En cuentas ADC, el termistor NTC en divisor de voltaje produce valores MENORES cuando la temperatura real es MAYOR. Las medias por clase confirman esto: F0 (normal): T1≈510, T2≈501, T3≈476. F6 (HB1 caliente): T1≈319. F8 (HB3 caliente): T3≈376.

**Decisión:** Limitación estructural confirmada (ver D-F2-006). La temperatura absoluta sola separa casi perfectamente las clases de sobretemperatura. El modelo puede aprender nivel térmico absoluto en lugar de la firma dinámica de la falla. Se requiere análisis de feature `Temp_Diff_Max` en F3 y análisis de importancia en F5.

Script: `src/analyze_data.py` → `outputs/tables/f2_thermal_confound_auc.csv` · `outputs/figures/f2_thermal_signatures_by_class.png`

**Estado: COMPLETADO (2026-07-13)**

### QA-F2-02 — Diagnóstico de confound F6–F8 (índice temporal)

**Criterio:** AUC > 0.75 → declarar limitación.

**Resultado (2026-07-08) — CONFIRMADO:**

| Clase | AUC (índice de fila vs otras clases OT) |
|-------|----------------------------------------|
| F6 | **1.000** |
| F7 | 0.548 |
| F8 | **1.000** |

**Interpretación:** Las muestras de F6 y F8 están completamente separadas temporalmente del resto de clases OT. Esto confirma que el orden de concatenación en el dataset CSV introduce fuga temporal. Se debe aplicar split estrictamente temporal por clase en F4 para que el test corresponda al final de cada corrida, no a una mezcla. La variable índice de fila (posición en el CSV) nunca debe ser predictor.

Script: `src/analyze_data.py` → `outputs/tables/f2_temporal_confound_auc.csv` · `outputs/figures/f2_temporal_order_by_class.png`

**Estado: COMPLETADO (2026-07-13)**

---

## Pruebas QA de F3 — COMPLETADAS (reproducibles por src/build_dataset.py y src/analyze_data.py)

### QA-F3-01 — Construcción del dataset canónico

**Criterio:** Dataset regenerable desde raw, 0 nulos/infinitos/duplicados/columnas constantes tras deduplicación.

**Resultado (2026-09-06):**

| Verificación | Resultado | Estado |
|---|---|---|
| Filas crudas | 10 892 | — |
| Duplicados exactos eliminados | 17 | ACCIÓN aplicada |
| Filas dataset canónico | 10 875 | PASS |
| Nulos | 0 | PASS |
| Infinitos | 0 | PASS |
| Columnas constantes | 0 | PASS |
| `source_file` / `run_id` presentes y no nulos | Sí | PASS |

Script: `src/build_dataset.py` → `data/processed/dataset_canonical.csv` · `outputs/tables/data_summary.csv`

### QA-F3-02 — Pertinencia de variables (correlación y series representativas)

**Criterio:** Documentar correlación entre predictores y comportamiento temporal representativo por familia de falla, sin introducir features de ventana.

**Resultado (2026-09-06):** Correlación Ia–Ib = -0.77 (fases complementarias, coherente con topología half-bridge). `Temp_Diff_Max` anti-correlacionado con T1 (-0.85), T2 (-0.60), T3 (-0.44), consistente con su construcción como diferencia respecto a la línea base de F0. VDC, IDC y VD no muestran correlación relevante con el resto de predictores.

Script: `src/analyze_data.py` → `outputs/figures/series_temporales.png` · `outputs/figures/correlacion.png`

**Estado: COMPLETADO (2026-09-06)**

---

## Pruebas QA de F4 — COMPLETADAS (reproducibles por src/train_models.py)

### QA-F4-01 — Split temporal bloqueado por clase

**Criterio:** Sin solapamiento entre train/validation/test; orden cronológico respetado; tamaño por clase documentado con N efectivo.

**Resultado (2026-09-06):**

| Clase | n_train | n_validation | n_test | N efectivo test ≥ 80 |
|---|---:|---:|---:|---|
| F0 | 2573 | 857 | 859 | Sí |
| F1 | 415 | 138 | 139 | Sí |
| F2 | 672 | 224 | 225 | Sí |
| F3 | 244 | 81 | 82 | Sí |
| F4 | 200 | 66 | 68 | **No** |
| F5 | 246 | 82 | 82 | Sí |
| F6 | 512 | 170 | 172 | Sí |
| F7 | 1040 | 346 | 348 | Sí |
| F8 | 620 | 206 | 208 | Sí |

Script: `src/train_models.py` → `data/processed/dataset_split.csv` · `outputs/tables/split_sizes.csv` · `outputs/figures/f4_split_diagram.png`

### QA-F4-02 — Pesos de clase (solo train)

**Criterio:** Obligatorio para F3, F4, F5 (Plan Maestro F4.7).

**Resultado:** Pesos calculados solo con train; F4 (peso 3.623) y F3 (2.970) reciben los pesos más altos, seguidos de F5 (2.946). Ver `outputs/tables/f4_class_weights.csv`.

### QA-F4-03 — Confound térmico F6–F8 en el split

**Criterio:** Verificar si el test set de sobretemperatura corresponde sistemáticamente a temperaturas más altas que train.

**Resultado (2026-09-06):** Confirmado sesgo térmico intra-corrida en el sensor primario de cada clase (F6/T1, F7/T2, F8/T3: test más caliente que train). Decisión aplicada: se declara que la evaluación de F6–F8 en F6/G4 refleja régimen permanente sin generalización a corridas nuevas (D-F4-006).

Script: `src/train_models.py` → `outputs/tables/f4_thermal_confound_split.csv`

**Estado: COMPLETADO (2026-09-06)**

---

## Pruebas QA de F5 — COMPLETADAS (reproducibles por src/train_models.py)

### QA-F5-01 — Comparación baseline–modelo en validation

**Criterio:** Baseline físico, baseline supervisado y candidatos evaluados bajo el mismo protocolo; ML debe documentarse si mejora, iguala o no supera al baseline físico.

**Resultado (2026-09-06):**

| Modelo | Tipo | Macro-F1 | Recall falla | False alarm rate |
|---|---|---:|---:|---:|
| baseline_fisico | baseline físico | 0.2223 | 0.9992 | 0.1727 |
| baseline_LR | baseline supervisado | 0.8990 | 0.9970 | 0.2019 |
| RandomForest | candidato | 0.9803 | 0.9977 | 0.0222 |
| HistGradientBoosting | candidato | 0.9842 | 0.9977 | 0.0175 |

**Candidato seleccionado (regla D-F1-006/D-F5-004): HistGradientBoosting.** ML mejora sustancialmente sobre ambos baselines.

Script: `src/train_models.py` → `outputs/tables/validation_comparison.csv` · `outputs/figures/f5_validation_comparison.png` · `outputs/models/`

### QA-F5-02 — Importancia T1/T2/T3 vs Temp_Diff_Max (confound F6–F8)

**Criterio (D-F2-006 punto 3–4):** Reportar importancia de temperatura absoluta vs. feature diferencial; declarar explícitamente si el modelo usa temperatura absoluta.

**Resultado (2026-09-06):** Importancia T1+T2+T3 = 0.8046 vs. Temp_Diff_Max = 0.0108 (permutation importance, validation). El modelo depende abrumadoramente de temperatura absoluta. Baseline térmico dedicado alcanza macro-F1=0.591 solo en F6–F8, y HistGradientBoosting llega a 1.000 en el mismo subconjunto — consistente con clasificación por nivel térmico, no por firma dinámica.

Script: `src/train_models.py` → `outputs/tables/f5_feature_importance.csv` · `outputs/tables/f5_thermal_baseline_vs_candidate.csv`

**Estado: COMPLETADO (2026-09-06)**

---

## Pruebas QA de F5 Rama B — COMPLETADAS (revisión del tutor, 2026-09-07)

### QA-F5-03 — Detección one-class ajustada exclusivamente con F0-train

**Criterio:** Isolation Forest, One-Class SVM y PCA_monitoring deben ajustarse solo con F0-train (scaler incluido); hiperparámetros/umbrales solo con validation; test sin abrir.

**Resultado (2026-09-07):**

| Modelo | Tipo | Recall falla | F1 | FAR | ROC-AUC | PR-AUC |
|---|---|---:|---:|---:|---:|---:|
| Isolation Forest | one-class | 0.9855 | 0.9329 | 0.1949 | 0.9693 | 0.9789 |
| One-Class SVM | one-class | 0.9931 | 0.9746 | 0.0688 | 0.9871 | 0.9910 |
| PCA_monitoring | one-class | 0.9901 | 0.9332 | 0.2019 | 0.9672 | 0.9774 |

Mejor detector one-class: **One-Class SVM**. Todos quedan por debajo de los clasificadores supervisados (HistGradientBoosting F1=0.9932), como es esperable al no usar etiquetas de falla durante el ajuste. Recall de anomalía por clase F1–F8 (`outputs/tables/f5_unsupervised_recall_by_fault.csv`): ≥0.99 en F3–F8; menor en F1 (0.96–0.97) y F2 (0.94–0.98) — los circuitos abiertos son más difíciles de detectar como anomalía.

Script: `src/train_models.py` (sección "F5 RAMA B") → `outputs/tables/f5_unsupervised_hyperparams.csv`, `f5_pca_limits.csv`, `f5_unsupervised_recall_by_fault.csv`, `f5_unsupervised_validation_comparison.csv` · `outputs/figures/f5_supervised_vs_unsupervised_binary.png` · `outputs/models/{IsolationForest,OneClassSVM,PCA_monitoring}.joblib`

**Verificado:** ningún modelo usó F1–F8/validation/test para ajuste; scaler y PCA ajustados solo con F0-train; umbrales elegidos solo con validation; test sin abrir.

**Estado: COMPLETADO (2026-09-07)**

---

## Declaración formal de limitación metodológica (revisión del tutor, 2026-09-07)

> Debido a que cada condición F0–F8 está representada esencialmente por una única corrida experimental, la partición train/validation/test se realiza sobre segmentos temporales no solapados de la misma corrida. En consecuencia, las métricas obtenidas cuantifican desempeño intra-corrida y no constituyen evidencia de generalización a nuevas realizaciones experimentales.

Esta declaración aplica a todas las métricas reportadas en F4, F5 y F6 de este trabajo, y se repite en `Plan_Maestro_Ejecutar.md` y en el manuscrito.

---

## Pruebas QA de F6 — COMPLETADAS (test abierto una única vez, 2026-09-07)

### QA-F6-01 — Métricas finales de test

**Resultado:** macro-F1=0.9020, balanced accuracy=0.9292 (multiclase); recall_falla=0.9985, FAR=0.1548, FNR=0.0015 (binaria). Desempeño inferior al de validation (macro-F1=0.9842), consistente con la naturaleza de validación temporal intra-corrida (D-F6-002).

Script: `src/evaluate_models.py` → `outputs/tables/final_binary_metrics.csv`, `final_multiclass_metrics.csv`, `final_per_class_metrics.csv`, `confusion_matrix_final.csv` · `outputs/figures/confusion_matrix.png`, `f1_per_class.png`

### QA-F6-02 — Ablación térmica

**Resultado:** Full macro-F1=0.902 (recall F6/F7/F8=1.000); Solo_T macro-F1=0.822 (recall F6/F7/F8=1.000); Sin_T macro-F1=0.462 (recall F6/F7/F8=0.20–0.28). Confirma cuantitativamente la dependencia de F6–F8 en temperatura absoluta.

Script: `src/evaluate_models.py` → `outputs/tables/thermal_ablation.csv` · `outputs/figures/thermal_ablation.png`

### QA-F6-03 — Robustez a ruido de medición

**Resultado:** macro-F1 cae de 0.902 (0% ruido) a 0.512 (10% ruido); degradación gradual y cuantificada, sin reentrenamiento.

Script: `src/evaluate_models.py` → `outputs/tables/robustness_test.csv` · `outputs/figures/robustness.png`

### QA-F6-04 — Confusiones principales

**Resultado:** F0→F2 (8.7% de F0), F0→F1 (6.2% de F0), F3→F4 (31.7% de F3), cada una con explicación física documentada (D-F6-006).

Script: `src/evaluate_models.py` → `outputs/tables/top_confusions.csv`

**Estado: COMPLETADO (2026-09-07)**

---

*Última actualización: 2026-09-07 — F6 completada (apertura única de test, ablación térmica, robustez, confusiones); T5, T6, T7 en PASS; T8 con matriz de claims completa y PASS; F1–F5 permanecen con sus gates aprobados (G1, G2, G3).*

---

## Cierre de F7 — Documentación e Informe (2026-10-16)

### QA-F7-01 — Consolidación de limitaciones y mapa objetivo–evidencia

**Criterio:** Toda limitación declarada en F1–F6 debe quedar consolidada con su efecto sobre las conclusiones; cada objetivo específico (OE1–OE3) debe tener evidencia y resultado final trazables.

**Resultado (2026-10-16, `src/close_f7.py`, sin recalcular ninguna métrica):**

- `outputs/tables/f7_limitations.csv`: 10 limitaciones (L1–L10), cada una con `evidencia` (archivo/decisión fuente) y `efecto_sobre_conclusiones`.
- `outputs/tables/f7_objective_evidence_map.csv`: OE1 (F1–F3), OE2 (F4–F5), OE3 (F6–F7), cada uno con evidencia clave, resultado final y limitaciones asociadas.
- `outputs/figures/f7_pipeline_architecture.png`: diagrama del pipeline completo F1–F7 (raw → dataset canónico → split/antifuga → baselines/candidatos/one-class → modelo congelado → test → tablas/figuras → cierre).

**Estado: COMPLETADO (2026-10-16)**

### QA-F7-02 — Revisión final de T1–T8

**Resultado (2026-10-16):** las ocho pruebas obligatorias quedan en **PASS**. Única corrección: el resumen de T6 se actualizó de "PARCIAL" a "PASS" para reflejar el contenido ya documentado en la sección T6 (verificación F3–F6 con dos corridas independientes, D-F7-004). Ninguna prueba requirió reabrir el test ni recalcular métricas.

**Estado: COMPLETADO (2026-10-16)**

### Cierre de Gate G4

**Gate G4 — Cierre científico: APROBADO (2026-10-16, D-F7-005 en `ops/decision_log.md`).** Los tres objetivos específicos tienen evidencia verificable; dataset, scripts, tablas y figuras se regeneran desde `src/` (T6 PASS); el texto no excede el alcance (T8 PASS, sin claims prohibidos); se distingue explícitamente validación temporal intra-corrida de generalización externa; las limitaciones quedan explícitas en `outputs/tables/f7_limitations.csv`.

**F1–F7 quedan formalmente cerradas bajo el alcance de validación interna temporal, sin módulo VEX activado.**

---

*Última actualización: 2026-10-16 — F7 completada: limitaciones consolidadas (QA-F7-01), T1–T8 revisadas con T6 corregido a PASS (QA-F7-02), Gate G4 APROBADO. Proyecto cerrado bajo alcance de validación interna temporal.*
