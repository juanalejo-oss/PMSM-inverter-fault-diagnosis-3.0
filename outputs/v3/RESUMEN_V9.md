# RESUMEN V9 — Sensibilidad a perturbaciones sintéticas (protocolo v3)

**Rama:** `rev-gm2` · **Fecha:** 2026-12-01 · **Sigue:** `ops/protocolo_v3.md` §10.

Modelo elegido **ya congelado** (S_RAW, RandomForest, D-V3-023) — nunca se reentrena. Se agregan dos modelos entrenados solo por cambio de conjunto de variables (mismos hiperparámetros y semilla=42, mismo criterio que V6): S_ELEC y S_ELEC_TREL. **Ningún modelo se reentrena como consecuencia de una perturbación**: las perturbaciones se aplican solo a las 8 entradas, antes de construir cualquier conjunto de variables; las derivadas de S_ELEC_TREL se recalculan después de perturbar y recortar a [0,1023]. Especificación completa de los 7 escenarios y supuestos: `docs/perturbaciones_v3.md`. El bloque de prueba se reporta como reevaluación exploratoria (fila registrada en "Historial de aperturas del bloque de prueba", `ops/decision_log.md`). **Saturaciones: 0 en las 1404 realizaciones** (`v9_realizaciones.csv`) — ningún valor perturbado salió del rango [0,1023] en estos niveles.

## 1. Resumen por escenario, S_RAW (bloque de prueba), `v9_perturbaciones.csv`

| Escenario | Nivel | macro-F1(T3) mediana | FAR(T1) mediana |
|---|---|---:|---:|
| Sin perturbar (referencia D-V3-023/024) | — | 0,9383 | 11,76% |
| Ruido gaussiano | σ=1 → σ=10 | 0,9096 → 0,6302 | 13,6% → 37,8% |
| Ruido relativo histórico | α=0,01 → α=0,10 | 0,9286 → 0,7877 | 12,9% → 33,8% |
| Offset térmico común | Δ=−20 → Δ=+20 | 0,3347 → 0,4157 (mínimo en Δ=−20; máximo relativo en Δ=+5, 0,7414) | 87,5% (Δ=−20) → 0,23% (Δ=+20) |
| Offset térmico diferencial | T1/T2/T3, Δ=±10 | 0,73 – 0,89 | 0,70% – 86,6% (Δ=−10 en T1 es el peor caso) |
| Offset de corriente | Δ=−10 → Δ=+10 | 0,91 – 0,92 | 8,8% – 11,2% |
| Ganancia de corriente | ±2%/±5% | 0,93 – 0,94 | 11,1% – 15,3% |
| Offset del bus | Δ=−5 → Δ=+5 | 0,93 – 0,94 | 10,0% – 11,9% |

**El escenario más dañino para S_RAW es el offset térmico común negativo** (Δ=−20: macro-F1=0,335, FAR=87,5%) y el ruido gaussiano de σ=10 (macro-F1=0,630, FAR=37,8%). **Los menos dañinos son offset de corriente, ganancia de corriente y offset del bus** (macro-F1 se mantiene ≥0,91 en todos sus niveles).

**Asimetría en los escenarios térmicos (observación descriptiva, sin nueva atribución causal):** en offset_termico_comun y offset_termico_diferencial, los deltas **negativos** producen FAR mucho más alta (hasta 87,5%/86,6%) que los positivos de la misma magnitud (FAR≤0,7% en varios casos). Los sensores NTC usados en este montaje son de respuesta inversa (ya documentado en `docs/diccionario_datos.md`: mayor temperatura real → menor cuenta ADC); un delta negativo en cuentas ADC corresponde a una lectura que, en cuentas, se parece a una temperatura más alta, consistente con que el modelo clasifique muchas más filas como falla térmica. No se añade ninguna atribución causal nueva más allá de esta relación ya documentada.

## 2. Comparación entre conjuntos de variables (prueba)

- **S_ELEC** (sin variables térmicas) parte de un macro-F1 mucho más bajo sin perturbar (0,456, D-V3-027) y se degrada más con ruido/offset de corriente (hasta 0,24 con offset de corriente Δ=−10 o Δ=+10) — consistente con depender únicamente de señales eléctricas.
- **S_ELEC_TREL es exactamente invariante al escenario offset_termico_comun** (macro-F1=0,9309 y FAR=9,78% en los 6 niveles, sin ninguna variación): sus 4 variables derivadas son diferencias entre T1, T2 y T3 (`T1−T2`, `T1−T3`, `T2−T3`, rango_T); un desplazamiento **igual** aplicado a los tres sensores simultáneamente se cancela exactamente en cada diferencia — es una consecuencia matemática del diseño de la variable, no un hallazgo empírico.
- **S_ELEC_TREL NO es invariante al offset térmico diferencial** (un solo sensor a la vez, que sí rompe la igualdad de los tres): macro-F1 varía entre 0,45 y 0,84 según el sensor y el signo — esto confirma que la invariancia de arriba es específica del escenario "común", no general.
- Para ruido gaussiano y ruido relativo histórico, S_ELEC_TREL se comporta de forma intermedia entre S_RAW y S_ELEC en macro-F1, consistente con combinar señales eléctricas (sensibles al ruido en Ia/Ib) con diferencias térmicas (menos sensibles individualmente que los niveles absolutos de S_RAW).

Tabla completa (3 modelos × 2 bloques × 7 escenarios × niveles): `v9_perturbaciones.csv` (resumen: mediana, p5, p95, peor caso) y `v9_realizaciones.csv` (1404 filas, una por realización).

## 3. Figuras

`outputs/v3/figures/v9_{escenario}.{pdf,png}` — una por escenario (7 en total): `ruido_gaussiano`, `ruido_relativo_historico`, `offset_termico_comun`, `offset_termico_diferencial`, `offset_corriente`, `ganancia_corriente`, `offset_bus`. Cada figura muestra macro-F1 y FAR frente al nivel (mediana con banda p5-p95), para los 3 modelos y los 2 bloques.

## 4. Qué se puede y qué no se puede concluir

**Se puede concluir:** los niveles de perturbación evaluados afectan de forma muy distinta según el canal perturbado — las perturbaciones térmicas (incluso de pocas cuentas) degradan mucho más el desempeño y la FAR que las perturbaciones eléctricas o de bus de magnitud comparable, para los 3 conjuntos de variables. S_ELEC_TREL es matemáticamente invariante al escenario de offset térmico común, por construcción de sus variables derivadas.

**No se puede concluir:** ninguna causa física para la asimetría entre deltas positivos/negativos más allá de la relación ADC-inversa ya documentada; ninguna magnitud de "robustez industrial" (el protocolo llama a esto explícitamente "sensibilidad a perturbaciones sintéticas"); generalización a otros montajes, otros rangos de ruido, u otra calibración de sensores.

## 5. Registro

`ops/decision_log.md`: fila nueva en "Historial de aperturas del bloque de prueba"; **D-V3-031** (resultados completos de V9). Ningún modelo congelado en V4/V6/V8 se modificó.
