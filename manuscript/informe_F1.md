# Informe de Fase F1 — Especificación y Trazabilidad Inicial

**Proyecto:** Detección de fallas en sistemas de accionamiento con variadores de frecuencia y motores PMSM mediante aprendizaje automático  
**Autor:** Juan Pablo Alejo Lima — Universidad del Valle  
**Dataset:** Bacha et al. (2025) — 10 892 muestras, condiciones F0–F8  
**Fecha:** 2026-06-26  
**Estado de fase:** COMPLETADA

---

## 1. Objetivo de la fase

Fijar el objetivo defendible, el alcance, los criterios de éxito y la estructura mínima del proyecto antes de analizar datos o entrenar modelos. Esta fase no produce resultados experimentales; produce el marco de referencia que garantiza que los resultados posteriores sean válidos y trazables.

---

## 2. Tabla F1.1 — Matriz Objetivo–Evidencia–Criterio de Aceptación

| Objetivo Específico | Evidencia Requerida | Script / Artefacto | Criterio de Aceptación |
|---|---|---|---|
| OE1 — Especificar variables, condiciones y criterios | Inventario de clases F0–F8, diccionario de variables, exclusiones por fuga, dataset canónico | `build_dataset.py`, `analyze_data.py` | Dataset regenerable desde raw; selección de variables físicamente defendible |
| OE2 — Implementar algoritmo de aprendizaje automático | Protocolo antífuga, baseline físico, modelos candidatos, candidato seleccionado por validación | `train_models.py` | Baseline reproducible; candidato seleccionado sin abrir test; sin variables prohibidas |
| OE3 — Evaluar desempeño binario y multiclase | Métricas por clase en test final, matriz de confusión, prueba de robustez, limitaciones declaradas | `evaluate_models.py`, `make_figures.py` | Resultados reproducibles; todas las clases reportadas; conclusiones distinguen validación interna de generalización |

---

## 3. Tabla F1.2 — Taxonomía de Condiciones Operativas F0–F8

| Clase | Componente | Tipo de falla | Familia | Muestras | % del total |
|---|---|---|---|---:|---:|
| F0 | — | Operación normal | Normal | 4 295 | 39.4 % |
| F1 | S3 | Circuito abierto — lado alto | OC | 692 | 6.4 % |
| F2 | S6 | Circuito abierto — lado bajo | OC | 1 122 | 10.3 % |
| F3 | S2 | Cortocircuito — lado bajo | SC | 407 | 3.7 % |
| F4 | S3 | Cortocircuito — lado alto | SC | 341 | 3.1 % |
| F5 | S5 | Cortocircuito — lado alto | SC | 412 | 3.8 % |
| F6 | HB1 | Sobretemperatura | Thermal | 854 | 7.8 % |
| F7 | HB1 & HB2 | Sobretemperatura | Thermal | 1 735 | 15.9 % |
| F8 | HB3 | Sobretemperatura | Thermal | 1 034 | 9.5 % |
| **Total** | | | | **10 892** | **100 %** |

**Observación:** Las clases F3, F4 y F5 (cortocircuito) son minoritarias (341–412 muestras). Las clases F6–F8 (sobretemperatura) se registraron en corridas únicas con temperatura creciente, lo que constituye una limitación estructural del dataset que se investigará en F2.

---

## 4. Tabla F1.3 — Tareas de Clasificación Definidas

| Aspecto | Clasificación Binaria | Clasificación Multiclase |
|---|---|---|
| **Pregunta** | ¿Hay falla? | ¿Qué tipo de falla? |
| **Clases** | F0 vs {F1–F8} | F0, F1, F2, F3, F4, F5, F6, F7, F8 |
| **Número de clases** | 2 | 9 |
| **Métrica primaria** | Recall de falla (≥ 0.85) | Macro-F1 (≥ 0.75) |
| **Métrica secundaria** | Specificity / tasa de falsas alarmas (≤ 0.15) | Balanced accuracy, F1 y recall por clase |
| **Salida del modelo** | Sí falla / No falla | F0 / F1 / F2 / … / F8 |
| **Objetivo específico** | OE2, OE3 | OE2, OE3 |

---

## 5. Tabla F1.4 — Formulación Adoptada vs Formulaciones Descartadas

| Dimensión | Adoptado en este trabajo | Descartado / fuera de alcance |
|---|---|---|
| **Tipo de problema** | Clasificación supervisada *offline* en régimen permanente | Detección de inicio de falla / estimación de RUL |
| **Alcance** | Banco experimental Bacha et al. (2025), clases F0–F8 | Generalización a cualquier sistema PMSM |
| **Validación** | Interna temporal (mismo banco) | Generalización a nuevas corridas (requiere módulo VEX) |
| **Variable de salida** | Condición operativa discreta (etiqueta de clase) | Tiempo hasta falla / degradación continua |
| **Despliegue** | Offline / diagnóstico diferido | Tiempo real / mantenimiento preventivo industrial |
| **Validez garantizada** | Dentro del dataset disponible | Más allá del rango operacional observado |

---

## 6. Tabla F1.5 — Gates de Decisión y Estado Inicial

| Gate | Descripción | Evidencia mínima requerida | Estado |
|---|---|---|---|
| G1 — Datos confiables | Los datos pueden entrar al pipeline | Taxonomía trazable, diccionario validado, exclusiones documentadas | Pendiente (F2) |
| G2 — Protocolo válido | Puede comenzar el entrenamiento | Split temporal sin solapamiento, antífuga aprobada, métricas pre-fijadas | Pendiente (F4) |
| G3 — Modelo candidato | Puede abrirse el test final | Baseline reproducible, candidato seleccionado sin ver test | Pendiente (F5) |
| G4 — Cierre científico | El trabajo está listo para informe | Evaluación completa, reproducibilidad, limitaciones, claims ajustados | Pendiente (F7) |
| G5-VEX — Validación externa | Generalización experimental (opcional) | Corridas independientes con run_id no visto en entrenamiento | No activado |

---

## 7. Decisiones clave registradas en F1

| ID | Decisión | Justificación |
|---|---|---|
| D-F1-001 | Formulación como clasificación supervisada offline | El dataset captura régimen permanente etiquetado, no transiciones dinámicas |
| D-F1-002 | Definición de tareas binaria y multiclase con métricas pre-fijadas | Binaria responde a detección; multiclase responde a diagnóstico |
| D-F1-003 | Módulo VEX declarado opcional | Dataset disponible corresponde a única sesión por condición; generalización no demostrable sin datos nuevos |
| D-F1-004 | Registro formal de claims permitidos y prohibidos | Evitar conclusiones que excedan la evidencia disponible |
| D-F1-005 | Variables prohibidas como predictores: Timestamp, FDD, source_file, run_id, índice de fila | Constituyen fuga de información directa |
| D-F1-006 | Criterios de éxito mínimos pre-definidos (recall ≥ 0.85 binario; macro-F1 ≥ 0.75 multiclase) | Se fijan antes de entrenar para evitar ajuste post-hoc de umbrales |
| D-F1-007 | Limitación F6–F8 declarada anticipadamente (confound de temperatura absoluta) | Corridas únicas con temperatura creciente; el modelo puede aprender nivel térmico en lugar de firma de falla |
| D-F1-008 | Estructura de repositorio adoptada según plan maestro | Reproducibilidad y trazabilidad desde raw hasta resultados |

---

## 8. Tabla F1.6 — Alcance vs No Alcance del Proyecto

*(Revisión 2026-07-13 por indicación del tutor — pragmáticamente indispensable para la defensa)*

| Dimensión | Dentro del alcance | Fuera del alcance |
|---|---|---|
| **Tipo de problema** | Clasificación supervisada *offline* de condiciones operativas en régimen permanente | Mantenimiento predictivo industrial desplegado |
| **Datos** | Dataset Bacha et al. (2025) — banco experimental inversor-PMSM | Nuevas corridas independientes no disponibles |
| **Validación** | Interna temporal sobre el mismo banco | Generalización a corridas nuevas o sistemas distintos |
| **Fallas cubiertas** | F0–F8 previamente etiquetadas | Fallas incipientes no etiquetadas o transiciones dinámicas |
| **Salida del modelo** | Clase de condición operativa discreta | RUL, tiempo hasta falla, degradación continua |
| **Despliegue** | Offline / diagnóstico diferido | Tiempo real, HIL, sistema embebido industrial |
| **Metrología térmica** | Cuentas ADC (relación inversa con temp. real) | Temperatura calibrada en °C con verificación externa |
| **Validación externa** | No incluida (módulo VEX opcional) | Generalización universal a todo sistema PMSM |

---

## 9. Tabla F1.7 — Claims Permitidos y Prohibidos con Evidencia Requerida

*(Revisión 2026-07-13 — operacionaliza la lista de claims como tabla de control)*

| Claim | Estado | Evidencia necesaria |
|---|---|---|
| El algoritmo clasifica F0–F8 en el dataset disponible | **Permitido** | Métricas en test interno (F6) |
| Las variables eléctricas y térmicas son discriminantes entre clases observadas | **Permitido** | Análisis F3 + comparación vs baseline (F5) |
| El modelo supera a las reglas físicas simples en el dataset | **Permitido condicionado** | Comparación baseline físico vs ML en validation (F5) |
| Los resultados son válidos bajo un protocolo sin fuga de información | **Permitido** | Pruebas T3–T5 aprobadas (F4) |
| Generaliza a cualquier inversor PMSM o condición operativa | **Prohibido** | Requeriría módulo VEX con corridas independientes |
| Detecta fallas tempranas o incipientes | **Prohibido** | Requeriría datos de transición, no régimen permanente |
| Mejora la confiabilidad operacional de una planta industrial | **Prohibido** | Requeriría validación operacional en campo |
| Precisión de 99 % con división aleatoria | **Prohibido** | Inflaría métricas por muestras correlacionadas temporalmente |
| La temperatura detectada es X °C | **Prohibido sin calibración** | Requeriría validación formal de calibración termistor |

---

## 10. Tabla F1.8 — Criterios de Éxito Revisados (revisión 2026-07-13)

*(Separación de condiciones de validez metodológica y criterios de desempeño académico)*

### Condiciones de validez metodológica (no negociables)

| Condición | Verificación |
|---|---|
| No usar Timestamp, FDD, source_file, run_id, índice de fila como predictores | Pruebas T2, T3 |
| Split temporal bloqueado por clase/corrida — sin solapamiento | Prueba T4 |
| Escalamiento, imputación, selección y tuning solo con train | Prueba T5 |
| No abrir el test final antes de congelar el modelo candidato | Gate G3 |
| Dataset canónico regenerable desde raw | Prueba T6 |

### Criterios mínimos de desempeño académico (umbrales preliminares — confirmar en F4)

| Métrica | Umbral | Clasificación |
|---|---|---|
| Recall binario de falla | ≥ 0.90 | Binaria |
| Specificity | ≥ 0.90 | Binaria |
| False alarm rate | ≤ 0.10 | Binaria |
| Macro-F1 | ≥ 0.80 | Multiclase |
| Balanced accuracy | ≥ 0.80 | Multiclase |
| Recall por clase — F3, F4, F5 (críticas) | ≥ 0.75 | Multiclase |
| Recall y F1 por las 9 clases | Reportar todas | Multiclase |
| Comparación vs baseline físico | Obligatoria | Ambas |
| Comparación vs baseline supervisado simple | Obligatoria | Ambas |
| Comparación vs baseline térmico para F6–F8 | Obligatoria | Multiclase |

> **Advertencia:** Estos son criterios de validación interna para una tesis académica, **no** criterios de despliegue industrial. Una tasa de falsas alarmas de 10 % o un recall de 90 % pueden ser inaceptables en aplicaciones reales. Las conclusiones del trabajo deben declarar este alcance explícitamente.

---

## 11. Criterio de aceptación de F1

> El proyecto tiene alcance congelado, objetivos medibles y una declaración explícita de qué no se pretende demostrar.

**Verificación:**

- [x] Clasificación binaria y multiclase definidas con métricas primarias y secundarias
- [x] Condiciones de validez metodológica separadas de criterios de desempeño (revisión 2026-07-13)
- [x] Claims permitidos, condicionados y prohibidos tabulados con evidencia requerida
- [x] Tabla explícita de alcance vs no alcance
- [x] Módulo VEX declarado como opcional y no condicionante del cierre
- [x] Variables prohibidas declaradas formalmente (D-F1-005)
- [x] Limitación estructural de F6–F8 declarada anticipadamente (D-F1-007)
- [x] Cierre formal registrado en ops/decision_log.md (D-F1-009)
- [x] Artefactos de control: `ops/traceability.csv`, `ops/decision_log.md`, `ops/test_results.md`

**Resultado: APROBADO — F2 completada y G1 APROBADO.**

---

*Artefactos trazables de esta fase:*  
- `Plan_Maestro_Ejecutar.md` — Contrato científico central  
- `ops/traceability.csv` — Matriz objetivo–evidencia–script–output  
- `ops/decision_log.md` — Decisiones D-F1-001 a D-F1-009  
- `ops/test_results.md` — Plantilla de pruebas T1–T8  
