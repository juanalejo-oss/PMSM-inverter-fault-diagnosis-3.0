# RESUMEN V4 — Referencias, búsqueda acotada y selección en desarrollo (protocolo v3)

**Rama:** `rev-gm2` · **Fecha:** 2026-12-01 · **Sigue:** `ops/protocolo_v3.md` §2, §5, §6.

El bloque de prueba **no se usó** en ninguno de estos pasos. Toda elección usa el promedio de los 3 pliegues de desarrollo. Semilla 42 salvo donde se indica otra cosa. Tiempo total de la búsqueda en rejilla: **6,6 minutos** (muy por debajo del límite de 2 horas).

## 1. Configuración elegida

**Modelo elegido: HistGradientBoosting** `{learning_rate: 0,1, max_leaf_nodes: 31, min_samples_leaf: 20, l2_regularization: 0, max_iter: 300}`

| Métrica (promedio 3 pliegues) | Valor |
|---|---:|
| macro-F1 (T3) | 0,9780 |
| macro-F1 (T2, familia) | 0,9903 |
| FAR (T1) | 1,18% |
| Recall de falla (T1) | 99,84% |

**Restricción (FAR≤10% y recall≥95%): CUMPLIDA.**

**Competidor principal: RandomForest** `{max_depth: None, min_samples_leaf: 1, max_features: sqrt}` — macro-F1(T3)=0,9811, FAR=1,77% (interpretación documentada: mejor configuración de una familia distinta que también cumple la restricción; el protocolo no define "competidor principal" con más precisión).

**Nota importante:** el modelo elegido **no** es el de mayor macro-F1 bruto de toda la rejilla (ese es el competidor, RandomForest, con 0,9811). La regla de selección (§5.3), aplicada en cascada con desempates por FAR, terminó prefiriendo una configuración HGB de macro-F1 ligeramente menor pero FAR menor — es el resultado correcto de la regla tal cual está escrita, no un error de cómputo.

## 2. Búsqueda en rejilla — top 5 por familia (de 58 configuraciones)

**LR** (4 configs): mejor `{C:10}` → macro-F1=0,896, FAR=15,2%, recall=99,8% — **no cumple la restricción** (FAR>10%).

**RF** (18 configs, top 5):
| Parámetros | macro-F1(T3) | FAR(T1) | recall(T1) |
|---|---:|---:|---:|
| `max_depth=None, min_samples_leaf=1, max_features=sqrt` | 0,9811 | 1,77% | 99,84% |
| `max_depth=10, min_samples_leaf=1, max_features=sqrt` | 0,9807 | 1,83% | 99,84% |
| `max_depth=10, min_samples_leaf=5, max_features=sqrt` | 0,9786 | 2,01% | 99,79% |
| `max_depth=None, min_samples_leaf=5, max_features=sqrt` | 0,9784 | 1,95% | 99,79% |
| `max_depth=None, min_samples_leaf=20, max_features=sqrt` | 0,9759 | 2,13% | 99,88% |

**HGB** (32 configs, top 5):
| Parámetros | macro-F1(T3) | FAR(T1) | recall(T1) |
|---|---:|---:|---:|
| `lr=0,1, nodes=15, leaf=20, l2=1, iter=100` | 0,9800 | 1,24% | 99,88% |
| `lr=0,1, nodes=31, leaf=20, l2=1, iter=300` | 0,9794 | 1,30% | 99,79% |
| `lr=0,1, nodes=31, leaf=50, l2=1, iter=300` | 0,9793 | 1,36% | 99,84% |
| `lr=0,05, nodes=15, leaf=20, l2=1, iter=300` | 0,9792 | 1,24% | 99,84% |
| **`lr=0,1, nodes=31, leaf=20, l2=0, iter=300`** (⭐ elegido final) | 0,9780 | 1,18% | 99,84% |

**SVM** (4 configs): mejor `{C:10, gamma:0,1}` → macro-F1=0,959, FAR=3,07%, recall=99,0% — cumple la restricción pero queda por debajo de RF/HGB.

**n_iter_ de HGB:** confirmado igual a `max_iter` en las 32 configuraciones — **sin partición interna**, pese a `early_stopping=False` (`v4_hgb_n_iter.csv`).

**Cumplimiento de la restricción:** 53/58 configuraciones cumplen FAR≤10% y recall≥95% (las 5 que no cumplen son las LR con C bajo, FAR muy alto).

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
| Con `sample_weight` | 0,9780 | 1,18% |
| Sin ponderación | 0,9783 | 1,06% |

Diferencia mínima para este modelo/dataset — `v4_ponderacion.csv`.

## 5. Conjuntos de variables (informativo — el principal sigue siendo S_RAW)

| Conjunto | macro-F1(T3) | FAR(T1) |
|---|---:|---:|
| S_RAW (principal) | 0,9780 | 1,18% |
| S_WIN_5 | 0,9812 | 3,87% |
| **S_WIN_10** | **0,9940** | 0,0% |
| S_WIN_20 | 0,9556 | 0,0% |
| **S_FASE** | **0,078** | 27,0% |
| S_ELEC_TREL | 0,9661 | 2,84% |

S_FASE colapsa porque no incluye ninguna variable térmica (T1-T3), y ya se sabe (REV-GM, V2) que F6–F8 dependen fuertemente de ellas — consistente, no un error. `v4_conjuntos_variables.csv`.

## 6. Sensibilidad a G∈{25,50,100}

| G | elegido (macro-F1) | competidor (macro-F1) | B3 (macro-F1) |
|---:|---:|---:|---:|
| 25 | 0,9765 | 0,9824 | 0,575 |
| 50 (congelado) | 0,9780 | 0,9811 | 0,572 |
| 100 | 0,9295 | 0,9339 | 0,566 |

Estable entre G=25 y G=50; cae en G=100 (consistente con la pérdida de soporte en clases pequeñas ya señalada en V2, D-V3-008). `v4_sensibilidad_gap.csv`.

## 7. Persistencia k∈{1,3,5}

| k | FAR promedio | Recall promedio | Latencia (s) |
|---:|---:|---:|---:|
| **1** (elegido) | 1,18% | 99,84% | 0,00 |
| 3 | 0,00% | 97,53% | 0,20 |
| 5 | 0,00% | 95,22% | 0,40 |

**k elegido = 1**: ya cumple FAR≤5% sin necesidad de persistencia (regla: menor k con FAR≤5%). `v4_persistencia.csv`.

## 8. Tareas T1, T2, T4, T5 (desarrollo)

| Tarea | Modelo | macro-F1 |
|---|---|---:|
| T4 (eléctrico F0-F5) | elegido | 0,969 |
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

## 10. MODELOS CONGELADOS

A partir de este commit, el modelo elegido, el competidor, B0–B4 y los 3 detectores quedan **congelados** (entrenados con el entrenamiento completo del pliegue 3), serializados en `outputs/v3/models/` con hash SHA-256 (`v4_modelos_hashes.csv`). Hash del manifiesto de particiones (sin cambios desde V2): `5c1ae4bd59af7de0ff4a8f122471fe573157d5d57ed95078a3b652770dfbda60`.

**Variabilidad algorítmica (10 semillas, desarrollo):** elegido (HGB) sin ninguna variación (std=0,0 — a este tamaño de dataset no se activa submuestreo interno); competidor (RF) std=0,0008 (variabilidad habitual de bootstrap). `v4_semillas.csv`.

Ningún resultado de V5 en adelante puede usarse para modificar lo congelado aquí.

## 11. Resultado de las pruebas

```
37 passed in 4.72s
```

(9 nuevas de V4 + 28 de V0-V3): ningún `row_id` de prueba usado en desarrollo; umbral empírico con FAR≤5% en caso normal y con empates artificiales; pesos de clase suman `N_train`; sin doble ponderación en ningún modelo; HGB sin parada temprana y sin partición interna. Salida completa en `outputs/v3/tests_v4.txt`.

## 12. Decisiones registradas

`ops/decision_log.md`: D-V3-016 (referencias), D-V3-017 (búsqueda y selección), D-V3-018 (comparaciones), D-V3-019 (tareas), D-V3-020 (detectores/umbral), **D-V3-021 (CONGELAMIENTO, con hashes)**.
