# Resumen de correcciones metodológicas — revisión del director (REV-GM)

**Fecha:** 2026-11-25
**Rama:** `correcciones-gabriel`
**Resultados previos a esta revisión, preservados íntegros en:** `outputs/legacy_v1/`
**Decisiones detalladas, cambio por cambio:** `ops/decision_log.md`, sección "REV-GM (revisión del director, 2026-11)", D-REVGM-000 a D-REVGM-005.

## 1. Qué pidió corregir el director (10 observaciones → 5 cambios de código)

El director de tesis revisó los resultados ya cerrados en F5/F6/F7 (Gates G3/G4 aprobados) y señaló 10 problemas metodológicos concretos, agrupados en 5 cambios de código sobre `src/train_models.py` y `src/evaluate_models.py`:

1. **Brecha (GAP) entre particiones** — muestras contiguas quedaban repartidas entre train/validation/test a pesar de autocorrelación >0,92 en clases de falla.
2. **Supervisión oculta en los detectores one-class** — su umbral (y el `nu` de One-Class SVM) se elegía maximizando F1 con las etiquetas de falla, contradiciendo que fueran "no supervisados".
3. **Fuga del test en la prueba de sensibilidad al punto de corte** — el corte 70/15/15 recalculaba el split sobre todo el dataset, metiendo en la "validation" alternativa muestras del test oficial.
4. **Umbral de decisión no explícito** — los modelos supervisados decidían por `argmax` sin una meta explícita de falsas alarmas.
5. **Robustez con fuga de escala y matemática inconsistente** — el ruido se calibraba con los rangos del propio test, y `Temp_Diff_Max` no se recalculaba tras añadir ruido a T1–T3; además, los intervalos de Wilson asumían independencia que los datos no tienen, y la ablación térmica no reportaba las fallas eléctricas (F1–F5).

**Ninguno de estos cambios reentrena para "elegir mejor modelo" ni se hizo viendo el test de antemano**: el test se reabre una sola vez más (tras la apertura original D-F6-002), exclusivamente porque el *protocolo* de evaluación cambió por instrucción del director.

## 2. Resultado principal: antes vs. después (test)

| Métrica (test) | Antes (HistGradientBoosting, `legacy_v1`) | Después (RandomForest, corregido) |
|---|---:|---:|
| Modelo congelado | HistGradientBoosting | **RandomForest** (cambia por D-REVGM-001, no por decisión manual) |
| Macro-F1 | 0,9020 | **0,9319** (mejor) |
| Balanced accuracy | 0,9292 | 0,9437 (mejor) |
| Recall de falla | 0,9985 | 0,9983 (prácticamente igual) |
| Tasa de falsas alarmas (FAR) | 0,1548 | **0,0965** (mejor) |

**El resultado final de test mejora, no empeora.** Lo que cambió hacia abajo fue **validation** (0,9842→0,9762 para el campeón de turno), precisamente porque antes ese número estaba inflado por la fuga de muestras casi idénticas entre particiones (observación 1 del director).

## 3. Qué cambió en cada paso

### CAMBIO 1 — GAP=50 antifuga entre particiones (D-REVGM-001)
`temporal_split()` descarta 50 muestras por clase entre train-validation y entre validation-test. Las proporciones 60/20/20 se calculan sobre el resto.
- **Consecuencia:** el candidato seleccionado por la regla D-F5-004 cambia de HistGradientBoosting a RandomForest (macro-F1 validation 0,9762 vs. 0,9581). F3 y F5 se suman a F4 con N de test <80 (antes solo F4).

### CAMBIO 2 — Umbrales one-class sin etiquetas de falla (D-REVGM-002)
Isolation Forest y One-Class SVM: umbral = percentil 95 del score sobre **F0 de validation** (FAR objetivo 5%), sin ninguna etiqueta F1–F8. One-Class SVM: `nu` fijo = 0,05. PCA: percentil fijo = 95 sobre **F0-train**.
- **Consecuencia:** Isolation Forest y One-Class SVM bajan su recall de falla (antes inflado por F1) pero alcanzan el FAR objetivo (~5%); PCA no cambia (su percentil óptimo por F1 ya coincidía con 95).

### CAMBIO 3 — Sensibilidad al corte sin tocar el test (D-REVGM-003)
El corte alternativo (50/50, 70/30, 80/20) se mueve solo dentro del bloque train+validation oficial, con su propio GAP=50; el test oficial nunca se lee.
- **Consecuencia:** rango de macro-F1 = 0,0048 (antes 0,0075) → conclusiones aún más estables, y ahora sin la fuga hacia el test.

### CAMBIO 4 — Umbral de decisión fijado en validation, FAR≤5% (D-REVGM-004)
Para cada modelo supervisado: "falla" si `1-P(F0) > t`, con `t` = menor valor con FAR≤5% en validation. Se guarda junto al modelo en `outputs/models/{modelo}_decision_config.json`.
- **Consecuencia (validation):** mejora clara en baseline_LR (FAR 23,1%→5,0%, macro-F1 0,871→0,916); leve baja en RandomForest/HistGradientBoosting, que ya cumplían el objetivo por defecto.

### CAMBIO 5 — Evaluación completa en test y robustez corregida (D-REVGM-005)
`evaluate_models.py` ya no asume un modelo fijo (lee `outputs/models/champion.json`); evalúa en test los 7 modelos (físico, 3 supervisados ×2 umbrales, 3 one-class) en una sola tabla. Robustez: ruido solo en las 8 variables medidas, escala = nivel × desviación de **train**, `Temp_Diff_Max` recalculado con verificación. Wilson CI retirado (reemplazado por N efectivo de train). Ablación térmica ahora incluye recall F1–F5.
- **Hallazgo relevante:** el umbral ajustado de CAMBIO 4 **no generaliza** a test para RandomForest/HistGradientBoosting (FAR sube a ~46-47%, peor que el umbral por defecto); sí funciona bien para baseline_LR en ambas particiones. Esto se declara como limitación explícita, no se oculta.

## 4. Qué NO cambió

- El dataset canónico y la taxonomía F0–F8 (F1–F3 del Plan Maestro).
- Los hiperparámetros candidatos evaluados (misma lista de modelos: LR, RandomForest, HistGradientBoosting; Isolation Forest, One-Class SVM, PCA).
- La regla de selección del candidato (D-F5-004): sigue siendo macro-F1 → recall de falla → FAR → tiempo de ajuste; solo cambió el split sobre el que se aplica.
- Los Gates G1–G4 (aprobados antes de esta revisión); esta revisión no los reabre, corrige el protocolo bajo el cual ya fueron aprobados.

## 5. Pendiente (fuera del alcance de código de REV-GM)

- Actualizar el capítulo **Resultados** de `manuscript/documento_tesis.md` con las cifras de esta tabla (hoy todavía refleja `legacy_v1`).
- Actualizar `Plan_Maestro_Ejecutar.md` (nueva sección "REV-GM") y `ops/test_results.md` con el protocolo corregido.
- Decidir, para el texto final, si se reporta el umbral ajustado de CAMBIO 4 como resultado principal o solo como análisis complementario, dado que no generaliza a test para el candidato.
