# PMSM Inverter Fault Diagnosis — ML Pipeline

**Trabajo de grado** · Juan Pablo Alejo Lima  
Maestría en Automatización · Universidad del Valle  
Director: Dr. Gabriel Eduardo Mejía Ruiz

## Objetivo

Desarrollar un algoritmo supervisado reproducible que detecte y clasifique condiciones normales (F0) y modos de falla (F1–F8) en un banco experimental inversor–PMSM, usando variables eléctricas y térmicas del dataset Bacha et al. (2025).

El alcance es clasificación diagnóstica *offline* con validación interna temporal. No incluye despliegue industrial, estimación de RUL ni validación en tiempo real.

## Dataset

**Fuente:** A. Bacha et al., "Comprehensive dataset for fault detection and diagnosis in inverter-driven permanent magnet synchronous motor systems," *Data in Brief*, vol. 58, p. 111295, 2025.

| Parámetro | Valor |
|---|---|
| Muestras totales | 10 892 |
| Condiciones | 9 (F0–F8) |
| Variables crudas | 8: Ia, Ib, VDC, IDC, T1, T2, T3, VD |
| Frecuencia de muestreo | 10 Hz |
| Velocidad de operación | 10 rad/s (constante) |

### Condiciones etiquetadas

| Clase | Descripción | Muestras |
|---|---|---|
| F0 | Operación normal | 4 295 |
| F1 | Circuito abierto lado alto (S3) | 692 |
| F2 | Circuito abierto lado bajo (S6) | 1 122 |
| F3 | Cortocircuito lado bajo (S2) | 407 |
| F4 | Cortocircuito lado alto (S3) | 341 |
| F5 | Cortocircuito lado alto (S5) | 412 |
| F6 | Sobretemperatura HB1 | 854 |
| F7 | Sobretemperatura HB1 y HB2 | 1 735 |
| F8 | Sobretemperatura HB3 | 1 034 |

## Estructura del repositorio

```
PMSM-inverter-fault-diagnosis/
├── Plan_Maestro_Ejecutar.md   # Contrato científico v2.0 (leer primero)
├── CLAUDE.md                  # Reglas para Claude Code
├── AGENTS.md                  # Roles, gates y acciones prohibidas
├── README.md
│
├── data/
│   ├── raw/                   # Solo lectura: archivos originales del dataset
│   └── processed/             # dataset_canonical.csv (generado por build_dataset.py)
│
├── src/
│   ├── build_dataset.py       # Reconstruye el dataset canónico desde raw
│   ├── analyze_data.py        # Estadísticos, correlaciones, series temporales
│   ├── train_models.py        # Baseline + modelos candidatos
│   ├── evaluate_models.py     # Evaluación final con métricas T1–T8
│   └── make_figures.py        # Genera todas las figuras del manuscrito
│
├── ops/
│   ├── traceability.csv       # Relación objetivo–evidencia–script–output–estado
│   ├── decision_log.md        # Decisiones metodológicas y aprobaciones de gate
│   └── test_results.md        # Resultados de pruebas T1–T8
│
├── outputs/
│   ├── figures/
│   ├── tables/
│   └── models/
│
├── manuscript/                # Informe o artículo final
│
├── metadata/                  # Especificaciones de sensores y definición de fallas
│   ├── fault_definitions.csv
│   └── sensor_specs.csv
│
└── .claude/ .agents/ .codex/  # Configuración de agentes IA
```

## Flujo de trabajo — fases y gates

| Fase | Resultado | Gate |
|---|---|---|
| F1 — Especificación | Alcance y trazabilidad congelados | — |
| F2 — Auditoría de datos | Dataset auditado y diccionario aprobado | G1 |
| F3 — Dataset canónico | `data/processed/dataset_canonical.csv` reproducible | — |
| F4 — Protocolo antífuga | Split temporal y métricas fijadas | G2 |
| F5 — Baselines y entrenamiento | Candidato final congelado sin abrir test | G3 |
| F6 — Evaluación diagnóstica | Test final, robustez, análisis de errores | — |
| F7 — Cierre e informe | Resultados reproducibles, claims ajustados | G4 |

## Objetivos específicos

1. **OE1** — Especificar variables, condiciones y criterios para detección de fallas (F1–F3).
2. **OE2** — Implementar algoritmo de aprendizaje automático supervisado (F4–F5).
3. **OE3** — Evaluar desempeño con métricas de clasificación binaria y multiclase (F6–F7).

## Reproducibilidad

Todo resultado publicado se genera desde scripts en `src/`. El dataset canónico se reconstruye ejecutando:

```bash
python src/build_dataset.py
```

La semilla aleatoria, lista de predictores e hiperparámetros se registran en `ops/decision_log.md`.

## Licencia del dataset

Creative Commons Attribution 4.0 International (CC BY 4.0)  
Contacto original: Prof. Abdelkabir Bacha, Institut Supérieur d'Etudes Maritimes, Université Hassan II de Casablanca.
