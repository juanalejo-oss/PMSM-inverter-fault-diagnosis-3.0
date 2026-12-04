# Referencias B0–B4 — ecuaciones y supuestos (protocolo v3 §5.1)

**Código:** `src/v4_referencias.py`. **B1 y B2 son heurísticas** (no modelos físicos validados). Ninguna usa el bloque de prueba.

## B0 — Clase mayoritaria de entrenamiento (control estadístico)

`clase_predicha = moda(y_train)` (del pliegue correspondiente), aplicada a cualquier tarea (T1–T5, relabeled según la tarea). Sirve como piso: cualquier modelo que no supere a B0 no aporta nada.

## B1 — Heurística histórica (sin cambios)

Copia exacta de `fit_baseline_fisico`/`predict_baseline_fisico` (`src/train_models.py`), sin modificar ninguna línea:

- **Regla térmica (precedencia alta):** percentil 1 de T1/T2/T3 en F0-train (ADC inverso: por debajo del umbral = rama caliente). `T1 bajo & ¬T2 bajo → F6`; `T1 bajo & T2 bajo → F7`; `¬T1 bajo & T3 bajo → F8`.
- **Regla eléctrica:** percentil 10 de |Ia−Ib| en F0-train; por debajo del umbral se asigna la clase eléctrica más frecuente de train (`electrical_mode`), sin resolver el subtipo exacto (solo 2 sensores de corriente).
- **Precedencia:** la regla térmica sobrescribe cualquier disparo simultáneo de la eléctrica (igual que en el pipeline original).
- **Casos ambiguos:** ninguno adicional — la regla eléctrica asigna siempre una sola clase (la moda), nunca dos.

Validación externa de consistencia: macro-F1(T3) de B1 en v3 (≈0,22) coincide con el `baseline_fisico` de F5/REV-GM (0,2223) — confirma que la heurística se reprodujo sin alterarla.

## B2 — Referencia física por ventanas (L=10)

**Implementación (el protocolo no fija la combinación exacta de las 3 señales eléctricas en un solo criterio; se documenta la interpretación adoptada). D-V3-042 corrigió 3 problemas de la versión original (auditoría del director):**

- **Puntaje combinado (sin cambios en la fórmula):** `score = max(exceso_térmico_normalizado, exceso_eléctrico_normalizado)`, con `exceso_térmico = max_j (percentil1_F0train[Tj] − Tj) / IQR_F0train[Tj]` (j∈{T1,T2,T3}) y `exceso_eléctrico = max(|std(Ia,L10) − mediana_F0train| / IQR_F0train, |std(Ib,L10) − mediana_F0train| / IQR_F0train, |media(IDC,L10) − mediana_F0train| / IQR_F0train)` (ventana `CausalWindow`, L=10).
- **Calibración del umbral, SIN fuga (D-V3-042a):** en desarrollo (`v4_referencias.py`), el umbral de cada pliegue se calibra con F0 del **entrenamiento del mismo pliegue** (menor t con FAR≤5%), no con la validación con la que luego se evalúa. En el modelo **congelado** (`v4_final.py`) se mantiene la calibración con F0 de la validación del pliegue 3, igual que los detectores de una clase (D-V3-023) — ahí la calibración y la evaluación usan particiones distintas (val-pliegue3 vs. bloque de prueba), así que no hay fuga.
- **Una fila es falla solo si `score > umbral` (D-V3-042b):** antes, la rama térmica (T1/T2/T3 bajo su percentil 1 de F0-train) se asignaba a CUALQUIER fila que cumpliera el patrón térmico, sin pasar por el umbral — eso hacía que la FAR real superara el 5% declarado (6,8–8,1% observado). Ahora, entre las filas con `score > umbral`, la familia se asigna por el patrón de rama (T1/T2 bajo → F6; T1/T2 bajo → F7; T3 bajo → F8; si ninguno, `electrical_mode`); las filas con `score ≤ umbral` son F0, sin excepción.
- **Cobertura completa (D-V3-042c):** las filas sin ventana L=10 completa (las primeras L−1=9 de cada corrida/partición) ya NO quedan `no_disponible`: se evalúan con solo el exceso térmico (el eléctrico no existe sin ventana); se marcan con la columna `sin_ventana_electrica=True` en las predicciones guardadas. B2 se evalúa así sobre las mismas filas que los demás modelos.
- **Asignación de clase eléctrica:** `electrical_mode` = clase eléctrica más frecuente (moda) de F1–F5 en el entrenamiento del modelo (no resuelve el subtipo exacto, solo 2 sensores de corriente) — sin cambios respecto a la versión original.
- **Casos ambiguos:** ninguno adicional a los de B1 — la rama se decide por el primer patrón que coincide (T1∧¬T2 → F6; T1∧T2 → F7; ¬T1∧T3 → F8; si ninguno, `electrical_mode`).

## B3 — Centroide más cercano

`NearestCentroid()` de scikit-learn sobre `S_RAW` **estandarizado** (ajustado solo con train). Aplicable a T1–T5 (se relabela `y` según la tarea). **No acepta `sample_weight`** (su `.fit` de scikit-learn no tiene ese parámetro) — se entrena siempre sin ponderar, a diferencia de RF/HGB/B4.

## B4 — Regresión logística solo térmica

`LogisticRegression` sobre `S_TABS` (T1, T2, T3) **estandarizado**. Aplicable a T1–T5. **D-V3-043:** se entrena CON los mismos pesos de clase `w_c = N/(K·n_c)` que usan RF/HGB (antes se entrenaba sin pesos, lo que hacía la comparación con el elegido/competidor no equivalente). Se conserva también `B4_sin_pesos` (misma arquitectura, sin `sample_weight`) como artefacto congelado adicional, solo para mostrar el efecto de la ponderación — no es la referencia B4 de comparación.

## Resultados en desarrollo (promedio de los 3 pliegues)

| Referencia | macro-F1 (T3) | macro-F1 (T2) | FAR (T1) | Recall falla (T1) |
|---|---:|---:|---:|---:|
| B0 | 0,065 | 0,146 | 0,000 | 0,000 |
| B1 | 0,223 | 0,405 | 0,173 | 0,999 |
| B2 | 0,232 | 0,421 | 0,076 | 0,998 |

Detalle completo: `outputs/v3/tables/v4_referencias_desarrollo.csv`, `outputs/v3/tables/v4_b2_umbral.csv`.
