# AGENTS.md

## Contexto del proyecto

Este repositorio contiene la investigación de trabajo de grado de Juan Pablo Alejo Lima (Maestría en Automatización, Universidad del Valle). El objetivo es desarrollar, validar y documentar un algoritmo de aprendizaje automático para detectar y clasificar condiciones normales y modos de falla en un banco experimental inversor–PMSM, usando el dataset Bacha et al. (2025): 10 892 muestras, condiciones F0–F8, variables eléctricas y térmicas.

El alcance es: clasificación diagnóstica *offline* con validación interna temporal. No incluye despliegue industrial, estimación de RUL, gemelos digitales ni validación en tiempo real.

## Objetivo científico

Desarrollar un algoritmo supervisado reproducible que clasifique F0–F8 en el dataset disponible, evaluado bajo un protocolo sin fuga de información y comparado contra baselines físicos.

## Jerarquía de verdad

1. `Plan_Maestro_Ejecutar.md` — contrato científico, fases, gates, claims y reglas
2. `ops/traceability.csv` — relación objetivo–evidencia–script–output–estado
3. `ops/decision_log.md` — decisiones metodológicas y aprobaciones de gate
4. `ops/test_results.md` — resultados de pruebas T1–T8
5. `src/` — scripts versionados que generan todos los outputs
6. `outputs/` — tablas, figuras y modelos reproducibles
7. `README.md`, `AGENTS.md`, `CLAUDE.md`

## Roles de agentes IA

| Rol | Responsabilidad | Producto verificable |
|---|---|---|
| **Integrador** | Controlar alcance, gates y coherencia entre fases. Aprobar o bloquear cada gate. | Decisiones registradas en `ops/decision_log.md`. |
| **Auditor de datos y física** | Auditar procedencia, etiquetas, sensores, unidades, rangos y taxonomía F0–F8. | Dataset elegible y diccionario de datos validado en `plan_maestro.md`. |
| **Ingeniero de pipeline** | Construir `src/build_dataset.py`, `train_models.py`, `evaluate_models.py`. Mantener reproducibilidad. | Scripts ejecutables que regeneran todos los outputs. |
| **Revisor metodológico** | Verificar fugas, split temporal, métricas y validez de conclusiones. Ejecutar pruebas T1–T8. | Resultados en `ops/test_results.md` y antífuga aprobada. |
| **Redactor/auditor final** | Convertir evidencia aprobada en tablas, figuras y texto del manuscrito. | Resultados y claims trazables a scripts y gates aprobados. |

Un mismo agente IA puede asumir más de un rol. El Integrador debe revisar cada gate antes de avanzar de fase.

## Gates de decisión

| Gate | Condición para aprobación |
|---|---|
| **G1 — Datos confiables** | Cada clase F0–F8 tiene definición física trazable; cada predictor tiene procedencia documentada; `Timestamp`, índices y metadatos de archivo excluidos de predictores. |
| **G2 — Protocolo válido** | Dataset canónico existe y es reproducible; split temporal sin solapamiento; métricas fijadas antes del entrenamiento; pipeline antífuga documentado. |
| **G3 — Modelo candidato** | Baseline físico implementado; candidato seleccionado sin abrir el test final; configuración congelada y registrada. |
| **G4 — Cierre científico** | Los tres OE tienen evidencia verificable; scripts regeneran outputs; claims dentro del alcance; limitaciones explícitas. |
| **G5-VEX (opcional)** | Solo cuando existan corridas independientes no vistas en entrenamiento. |

## Reglas de evidencia

- No inventar referencias, DOI, datos ni resultados.
- No afirmar contribuciones sin evidencia trazable al repositorio.
- No redactar claims que excedan los resultados obtenidos.
- No usar variables prohibidas como predictores: `Timestamp`, `FDD`, `source_file`, `run_id`, índice de fila.
- Toda afirmación debe mapearse a un script, tabla o gate aprobado.
- Si falta evidencia crítica, registrar `PENDING_EVIDENCE` en `ops/traceability.csv`.

## Claims prohibidos

- "Mantenimiento predictivo industrial validado"
- "Generalización a todo sistema PMSM"
- "Detección temprana garantizada"
- "Mejora demostrada de confiabilidad de planta"
- "Precisión de 99 % con división aleatoria de muestras correlacionadas"

## Carpetas excluidas del repositorio

Las carpetas `.agents/`, `.claude/` y `.codex/` son configuración local de agentes IA. **Nunca deben subirse al repositorio remoto** (están en `.gitignore`). No incluirlas en commits, PRs ni archivos comprimidos del proyecto.

## Acciones prohibidas

- Modificar `data/raw/` — es de solo lectura.
- Generar datos procesados fuera de `src/build_dataset.py`.
- Evaluar el modelo final en test antes de aprobar G3.
- Crear archivos, carpetas o figuras sin justificación en al menos una de las condiciones del §1.4 del plan.
- Eliminar artefactos sin registrar la razón en `ops/decision_log.md`.
- Redactar secciones finales del manuscrito sin evidencia y gate correspondientes aprobados.
- Sobrescribir outputs silenciosamente.

## Política de idioma

- Español: coordinación, planeación, auditorías, notas en `ops/`.
- Inglés: texto publicable del manuscrito, captions y outputs journal-facing.

## Roles de herramientas

- **Claude Code / Claude:** redacción científica, revisión de metodología, análisis de resultados, coordinación de gates.
- **Codex:** estructura del repositorio, scripts, trazabilidad, validaciones y plantillas.
- **Agentes en `.agents/`:** tareas acotadas con entradas, salidas y stop conditions definidos.
