# Resultados de Pruebas de Integridad y Validación
## PMSM Inverter Fault Diagnosis — Bacha et al. (2025)

**Proyecto:** Trabajo de grado Juan Pablo Alejo Lima — Universidad del Valle  
**Protocolo de pruebas:** 8 pruebas obligatorias definidas en Plan_Maestro_Ejecutar.md sección 8

---

## Resumen de Estado

| ID | Prueba | Estado | Fase | Fecha |
|----|--------|--------|------|-------|
| T1 | Integridad de datos | PARCIAL (F2 OK via script, falta canónico) | F2–F3 | 2026-07-13 |
| T2 | Procedencia | PENDIENTE | F2–F3 | — |
| T3 | Antífuga | PENDIENTE | F3–F4 | — |
| T4 | Split | PENDIENTE | F4 | — |
| T5 | Pipeline | PENDIENTE | F4–F5 | — |
| T6 | Reproducibilidad | PENDIENTE | F5–F6 | — |
| T7 | Equidad de comparación | PENDIENTE | F5–F6 | — |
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

**Estado:** PARCIAL — se confirma sobre `dataset_canonical.csv` en F3

---

## T2 — Procedencia

**Criterio de aceptación:** Cada fila del dataset canónico tiene columnas `source_file` y `run_id` derivadas de los archivos raw. Estas columnas no aparecen entre predictores.

**Verificaciones requeridas:**
- [ ] `source_file` presente en dataset canónico (no nula)
- [ ] `run_id` presente en dataset canónico (no nulo)
- [ ] `source_file` y `run_id` ausentes de la lista de features de cualquier modelo
- [ ] Trazabilidad: cada valor de `source_file` corresponde a un archivo en `raw_data/`

**Resultado:** PENDIENTE — se ejecuta en F3 al construir `dataset_canonical.csv`

---

## T3 — Antífuga

**Criterio de aceptación:** `Timestamp`, índice de fila, `source_file`, `run_id` y etiqueta (`FDD`) no aparecen en predictores. Las features `*_MovingAvg` y `*_RateOfChange` se recalcularon estrictamente dentro de cada partición del split, no sobre la serie completa.

**Verificaciones requeridas:**
- [ ] Lista de predictores no contiene: Timestamp, source_file, run_id, FDD, índice de fila
- [ ] Si existen features de ventana (MovingAvg, RateOfChange): recalculadas dentro de cada split
- [ ] Inspección del pipeline: ninguna transformación usa datos de validation o test durante el ajuste

**Resultado:** PENDIENTE — se ejecuta en F3/F4

---

## T4 — Split

**Criterio de aceptación:** No hay solapamiento temporal entre train, validation y test.

**Verificaciones requeridas:**
- [ ] Índices o timestamps de train, val y test son disjuntos
- [ ] El orden temporal es respetado: train < val < test (por clase/corrida)
- [ ] Tamaño de cada partición documentado por clase con N efectivo

**Resultado:** PENDIENTE — se ejecuta en F4

---

## T5 — Pipeline

**Criterio de aceptación:** Escalamiento, imputación, selección y tuning se ajustan solo con train. Los pesos de clase y el umbral de clasificación se fijan antes de abrir el test. Las features de ventana no se recalculan con datos de validation ni del test.

**Verificaciones requeridas:**
- [ ] Scaler/imputer se ajusta con `.fit()` solo sobre X_train
- [ ] Hiperparámetros seleccionados usando métricas de validation, no de test
- [ ] Pesos de clase fijados antes de abrir test
- [ ] Ningún paso del pipeline accede a X_test durante el ajuste

**Resultado:** PENDIENTE — se ejecuta en F4/F5

---

## T6 — Reproducibilidad

**Criterio de aceptación:** Los scripts regeneran el dataset canónico y las tablas/figuras críticas con los mismos resultados.

**Verificaciones requeridas:**
- [ ] `src/build_dataset.py` regenera `dataset_canonical.csv` idénticamente desde `raw_data/`
- [ ] `src/train_models.py` con semilla fija produce el mismo modelo candidato
- [ ] `src/evaluate_models.py` produce las mismas métricas finales
- [ ] `src/make_figures.py` produce las mismas figuras

**Resultado:** PENDIENTE — se ejecuta en F5/F6

---

## T7 — Equidad de Comparación

**Criterio de aceptación:** Baseline y modelo candidato usan exactamente el mismo protocolo de evaluación (mismo split, mismas métricas, mismos datos de test).

**Verificaciones requeridas:**
- [ ] Baseline evaluado sobre el mismo test set que el modelo candidato
- [ ] Mismas métricas calculadas para ambos
- [ ] Ningún baseline recibe ajuste posterior al ver el test

**Resultado:** PENDIENTE — se ejecuta en F5/F6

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

*Última actualización: 2026-06-26 — Plantilla creada en F1. Todas las pruebas PENDIENTE.*
