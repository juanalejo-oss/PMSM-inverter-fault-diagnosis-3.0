# Sensibilidad a perturbaciones sintéticas — escenarios y supuestos (protocolo v3 §10)

**Código:** `src/v9_perturbaciones.py`. **Modelo elegido (S_RAW) ya congelado** (D-V3-023) — nunca se reentrena. Se agregan dos modelos entrenados solo por cambio de conjunto de variables (mismos hiperparámetros y semilla=42, mismo criterio que V6): S_ELEC y S_ELEC_TREL, ambos sobre el entrenamiento completo del pliegue 3. **Ninguno de los tres se reentrena como consecuencia de una perturbación**: las perturbaciones se aplican solo a las 8 entradas (S_RAW), antes de construir cualquier conjunto de variables.

**Llamado «sensibilidad a perturbaciones sintéticas»** (nunca «robustez industrial»). Los niveles en cuentas son **supuestos explícitos del autor** (no hay especificación metrológica del montaje); no se convierten a °C ni a amperios. Rango ADC de los 8 canales: 0–1023 (`metadata/sensor_specs.csv`); todo valor perturbado se recorta a ese rango y se cuenta cuántos valores se recortaron (saturaciones).

## Los 7 escenarios

| Escenario | Niveles | Realizaciones | Implementación |
|---|---|---:|---|
| 1. Ruido gaussiano por canal | σ∈{1,2,5,10} cuentas | 30 | Ruido N(0,σ²) i.i.d. añadido independientemente a cada uno de los 8 canales, por fila. |
| 2. Ruido relativo histórico | σ=α·s_j,train, α∈{0,01; 0,05; 0,10} | 30 | Igual que el escenario 1, pero σ se escala por canal con la desviación estándar de ESE canal en el entrenamiento del pliegue 3 (las 9 clases juntas, no solo F0 — implementación documentada; el protocolo no precisa la población de referencia). |
| 3. Offset térmico común | Δ∈{−20,−10,−5,+5,+10,+20} cuentas | 1 (determinista) | Mismo Δ sumado a T1, T2 y T3 simultáneamente, en todas las filas. |
| 4. Offset térmico diferencial | Δ∈{−10,+10} cuentas, un sensor a la vez | 1 | Δ sumado a **un solo** canal térmico (T1, T2 **o** T3); se evalúan los 3 sensores por separado (6 combinaciones sensor×Δ en total). |
| 5. Offset de corriente | Δ∈{−10,−5,+5,+10} cuentas | 1 | Mismo Δ sumado a Ia **y** Ib simultáneamente (implementación documentada: el protocolo no precisa si es conjunto o por canal; se adopta un desplazamiento compartido de la etapa de medición de corriente). |
| 6. Ganancia de corriente alrededor de 512 | ±2%, ±5% (4 niveles) | 1 | `canal_perturbado = (canal − 512)·(1+pct) + 512`, aplicado a Ia y Ib; 512 cuentas = 0 A (punto medio, `sensor_specs.csv`). |
| 7. Offset del bus | Δ∈{−5,−2,+2,+5} cuentas | 1 | Mismo Δ sumado a VDC, IDC y VD simultáneamente. |

**Derivadas recalculadas tras perturbar:** S_ELEC_TREL incluye `T1−T2`, `T1−T3`, `T2−T3` y `rango_T` (máx−mín de T1-T3); estas 4 columnas se calculan a partir de T1-T3 **ya perturbadas y recortadas**, nunca perturbando las diferencias directamente.

**Semillas:** `SEMILLA_BASE=42`; la realización `r` de un escenario estocástico usa la semilla `42+r` (r=0..29), registrada en `v9_realizaciones.csv`.

## Métricas reportadas

Por escenario, nivel, bloque (validación-pliegue3 y prueba) y modelo (S_RAW, S_ELEC, S_ELEC_TREL): mediana, percentil 5, percentil 95 y peor caso de macro-F1(T3) y FAR(T1); recall por familia (Normal, OC, SC, Thermal) — `outputs/v3/tables/v9_perturbaciones.csv` (resumen) y `v9_realizaciones.csv` (una fila por realización individual). Figuras `outputs/v3/figures/v9_{escenario}.{pdf,png}`: macro-F1 y FAR frente al nivel, con banda p5–p95, una por escenario.

Se describe sin atribuir causas a las diferencias entre escenarios, niveles o conjuntos de variables.
