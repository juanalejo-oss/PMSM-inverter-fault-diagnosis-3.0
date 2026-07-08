# Informe de Fase F2 — Auditoría Física y de Datos

**Proyecto:** Detección de fallas en sistemas de accionamiento con variadores de frecuencia y motores PMSM mediante aprendizaje automático  
**Autor:** Juan Pablo Alejo Lima — Universidad del Valle  
**Dataset:** Bacha et al. (2025) — 10 892 muestras, condiciones F0–F8  
**Fecha:** 2026-07-08  
**Estado de fase:** COMPLETADA — Gate G1 APROBADO

---

## 1. Objetivo de la fase

Determinar qué datos son utilizables, qué significan físicamente y qué variables o archivos deben excluirse. Esta fase produce el inventario de archivos, el diccionario de datos, la taxonomía física de fallas y el diagnóstico de confound para las fallas de sobretemperatura.

---

## 2. Tabla F2.1 — Inventario de Archivos Raw: Archivo–Clase–Componente–Estado

| Archivo raw | Clase | Switch | Componente | Tipo de falla | Muestras | Estado |
|---|---|---|---|---|---:|---|
| `normal_operation/NORMAL_OP.csv` | F0 | — | Todos normales | Operación normal | 4 295 | Elegible |
| `fault_scenarios/HB2_HIGH_SIDE_OC.csv` | F1 | S3 (HB2-HS) | IGBT lado alto HB2 | Circuito abierto | 692 | Elegible |
| `fault_scenarios/HB3_LOW_SIDE_OC.csv` | F2 | S6 (HB3-LS) | IGBT lado bajo HB3 | Circuito abierto | 1 122 | Elegible |
| `fault_scenarios/HB1_LOW_SIDE_SC.csv` | F3 | S2 (HB1-LS) | IGBT lado bajo HB1 | Cortocircuito | 407 | Elegible |
| `fault_scenarios/HB2_HIGH_SIDE_SC.csv` | F4 | S3 (HB2-HS) | IGBT lado alto HB2 | Cortocircuito | 341 | Elegible |
| `fault_scenarios/HB3_HIGH_SIDE_SC.csv` | F5 | S5 (HB3-HS) | IGBT lado alto HB3 | Cortocircuito | 412 | Elegible |
| `fault_scenarios/HB1_OVER_TEMP.csv` | F6 | — | Half-bridge 1 | Sobretemperatura | 854 | Elegible* |
| `fault_scenarios/HB1&2_OVER_TEMP.csv` | F7 | — | Half-bridge 1 y 2 | Sobretemperatura | 1 735 | Elegible* |
| `fault_scenarios/HB3_OVER_TEMP.csv` | F8 | — | Half-bridge 3 | Sobretemperatura | 1 034 | Elegible* |
| `thermistor_calib_data/*.csv` | — | — | Termistores NTC | Calibración | — | No predictor |
| **Total predictores** | | | | | **10 892** | |

*Elegible con limitación: corrida única con temperatura creciente (confound documentado en §6).

**Topología del inversor trifásico:**

| Half-bridge | Switch lado alto | Switch lado bajo | Fases involucradas |
|---|---|---|---|
| HB1 | S1 | S2 (F3) | Fase A |
| HB2 | S3 (F1, F4) | S4 | Fase B |
| HB3 | S5 (F5) | S6 (F2) | Fase C |

---

## 3. Tabla F2.2 — Diccionario de Datos: Predictor–Sensor–Unidad/Rango–Uso

| Variable | Sensor | Principio físico | Unidad en dataset | Rango observado | Varianza | Uso |
|---|---|---|---|---|---|---|
| **Ia** | ACS712 20A | Efecto Hall — corriente de fase A | Cuentas ADC (0–1023) | 350–651 | 5 310 | Predictor ✓ |
| **Ib** | ACS712 20A | Efecto Hall — corriente de fase B | Cuentas ADC (0–1023) | 355–647 | 6 399 | Predictor ✓ |
| **VDC** | ACS712 + R=100 Ω | Tensión del bus DC | Cuentas ADC (0–1023) | 494–518 | 1.5 | Predictor ✓ (baja varianza) |
| **IDC** | ACS712 20A | Corriente del bus DC | Cuentas ADC (0–1023) | 488–517 | 1.9 | Predictor ✓ (baja varianza) |
| **T1** | NTCLE413 NTC 10k | Temperatura HB1 (inversa: ↑temp → ↓ADC) | Cuentas ADC (0–1023) | 281–554 | 4 379 | Predictor ✓ |
| **T2** | NTCLE413 NTC 10k | Temperatura HB2 (inversa: ↑temp → ↓ADC) | Cuentas ADC (0–1023) | 357–542 | 1 108 | Predictor ✓ |
| **T3** | NTCLE413 NTC 10k | Temperatura HB3 (inversa: ↑temp → ↓ADC) | Cuentas ADC (0–1023) | 317–533 | 1 016 | Predictor ✓ |
| **VD** | ACS712 | Voltaje diferencial | Cuentas ADC (0–1023) | 494–523 | 1.4 | Predictor ✓ (baja varianza) |
| **FDD** | Etiqueta manual | Condición operativa | Categórica (F0–F8) | — | — | **Target — NUNCA predictor** |

**Nota sobre termistores NTC:** La relación ADC–temperatura es inversa. A mayor temperatura real, menor resistencia NTC, menor tensión en el divisor de voltaje y menor cuenta ADC. Los datos se mantienen en cuentas ADC (calibración a °C no verificada externamente).

---

## 4. Tabla F2.3 — Variables y Metadatos Excluidos por Fuga de Información

| Variable / Metadato | Razón de exclusión | Presente en dataset_CSV.csv | Acción |
|---|---|---|---|
| `Timestamp` | Fuga temporal directa; el índice temporal separa F6 y F8 con AUC = 1.0 | No (solo en archivos raw) | No transferir a dataset canónico |
| `FDD` | Etiqueta de clase — es el target, no un predictor | Sí (columna 9) | Solo como variable dependiente |
| `source_file` | Metadato de procedencia — identificaría la clase directamente | No (ausente en CSV) | Añadir como columna no-predictora en build_dataset.py |
| `run_id` | Identifica la corrida — fuga de procedencia | No (ausente en CSV) | Añadir como columna no-predictora en build_dataset.py |
| Índice de fila | Posición en CSV — correlacionada con clase (AUC=1.0 para F6 y F8) | Implícito | Nunca usar como predictor |
| `*_MovingAvg` | Si se calculan sobre la serie completa, cruzan fronteras de split | No existe aún | Solo calcular dentro de cada partición en build_dataset.py |
| `*_RateOfChange` | Igual que `*_MovingAvg` | No existe aún | Solo calcular dentro de cada partición |

---

## 5. Tabla F2.4 — Calidad de Datos (Prueba T1 — Resultados F2)

| Verificación | Resultado | Estado |
|---|---|---|
| Nulos por columna (8 predictores + FDD) | **0** en todas las columnas | ✓ PASS |
| Infinitos por columna | **0** en todas las columnas | ✓ PASS |
| Duplicados exactos (todas las columnas) | **17 filas** (0.16%) | ⚠ ACCIÓN: eliminar en build_dataset.py |
| Duplicados solo en predictores | **17 filas** (coinciden con duplicados totales) | ⚠ misma acción |
| Columnas con varianza = 0 | **Ninguna** — var mínima = 1.4 (VD) | ✓ PASS |
| Rango ADC fuera de 0–1023 | **Ninguno** — todos dentro del rango válido | ✓ PASS |
| Muestras totales vs. esperado (10 892) | 10 892 — coincide con suma de fault_definitions.csv | ✓ PASS |

---

## 6. Tabla F2.5 — Distribución de Muestras por Clase

| Clase | Tipo de falla | Familia | Muestras | % del total | Nota |
|---|---|---|---:|---:|---|
| F0 | Operación normal | Normal | 4 295 | 39.4 % | Clase mayoritaria |
| F1 | OC lado alto HB2 | OC | 692 | 6.4 % | — |
| F2 | OC lado bajo HB3 | OC | 1 122 | 10.3 % | — |
| F3 | SC lado bajo HB1 | SC | 407 | 3.7 % | Clase minoritaria |
| F4 | SC lado alto HB2 | SC | 341 | 3.1 % | Clase más pequeña del dataset |
| F5 | SC lado alto HB3 | SC | 412 | 3.8 % | Clase minoritaria |
| F6 | Sobretemperatura HB1 | Thermal | 854 | 7.8 % | Corrida única — confound temp. |
| F7 | Sobretemperatura HB1+HB2 | Thermal | 1 735 | 15.9 % | Corrida única — confound temp. |
| F8 | Sobretemperatura HB3 | Thermal | 1 034 | 9.5 % | Corrida única — confound temp. |
| **Total** | | | **10 892** | **100 %** | |

**Desbalance:** F4 (341 muestras, 3.1%) vs F0 (4295 muestras, 39.4%). Razón máxima de desbalance: **12.6:1**. Se aplicarán pesos de clase inversamente proporcionales en F4–F5 (obligatorio según Plan_Maestro_Ejecutar.md §F4).

---

## 7. Tabla F2.6 — Estadísticos por Clase: Variables Térmicas (Confound F6–F8)

| Clase | T1 (media ADC) | T2 (media ADC) | T3 (media ADC) | Interpretación |
|---|---:|---:|---:|---|
| F0 | 510.2 | 500.9 | 475.5 | Referencia — temperatura ambiente normal |
| F1 | 496.4 | 497.3 | 480.7 | Similar a F0 — falla eléctrica sin efecto térmico |
| F2 | 498.0 | 496.4 | 476.5 | Similar a F0 |
| F3 | 496.6 | 473.3 | 486.1 | Similar a F0 |
| F4 | 495.5 | 481.2 | 493.0 | Similar a F0 |
| F5 | 494.7 | 485.0 | 495.9 | Similar a F0 |
| **F6** | **319.2** | 489.6 | 474.7 | T1 muy baja → HB1 muy caliente |
| **F7** | **368.6** | **418.4** | 471.8 | T1 y T2 bajas → HB1 y HB2 calientes |
| **F8** | 499.9 | 452.5 | **375.7** | T3 muy baja → HB3 muy caliente |

**Recordatorio:** ADC bajo = temperatura real alta (termistor NTC con relación inversa).

---

## 8. Tabla F2.7 — Diagnóstico de Confound F6–F8: AUC de Temperatura Sola

### 8a. AUC entre clases de sobretemperatura (F6 vs F7 vs F8)

| Clase objetivo | Sensor | AUC (un sensor, clases OT solamente) | Severidad |
|---|---|---:|---|
| F6 vs {F7, F8} | T1 | **0.998** | Crítico |
| F6 vs {F7, F8} | T2 | 0.968 | Crítico |
| F6 vs {F7, F8} | T3 | 0.905 | Alto |
| F7 vs {F6, F8} | T1 | 0.549 | Bajo |
| F7 vs {F6, F8} | T2 | 0.867 | Alto |
| F7 vs {F6, F8} | T3 | 0.616 | Moderado |
| F8 vs {F6, F7} | T1 | **1.000** | Crítico |
| F8 vs {F6, F7} | T2 | 0.535 | Bajo |
| F8 vs {F6, F7} | T3 | **1.000** | Crítico |

### 8b. AUC temperatura sola vs operación normal (F0)

| Clase objetivo | Sensor | AUC (sensor único vs F0) | Severidad |
|---|---|---:|---|
| F6 vs F0 | T1 | **1.000** | Crítico |
| F6 vs F0 | T2 | 0.975 | Crítico |
| F7 vs F0 | T1 | **1.000** | Crítico |
| F7 vs F0 | T2 | **0.998** | Crítico |
| F8 vs F0 | T2 | **1.000** | Crítico |
| F8 vs F0 | T3 | **1.000** | Crítico |

### 8c. AUC del índice temporal (posición de fila en CSV) como predictor de clase OT

| Clase objetivo | AUC (índice fila vs otras clases OT) | Interpretación |
|---|---:|---|
| F6 vs {F7, F8} | **1.000** | Las muestras de F6 están completamente agrupadas antes que F7 y F8 |
| F7 vs {F6, F8} | 0.548 | F7 no se separa limpiamente por posición |
| F8 vs {F6, F7} | **1.000** | Las muestras de F8 están completamente agrupadas después de F6 y F7 |

**Conclusión del diagnóstico:** El confound de temperatura absoluta es **estructural y crítico** para F6, F7 y F8. Un clasificador puede alcanzar AUC ≈ 1.0 en estas clases usando un único sensor de temperatura sin capturar ninguna firma específica de la falla. Esta limitación se declarará explícitamente en las conclusiones del trabajo.

---

## 9. Tabla F2.8 — Decisiones Metodológicas de F2

| ID | Decisión | Justificación |
|---|---|---|
| D-F2-001 | Mapeo archivo raw → clase establecido (HB ↔ Switch) | Coherencia verificada entre topología del inversor y nombres de archivo |
| D-F2-002 | Variables en cuentas ADC — sin conversión a unidades físicas | Calibración °C no verificada externamente; relación ADC-temp es monotónica (preserva información) |
| D-F2-003 | VDC, IDC, VD se mantienen como predictores en Nivel 1 | Varianza > 0; eliminación a priori requiere justificación física más sólida |
| D-F2-004 | 17 duplicados exactos se eliminan en build_dataset.py | Artefactos de concatenación; impacto < 0.2% |
| D-F2-005 | Lista de variables prohibidas confirmada y ampliada | Fuga de información directa confirmada por AUC del índice temporal |
| D-F2-006 | Confound F6–F8 confirmado — limitación estructural declarada | AUC de temperatura sola ≥ 0.998; se requiere feature Temp_Diff_Max en F3 |

---

## 10. Criterio de aceptación de F2 y estado de Gate G1

| Criterio Gate G1 | Verificación | Estado |
|---|---|---|
| Cada clase F0–F8 tiene definición física trazable | Tabla F2.1: archivo, switch, componente y tipo documentados | ✓ |
| Cada predictor tiene procedencia y significado conocido | Tabla F2.2: sensor, principio, unidad y rango documentados | ✓ |
| Archivos derivados defectuosos excluidos | Sin archivos defectuosos; 17 duplicados se eliminan en build_dataset.py | ✓ |
| Timestamp, source_file, run_id e índices no son predictores | Tabla F2.3: documentados y excluidos | ✓ |
| Incertidumbres no resueltas declaradas como limitaciones | D-F2-002 (calibración °C); D-F2-006 (confound F6–F8) | ✓ |

**Gate G1 — Datos confiables: APROBADO**  
**Los datos pueden entrar al pipeline. F3 puede iniciarse.**

---

*Artefactos trazables de esta fase:*  
- `ops/decision_log.md` — Decisiones D-F2-001 a D-F2-007 (incluyendo aprobación G1)  
- `ops/test_results.md` — QA-F2-01 y QA-F2-02 completadas; T1 parcial  
- `ops/traceability.csv` — Fila F2 actualizada a COMPLETADO  
- `manuscript/informe_F2.md` — Este documento
