# Informe de Fases F3–F5 — Dataset Canónico, Protocolo de Validación y Modelo Candidato

**Proyecto:** Detección de fallas en sistemas de accionamiento con variadores de frecuencia y motores PMSM mediante aprendizaje automático
**Autor:** Juan Pablo Alejo Lima — Maestría en Automatización, Universidad del Valle
**Dataset:** Bacha et al. (2025) — 10 892 muestras crudas, condiciones F0–F8
**Fecha:** 2026-09-06
**Estado de fases:** COMPLETADAS — Gates G2 y G3 APROBADOS (G1 ya aprobado en F2)

---

## Resumen ejecutivo

| Fase | Propósito | Gate | Estado |
|---|---|---|---|
| F3 | Dataset canónico reproducible y análisis de pertinencia de variables | — (sin gate propio) | COMPLETADA |
| F4 | Protocolo de split temporal y controles antifuga | G2 — Protocolo válido | **APROBADO** |
| F5 | Baselines físico/supervisado y selección del modelo candidato | G3 — Modelo candidato | **APROBADO** |

**Resultado central:** el modelo candidato congelado (**HistGradientBoosting**) alcanza **macro-F1 = 0.984** en validación, frente a **0.222** del baseline físico y **0.899** del baseline supervisado simple (Logistic Regression), con una tasa de falsas alarmas de solo **1.75%**. El test final permanece sin abrir; se abrirá en F6 bajo el modelo ya congelado en esta fase.

**Limitaciones que se mantienen explícitas y no se han diluido:**
1. La clase **F4** (cortocircuito HB2 lado alto) queda con solo 68 muestras efectivas en test — su métrica individual debe leerse con cautela.
2. Se **confirmó** el sesgo térmico intra-corrida en F6–F8 y se **confirmó** que el modelo candidato depende de la **temperatura absoluta**, no de una firma diferencial de falla. Esto se declarará en las conclusiones: la clasificación de F6–F8 refleja nivel térmico de régimen permanente, no detección de una dinámica de falla incipiente.
3. El baseline físico, con solo dos sensores de corriente, no tiene fundamento suficiente para resolver el subtipo exacto (OC vs. SC, ni la rama) dentro de la familia eléctrica — limitación reconocida, no oculta.

---

## Fase F3 — Dataset Canónico y Análisis de Pertinencia

### Objetivo

Construir un dataset reproducible desde los archivos raw y demostrar que las variables seleccionadas son física y estadísticamente pertinentes, antes de definir cualquier protocolo de entrenamiento.

### Tabla F3.1 — Construcción del dataset canónico

| Paso | Resultado |
|---|---|
| Filas crudas (`raw_data/dataset_CSV.csv`) | 10 892 |
| Duplicados exactos eliminados (D-F2-004 aplicado en código) | 17 (0.16%) |
| Filas del dataset canónico | **10 875** |
| Nulos / infinitos / columnas constantes | 0 / 0 / 0 |
| Columnas de procedencia añadidas | `source_file`, `run_id` (mapeo D-F2-001, ambas no predictivas) |
| Feature derivada añadida | `Temp_Diff_Max` (mitigación de confound F6–F8, D-F2-006) |
| Etiquetas | `FDD` (multiclase F0–F8), `label_binary` (0=Normal, 1=Falla) |

Script: `src/build_dataset.py` → `data/processed/dataset_canonical.csv` · `outputs/tables/data_summary.csv`

### Tabla F3.2 — Variables incluidas y excluidas (resumen de `data_summary.csv`)

| Variable | Tipo | Justificación |
|---|---|---|
| Ia, Ib, VDC, IDC, T1, T2, T3, VD | Predictor Nivel 1 | Variables medidas originales en cuentas ADC, sin transformación física ni ventanas |
| Temp_Diff_Max | Feature derivada (uso condicionado) | Mitigación de confound F6–F8; **advertencia registrada:** calculada en F3 con mediana global de F0 (solo descriptiva); no válida para modelado sin recalcularse por partición |
| label_binary, FDD | Etiquetas (target) | Nunca predictores |
| source_file, run_id | Metadato no predictivo | Trazabilidad T2; nunca predictores |
| Timestamp, índice de fila | Excluidas | Fuga directa (D-F1-005, D-F2-005) |

### Figuras generadas

- `outputs/figures/series_temporales.png` — series representativas de F0 y una clase por familia (OC, SC, Thermal).
- `outputs/figures/correlacion.png` — matriz de correlación de predictores. Hallazgo relevante: Ia–Ib correlación = −0.77 (fases complementarias, coherente con la topología); `Temp_Diff_Max` anti-correlacionado con T1 (−0.85).

### Decisión relevante y advertencia dejada para F4

**D-F3-002** dejó registrado explícitamente que `Temp_Diff_Max`, tal como se calculó en F3 (mediana global de F0), **no es válido para modelado** por una fuga leve: incluye estadísticas de F0 que en F4 caerían en validation/test. Esta advertencia se resolvió formalmente en F4 (ver D-F4-005 más abajo) antes de que ningún modelo la usara como predictor.

**F3 no tiene gate propio** (el Plan Maestro solo define G1, G2, G3, G4); su criterio de aceptación —dataset regenerable y variables defendibles— se cumplió y quedó documentado en `ops/decision_log.md` (D-F3-001 a D-F3-005).

---

## Fase F4 — Protocolo de Validación y Antifuga

### Objetivo

Definir cómo se entrena y evalúa sin fuga de información y sin tocar el test final, antes de entrenar cualquier modelo.

### Tabla F4.1 — Split temporal bloqueado por clase/corrida (60/20/20)

| Clase | n_train | n_validation | n_test | N efectivo test ≥ 80 |
|---|---:|---:|---:|---|
| F0 | 2573 | 857 | 859 | Sí |
| F1 | 415 | 138 | 139 | Sí |
| F2 | 672 | 224 | 225 | Sí |
| F3 | 244 | 81 | 82 | Sí |
| **F4** | 200 | 66 | **68** | **No (<80)** |
| F5 | 246 | 82 | 82 | Sí |
| F6 | 512 | 170 | 172 | Sí |
| F7 | 1040 | 346 | 348 | Sí |
| F8 | 620 | 206 | 208 | Sí |

Unidad experimental: corrida única por clase (D-F1-007). Cada clase se divide cronológicamente — segmento inicial (train), intermedio (validation) y final (test) — sin mezclar clases ni solapar particiones. Verificación automática de disjunción y orden cronológico: **PASS** (prueba T4) para las 9 clases.

### Tabla F4.2 — Pesos de clase obligatorios (calculados solo con train)

| Clase | Peso |
|---|---:|
| F0 | 0.282 |
| F1 | 1.746 |
| F2 | 1.078 |
| **F3** | **2.970** |
| **F4** | **3.623** |
| **F5** | **2.946** |
| F6 | 1.415 |
| F7 | 0.697 |
| F8 | 1.169 |

Las clases minoritarias de cortocircuito (F3, F4, F5) reciben los pesos más altos, como exige el Plan Maestro §F4.7.

### Tabla F4.3 — Confound térmico F6–F8 confirmado en el split

| Clase | Sensor primario | ADC medio train | ADC medio test | Test más caliente que train |
|---|---|---:|---:|---|
| F6 | T1 | 322.2 | 320.6 | Sí |
| F7 | T2 | 439.0 | 381.7 | Sí |
| F8 | T3 | 391.6 | 342.6 | Sí |

**Interpretación:** dado que cada clase de sobretemperatura proviene de una única corrida con calentamiento monótono, el segmento final (test) es sistemáticamente más caliente que el inicial (train). Esto es estructural, no un error de partición, y `Temp_Diff_Max` no lo elimina (solo corrige el nivel base entre clases, no la tendencia dentro de una misma clase). **Se declara que la evaluación de F6–F8 refleja un contexto de régimen permanente, sin evidencia de generalización a corridas nuevas** (D-F4-006).

### Antifuga aplicada

- `Temp_Diff_Max` recalculado usando **únicamente** la mediana de F0 dentro de train (T1=514.0, T2=503.0, T3=474.0 ADC) — resuelve la advertencia de F3.
- Pipeline de escalamiento (`StandardScaler`) diseñado para ajustarse solo con train.
- Riesgos de fuga y su control documentados exhaustivamente en `outputs/tables/f4_leakage_risks.csv`.

Script: `src/train_models.py` → `data/processed/dataset_split.csv` · `outputs/tables/split_sizes.csv`, `f4_class_weights.csv`, `f4_leakage_risks.csv`, `f4_thermal_confound_split.csv` · `outputs/figures/f4_split_diagram.png`

**Gate G2 — Protocolo válido: APROBADO (2026-09-06).** Sin solapamiento, test blindado, metadata prohibida como predictor, transformaciones ajustadas solo con train, métricas fijadas antes de entrenar.

---

## Fase F5 — Baselines y Entrenamiento Secuencial

### Objetivo

Demostrar si el aprendizaje automático añade valor frente a reglas físicas simples, y seleccionar un único candidato sin abrir el test.

### Tabla F5.1 — Baseline físico (Nivel A): dos reglas, calibradas solo con train

| Regla | Variables | Umbral (train) | Lógica |
|---|---|---|---|
| Térmica (obligatoria F6–F8) | T1, T2, T3 | Percentil 1 de F0 | Por debajo del umbral = rama caliente. Patrón T1→F6, T1+T2→F7, T3→F8 (replica la taxonomía física) |
| Desequilibrio de corriente (familia OC/SC) | Ia, Ib | Percentil 10 de \|Ia−Ib\| en F0 | Por debajo = falla eléctrica; se asigna la clase más frecuente de la familia (limitación: 2 sensores de corriente no bastan para resolver el subtipo exacto) |

### Tabla F5.2 — Comparación de modelos en validation

| Modelo | Tipo | Macro-F1 | Balanced Acc. | Recall falla | False alarm rate | Tiempo ajuste |
|---|---|---:|---:|---:|---:|---:|
| baseline_fisico | Baseline físico | 0.2223 | 0.3098 | 0.9992 | 0.1727 | — |
| baseline_LR | Baseline supervisado (Nivel B) | 0.8990 | 0.9397 | 0.9970 | 0.2019 | 0.20 s |
| RandomForest | Candidato (Nivel C) | 0.9803 | 0.9843 | 0.9977 | 0.0222 | 0.74 s |
| **HistGradientBoosting** | **Candidato seleccionado** | **0.9842** | **0.9854** | **0.9977** | **0.0175** | 2.99 s |

**Aplicación de la regla de decisión pre-registrada** (macro-F1 → recall de falla → falsas alarmas → complejidad):
1. Macro-F1: RandomForest y HistGradientBoosting difieren en 0.0039 (< 0.01) → **empate**.
2. Recall de falla: ambos 0.9977 → **empate persiste**.
3. Tasa de falsas alarmas: HistGradientBoosting (1.75%) < RandomForest (2.22%) → **gana el desempate**.

**Candidato final congelado: HistGradientBoosting.** Hiperparámetros documentados en `outputs/tables/f5_candidate_hyperparams.csv`; modelo serializado en `outputs/models/HistGradientBoosting.joblib`. Semilla fija (42) en todo el pipeline.

**Conclusión sobre el valor de ML (obligatoria por el Plan Maestro §1.2):** el baseline físico logra alto recall (99.9%) pero a costa de 17.3% de falsas alarmas y una resolución multiclase pobre (macro-F1=0.22, al no poder resolver 5 de 9 clases más que por su moda). El aprendizaje automático mejora sustancial y mediblemente ambas dimensiones dentro del alcance de validación interna de este trabajo.

### Tabla F5.3 — Importancia de variables: temperatura absoluta vs. Temp_Diff_Max

| Feature | Importancia (permutation, validation) |
|---|---:|
| **T1** | **0.4119** |
| **T2** | **0.2173** |
| **T3** | **0.1754** |
| Ib | 0.0541 |
| Ia | 0.0199 |
| Temp_Diff_Max | 0.0108 |
| IDC, VDC, VD | ≈ 0 |

Suma T1+T2+T3 = 0.8046 vs. Temp_Diff_Max = 0.0108. **El modelo candidato depende abrumadoramente de la temperatura absoluta.**

Baseline de temperatura absoluta restringido a F6–F8: macro-F1 = 0.591. HistGradientBoosting en el mismo subconjunto: macro-F1 = 1.000.

**Declaración obligatoria (D-F2-006 / D-F5-005):** *la clasificación de F6, F7 y F8 refleja el nivel térmico absoluto de régimen permanente alcanzado durante la corrida, no una firma dinámica diferencial de la falla.* Esta declaración se mantendrá en las conclusiones del trabajo independientemente del excelente desempeño observado.

Script: `src/train_models.py` → `outputs/tables/f5_baseline_rules.csv`, `validation_comparison.csv`, `f5_candidate_hyperparams.csv`, `f5_feature_importance.csv`, `f5_thermal_baseline_vs_candidate.csv` · `outputs/figures/f5_validation_comparison.png` · `outputs/models/`

**Gate G3 — Modelo candidato: APROBADO (2026-09-06).** Baseline reproducible, candidato seleccionado sin abrir test, se documenta que ML mejora sobre las reglas físicas, sin variables prohibidas, configuración reproducible (semilla + hiperparámetros documentados).

---

## Estado consolidado de pruebas T1–T8 (`ops/test_results.md`)

| ID | Prueba | Estado tras F3–F5 |
|---|---|---|
| T1 | Integridad de datos | **PASS** |
| T2 | Procedencia | **PASS** |
| T3 | Antifuga | **PASS** |
| T4 | Split | **PASS** (limitación N efectivo de F4 declarada) |
| T5 | Pipeline | **PASS** (sin búsqueda de hiperparámetros; alcance documentado) |
| T6 | Reproducibilidad | PARCIAL (F3–F5 confirmado; `evaluate_models.py`/`make_figures.py` pendientes de F6) |
| T7 | Equidad de comparación | **PASS** en validation (confirmación final en test corresponde a F6) |
| T8 | Coherencia de claims | PENDIENTE (se ejecuta en F7) |

---

## Qué falta (F6 y F7)

1. **F6 — Evaluación diagnóstica y robustez:** abrir el test final (una sola vez) con el modelo ya congelado, reportar métricas binarias y multiclase completas, matriz de confusión, análisis de las clases más confundidas, una prueba de robustez (ruido/pérdida de sensor/offset) y el análisis de confound de F6–F8 sobre test.
2. **F7 — Cierre y documentación:** consolidar limitaciones, verificar trazabilidad completa de tablas/figuras y redactar el informe final dentro del alcance de validación interna.

---

*Artefactos trazables de estas fases:*
- `ops/decision_log.md` — D-F3-001 a D-F3-005 (F3), D-F4-001 a D-F4-008 (F4, incluye G2), D-F5-001 a D-F5-007 (F5, incluye G3)
- `ops/test_results.md` — QA-F3-01/02, QA-F4-01/02/03, QA-F5-01/02; T1–T7 actualizados
- `ops/traceability.csv` — Filas F3, F4 y F5 marcadas COMPLETADO
- `Plan_Maestro_Ejecutar.md` — Secciones 14 (F4) y 15 (F5) añadidas
- `src/build_dataset.py`, `src/train_models.py` — Scripts reproducibles (semilla fija, sin edición manual de resultados)
- `manuscript/informe_F3_F4_F5.md` — Este documento
