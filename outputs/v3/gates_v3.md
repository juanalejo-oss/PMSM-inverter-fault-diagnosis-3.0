# Gates G2–G4 reabiertos con los criterios del protocolo v3

**Rama:** `rev-gm2` · **Fecha:** 2026-12-02 · **Registro de la decisión:** D-V3-033, corregido por D-V3-034 (`ops/decision_log.md`).

Este documento reabre y vuelve a evaluar los gates G2–G4, definidos en `Plan_Maestro_Ejecutar.md` (secciones F4, F5 y F7), con la evidencia generada bajo el **protocolo pre-registrado v3** (`ops/protocolo_v3.md`, congelado el 2026-12-01, D-V3-000). No reemplaza la aprobación original de estos gates bajo el protocolo anterior (`Plan_Maestro_Ejecutar.md` §18.4, 2026-09-06 a 2026-10-16): esa aprobación permanece registrada como histórica. Esta reapertura es la que exige el protocolo v3 §11 ("Se reabren los gates G2–G4 con los criterios de este protocolo") y responde además a las observaciones R19–R21 del director.

Cada gate se marca **PASA** o **CONDICIONADO**, nunca se cierra con una prueba fallida (protocolo §11, `ops/INSTRUCCIONES_VSCODE.md` V10 paso 8).

---

## Gate G2 — Protocolo válido

**Criterio (`Plan_Maestro_Ejecutar.md` §F4):** se aprueba solo si no hay solapamiento entre train, validación y prueba; el bloque de prueba final queda blindado; se prohíbe metadata como predictor; toda transformación se ajusta usando solo entrenamiento; las métricas se fijan antes del entrenamiento.

| Sub-criterio | Evidencia v3 | Estado |
|---|---|---|
| Sin solapamiento train/val/prueba | `tests/test_particiones_v3.py`: ningún `row_id` en dos particiones del mismo pliegue; aserciones sobre `outputs/v3/manifiesto_particiones.csv` (hash `5c1ae4bd...dfbda60`, D-V3-009) | PASA |
| Bloque de prueba blindado hasta congelar | Protocolo §3.1: prueba se abre solo después de V4 (D-V3-023); historial de aperturas íntegro en `ops/decision_log.md` desde D-V3-000 | PASA |
| Metadata nunca como predictor | `src/config_v3.py::METADATA_COLS`; `tests/test_ingesta_v3.py`/`test_features_v3.py` verifican que ningún metadato entra como predictor salvo `t_s` en `S_CTRL`, marcado explícitamente como control negativo (protocolo §4.2) | PASA |
| Transformaciones ajustadas solo con entrenamiento | `src/features_v3.py` (fit/transform por pliegue); `tests/test_features_v3.py`: alterar validación o prueba no cambia ningún parámetro ajustado; causalidad de ventanas verificada | PASA |
| Métricas fijadas antes del entrenamiento | Protocolo §5.3 (regla de selección) y §8 (métricas) congelados y versionados en `ops/protocolo_v3.md` (hash SHA-256 registrado en D-V3-000) **antes** de ejecutar V2–V10 | PASA |

**G2 — Protocolo válido: PASA.**

---

## Gate G3 — Modelo candidato

**Criterio (`Plan_Maestro_Ejecutar.md` §F5):** se aprueba solo si existe baseline reproducible; el modelo candidato se seleccionó sin abrir el test; se documenta si ML mejora, iguala o no supera las reglas físicas; los modelos no usan variables prohibidas; la configuración del candidato final puede reproducirse.

| Sub-criterio | Evidencia v3 | Estado |
|---|---|---|
| Baseline reproducible | B0–B4 (protocolo §5.1), `src/v4_referencias.py`, `outputs/v3/tables/v4_referencias_desarrollo.csv`; B1/B2 documentadas explícitamente como heurísticas, no modelos físicos validados (`docs/referencias_v3.md`) | PASA |
| Selección sin abrir el test | Búsqueda y regla de selección 5.3 (`src/v4_busqueda.py`, `src/v4_seleccion.py`) usan solo el promedio de los 3 pliegues de desarrollo; el bloque de prueba se abre por primera vez en V5, después del congelamiento (D-V3-023) | PASA |
| ML vs. reglas físicas, documentado | `outputs/v3/tables/v7_comparacion_T1.csv` (D-V3-028; corregido en D-V3-042/043, auditoría del director) y `v6_ablacion.csv`/`v4_referencias_desarrollo.csv`: el elegido supera a B0–B4 en macro-F1(T3) en desarrollo y en la reevaluación exploratoria (0,938 frente a 0,742 de B4 en prueba). En la tarea binaria T1 no domina en FAR: B2 (referencia física por ventanas, calibrada sin fuga desde D-V3-042) tiene FAR menor en prueba (7,33 % frente a 11,76 % del elegido, con recall 93,12 % frente a 99,85 %), y B0 tiene FAR 0 de forma trivial (recall 0). Al entrenar B4 (LR solo térmica) CON los mismos pesos de clase que el elegido/competidor (D-V3-043, para que la comparación sea equivalente), su FAR en prueba **sube** a 49,48 % (frente a 6,87 % sin pesos) — ponderar por clase mejora su macro-F1 en desarrollo pero empeora notablemente su generalización de FAR fuera de calibración; se reporta tal cual, sin forzar una lectura favorable. La ventaja del modelo elegido está en la discriminación entre las 9 clases, no en la detección binaria. Los detectores de una clase (sin etiquetas de falla) tienen FAR más baja pero recall notablemente menor | PASA |
| Sin variables prohibidas | `src/config_v3.py::PRED_COLS` (8 señales); `S_CTRL` (`t_s`) nunca es el conjunto final, solo control negativo (D-V3-029); verificado en `tests/test_features_v3.py`/`test_modelos_v3.py` | PASA |
| Configuración reproducible | `outputs/v3/models/elegido_RF.joblib` + hash SHA-256 en `v4_modelos_hashes.csv` (D-V3-023); hiperparámetros exactos documentados (`max_depth=None, min_samples_leaf=1, max_features=sqrt, n_estimators=300, bootstrap=True, random_state=42`); reproducibilidad verificada en V10 (`outputs/v3/verificacion_entorno_limpio.txt`) | PASA |

**G3 — Modelo candidato: PASA.**

---

## Gate G4 — Cierre científico

**Criterio (`Plan_Maestro_Ejecutar.md` §F7):** se aprueba cuando los tres objetivos específicos tienen evidencia verificable; dataset, scripts, tablas y figuras se pueden regenerar; el texto no excede el alcance; se distinguen resultados internos y externos; las limitaciones están explícitas; el Integrador registra una decisión final.

| Sub-criterio | Evidencia v3 | Estado |
|---|---|---|
| OE1–OE3 con evidencia verificable | `outputs/v3/tables/v10_objective_evidence_map.csv` (generado dinámicamente por `src/close_f7_v3.py`, sin cifras escritas a mano); protocolo §12 (criterios de aceptación por objetivo) | PASA |
| Dataset, scripts, tablas y figuras regenerables | `run_all_v3.py` (comando único, protocolo §11); `outputs/v3/verificacion_entorno_limpio.txt` (regeneración en entorno limpio, comparación con tolerancia 1e-9 contra lo ya guardado) | PASA (ver reporte para el detalle de lo que no es determinista a nivel de bytes, p. ej. metadatos de fecha en figuras PDF — documentado, no bloqueante) |
| Texto no excede el alcance | Protocolo §1: generalización externa, detección temprana, latencia y confiabilidad industrial declaradas explícitamente «no evaluables con estos datos», no simuladas ni reclamadas | PASA |
| Interno vs. externo distinguido | Protocolo §1 y §12 (fila "Generalización externa" → **"No evaluable"** sin corridas nuevas, nunca "condicionado") | PASA |
| Limitaciones explícitas | `outputs/v3/tables/v10_limitations.csv` (11 limitaciones con evidencia y efecto sobre las conclusiones, generadas dinámicamente): unidad experimental única, autocorrelación intra-corrida, no-estacionariedad de F0 (D-V3-026), fallo de transferencia de P2 fuera de calibración (D-V3-030, observación D40), recall bajo de detectores en OC, sensibilidad a perturbaciones térmicas, retención parcial sin variables térmicas, confusión clase=sesión (S_TABS/S_CTRL, D-V3-027/029), ausencia de transiciones etiquetadas, submuestreo de S_FASE, y FAR(T1) no dominada frente a B2 (D-V3-034, corregido en D-V3-042) | PASA |
| Decisión final del Integrador | Esta sección, D-V3-033 | Registrada abajo |

**Nota sobre el alcance de esta reapertura (evita una sobre-interpretación):** G4 se aprueba aquí para el cierre **computacional y evidenciario** del protocolo v3 (V0–V10: scripts, tablas, figuras, pruebas, reproducibilidad). El capítulo de resultados de la tesis en su redacción final (manuscrito) **no** se reescribió en esta tarea — es trabajo posterior, con el mismo criterio ya aplicado en el cierre G4 original (`Plan_Maestro_Ejecutar.md` línea 1025: "El capítulo de resultados ... queda como tarea posterior; no condiciona la aprobación de G4"). Esto no es una condición pendiente sobre la evidencia, sino un trabajo de redacción que consume la evidencia ya cerrada.

**G4 — Cierre científico: PASA**, con la nota anterior (no es "condicionado": no falta evidencia, falta solo la redacción del capítulo, que es posterior y no bloqueante).

---

## Decisión final (Integrador)

**G2, G3 y G4 quedan PASA bajo los criterios del protocolo v3**, reabiertos y re-evaluados en esta tarea (no una nueva aprobación desde cero: la evidencia reutiliza directamente los artefactos de V0–V10 ya congelados y verificados; ningún modelo, umbral ni partición se modificó para obtener este resultado). La aprobación original de estos gates bajo el protocolo anterior (`Plan_Maestro_Ejecutar.md` §18.4) permanece además como registro histórico, sin contradicción: el protocolo v3 es una corrección metodológica del mismo trabajo, no un proyecto distinto (ver enmiendas, `ops/protocolo_v3.md` §13).

**No se hace merge a `master` en esta tarea** (instrucción explícita del autor); esta reapertura de gates queda registrada en la rama `rev-gm2`, pendiente de esa decisión posterior.

**Autorizado por:** Autor, transmitiendo protocolo v3 §11; ejecutado por Ingeniero de pipeline. Registro completo: D-V3-033 (`ops/decision_log.md`).
