# Informe de Fases F3–F5 — Dataset Canónico, Protocolo de Validación y Modelo Candidato

**Proyecto:** Detección de fallas en sistemas de accionamiento con variadores de frecuencia y motores PMSM mediante aprendizaje automático
**Autor:** Juan Pablo Alejo Lima — Maestría en Automatización, Universidad del Valle
**Dataset:** Bacha et al. (2025) — 10 892 muestras crudas, condiciones F0–F8
**Fecha:** 2026-09-06 (revisado 2026-09-07 por observaciones del tutor)
**Estado de fases:** COMPLETADAS — Gates G2 y G3 APROBADOS (G1 ya aprobado en F2)
**Nota de terminología (revisión 2026-09-07):** este trabajo realiza **validación temporal intra-corrida**, no validación independiente. Ver Adenda.

---

## Adenda — Revisión metodológica del tutor (2026-09-07)

El tutor observó que, si bien el split 60/20/20 es válido para evitar mezcla aleatoria de muestras correlacionadas, cada clase F0–F8 proviene de una única corrida experimental: train/validation/test son segmentos de la **misma realización experimental**, no de corridas independientes. Se incorporaron las siguientes correcciones:

**Declaración formal de alcance (incorporada en `Plan_Maestro_Ejecutar.md`, `ops/decision_log.md`, `ops/test_results.md` y este informe):**

> Debido a que cada condición F0–F8 está representada esencialmente por una única corrida experimental, la partición train/validation/test se realiza sobre segmentos temporales no solapados de la misma corrida. En consecuencia, las métricas obtenidas cuantifican desempeño intra-corrida y no constituyen evidencia de generalización a nuevas realizaciones experimentales.

**Unidad experimental documentada** (`outputs/tables/f4_experimental_unit.csv`): las 9 clases tienen `n_corridas_independientes = 1`.

**Dependencia temporal cuantificada** (`outputs/tables/f4_temporal_dependence.csv`): autocorrelación lag-1 entre 0.93–0.99 en clases de falla (0.42 en F0); **N efectivo entre 2 y 24 observaciones independientes por clase de falla en train**, frente a cientos de filas brutas. El número de muestras reportado sobreestima sustancialmente el número de observaciones estadísticamente independientes.

**Sensibilidad al punto de corte** (`outputs/tables/f4_split_sensitivity.csv`, mismo modelo congelado): macro-F1 = 0.961 (50/25/25), 0.984 (60/20/20), 0.988 (70/15/15) — conclusiones estables ante el punto de corte (rango 0.027).

**Prohibición formal:** ningún `train_test_split` aleatorio ni k-fold aleatorio en este proyecto; solo validación bloqueada temporalmente.

**Ampliación de F5 — Rama B (detección one-class):** se agregó Isolation Forest, One-Class SVM y PCA (Hotelling T²/SPE-Q), ajustados **exclusivamente con F0-train** (sin ver ninguna etiqueta de falla), para responder una pregunta distinta y complementaria: ¿un detector que solo conoce "operación normal" distingue normal de falla? Mejor resultado: **One-Class SVM, F1=0.975** en la tarea binaria común, por debajo de los clasificadores supervisados (F1=0.993) pero muy por encima del azar — evidencia adicional de que las variables contienen información discriminante. Ver sección F5 ampliada, §"Rama B" más abajo.

Todas las decisiones de esta revisión están registradas en `ops/decision_log.md` (D-F4-REV-001 a D-F4-REV-007, D-F5-RB-001 a D-F5-RB-006).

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

### Rama B — Detección one-class (ampliación por revisión del tutor, 2026-09-07)

**Pregunta distinta a la Rama A:** un detector ajustado ÚNICAMENTE con F0-train (sin ver ninguna etiqueta de falla), ¿distingue Normal de Falla? Isolation Forest, One-Class SVM y PCA (Hotelling T²/SPE-Q se ajustan exclusivamente con `F0 ∩ train`; scaler y PCA propios de esta rama, ajustados también solo con F0-train. Hiperparámetros/umbrales seleccionados únicamente con validation.

| Modelo | Tipo | Recall falla | F1 | FAR | ROC-AUC | PR-AUC |
|---|---|---:|---:|---:|---:|---:|
| Isolation Forest | one-class | 0.9855 | 0.9329 | 0.1949 | 0.9693 | 0.9789 |
| **One-Class SVM** | one-class | 0.9931 | **0.9746** | 0.0688 | 0.9871 | 0.9910 |
| PCA_monitoring | one-class | 0.9901 | 0.9332 | 0.2019 | 0.9672 | 0.9774 |

Todos quedan por debajo de los clasificadores supervisados (HistGradientBoosting F1=0.9932), como es esperable sin usar etiquetas de falla. Recall de anomalía por clase: ≥0.99 en F3–F8; menor en F1 (0.96–0.97) y F2 (0.94–0.98) — los circuitos abiertos son más difíciles de detectar como anomalía. **Conclusión:** un modelo que nunca vio ninguna etiqueta de falla ya distingue normal de falla con F1>0.93 — evidencia adicional y complementaria a la Rama A.

Script: `src/train_models.py` (sección F5 Rama B) → `outputs/tables/f5_unsupervised_hyperparams.csv`, `f5_pca_limits.csv`, `f5_unsupervised_recall_by_fault.csv`, `f5_unsupervised_validation_comparison.csv` · `outputs/figures/f5_supervised_vs_unsupervised_binary.png` · `outputs/models/{IsolationForest,OneClassSVM,PCA_monitoring}.joblib`

---

## Fase F6 — Evaluación Diagnóstica y Robustez (apertura única del test, 2026-09-07)

**Modelo formalmente congelado antes de abrir test (D-F6-001):** HistGradientBoosting, hiperparámetros/variables/pesos fijados en F5. El test se abrió **exactamente una vez**, en `src/evaluate_models.py`.

| Métrica | Validation | **Test** |
|---|---:|---:|
| Macro-F1 | 0.9842 | **0.9020** |
| Recall de falla | 0.9977 | **0.9985** |
| Tasa de falsas alarmas | 0.0175 | **0.1548** |

**Hallazgo declarado sin atenuar:** el desempeño cae de validation a test, consistente con la validación temporal intra-corrida (el test es el segmento más alejado de train). Esto confirma la preocupación del tutor: las métricas de validation eran optimistas por cercanía temporal.

**Ablación térmica (cuantifica el confound F6–F8):** Full macro-F1=0.902 (recall F6/F7/F8=1.000); **Solo temperaturas** macro-F1=0.822 (recall F6/F7/F8=**1.000**); **Sin temperaturas** macro-F1=0.462 (recall F6/F7/F8=**0.20–0.28**). Confirma cuantitativamente que F6–F8 dependen del nivel térmico absoluto.

**Robustez (ruido, sin reentrenar):** macro-F1 cae de 0.902 (sin ruido) a 0.512 (10% de ruido) — degradación gradual y cuantificada.

**Confusiones principales:** F0→F2 (8.7%), F0→F1 (6.2%) — atribuibles a que la fase C (HB3) no se mide directamente; **F3→F4 (31.7% de F3)** — ambas SC, indistinguibles con solo 2 sensores de corriente.

**F4 (N test=68<80):** reportada con intervalo de confianza (Wilson); ninguna conclusión depende exclusivamente de ella.

Script: `src/evaluate_models.py` → `outputs/tables/final_binary_metrics.csv`, `final_multiclass_metrics.csv`, `final_per_class_metrics.csv`, `thermal_ablation.csv`, `robustness_test.csv`, `top_confusions.csv` · `src/make_figures.py` → `outputs/figures/confusion_matrix.png`, `f1_per_class.png`, `thermal_ablation.png`, `robustness.png`

**F6 completada. El test no debe reabrirse para tuning ni reselección de modelo.**

---

## Estado consolidado de pruebas T1–T8 (`ops/test_results.md`)

| ID | Prueba | Estado tras F3–F6 |
|---|---|---|
| T1 | Integridad de datos | **PASS** |
| T2 | Procedencia | **PASS** |
| T3 | Antifuga | **PASS** |
| T4 | Split | **PASS** (limitación N efectivo de F4 declarada) |
| T-DEP | Dependencia temporal y unidad experimental | **PASS** |
| T5 | Pipeline | **PASS** |
| T6 | Reproducibilidad | **PASS** (secuencia de 5 scripts documentada y verificada) |
| T7 | Equidad de comparación | **PASS** (validation y test) |
| T8 | Coherencia de claims | **PASS** (matriz de claims completa; sin claims prohibidos) |

---

## Qué falta (F7)

**F7 — Cierre y documentación final:** consolidar limitaciones en el capítulo de resultados/manuscrito final en inglés, verificar trazabilidad completa de tablas/figuras, y emitir la decisión de cierre científico (Gate G4). El contenido técnico y las tablas de cierre ya están completos (F6); F7 es principalmente redacción del informe final dentro del alcance de validación temporal intra-corrida.

---

*Artefactos trazables de estas fases:*
- `ops/decision_log.md` — D-F3-001 a D-F3-005 (F3); D-F4-001 a D-F4-008, D-F4-REV-001 a D-F4-REV-007 (F4); D-F5-001 a D-F5-007, D-F5-RB-001 a D-F5-RB-006 (F5); D-F6-001 a D-F6-007 (F6)
- `ops/test_results.md` — QA-F3-01/02, QA-F4-01/02/03, QA-F5-01/02/03, QA-F6-01/02/03/04; T1–T8 actualizados (T8 PASS)
- `ops/traceability.csv` — Filas F3, F4, F5 y F6 marcadas COMPLETADO
- `Plan_Maestro_Ejecutar.md` — Secciones 14 (F4, incl. revisión), 15 (F5, incl. Rama B) y 16 (F6) añadidas
- `src/build_dataset.py`, `src/train_models.py`, `src/evaluate_models.py`, `src/make_figures.py` — Scripts reproducibles (semilla fija, sin edición manual de resultados)
- `manuscript/informe_F3_F4_F5.md` — Este documento
