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

**Implementación (el protocolo no fija la combinación exacta de las 3 señales eléctricas en un solo criterio; se documenta la interpretación adoptada):**

- **Rama térmica:** igual que B1 (percentil 1 de T1/T2/T3 en F0-train), misma precedencia y mismo patrón de ramas (F6/F7/F8).
- **Rama eléctrica (ventana L=10, `CausalWindow`):** score = `max(|std(Ia,L10) − mediana_F0train| / IQR_F0train, |std(Ib,L10) − mediana_F0train| / IQR_F0train, |media(IDC,L10) − mediana_F0train| / IQR_F0train)`. Si el score supera el umbral, se asigna `electrical_mode` (igual que B1).
- **Umbral único combinado** = `max(exceso_térmico_normalizado, exceso_eléctrico_normalizado)`, calibrado con la regla de umbral empírico de la sección 6.2 (menor t con FAR≤5% en F0 de la **calibración**, validation del pliegue 3) — así se interpreta "percentiles ajustados para una FAR común ≤5%".
- **Cobertura:** ~94,1% de las filas de cada partición (las primeras L−1=9 filas de cada corrida/partición no tienen ventana completa y quedan `no_disponible`, no se inventa una predicción).
- **Casos ambiguos:** si tanto la rama térmica como la eléctrica disparan, la térmica tiene precedencia (igual que B1); una fila sin ventana completa nunca se clasifica.
- **Resultado:** FAR en calibración ≈4,5–4,9% (dentro del objetivo); macro-F1(T3) ligeramente mejor que B1 (≈0,23 vs 0,22), con FAR menor (~7-8% vs ~17-18%) — consistente con que la regla eléctrica por ventana filtra mejor que el umbral fijo de B1.

## B3 — Centroide más cercano

`NearestCentroid()` de scikit-learn sobre `S_RAW` **estandarizado** (ajustado solo con train). Aplicable a T1–T5 (se relabela `y` según la tarea).

## B4 — Regresión logística solo térmica

`LogisticRegression` sobre `S_TABS` (T1, T2, T3) **estandarizado**. Aplicable a T1–T5.

## Resultados en desarrollo (promedio de los 3 pliegues)

| Referencia | macro-F1 (T3) | macro-F1 (T2) | FAR (T1) | Recall falla (T1) |
|---|---:|---:|---:|---:|
| B0 | 0,065 | 0,146 | 0,000 | 0,000 |
| B1 | 0,223 | 0,405 | 0,173 | 0,999 |
| B2 | 0,232 | 0,421 | 0,076 | 0,998 |

Detalle completo: `outputs/v3/tables/v4_referencias_desarrollo.csv`, `outputs/v3/tables/v4_b2_umbral.csv`.
