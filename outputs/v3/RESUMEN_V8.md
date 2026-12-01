# RESUMEN V8 — Umbral empírico y deriva de scores (protocolo v3)

**Rama:** `rev-gm2` · **Fecha:** 2026-12-01 · **Sigue:** `ops/protocolo_v3.md` §6.

Políticas P1 (argmax) y P2 (score=1−P(F0), umbral empírico) del modelo elegido y del competidor, **ya congelados** en D-V3-023. **No se reentrena ni se recalibra nada**: se reusan las predicciones P1/P2 ya guardadas en V5. El bloque de prueba se reporta como reevaluación exploratoria (fila registrada en "Historial de aperturas del bloque de prueba", `ops/decision_log.md`).

## 1. Tabla de políticas (`v8_politicas.csv`)

| Modelo | Política | t (precisión completa) | Operador | N0 | m | Empates | Bloque | FAR | Recall | Precisión | FNR |
|---|---|---|---|---:|---:|---:|---|---:|---:|---:|---:|
| elegido | P1 | — | argmax (9 clases) | — | — | — | validación | 2,66% | 99,75% | 98,18% | 0,25% |
| elegido | P1 | — | argmax (9 clases) | — | — | — | prueba | 11,76% | 99,85% | 92,90% | 0,15% |
| elegido | P2 | 0,33000000 | > | 564 | 28 | 2 | validación | 4,96% | 100% | 96,65% | 0,00% |
| elegido | P2 | 0,33000000 | > | 564 | 28 | 2 | **prueba** | **44,35%** | 100% | 77,64% | 0,00% |
| competidor | P1 | — | argmax (9 clases) | — | — | — | validación | 1,77% | 99,88% | 98,78% | 0,12% |
| competidor | P1 | — | argmax (9 clases) | — | — | — | prueba | 16,53% | 99,77% | 90,29% | 0,23% |
| competidor | P2 | 0,00996000 | > | 564 | 28 | 1 | validación | 4,96% | 99,88% | 96,65% | 0,12% |
| competidor | P2 | 0,00996000 | > | 564 | 28 | 1 | **prueba** | **48,43%** | 100% | 76,08% | 0,00% |

**El objetivo de FAR no se alcanzó fuera de calibración**, para P2, en ambos modelos: FAR=4,96% en calibración (por construcción) pero **44,35%** (elegido) y **48,43%** (competidor) en el bloque de prueba — muy por encima del 5% objetivo, y por encima incluso del FAR de P1 en el mismo bloque. Se describe como observación, sin atribuir causa: el score de falla en F0 se desplaza hacia valores más altos de validación a prueba (ya cuantificado en D-V3-025, deriva del score restringida a F0: mediana 0,0033→0,0217→0,2867 de train a validación a prueba), lo que hace que un umbral fijo calibrado en validación clasifique muchas más filas de F0 de prueba como falla.

## 2. Distribución de scores y puntos operativos

**Figura `v8_scores`** (ECDF de s=1−P(F0) por clase, validación vs. prueba, elegido y competidor): el ECDF de F0 se desplaza visiblemente hacia la derecha de validación a prueba en ambos modelos — mismo fenómeno ya cuantificado en D-V3-025. Las clases de falla (F1–F8) permanecen con s cercano a 1 en ambos bloques.

**Figura `v8_puntos_operativos`** (ROC con los puntos P1 ○ / P2 □ marcados, y zoom de la región FAR-recall operativa): P1 se mantiene cerca de la rodilla de la curva ROC en ambos bloques; P2 se desplaza muy a la derecha en prueba (FAR>40%, fuera de la región de FAR bajo), claramente separado de su posición en validación y de P1.

**Interpretación (D40):** el umbral empírico P2 no se transfiere del bloque de calibración al bloque final sin recalibración; por eso P1 se mantiene como política principal y P2 se reporta como limitación (observación D40).

## 3. Pruebas

```
55 passed
```

`tests/test_umbral_v3.py` (4 pruebas nuevas, PASO 3): operador estricto ">" (no ">=") verificado con empates artificiales en el borde del umbral; estadístico de orden correcto cuando la mayoría del vector está empatada en un solo valor; `t` a precisión completa, sin redondeo (igual exactamente a un valor de entrada); el umbral P2 recalculado aquí para elegido/competidor reproduce exactamente el ya fijado en `v5_umbrales_p2.json` (V5), confirmando que V8 no recalibró nada nuevo. Sumadas a las 51 anteriores: **55/55 en total**.

## 4. Registro

`ops/decision_log.md`: fila nueva en "Historial de aperturas del bloque de prueba"; **D-V3-030** (resultados completos de V8). Ningún modelo ni umbral congelado en V4/V5 se modificó.
