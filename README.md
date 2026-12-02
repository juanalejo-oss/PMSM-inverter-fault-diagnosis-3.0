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

## Protocolo v3 (revisión del director)

A partir de diciembre de 2026, la evaluación vigente del proyecto es la del **protocolo pre-registrado v3** (`ops/protocolo_v3.md`, CONGELADO, respuesta a las observaciones R1–R21/D1–D52 del Prof. Gabriel Mejía). Vive en la rama `rev-gm2` y **no reemplaza** los resultados de versiones anteriores (`outputs/legacy_v1/` y las salidas con prefijo `v1`/`v2` fuera de `outputs/v3/`), que se conservan como históricos.

### Reproducir todo con un solo comando

```bash
python run_all_v3.py              # regenera outputs/v3/ y data/processed/dataset_v3.csv desde cero
python run_all_v3.py --verificar  # regenera en un directorio aislado y compara contra outputs/v3/ ya guardado (tolerancia 1e-9), sin sobreescribir nada
```

`run_all_v3.py` ejecuta en orden: ingesta (`src/ingest_raw.py`) → particiones (`src/v2_particiones.py`, `src/v2_acf_neff.py`) → variables (`src/v3_variables.py`) → referencias, búsqueda y congelamiento de modelos (`src/v4_*.py`) → reevaluación exploratoria del bloque final, ablación, detectores, umbral y perturbaciones (`src/v5_*.py` a `src/v9_perturbaciones.py`) → cierre y exportación LaTeX (`src/close_f7_v3.py`, `src/v10_cierre.py`). El reporte de la verificación en entorno limpio queda en `outputs/v3/verificacion_entorno_limpio.txt`.

### Estructura de `outputs/v3/`

```
outputs/v3/
├── tables/       # *.csv — una tabla por paso de cada bloque Vx, con sufijo del script que la genera
├── figures/      # *.pdf / *.png — version vectorial + raster, español, fuente >= 10 pt
├── latex/        # *.tex — tablas exportadas para la tesis (booktabs, coma decimal, 3 decimales)
├── models/       # *.joblib + hashes SHA-256 (D-V3-023) — modelos CONGELADOS desde V4, nunca reentrenados en V5-V10
├── predicciones/ # predicciones y scores por row_id, modelo y política (P1/P2), guardadas en V5
├── manifiesto_particiones.csv  # particiones por row_id/pliegue, con hash (D-V3-009)
├── gates_v3.md   # reapertura de los gates G2-G4 con los criterios del protocolo v3
├── ENTORNO.md    # Python, SO, versiones, semillas
└── RESUMEN_Vx.md # un resumen en Markdown por bloque (V1 a V10), es el punto de entrada de cada bloque
```

### Qué es exploratorio

El bloque de prueba (último 20 % de cada corrida) **ya había sido examinado en versiones anteriores**; por eso, de V5 en adelante, cualquier resultado sobre él se reporta como **«reevaluación exploratoria del bloque final»**, nunca como prueba ciega ni confirmatoria. Ningún resultado sobre este bloque modifica un modelo, umbral o conjunto de variables ya congelado en V4 (D-V3-023): el historial completo de cada apertura (fecha, commit, hash) está en `ops/decision_log.md`, tabla «Historial de aperturas del bloque de prueba».

### Más detalle

- Protocolo completo: `ops/protocolo_v3.md`.
- Decisiones, hallazgos y correcciones de cada bloque: `ops/decision_log.md` (entradas `D-V3-xxx`).
- Instrucciones bloque por bloque (V0–V10) tal como se ejecutaron: `ops/INSTRUCCIONES_VSCODE.md`.

## Licencia del dataset

Creative Commons Attribution 4.0 International (CC BY 4.0)  
Contacto original: Prof. Abdelkabir Bacha, Institut Supérieur d'Etudes Maritimes, Université Hassan II de Casablanca.
