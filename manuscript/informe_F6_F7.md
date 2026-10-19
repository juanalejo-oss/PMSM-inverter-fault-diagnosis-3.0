# Informe de Fases F6–F7 — Evaluación Diagnóstica, Robustez y Cierre Científico

**Proyecto:** Detección de fallas en sistemas de accionamiento con variadores de frecuencia y motores PMSM mediante aprendizaje automático
**Autor:** Juan Pablo Alejo Lima — Maestría en Automatización, Universidad del Valle
**Dataset:** Bacha et al. (2025) — 10 892 muestras crudas, condiciones F0–F8
**Fecha:** 2026-09-07 (F6) / 2026-10-16 (F7, cierre)
**Estado de fases:** COMPLETADAS — Gate G4 (Cierre científico) **APROBADO**
**Nota de terminología:** este trabajo realiza **validación temporal intra-corrida**, no validación independiente ni generalización experimental (ver `manuscript/informe_F3_F4_F5.md`, Adenda).

---

## Resumen ejecutivo

| Fase | Propósito | Gate | Estado |
|---|---|---|---|
| F6 | Evaluación única del modelo congelado en test, robustez y análisis de errores | — (sin gate propio) | COMPLETADA |
| F7 | Cierre, documentación y decisión final | **G4 — Cierre científico** | **APROBADO** |

**Resultado final:** el modelo candidato congelado (**HistGradientBoosting**, D-F6-001) alcanza **macro-F1 = 0.902** y **recall de falla = 0.9985** en el test final (abierto exactamente una vez, D-F6-002), frente a **macro-F1 = 0.984** observado en validation. La caída es consistente con la validación temporal intra-corrida: el segmento de test es el tramo más alejado de train dentro de la misma corrida.

**El proyecto queda cerrado bajo el alcance comprometido desde F1:** clasificación diagnóstica *offline* de condiciones F0–F8 con validación interna temporal, sin despliegue industrial, sin estimación de vida útil remanente y sin generalización a nuevas corridas o sistemas PMSM (módulo VEX no activado).

---

## Fase F6 — Evaluación Diagnóstica y Robustez

### Objetivo

Evaluar una única vez el modelo congelado en el test interno, comparar contra el baseline y explicar límites y errores, sin posibilidad de retroceder a F5.

### Tabla F6.1 — Métricas finales de test frente a validation

| Métrica | Validation (F5) | Test (F6, apertura única) |
|---|---:|---:|
| Macro-F1 | 0.9842 | **0.9020** |
| Balanced accuracy (multiclase) | 0.9854 | **0.9292** |
| Recall de falla (binaria) | 0.9977 | **0.9985** |
| Tasa de falsas alarmas | 0.0175 | **0.1548** |
| FNR (binaria) | 0.0023 | **0.0015** |

**Hallazgo declarado sin atenuar (D-F6-002):** el desempeño cae de validation a test, especialmente en macro-F1 y tasa de falsas alarmas. Esto confirma, más que contradice, la advertencia metodológica del tutor (F4-REV): las métricas de validation eran optimistas por su cercanía temporal al segmento de entrenamiento.

### Tabla F6.2 — Métricas por clase (test)

| Clase | N test | Precision | Recall | F1 | IC95% recall (Wilson) |
|---|---:|---:|---:|---:|---|
| F0 | 859 | 0.997 | 0.845 | 0.915 | [0.819, 0.868] |
| F1 | 139 | 0.695 | 0.885 | 0.779 | [0.821, 0.928] |
| F2 | 225 | 0.713 | 0.991 | 0.829 | [0.968, 0.998] |
| F3 | 82 | 0.932 | 0.671 | 0.780 | [0.563, 0.763] |
| **F4** | **68** | 0.717 | 0.971 | 0.825 | [0.899, 0.992] |
| F5 | 82 | 1.000 | 1.000 | 1.000 | [0.955, 1.000] |
| F6 | 172 | 1.000 | 1.000 | 1.000 | [0.978, 1.000] |
| F7 | 348 | 1.000 | 1.000 | 1.000 | [0.989, 1.000] |
| F8 | 208 | 0.981 | 1.000 | 0.991 | [0.982, 1.000] |

**F4 (N test = 68 < 80, D-F4-007):** se reporta con intervalo de confianza; ninguna conclusión principal del trabajo depende exclusivamente de su desempeño (D-F6-003).

### Tabla F6.3 — Ablación térmica (cuantificación del confound F6–F8)

| Configuración | N features | Macro-F1 | Recall F6 | Recall F7 | Recall F8 |
|---|---:|---:|---:|---:|---:|
| Full | 9 | 0.9020 | 1.000 | 1.000 | 1.000 |
| Solo temperaturas | 4 | 0.8217 | 1.000 | 1.000 | 1.000 |
| Sin temperaturas | 5 | 0.4621 | 0.198 | 0.276 | 0.231 |

**Confirmado cuantitativamente (D-F6-004):** la clasificación de F6, F7 y F8 depende casi por completo del nivel térmico absoluto, no de una firma dinámica diferencial de la falla. Esta declaración se mantiene en las conclusiones del trabajo.

### Tabla F6.4 — Robustez a ruido de medición (pasada única, sin reentrenar)

| Ruido | Macro-F1 | Recall falla | FAR |
|---:|---:|---:|---:|
| 0% | 0.902 | 0.999 | 0.155 |
| 1% | 0.854 | 0.993 | 0.284 |
| 5% | 0.646 | 0.870 | 0.368 |
| 10% | 0.512 | 0.842 | 0.463 |

El modelo tolera razonablemente 1% de ruido pero se degrada sustancialmente con 5–10%. Se declara como limitación de robustez ante sensores ruidosos o mal calibrados (D-F6-005).

### Tabla F6.5 — Confusiones principales

| Real → Predicha | Casos | % de la clase | Explicación física |
|---|---:|---:|---|
| F0 → F2 | 75 | 8.7% | F2 (OC en HB3, fase C) no se mide directamente; firma sutil vía balance de corrientes |
| F0 → F1 | 53 | 6.2% | F1 (OC en HB2, fase B) tiene firma estrecha en Ia–Ib |
| F3 → F4 | 26 | 31.7% | Ambas son cortocircuitos; con solo 2 sensores de corriente no se resuelve la rama exacta |

**Limitación de instrumentación reconocida (D-F6-006):** con solo 2 de 3 fases medidas, la resolución para distinguir OC/SC por rama exacta es limitada; no es un error del modelo sino del banco experimental.

Script: `src/evaluate_models.py` → `outputs/tables/final_binary_metrics.csv`, `final_multiclass_metrics.csv`, `final_per_class_metrics.csv`, `thermal_ablation.csv`, `robustness_test.csv`, `top_confusions.csv` · `src/make_figures.py` → `outputs/figures/confusion_matrix.png`, `f1_per_class.png`, `thermal_ablation.png`, `robustness.png`

**F6 completada (D-F6-007).** Test abierto exactamente una vez; ningún resultado se usó para modificar el modelo; todas las clases reportadas individualmente; conclusión distingue explícitamente validación temporal intra-corrida de generalización externa (no evaluada).

---

## Fase F7 — Cierre, Documentación e Informe

### Objetivo

Consolidar el resultado final, documentar explícitamente las limitaciones acumuladas de F1–F6 y emitir la decisión de cierre científico (Gate G4), sin reabrir ningún resultado de F5/F6.

### F7.1 — Resultado final y pipeline consolidado (D-F7-001)

Se ratifica **HistGradientBoosting** (congelado en D-F6-001) como resultado final. El pipeline completo queda documentado en `outputs/figures/f7_pipeline_architecture.png`: `raw_data/` → `build_dataset.py` → `dataset_canonical.csv` → `train_models.py` (split + antifuga + baselines + candidatos + one-class) → modelo congelado → `evaluate_models.py` (test, apertura única) → `make_figures.py` → `close_f7.py` (cierre).

### F7.2 — Tabla de limitaciones consolidada (D-F7-002)

`outputs/tables/f7_limitations.csv` reúne las diez limitaciones declaradas a lo largo del trabajo, cada una con su evidencia y su efecto concreto sobre las conclusiones:

| ID | Limitación | Efecto sobre las conclusiones |
|---|---|---|
| L1 | Unidad experimental única (1 corrida por clase) | Validación temporal intra-corrida, no generalización |
| L2 | Autocorrelación alta (N efectivo AR(1) 2–24) | N bruto sobreestima precisión estadística; IC con cautela |
| L3 | Confound térmico F6–F8 | Clasificación por nivel térmico, no firma dinámica |
| L4 | Calibración ADC→°C no verificada | Sin claims en grados Celsius |
| L5 | Solo 2 sensores de corriente | Resolución limitada OC/SC por rama exacta |
| L6 | F4 con N test bajo (68) | IC95% Wilson; sin conclusiones dependientes solo de F4 |
| L7 | Degradación ante ruido (10%: macro-F1=0.512) | Sin claim de robustez sin reentrenamiento |
| L8 | Sin corridas independientes (VEX no activado) | Sin claim de generalización a otros bancos/sistemas |
| L9 | Régimen permanente, sin transición | Sin claim de detección temprana |
| L10 | Sin búsqueda de hiperparámetros | Desempeño de configuraciones fijas, no el óptimo |

### F7.3 — Mapa objetivo–evidencia–resultado final (D-F7-003)

`outputs/tables/f7_objective_evidence_map.csv`:

| Objetivo | Fases | Resultado final |
|---|---|---|
| OE1 | F1–F3 | Dataset canónico reproducible, taxonomía F0–F8 trazable |
| OE2 | F4–F5 | HistGradientBoosting congelado; ML mejora macro-F1 de 0.222 a 0.984 (validation) |
| OE3 | F6–F7 | macro-F1 test=0.902, recall falla=0.9985; limitaciones explícitas |

### F7.4 — Revisión final de T1–T8 (D-F7-004)

Se corrige el resumen de `ops/test_results.md`: **T6** pasa de "PARCIAL" a **PASS** (el cuerpo de la prueba ya documentaba la verificación completa de F3–F6 con dos corridas independientes y resultados idénticos). Las ocho pruebas obligatorias quedan en **PASS**.

### F7.5 — Gate G4 — Cierre científico: APROBADO (D-F7-005, 2026-10-16)

| Criterio G4 | Estado |
|---|---|
| Los tres OE tienen evidencia verificable | ✓ `f7_objective_evidence_map.csv` |
| Dataset, scripts, tablas y figuras se pueden regenerar | ✓ T6 PASS |
| El texto no excede el alcance | ✓ T8 PASS, sin claims prohibidos |
| Se distinguen resultados internos y externos | ✓ Terminología estandarizada; VEX no activado |
| Las limitaciones están explícitas | ✓ `f7_limitations.csv` (10 limitaciones) |
| El Integrador registra una decisión final | ✓ D-F7-005 |

**Decisión de cierre (Plan Maestro §11, sin módulo VEX):**

> Aprobado con salvedades para un estudio de clasificación diagnóstica *offline* con validación interna temporal. Las conclusiones se limitan al banco, sensores, clases y condiciones observadas en el dataset Bacha et al. (2025). No se afirma generalización a otros sistemas PMSM, mantenimiento predictivo industrial validado, ni detección temprana de fallas. La clasificación de F6–F8 refleja nivel térmico absoluto de régimen permanente, no una firma dinámica diferencial de la falla.

Script: `src/close_f7.py` → `outputs/tables/f7_limitations.csv`, `outputs/tables/f7_objective_evidence_map.csv` · `outputs/figures/f7_pipeline_architecture.png`

---

## Estado final consolidado de pruebas T1–T8 (`ops/test_results.md`)

| ID | Prueba | Estado final |
|---|---|---|
| T1 | Integridad de datos | **PASS** |
| T2 | Procedencia | **PASS** |
| T3 | Antifuga | **PASS** |
| T4 | Split | **PASS** |
| T-DEP | Dependencia temporal y unidad experimental | **PASS** |
| T5 | Pipeline | **PASS** |
| T6 | Reproducibilidad | **PASS** (corregido en F7) |
| T7 | Equidad de comparación | **PASS** |
| T8 | Coherencia de claims | **PASS** |

---

## Qué queda fuera de este cierre (alcance explícitamente no comprometido)

- **Capítulo de resultados en inglés** (estilo IEEE/Elsevier) para la tesis/artículo: tarea de redacción posterior, no condiciona G4 (D-F7-006).
- **Módulo VEX (validación externa):** permanece opcional y no activado; solo se activaría si existieran corridas independientes con `run_id` distinto de las usadas en entrenamiento (D-F1-003).

---

*Artefactos trazables de estas fases:*
- `ops/decision_log.md` — D-F6-001 a D-F6-007 (F6); D-F7-001 a D-F7-006 (F7)
- `ops/test_results.md` — QA-F6-01 a 04; QA-F7-01, QA-F7-02; T1–T8 en PASS; cierre de Gate G4
- `ops/traceability.csv` — Fila F7 marcada COMPLETADO
- `Plan_Maestro_Ejecutar.md` — Sección 16 (F6) y Sección 17 (F7, cierre) añadidas
- `src/evaluate_models.py`, `src/make_figures.py`, `src/close_f7.py` — Scripts reproducibles del cierre
- `manuscript/informe_F6_F7.md` — Este documento
