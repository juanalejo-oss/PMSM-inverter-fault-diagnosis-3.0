# RESUMEN V7 — Detectores de una clase con calibración común (protocolo v3)

**Rama:** `rev-gm2` · **Fecha:** 2026-12-01 · **Sigue:** `ops/protocolo_v3.md` §5.4, §6.2.

Evaluación de los 3 detectores **ya congelados** en V4 (IsolationForest, OneClassSVM, PCA_monitoring; D-V3-020/023). **Ningún detector se reentrena ni se recalibra aquí**: se reusan las predicciones ya generadas en V5 (`outputs/v3/predicciones/*_binario_*.csv`). El bloque de prueba se reporta como reevaluación exploratoria (fila registrada en "Historial de aperturas del bloque de prueba", `ops/decision_log.md`).

## 1. FAR/recall por clase y por familia, umbrales (`v7_detectores.csv`)

**Umbrales numéricos, N0, m, empates** (calibración = F0 de validación-pliegue3, N0=564 en los 3):

| Detector | t | m | empates | FAR en calibración |
|---|---:|---:|---:|---:|
| IsolationForest | 0,007897233374811 | 28 | 1 | 4,96% |
| OneClassSVM | 0,4772354382897328 | 28 | 1 | 4,96% |
| PCA_monitoring | 1,4412430851644003 | 28 | 1 | 4,96% |

**Por familia, validación-pliegue3 / prueba:**

| Detector | Normal (FAR) | OC (recall) | SC (recall) | Thermal (recall) |
|---|---:|---:|---:|---:|
| IsolationForest | 4,96% / 8,03% | 25,0% / 22,5% | 100% / 99,6% | 99,6% / 98,1% |
| OneClassSVM | 4,96% / 8,15% | 70,1% / 59,1% | 100% / 100% | 100% / 100% |
| PCA_monitoring | 4,96% / 4,77% | 7,6% / 6,0% | 100% / 100% | 100% / 100% |

Por clase: `v7_detectores.csv`. Los 3 detectores distinguen SC y Thermal de F0 casi perfectamente; el recall en OC es bajo, especialmente en PCA (6-8%) — se describe como observación, sin atribuir causa (compatible con que, calibrados solo con F0, las fallas OC se parezcan más a F0 en el espacio de las 8 señales que SC o Thermal, dentro de este dataset).

## 2. Comparación con T1 de los modelos supervisados (`v7_comparacion_T1.csv`)

| Modelo | Tipo | Usa etiquetas de falla | FAR (prueba) | Recall-falla (prueba) |
|---|---|:---:|---:|---:|
| elegido (RandomForest) | supervisado | Sí | 11,76% | 99,85% |
| competidor (HistGradientBoosting) | supervisado | Sí | 16,53% | 99,77% |
| B4 (LR térmica) | supervisado | Sí | 6,87% | 99,24% |
| **IsolationForest** | **una clase** | **No** | 8,03% | 77,55% |
| **OneClassSVM** | **una clase** | **No** | 8,15% | 88,74% |
| **PCA_monitoring** | **una clase** | **No** | 4,77% | 74,15% |

**Se indica explícitamente que los detectores de una clase no usan ninguna etiqueta de falla (F1–F8) para calibrarse** — solo F0. Tienen FAR comparable o menor que varios modelos supervisados, pero recall sustancialmente menor que el elegido/competidor (74-89% vs. ~99,8%).

## 3. PCA, versión anterior (dos límites con OR) — referencia histórica (`v7_pca_referencia_historica.csv`)

| Regla | FAR en calibración (N0=564) |
|---|---:|
| Solo T² > T²_limit (D-REVGM-002) | 4,96% |
| Solo Q(SPE) > SPE_limit (D-REVGM-002) | 9,04% |
| **OR (T² o SPE)** — versión anterior | **13,48%** |
| **max(T²/T²_ref, Q/Q_ref) > t** — vigente en v3 | **4,96%** |

Cada límite por separado se calibró para ~5% de FAR, pero la unión (OR) de dos eventos de ~5% cada uno no vale 5% — resultó en 13,48% al aplicarse al PCA ya congelado en v3, evaluado en la misma calibración. Se reporta solo como referencia histórica; nunca se usó para decidir nada en v3.

## 4. Documentación de entradas, parámetros y ecuaciones

`docs/detectores_v3.md`: entradas (S_RAW, 8 señales), escalador (StandardScaler, ajustado solo con F0-train), parámetros fijos de cada detector (protocolo §5.4), orientación de `score_samples`/`decision_function` (ambos invertidos con signo negativo para que score más alto = más anómalo), ecuaciones de T² y Q, número de componentes (7) y varianza explicada en F0-train (97,02%). **Aclaración pedida explícitamente:** `ν=0,05` del One-Class SVM es un hiperparámetro de entrenamiento (cota de vectores de soporte/errores de margen), **no impone ni garantiza la FAR de prueba** — la FAR real viene del umbral empírico calibrado por separado.

## 5. Pruebas y registro

```
51 passed
```

Sin pruebas nuevas (evaluación descriptiva de detectores ya congelados). `ops/decision_log.md`: fila nueva en "Historial de aperturas del bloque de prueba"; **D-V3-028** (resultados completos de V7). Ningún detector ni modelo congelado en V4 se modificó.
