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
| T5 | Pipeline | PASS | F4–F5 | 2026-09-06 |
| T6 | Reproducibilidad | PARCIAL (F3–F5 confirmado, F6 pendiente) | F5–F6 | 2026-09-06 |
| T7 | Equidad de comparación | PASS (en validation; test en F6) | F5–F6 | 2026-09-06 |
| T8 | Coherencia de claims | PENDIENTE | F7 | — |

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

**Estado:** PASS (con limitación declarada de N efectivo en F4, ver D-F4-007)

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
- [ ] `src/evaluate_models.py` produce las mismas métricas finales
- [ ] `src/make_figures.py` produce las mismas figuras

**Resultado (2026-09-06):** `build_dataset.py` y `train_models.py` se ejecutaron dos veces de forma independiente durante F3–F5, reproduciendo exactamente el mismo dataset (10 875 filas) y las mismas métricas de validation (macro-F1 HistGradientBoosting = 0.9842327829405831 en ambas corridas). `evaluate_models.py` y `make_figures.py` aún no existen (se crean en F6).

**Estado:** PARCIAL — reproducibilidad confirmada para F3–F5; pendiente para F6

---

## T7 — Equidad de Comparación

**Criterio de aceptación:** Baseline y modelo candidato usan exactamente el mismo protocolo de evaluación (mismo split, mismas métricas, mismos datos de test).

**Verificaciones requeridas:**
- [x] Baseline y candidatos evaluados sobre el mismo conjunto (validation en F5; test se abre en F6)
- [x] Mismas métricas calculadas para todos (`binary_metrics`, `multiclass_metrics`, `outputs/tables/validation_comparison.csv`)
- [x] Ningún baseline ni modelo recibió ajuste posterior al ver datos de test (test sin abrir en F5)

**Resultado (2026-09-06, F5):** El baseline físico, el baseline supervisado (LR) y los dos candidatos (RandomForest, HistGradientBoosting) se evaluaron con idéntico protocolo sobre `validation`, produciendo `outputs/tables/validation_comparison.csv`. La confirmación final sobre `test` corresponde a F6.

**Estado:** PASS (en validation; confirmación sobre test pendiente de F6)

---

## T8 — Coherencia de Claims

**Criterio de aceptación:** Cada claim principal tiene evidencia y limitación asociada en el informe final.

**Verificaciones requeridas:**
- [ ] Claim 1 (clasifica F0–F8): respaldado por métricas en test
- [ ] Claim 2 (variables son pertinentes): respaldado por análisis F3 y baseline comparativo
- [ ] Claim 3 (protocolo sin fuga): respaldado por T3, T4, T5
- [ ] Claim 4 (validación interna, no generalización): declarado explícitamente en conclusiones
- [ ] Limitación de sobretemperatura (F6–F8): declarada explícitamente
- [ ] No hay claims prohibidos en el texto final

**Resultado:** PENDIENTE — se ejecuta en F7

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

*Última actualización: 2026-09-06 — F5 completada: T5 y T7 en PASS, T6 PARCIAL (F6 pendiente); Gate G3 APROBADO (candidato: HistGradientBoosting).*
