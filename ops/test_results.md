# Resultados de Pruebas de Integridad y Validación
## PMSM Inverter Fault Diagnosis — Bacha et al. (2025)

**Proyecto:** Trabajo de grado Juan Pablo Alejo Lima — Universidad del Valle  
**Protocolo de pruebas:** 8 pruebas obligatorias definidas en Plan_Maestro_Ejecutar.md sección 8

---

## Resumen de Estado

| ID | Prueba | Estado | Fase | Fecha |
|----|--------|--------|------|-------|
| T1 | Integridad de datos | PENDIENTE | F2–F3 | — |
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

**Resultado:** PENDIENTE — se ejecuta en F2/F3 sobre `data/processed/dataset_canonical.csv`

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

## Pruebas Adicionales de F2 (QA de Datos)

*(Se registran aquí al ejecutar la auditoría de datos en F2)*

### QA-F2-01 — Diagnóstico de confound F6–F8 (temperatura absoluta)

**Criterio:** AUC de temperatura absoluta (T1, T2 o T3) como predictor univariado de clases de sobretemperatura, calculado sobre el dataset completo. Si AUC > 0.85, declarar como limitación y considerar feature diferencial `Temp_Diff_Max`.

**Resultado:** PENDIENTE

### QA-F2-02 — Diagnóstico de confound F6–F8 (índice temporal)

**Criterio:** AUC del índice de fila (posición temporal) como predictor univariado de clases de sobretemperatura. Si AUC > 0.75, declarar como limitación.

**Resultado:** PENDIENTE

---

*Última actualización: 2026-06-26 — Plantilla creada en F1. Todas las pruebas PENDIENTE.*
