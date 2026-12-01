# RESUMEN V5 — Reevaluación exploratoria del bloque final (protocolo v3)

**Rama:** `rev-gm2` · **Fecha:** 2026-12-01 · **Sigue:** `ops/protocolo_v3.md` §3.1, §6, §7.3, §8.

**Esta es la primera vez que se abre el bloque de prueba bajo el protocolo v3.** Es una **reevaluación exploratoria del bloque final** (protocolo §3.1), no una prueba ciega ni confirmatoria. Antes de predecir se verificó que los hashes de los 10 modelos congelados en `outputs/v3/models/` coinciden uno a uno con `v4_modelos_hashes.csv`/D-V3-023, y que el hash del manifiesto de particiones coincide con `5c1ae4bd59af7de0ff4a8f122471fe573157d5d57ed95078a3b652770dfbda60` — **PASS, nada desajustado** (registrado en la tabla "Historial de aperturas del bloque de prueba" de `ops/decision_log.md`). **Nada de lo congelado en V4 se modificó**, pase lo que pase con los resultados de abajo.

## 1. Resultado principal (política P1, T3 = 9 clases) — validación vs. prueba

| Modelo | Bloque | macro-F1(T3) | balanced-acc(T3) | macro-F1(T2) | FAR(T1) | recall-falla(T1) |
|---|---|---:|---:|---:|---:|---:|
| elegido (RandomForest) | validación (pliegue 3) | 0,9814 | 0,9866 | 0,9857 | 2,66% | 99,75% |
| **elegido (RandomForest)** | **prueba** | **0,9383** | **0,9546** | **0,9505** | **11,76%** | **99,85%** |
| competidor (HistGradientBoosting) | validación (pliegue 3) | 0,9813 | 0,9817 | 0,9915 | 1,77% | 99,88% |
| **competidor (HistGradientBoosting)** | **prueba** | **0,9121** | **0,9343** | **0,9331** | **16,53%** | **99,77%** |
| B0 (mayoría) | validación / prueba | 0,065 / 0,063 | — | — | 0,0% / 0,0% | 0,0% / 0,0% |
| B1 (heurística histórica) | validación / prueba | 0,223 / 0,212 | — | — | 17,0% / 24,7% | 100% / 99,8% |
| B2 (ventanas L=10) | validación / prueba | 0,232 / 0,221 | — | — | 7,7% / 12,9% | 99,7% / 99,8% |
| B3 (centroide) | validación / prueba | 0,565 / 0,543 | — | — | 62,8% / 68,5% | 91,5% / 90,6% |
| B4 (LR térmica) | validación / prueba | 0,753 / 0,730 | — | — | 3,9% / 6,9% | 99,4% / 99,2% |

T4 (eléctrico, F0–F5) y T5 (térmico, F6–F8) se calculan como **vista filtrada del mismo modelo congelado** (no hay modelo T4/T5 separado): elegido T4=0,972 (val) / 0,909 (prueba); T5=1,000 en ambos bloques. `v5_resumen_global.csv`.

Todas las filas se evaluaron (`n_filas_no_disponible`=0 salvo B2, que tiene 81 filas "no_disponible" por ventana inválida, igual en ambos bloques).

## 2. Comparación con el resultado de prueba de REV-GM (protocolo anterior a v3)

| | REV-GM (RandomForest, argmax, `final_test_comparison.csv`) | v3 — elegido (RandomForest, D-V3-023) |
|---|---:|---:|
| macro-F1 | 0,9319 | **0,9383** |
| FAR | 9,65% (≈9,7%) | 11,76% |
| Recall de falla | 99,83% (≈99,8%) | 99,85% |
| Filas de prueba | 2003 | 2182 |

**El bloque de prueba v3 contiene el bloque de prueba anterior de REV-GM completo, más unas 20 filas adicionales por clase** (comparando `outputs/tables/split_sizes.csv` de REV-GM contra el soporte por clase de `v5_metricas_por_clase.csv`): F0 +20, F1 +20, F2 +20, F3 +20, F4 +21, F5 +21, F6 +19, F7 +19, F8 +19 (total +179 filas), consistente con la reingesta v3 (10 892 filas totales frente al dataset anterior). El macro-F1 de prueba en realidad **mejora levemente** (0,9383 vs. 0,9319) pese a que el FAR sube (11,76% vs. 9,65%).

**Verificado cargando ambos modelos** (`outputs/models/RandomForest.joblib` de REV-GM y `outputs/v3/models/elegido_RF.joblib`): **los hiperparámetros del RandomForest son idénticos** en los dos (`n_estimators=300, max_depth=None, min_samples_leaf=1, max_features=sqrt, bootstrap=True, criterion=gini, random_state=42, class_weight=None`) — la explicación de una versión anterior de este documento ("hiperparámetros distintos") era **incorrecta** y se corrige aquí (D-V3-025). Las diferencias de diseño reales, verificadas, son:

| | REV-GM | v3 |
|---|---|---|
| Variables | 9 (8 señales + `Temp_Diff_Max`) | S_RAW: 8 señales (Ia, Ib, VDC, IDC, T1, T2, T3, VD), **sin** `Temp_Diff_Max` |
| Filas de entrenamiento | 5 982, sobre 10 875 filas deduplicadas | 6 437 (train del pliegue 3), sobre 10 892 filas |
| Filas de prueba | 2 003 | 2 182 (+179, antes en la brecha G) |

Estas son diferencias de diseño entre el protocolo anterior y el protocolo v3 (reingesta, conjunto de variables S_RAW, partición con brecha G=50). **No se aisló experimentalmente cuánto aporta cada una** a la diferencia de FAR/macro-F1 observada entre REV-GM y v3 — no se atribuye la diferencia a una causa específica. Ver también la deriva del score de falla restringida a F0 (sección 5), que es información adicional sobre el mismo fenómeno dentro del propio bloque de prueba v3 (train→validación→prueba), no una comparación contra REV-GM.

## 3. Descomposición de errores y eventos — "elegido" en prueba (protocolo §8)

| Clase | n | detección F0→falla | detección falla→F0 | familia | localización |
|---|---:|---:|---:|---:|---:|
| F0 | 859 | 101 | — | — | — |
| F1 | 139 | — | 0 | 0 | 28 |
| F2 | 225 | — | 1 | 0 | 0 |
| F3 | 82 | — | 0 | 1 | 3 |
| F4 | 69 | — | 0 | 1 | 1 |
| F5–F8 | 83/171/347/207 | — | 0 | 0 | 0 |

El grueso del error es **detección** en F0 (101/859 falsas alarmas = 11,76% = el FAR de la tabla 1). F1 concentra su error en **localización** (confundida dentro de su propia familia eléctrica, no con otra familia). F6–F8 (clases térmicas, mayor soporte) tienen cero errores de cualquier tipo. `v5_descomposicion_errores.csv`.

**Rachas** (`v5_rachas.csv`): las 101 falsas alarmas en F0 ocurren en **68 rachas aisladas** (longitud mediana=1 muestra, máxima=7), no en un bloque continuo — no hay una ventana larga de alarma persistente sin resolver. Solo **2 fallas no detectadas** en todo el bloque de prueba (1 muestra cada una). Persistencia k=1 (ya elegida en V4, D-V3-018) equivale a no aplicar persistencia. Latencia de detección: **no evaluable** (protocolo v3 §1 — sin transiciones normal→falla etiquetadas en este dataset). Figura: `v5_errores_en_el_tiempo.{pdf,png}` (F0/F1/F2, acierto/error en el tiempo junto a Ia/Ib/T1–T3).

## 4. Incertidumbre (protocolo §7.3)

**Bootstrap por bloques móviles** (B=1000, longitud de bloque=10 muestras por ACF, `v5_bootstrap.csv`), error de "elegido" en prueba por clase real:

| Clase | error medio | IC 95% |
|---|---:|---:|
| F0 | 11,76% | [8,2%, 14,9%] |
| F1 | 20,86% | [10,8%, 33,1%] |
| F2 | 0,44% | [0,0%, 1,4%] |
| F6–F8 | 0,00% | [0,0%, 0,0%] |
| F3, F4, F5 | 4,9% / 2,9% / 0,0% | omitido (<10 bloques disponibles) |

**Variabilidad entre semillas** (10 semillas {0…9}, **bloque de PRUEBA**, no desarrollo, `v5_semillas.csv`): elegido (RandomForest) macro-F1(T3) media=0,93298, min=0,92361, max=0,93857 (std=0,0048 — variabilidad de bootstrap habitual, mismo orden que en desarrollo); competidor (HistGradientBoosting) sin ninguna variación (std=0,0, mismo patrón que en desarrollo, D-V3-023).

## 5. Deriva entre bloques train / validación (pliegue 3) / prueba (protocolo §6.3)

**Todas las clases mezcladas** (`v5_deriva.csv`, figura `v5_deriva`):

| Variable | Wasserstein train→val | Wasserstein val→prueba | Wasserstein train→prueba |
|---|---:|---:|---:|
| score de falla (elegido) | 0,039 | 0,111 | 0,150 |
| Ia | 11,65 | 3,42 | 9,65 |
| Ib | 20,47 | 3,64 | 22,06 |
| T1 | 6,81 | 2,58 | 7,76 |
| T2 | 9,81 | 3,01 | 12,25 |
| T3 | 4,71 | 2,52 | 6,46 |

**Solo F0** (D-V3-025, n=2772/564/859 en train/validación/prueba; `v5_deriva_F0.csv`, figura `v5_deriva_F0`; la misma tabla para las 9 clases en `v5_deriva_por_clase.csv`):

| Variable (en F0) | Wasserstein train→val | Wasserstein val→prueba | Wasserstein train→prueba |
|---|---:|---:|---:|
| score de falla (elegido) | 0,052 | **0,244** | **0,296** |
| Ia | 27,48 | 5,16 | 24,83 |
| Ib | 51,00 | 5,10 | 54,71 |
| T1 | 5,29 | 2,41 | 7,48 |
| T2 | 3,03 | 1,53 | 4,40 |
| T3 | 4,74 | 0,82 | 4,98 |

La mediana del score de falla en F0 pasa de 0,0033 (train) a 0,0217 (validación) a 0,2867 (prueba) (`v5_deriva_F0.csv`). Restringido a F0, el score se desplaza de forma mucho más marcada que al mezclar todas las clases: la distancia de Wasserstein entre validación y prueba (0,244) es más del doble que la de la tabla mezclada (0,111). Esto coincide con que la **FAR en F0 sube de 2,66% (validación) a 11,76% (prueba)** (tabla 1) — el desplazamiento del score en F0 y la subida de la FAR describen el mismo fenómeno visto desde dos ángulos. No se atribuye una causa a este desplazamiento (no se aisló experimentalmente si se debe a la composición del bloque de prueba, a las ~179 filas adicionales, a la reingesta v3, o a otro factor).

## 6. ROC/PR y calibración (protocolo §6.2)

`v5_roc_pr_brier.csv`, figura `v5_roc_pr`:

| Modelo | Bloque | AUC-ROC | AUC-PR | Brier |
|---|---|---:|---:|---:|
| elegido | validación | 0,9999 | 0,9999 | 0,0110 |
| **elegido** | **prueba** | **0,9989** | **0,9994** | **0,0606** |
| competidor | validación | 0,9999 | 0,9999 | 0,0074 |
| **competidor** | **prueba** | **0,9974** | **0,9984** | **0,0542** |

AUC se mantiene ≥0,997 en los 4 casos — el modelo sigue discriminando bien F0 vs. falla en prueba. El Brier score sube de validación a prueba (coherente con el FAR más alto observado), indicando que las probabilidades están algo menos calibradas en prueba, sin que la capacidad de discriminación (AUC) se deteriore de forma relevante. El diagrama de fiabilidad muestra dispersión en los bins intermedios (pocas filas por bin), sin sesgo sistemático claro en una dirección.

## 7. Verificación de consistencia y pruebas

`v5_verificacion_consistencia.csv`: recall de F0 recalculado desde la matriz de confusión coincide con el valor de tabla para los 7 modelos × 2 bloques (14/14 PASS); suma de la matriz = filas usadas (14/14 PASS). El agregado macro-F1 usa `zero_division=0` (una clase nunca predicha aporta 0 al promedio, no se excluye) — la misma convención que el resto del proyecto; esto corrigió un error de una versión anterior de la función (`.dropna()` en vez de `.fillna(0.0)`) que inflaba el macro-F1 de los modelos débiles al excluir clases nunca predichas del promedio.

```
51 passed in 4.85s
```

(8 pruebas nuevas de `tests/test_metricas_v3.py`: hashes de `elegido_RF`/`competidor_HGB` coinciden con D-V3-023; hash del manifiesto coincide con D-V3-009/023; recall de F0 recalculado coincide con la tabla; denominador nulo queda NaN+bandera por clase pero el agregado macro-F1 no excluye esa clase; matriz de confusión regenerable desde las predicciones guardadas; las predicciones de prueba contienen solo clases válidas + 43 de V0–V4). Salida completa en `outputs/v3/tests_v5.txt`.

## 8. Decisiones registradas

`ops/decision_log.md`: fila nueva en "Historial de aperturas del bloque de prueba" (verificación de hashes PASS antes de abrir); **D-V3-024** (resultados completos de esta reevaluación exploratoria). Ningún artefacto congelado en D-V3-023 se modificó.
