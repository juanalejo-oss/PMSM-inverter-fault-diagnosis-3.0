# RESUMEN V4 — Referencias, búsqueda acotada y selección en desarrollo (protocolo v3)

**Rama:** `rev-gm2` · **Fecha:** 2026-12-01 · **Sigue:** `ops/protocolo_v3.md` §2, §5, §6.

El bloque de prueba **no se usó** en ninguno de estos pasos. Toda elección usa el promedio de los 3 pliegues de desarrollo. Semilla 42 salvo donde se indica otra cosa. Tiempo total de la búsqueda en rejilla: **6,6 minutos** (muy por debajo del límite de 2 horas).

> **Corrección aplicada (D-V3-022/023, 2026-12-01, ANTES de abrir el bloque de prueba):** la implementación original de la regla de selección (§5.3) aplicaba una banda de equivalencia en cascada sobre todas las configuraciones que cumplían la restricción, no la comparación **líder contra segunda únicamente** que describe el texto del protocolo. Corregida la implementación, **el modelo elegido cambia de HistGradientBoosting a RandomForest** (y el competidor, de RandomForest a HistGradientBoosting). Este documento ya refleja el resultado corregido; el resultado anterior (ya superado) queda documentado en `ops/decision_log.md` D-V3-022 con fines de trazabilidad.

## 1. Configuración elegida

**Modelo elegido: RandomForest** `{max_depth: None, min_samples_leaf: 1, max_features: sqrt}`

| Métrica (promedio 3 pliegues) | Valor |
|---|---:|
| macro-F1 (T3) | 0,9811 |
| macro-F1 (T2, familia) | 0,9882 |
| FAR (T1) | 1,77% |
| Recall de falla (T1) | 99,84% |

**Restricción (FAR≤10% y recall≥95%): CUMPLIDA.**

**Competidor principal: HistGradientBoosting** `{learning_rate: 0,1, max_leaf_nodes: 15, min_samples_leaf: 20, l2_regularization: 1, max_iter: 100}` — macro-F1(T3)=0,9800, FAR=1,24% (interpretación documentada: mejor configuración de una familia distinta que también cumple la restricción; el protocolo no define "competidor principal" con más precisión).

**Por qué gana RandomForest:** es el líder por macro-F1 bruto (0,9811) de toda la rejilla. Su segunda más cercana es otra configuración de RandomForest (`max_depth=10, min_samples_leaf=1, max_features=sqrt`, macro-F1=0,9807, FAR=1,83%); la diferencia (0,0004) es menor que la desviación estándar entre pliegues del líder (0,004346) → son equivalentes según la regla → se prefiere la de **menor FAR** entre esas dos → el líder (FAR=1,77%) ya la tiene menor que la segunda (FAR=1,83%) → **gana el líder directamente**, sin que ninguna otra configuración (de otra familia) participe en el desempate.

## 2. Búsqueda en rejilla — top 5 por familia (de 58 configuraciones)

**LR** (4 configs): mejor `{C:10}` → macro-F1=0,896, FAR=15,2%, recall=99,8% — **no cumple la restricción** (FAR>10%).

**RF** (18 configs, top 5):
| Parámetros | macro-F1(T3) | FAR(T1) | recall(T1) |
|---|---:|---:|---:|
| **`max_depth=None, min_samples_leaf=1, max_features=sqrt`** (⭐ elegido final) | 0,9811 | 1,77% | 99,84% |
| `max_depth=10, min_samples_leaf=1, max_features=sqrt` | 0,9807 | 1,83% | 99,84% |
| `max_depth=10, min_samples_leaf=5, max_features=sqrt` | 0,9786 | 2,01% | 99,79% |
| `max_depth=None, min_samples_leaf=5, max_features=sqrt` | 0,9784 | 1,95% | 99,79% |
| `max_depth=None, min_samples_leaf=20, max_features=sqrt` | 0,9759 | 2,13% | 99,88% |

**HGB** (32 configs, top 5):
| Parámetros | macro-F1(T3) | FAR(T1) | recall(T1) |
|---|---:|---:|---:|
| **`lr=0,1, nodes=15, leaf=20, l2=1, iter=100`** (⭐ competidor principal) | 0,9800 | 1,24% | 99,88% |
| `lr=0,1, nodes=31, leaf=20, l2=1, iter=300` | 0,9794 | 1,30% | 99,79% |
| `lr=0,1, nodes=31, leaf=50, l2=1, iter=300` | 0,9793 | 1,36% | 99,84% |
| `lr=0,05, nodes=15, leaf=20, l2=1, iter=300` | 0,9792 | 1,24% | 99,84% |
| `lr=0,1, nodes=31, leaf=20, l2=0, iter=300` | 0,9780 | 1,18% | 99,84% |

**SVM** (4 configs): mejor `{C:10, gamma:0,1}` → macro-F1=0,959, FAR=3,07%, recall=99,0% — cumple la restricción pero queda por debajo de RF/HGB.

**n_iter_ de HGB:** confirmado igual a `max_iter` en las 32 configuraciones — **sin partición interna**, pese a `early_stopping=False` (`v4_hgb_n_iter.csv`).

**Cumplimiento de la restricción (corregido, D-V3-034):** 53/58 configuraciones cumplen FAR≤10% y recall≥95%. Las 5 que no cumplen son las **4 configuraciones de LR** (`C∈{0,01; 0,1; 1; 10}`, FAR entre 15,2% y 59,9%) **y una configuración de SVM** (`C=1, gamma=0,1`, FAR=10,52%) — no son 5 regresiones logísticas (`v4_busqueda_completa.csv`).

## 3. Referencias B0–B4 (desarrollo)

| Referencia | macro-F1(T3) | FAR(T1) |
|---|---:|---:|
| B0 (mayoría) | 0,065 | 0,0% |
| B1 (heurística histórica) | 0,223 | 17,3% |
| B2 (ventanas L=10) | 0,232 | 7,6% (cobertura 94,1%) |

B1 coincide con el `baseline_fisico` histórico de F5/REV-GM (0,2223) — verificación externa de que la heurística no se alteró. Detalle: `docs/referencias_v3.md`.

## 4. Ponderación de clases

| | macro-F1(T3) | FAR(T1) |
|---|---:|---:|
| Con `sample_weight` | 0,9811 | 1,77% |
| Sin ponderación | 0,9837 | 0,83% |

Diferencia pequeña para este modelo/dataset — `v4_ponderacion.csv`.

## 5. Conjuntos de variables (informativo — el principal sigue siendo S_RAW)

| Conjunto | macro-F1(T3) | FAR(T1) |
|---|---:|---:|
| S_RAW (principal) | 0,9759 | 1,71% |
| S_WIN_5 | 0,9840 | 3,79% |
| S_WIN_10 | 0,9899 | 2,81% |
| **S_WIN_20** | **0,9994** | 0,18% |
| **S_FASE** | **0,4411** | 37,25% |
| S_ELEC_TREL | 0,9563 | 3,91% |

Todos los conjuntos se evalúan sobre las mismas filas (válidas para L = 20): n_train_prom 4874, n_val_prom 1202 (D-V3-050).

S_FASE queda muy por debajo de S_RAW porque no incluye las temperaturas (T1–T3), de las que dependen F6–F8 (REV-GM, V2). Sus parámetros se ajustan solo con el entrenamiento de cada pliegue (D-V3-050). `v4_conjuntos_variables.csv`; sin filas comunes: `v4_conjuntos_sin_filas_comunes.csv`.

## 6. Sensibilidad a G∈{25,50,100}

| G | elegido (macro-F1) | competidor (macro-F1) | B3 (macro-F1) |
|---:|---:|---:|---:|
| 25 | 0,9824 | 0,9820 | 0,575 |
| 50 (congelado) | 0,9811 | 0,9800 | 0,572 |
| 100 | 0,9339 | 0,9249 | 0,566 |

Estable entre G=25 y G=50; cae en G=100 (consistente con la pérdida de soporte en clases pequeñas ya señalada en V2, D-V3-008). `v4_sensibilidad_gap.csv`.

## 7. Persistencia k∈{1,3,5}

| k | FAR promedio | Recall promedio | Latencia (s) |
|---:|---:|---:|---:|
| **1** (elegido) | 1,77% | 99,84% | 0,00 |
| 3 | 0,00% | 97,53% | 0,20 |
| 5 | 0,00% | 95,22% | 0,40 |

**k elegido = 1**: ya cumple FAR≤5% sin necesidad de persistencia (regla: menor k con FAR≤5%). `v4_persistencia.csv`.

## 8. Tareas T1, T2, T4, T5 (desarrollo)

| Tarea | Modelo | macro-F1 |
|---|---|---:|
| T4 (eléctrico F0-F5) | elegido | 0,970 |
| T4 | B4 (LR térmica) | 0,906 |
| T4 | B3 | 0,696 |
| T5 (térmico F6-F8) | elegido | 0,999 |
| T5 | B4 | 1,000 |
| T5 | B3 | 0,999 |

`v4_tareas_desarrollo.csv`.

## 9. Umbrales de los detectores de una clase (calibración F0, validation pliegue 3)

| Detector | t | N0 | m | FAR calibración |
|---|---:|---:|---:|---:|
| Isolation Forest | 0,007897 | 564 | 28 | 4,96% |
| One-Class SVM | 0,477235 | 564 | 28 | 4,96% |
| PCA (7 comp., 97,0% var.) | 1,441243 | 564 | 28 | 4,96% |

Aserción FAR≤5% en calibración: **PASS** en los 3. `v4_umbrales.csv`.

## 10. MODELOS CONGELADOS (versión corregida — D-V3-023)

A partir de este commit, el modelo elegido (RandomForest), el competidor (HistGradientBoosting), B0–B4 y los 3 detectores quedan **congelados** (entrenados con el entrenamiento completo del pliegue 3), serializados en `outputs/v3/models/` con hash SHA-256 (`v4_modelos_hashes.csv`):

| Modelo | SHA-256 |
|---|---|
| elegido_RF | `23c6b4cc4429bd51abb68e3c58391e4bca4641f6c94cc6402202f7c1acb26bc2` |
| competidor_HGB | `a320b51e7e49e86d7e504dcf5f484804077356322b379b303c822458a4c22a92` |
| B0 | `717c578e9e373c0605d84e62e67bd0f38404e089743a5f36de75ad5163195d92` |
| B1 | `40374c6d708d8052911008a570150ad80dce2f4c2bcb3de8dbfdff838928bb07` |
| B2 | `0fc037c0c41f4cc2ce9d29bf83e61490b8f0a41425cf588c627829fe122bad16` |
| B3_centroide | `a12537f933cf96ad24d55e916d9d77091bb9fc15fa4be44e8063d39ea4027bac` |
| B4_LR_termica | `995fa96e024b24d477a4c95512e17196c6f15a50f9b756e97c26424e0e93a006` |
| IsolationForest | `a0caa3ad77aaf34f1d942984db52e4bc61f7367a1eadc218f23213a9249a63e0` |
| OneClassSVM | `400b98731af9b87f46239d13af2d4ebe31125669885494abb86210c4ca48bafe` |
| PCA_monitoring | `47a0acb264ac6379f56decc6c194208d5c3d1cfa3c091916cc9535d3e87d7639` |

(B0–B4 y los 3 detectores tienen el mismo hash que en el congelamiento anterior, D-V3-021: no dependen del modelo elegido, no se tocaron. `elegido_RF` coincide byte a byte con el antiguo `competidor_RF` — es el mismo modelo, solo cambió de rol. `competidor_HGB` es un hash nuevo, porque la configuración de HGB también cambió.)

Hash de `outputs/v3/manifiesto_particiones.csv` (sin cambios desde V2/D-V3-009): `5c1ae4bd59af7de0ff4a8f122471fe573157d5d57ed95078a3b652770dfbda60`. Hash de `ops/protocolo_v3.md` tras la enmienda de la regla de selección (D-V3-022, §13): `9947a5b9e20ec56dd60c88fc5ff4d57b6d57cdcbc4ab974b260b7e7fd9085a03`.

**Variabilidad algorítmica (10 semillas, desarrollo):** elegido (RandomForest) media=0,98126, min=0,97916, max=0,98143 (std=0,000818 — variabilidad habitual de bootstrap); competidor (HistGradientBoosting) sin ninguna variación (std=0,0 — a este tamaño de dataset no se activa submuestreo interno de HGB). `v4_semillas.csv`.

Ningún resultado de V5 en adelante puede usarse para modificar lo congelado aquí.

## 11. Resultado de las pruebas

```
43 passed in 4.73s
```

(6 nuevas de la corrección de la regla de selección + 37 de V0-V4 anteriores): ningún `row_id` de prueba usado en desarrollo; umbral empírico con FAR≤5% en caso normal y con empates artificiales; pesos de clase suman `N_train`; sin doble ponderación en ningún modelo; HGB sin parada temprana y sin partición interna; **la regla de selección compara únicamente líder contra segunda** (lo prueba `tests/test_seleccion_v3.py`: el líder gana cuando la diferencia supera su margen; la segunda gana por menor FAR dentro del margen; el líder retiene el empate si ya tiene menor FAR; desempate por tiempo de ajuste; una tercera configuración lejana nunca puede ganar; y el caso real reproduce RandomForest). Salida completa en `outputs/v3/tests_v4.txt`.

## 12. Decisiones registradas

`ops/decision_log.md`: D-V3-016 (referencias), D-V3-017 (búsqueda y selección — **superada por D-V3-022**), D-V3-018 (comparaciones — superada por la repetición con el modelo corregido), D-V3-019 (tareas — ídem), D-V3-020 (detectores/umbral, sin cambios), D-V3-021 (congelamiento original — **superado**), **D-V3-022 (corrección de la regla de selección, antes de abrir la prueba)**, **D-V3-023 (RECONGELAMIENTO con hashes nuevos)**.
