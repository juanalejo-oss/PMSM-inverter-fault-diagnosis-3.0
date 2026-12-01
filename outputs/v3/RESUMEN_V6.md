# RESUMEN V6 — Ablación ampliada y controles de confusión (protocolo v3)

**Rama:** `rev-gm2` · **Fecha:** 2026-12-01 · **Sigue:** `ops/protocolo_v3.md` §9.

Mismo modelo y configuración seleccionados en 5.3 (RandomForest `{max_depth:None, min_samples_leaf:1, max_features:sqrt}`, D-V3-023), reentrenado **solo** por cambio del conjunto de variables (mismos hiperparámetros y semilla=42). Mismas particiones de V2. Política P1 (argmax). El bloque de prueba se reporta como **reevaluación exploratoria** (registrado en "Historial de aperturas del bloque de prueba", `ops/decision_log.md`). **Ningún modelo congelado en V4 se modifica.** Verificación de sanidad: S_RAW reproduce exactamente las cifras de D-V3-023/024 (ver tabla 1).

## 1. Ablación — 12 conjuntos × T1/T2/T3/T4/T5, validación vs. prueba (`v6_ablacion.csv`)

| Conjunto | macro-F1(T3) val | FAR(T1) val | macro-F1(T3) prueba | FAR(T1) prueba | macro-F1(T4) val/prueba | macro-F1(T5) val/prueba |
|---|---:|---:|---:|---:|---:|---:|
| **S_RAW** | 0,9814 | 2,66% | 0,9383 | 11,76% | 0,972 / 0,909 | 1,000 / 1,000 |
| S_HIST (+Temp_Diff_Max) | 0,9699 | 2,84% | 0,9452 | 8,50% | 0,955 / 0,920 | 1,000 / 1,000 |
| S_ELEC_TREL | 0,9603 | 5,67% | 0,9309 | 9,78% | 0,940 / 0,897 | 1,000 / 1,000 |
| S_TABS (solo T1-T3) | 0,9605 | 3,01% | 0,9018 | 8,96% | 0,941 / 0,854 | 1,000 / 1,000 |
| S_TREL (diferencias T) | 0,9433 | 5,32% | 0,9086 | 7,33% | 0,915 / 0,864 | 1,000 / 1,000 |
| S_T2 (solo T2) | 0,7788 | 8,33% | 0,6064 | 68,45% | 0,887 / 0,736 | 0,647 / 0,584 |
| S_T1 (solo T1) | 0,5972 | 8,51% | 0,3272 | 90,69% | 0,562 / 0,317 | 1,000 / 1,000 |
| S_T3 (solo T3) | 0,6873 | 98,58% | 0,6347 | 98,14% | 0,736 / 0,679 | 0,942 / 0,955 |
| S_CORR (Ia, Ib) | 0,4931 | 12,77% | 0,4578 | 16,41% | 0,768 / 0,734 | 0,485 / 0,448 |
| S_ELEC (Ia,Ib,VDC,IDC,VD) | 0,4386 | 16,49% | 0,4556 | 19,32% | 0,703 / 0,714 | 0,395 / 0,409 |
| S_BUS (VDC,IDC,VD) | 0,0836 | 95,21% | 0,0992 | 94,64% | 0,106 / 0,135 | 0,307 / 0,318 |
| S_CTRL (t_s, control negativo) | 0,0928 | 0,00% | 0,0900 | 0,00% | 0,167 / 0,161 | 0,000 / 0,000 |

Matrices de confusión T3 por conjunto y bloque: `outputs/v3/v6_matrices/{conjunto}.csv`.

## 2. Resumen por familia y subproblema (`v6_ablacion_por_familia.csv`)

**¿Cuánto del desempeño en T4 (F0–F5) se conserva sin variables térmicas?** S_ELEC retiene **72,4%** (validación) / **78,5%** (prueba) del macro-F1(T4) de S_RAW; S_CORR retiene **79,0%** (validación) / **80,7%** (prueba). No se atribuye la diferencia restante a una causa específica (no se aisló el efecto de cada señal individual dentro del grupo eléctrico).

Por familia (F1 medio, validación-pliegue3): S_TABS (solo térmicas) ya alcanza F1=1,000 en Thermal y F1=0,911 en OC, 0,947 en SC — **sorprendentemente alto para una familia que su nombre no indica** (OC/SC son fallas eléctricas, no térmicas); esto es una observación descriptiva, no una explicación causal (no se aisló si la temperatura covaría con la falla eléctrica por el propio diseño del banco, o por otra razón).

## 3. Control negativo S_CTRL (PASO 5)

A nivel de las 9 clases, S_CTRL (t_s solo) tiene macro-F1(T3)=0,093 (validación) / 0,090 (prueba) con **FAR=0%** — un desempeño **bajo**, no la señal de "desempeño alto" que el protocolo pide documentar como confusión de sesión. **Sin embargo**, a nivel de familia, el F1 de "Normal" (F0 vs. el resto) con S_CTRL es **0,835** — mucho más alto que el macro-F1 global de 0,093 (`v6_ablacion_por_familia.csv`). Esto es compatible con que cada clase es una corrida de duración propia y t_s puede, por sí solo, distinguir "dentro del rango de duración típico de F0" de "fuera de ese rango", sin que eso implique que t_s sea una señal diagnóstica válida. Se documenta como observación de posible artefacto de sesión, sin atribuir causa, y **no se usa t_s en ningún modelo final**.

## 4. Importancia por permutación agrupada por familia (validación-pliegue3, modelo congelado, `v6_importancia.csv`)

| Grupo | Variante simple (caída media) | Variante por bloques, L=10 (caída media) |
|---|---:|---:|
| térmicas (T1,T2,T3) | **0,860** (0,9814→0,1215) | 0,001 |
| corrientes (Ia,Ib) | 0,106 (0,9814→0,876) | 0,002 |
| bus (VDC,IDC,VD) | −0,001 (sin caída) | −0,001 (sin caída) |

Baseline (sin permutar) = 0,9814. 30 repeticiones por grupo y variante. **Observación, sin atribuir causa:** la variante por bloques (permuta el orden de bloques de 10 filas dentro de cada clase, no las filas individuales) produce caídas ≈0 en los tres grupos, mientras que la variante simple (permutación de filas independiente) sí produce caídas grandes en térmicas y corrientes. Esto es compatible con una autocorrelación fuerte dentro de cada clase (ya documentada en D-V3-008): un bloque de 10 filas permutado sigue perteneciendo a la distribución de esa misma clase, por lo que apenas se pierde la señal relevante para distinguirla de las demás. No se interpretan como causalidad y no suman 1 entre grupos.

## 5. Historia térmica por corrida y D-V3-026 (`v6_historia_termica.csv`, figura `v6_historia_termica`)

| Clase | T1 inicio→fin | T2 inicio→fin | T3 inicio→fin | Pausas (n, tiempo) |
|---|---|---|---|---|
| F0 | 515→504 | 504→497 | 495→473 | 0 |
| F1 | 495→497 | 492→497 | 481→468 | 0 |
| F2 | 498→498 | 496→492 | 477→475 | 0 |
| F3 | 500→495 | 469→475 | 488→479 | 0 |
| F4 | 495→496 | 481→482 | 493→494 | 0 |
| F5 | 494→495 | 485→486 | 496→495 | 0 |
| F6 | 357→327 | 489→492 | 475→474 | 1 (3,92s) |
| F7 | 364→385 | 493→377 | 474→471 | 0 |
| F8 | 501→498 | 471→439 | 425→338 | 0 |

F6–F8 (fallas térmicas) muestran las pendientes más pronunciadas de las 9 corridas (p. ej. F7-T2: −0,635/s; F8-T3: −0,699/s), consistente con el fenómeno físico que da nombre a esas clases; se reporta como observación descriptiva.

**D-V3-026 (registrado en `ops/decision_log.md`, sin atribuir causa):** en F0, el primer ~20% de la corrida (t<~90s) tiene Ia/Ib casi constantes (IQR 1–3 cuentas, `v6_estacionariedad_F0_deciles.csv`, deciles 0–1); desde ~130s el IQR sube a 140–203 cuentas; T1 baja de 515 (decil 0) a 504 (decil 9). F1 y F2 no muestran este patrón (IQR estable en todos los deciles, T1 plano). Implica que la corrida de F0 no es estacionaria.

## 6. Qué se puede y qué no se puede concluir

**Se puede concluir (descriptivamente, dentro de este dataset y protocolo):**
- Las variables térmicas (S_TABS) por sí solas alcanzan un desempeño multiclase alto (macro-F1 0,96/0,90), y su ausencia (S_ELEC, S_CORR) retiene solo 72–81% del desempeño de S_RAW en T4 (F0–F5).
- Bajo la variante simple de permutación, las variables térmicas producen la mayor caída de macro-F1; bajo la variante por bloques (que respeta la autocorrelación dentro de cada clase), las tres caídas son casi nulas.
- S_CTRL (t_s solo) tiene un desempeño multiclase global bajo, pero un desempeño binario (familia Normal) notablemente más alto que el global.
- La corrida de F0 muestra un cambio de régimen en Ia/Ib/T1 a lo largo del tiempo (D-V3-026); F1 y F2 no lo muestran.
- F6–F8 muestran las pendientes térmicas más pronunciadas de las 9 corridas.

**No se puede concluir:**
- **Ninguna causa** para las diferencias observadas (ablación, importancia por permutación, estacionariedad de F0, pendientes térmicas): el diseño del experimento no aísla mecanismos físicos ni de instrumentación — solo se describen patrones.
- **Que las variables térmicas "causen" o "expliquen" las fallas eléctricas** (OC/SC): su alto desempeño en S_TABS es una covariación observada en este dataset, no una relación causal establecida.
- **Que la importancia por permutación sume una fracción interpretable del desempeño total**: las caídas no suman 1 entre grupos, y la magnitud depende fuertemente de la variante (simple vs. por bloques).
- **Generalización a otro banco, otro régimen de operación o a condiciones no representadas en estas 9 corridas** (fuera de alcance, igual que en V0–V5).
- **Que S_CTRL demuestre un confound que invalide el modelo final**: S_RAW nunca incluye t_s como predictor; la observación de la familia Normal es una señal de alerta documentada, no un hallazgo que cambie el modelo congelado.

## 7. Pruebas y registro

```
51 passed
```

Sin pruebas nuevas (cálculos descriptivos y de ablación; verificados por la reproducción exacta de S_RAW contra D-V3-023/024, ver sección 1). `ops/decision_log.md`: fila nueva en "Historial de aperturas del bloque de prueba"; **D-V3-026** (observación de no estacionariedad de F0, con tabla de deciles) y **D-V3-027** (resultados completos de la ablación). Ningún artefacto congelado en V4 se modificó.
