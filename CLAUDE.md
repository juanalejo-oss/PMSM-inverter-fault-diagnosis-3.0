# CLAUDE.md

## Leer primero

Antes de editar cualquier archivo, leer en este orden:

1. `Plan_Maestro_Ejecutar.md` — contrato científico central (versión 2.0)
2. `AGENTS.md` — roles, jerarquía de verdad y acciones prohibidas
3. `ops/traceability.csv` — estado actual objetivo–evidencia–script
4. `ops/decision_log.md` — decisiones metodológicas y gates aprobados
5. `ops/test_results.md` — resultados de pruebas T1–T8

## Contexto del proyecto

**Título:** Detección de fallas en sistemas de accionamiento con variadores de frecuencia y motores PMSM mediante aprendizaje automático  
**Dataset:** Bacha et al. (2025), 10 892 muestras, condiciones F0–F8, variables Ia, Ib, VDC, IDC, T1, T2, T3, VD  
**Alcance:** clasificación diagnóstica *offline* con validación interna temporal; sin despliegue industrial ni estimación de RUL

## Estructura de repositorio objetivo

```
PMSM-inverter-fault-diagnosis/
├── Plan_Maestro_Ejecutar.md   # Contrato científico central
├── CLAUDE.md
├── AGENTS.md
├── README.md
├── data/
│   ├── raw/                   # Solo lectura: archivos originales
│   └── processed/             # dataset_canonical.csv generado por src/build_dataset.py
├── src/
│   ├── build_dataset.py
│   ├── analyze_data.py
│   ├── train_models.py
│   ├── evaluate_models.py
│   └── make_figures.py
├── ops/
│   ├── traceability.csv
│   ├── decision_log.md
│   └── test_results.md
├── outputs/
│   ├── figures/
│   ├── tables/
│   └── models/
└── manuscript/
```

## Flujo de trabajo obligatorio

No comenzar redacción ni entrenamiento sin verificar el gate activo.

1. Identificar la fase activa (F1–F7) en `Plan_Maestro_Ejecutar.md`.
2. Verificar que el gate previo esté aprobado en `ops/decision_log.md`.
3. Completar solo los artefactos indispensables para la fase actual.
4. Registrar toda decisión no trivial en `ops/decision_log.md`.
5. Actualizar `ops/traceability.csv` al cerrar cada actividad.

## Claims permitidos

1. El algoritmo clasifica F0–F8 en las condiciones del dataset Bacha et al. (2025).
2. Las variables eléctricas y térmicas disponibles contienen información discriminante entre clases observadas.
3. El modelo se evalúa contra baselines físicos bajo un protocolo sin fuga conocida.
4. Los resultados se limitan a la validación interna, salvo activación explícita del módulo VEX.

## Claims prohibidos — stop conditions

Detener y reportar `BLOCKED` si se detecta intención de escribir o respaldar:

- "Mantenimiento predictivo industrial validado"
- "Generalización a todo sistema PMSM"
- "Detección temprana garantizada"
- "Mejora demostrada de confiabilidad de planta"
- "Precisión de 99 % obtenida con división aleatoria de muestras correlacionadas"
- Cualquier claim que exceda la evidencia disponible en el repositorio

También reportar `BLOCKED` si:

- No existe `ops/decision_log.md` con el gate previo aprobado
- No existe dataset canónico reproducible
- `Timestamp`, `source_file`, `run_id` o índices aparecen como predictores
- Se solicita evaluación en test sin haber congelado el modelo candidato

## Variables prohibidas como predictores

`Timestamp`, `FDD` (etiqueta), `source_file`, `run_id`, índice de fila, nombres de archivo. Toda excepción requiere registro en `ops/decision_log.md`.

## Reglas de escritura científica

- Usar español para coordinación y notas internas; inglés para texto publicable en manuscript.
- Estilo IEEE/Elsevier: conciso, sin retórica, sin claims de novedad no respaldados.
- No inventar citas ni DOI.
- Preservar etiquetas LaTeX, referencias y vínculos figura/tabla.
- No redactar secciones finales antes de que la evidencia y el gate correspondiente estén aprobados.

## Carpetas excluidas del repositorio

Las carpetas `.agents/`, `.claude/` y `.codex/` son configuración local de agentes IA. **Nunca deben subirse al repositorio remoto** (están en `.gitignore`). No crear, mover ni referenciar archivos de estas carpetas como artefactos del proyecto.

## Regla de creación mínima

Solo crear un archivo, carpeta, tabla o gráfica si cumple al menos una de estas condiciones:

1. Permite demostrar un objetivo específico (OE1, OE2 u OE3).
2. Evita una amenaza de validez relevante.
3. Habilita reproducibilidad.
4. Soporta directamente una conclusión, figura o tabla final.
5. Desbloquea uno de los cuatro gates (G1–G4).

## Jerarquía de verdad del repositorio

1. `Plan_Maestro_Ejecutar.md`
2. `ops/traceability.csv`
3. `ops/decision_log.md`
4. `ops/test_results.md`
5. `src/` (scripts versionados)
6. `outputs/` (resultados reproducibles)
7. `README.md`, `AGENTS.md`, `CLAUDE.md`
