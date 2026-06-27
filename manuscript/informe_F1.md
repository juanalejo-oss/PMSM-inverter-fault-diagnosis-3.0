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

## 8. Criterio de aceptación de F1

> El proyecto tiene alcance congelado, objetivos medibles y una declaración explícita de qué no se pretende demostrar.

**Verificación:**

- [x] Clasificación binaria y multiclase definidas con métricas primarias y secundarias
- [x] Claims permitidos registrados y fundamentados
- [x] Claims prohibidos registrados con condición de bloqueo (BLOCKED)
- [x] Módulo VEX declarado como opcional y no condicionante del cierre
- [x] Variables prohibidas como predictores declaradas formalmente
- [x] Criterios de éxito mínimos pre-fijados antes de cualquier entrenamiento
- [x] Limitación estructural de F6–F8 declarada anticipadamente
- [x] Artefactos de control creados: `ops/traceability.csv`, `ops/decision_log.md`, `ops/test_results.md`

**Resultado: APROBADO — F2 puede iniciarse.**

---

*Artefactos trazables de esta fase:*  
- `Plan_Maestro_Ejecutar.md` — Contrato científico central  
- `ops/traceability.csv` — Matriz objetivo–evidencia–script–output  
- `ops/decision_log.md` — Decisiones D-F1-001 a D-F1-008  
- `ops/test_results.md` — Plantilla de pruebas T1–T8  
