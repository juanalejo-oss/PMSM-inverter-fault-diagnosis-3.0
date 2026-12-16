# Registro de Decisiones Metodológicas
## PMSM Inverter Fault Diagnosis — Bacha et al. (2025)

**Proyecto:** Trabajo de grado Juan Pablo Alejo Lima — Universidad del Valle  
**Fecha de inicio:** 2026-06-26  
**Responsable:** Juan Pablo Alejo Lima

---

## Estado de Gates

| Gate | Descripción | Estado | Fecha |
|------|-------------|--------|-------|
| G1 — Datos confiables | Los datos pueden entrar al pipeline | **APROBADO** | 2026-07-08 |
| G2 — Protocolo válido | Puede comenzar el entrenamiento | **APROBADO** | 2026-09-06 |
| G3 — Modelo candidato | Puede abrirse el test final | **APROBADO** | 2026-09-06 |
| G4 — Cierre científico | El trabajo está listo para informe | **APROBADO** | 2026-10-16 |
| G5-VEX — Validación externa | Opcional: generalización experimental | NO ACTIVADO | — |

> **Nota operativa G1:** Los datos están habilitados para entrar a F3. Antes de iniciar F4, los resultados de F2 deben ser completamente reproducibles desde `src/analyze_data.py` y el dataset canónico debe pasar las pruebas T1–T3.

---

## F1 — Especificación y Trazabilidad Inicial

### D-F1-001 — Formulación del problema como clasificación supervisada offline

**Fecha:** 2026-06-26  
**Decisión:** El problema se formula como clasificación supervisada *offline* de condiciones operativas F0–F8 en régimen permanente, usando variables eléctricas (Ia, Ib, VDC, IDC, VD) y térmicas (T1, T2, T3) del dataset Bacha et al. (2025). No se formula como detección de inicio de falla, estimación de RUL ni mantenimiento predictivo industrial.  
**Justificación:** El dataset captura condiciones de régimen permanente etiquetadas, no transiciones dinámicas. La pregunta del anteproyecto se reinterpreta operacionalmente: *¿En qué medida las variables del dataset permiten clasificar F0–F8 bajo un protocolo sin fuga de información?*  
**Autorizado por:** Integrador (Claude Code, en nombre de Juan Pablo Alejo Lima)

---

### D-F1-002 — Definición de tareas de clasificación

**Fecha:** 2026-06-26  
**Decisión:**  
- **Clasificación binaria:** F0 (operación normal) vs. {F1–F8} (cualquier condición de falla). Métrica primaria: recall de falla, métrica secundaria: specificity (tasa de falsas alarmas).  
- **Clasificación multiclase:** F0–F8 (9 clases). Métrica primaria: macro-F1 (trata todas las clases igualmente). Métrica secundaria: balanced accuracy, F1 y recall por clase, matriz de confusión.  
**Justificación:** La clasificación binaria responde a la detección (¿hay falla?). La multiclase responde al diagnóstico (¿qué falla?). Ambas son necesarias para los objetivos OE2 y OE3.  
**Autorizado por:** Integrador

---

### D-F1-003 — Declaración del módulo VEX como opcional

**Fecha:** 2026-06-26  
**Decisión:** El módulo de Validación Externa (VEX, Gate G5) se declara opcional y no condiciona el cierre del trabajo. Se activa solo si existen corridas con `run_id` independientes del entrenamiento. El alcance comprometido es validación interna temporal.  
**Justificación:** El dataset disponible corresponde a una única sesión experimental por condición. La generalización a corridas nuevas no puede demostrarse con los datos actuales sin activación explícita del módulo VEX.  
**Autorizado por:** Integrador

---

### D-F1-004 — Registro de claims permitidos y prohibidos

**Fecha:** 2026-06-26  

**Claims permitidos:**
1. El algoritmo clasifica F0–F8 en las condiciones representadas por el dataset Bacha et al. (2025).
2. Las variables eléctricas y térmicas disponibles contienen información útil para distinguir las clases observadas.
3. El modelo se evalúa contra baselines físicos y supervisados simples bajo un protocolo sin fuga conocida.
4. Los resultados se limitan a la validación interna temporal, salvo activación del módulo VEX.

**Claims prohibidos (generan estado BLOCKED):**
- "Mantenimiento predictivo industrial validado"
- "Generalización a todo sistema PMSM"
- "Detección temprana garantizada"
- "Mejora demostrada de confiabilidad de planta"
- "Precisión de 99 % obtenida con división aleatoria de muestras correlacionadas"
- "Detección del inicio de sobretemperatura" (el dataset captura régimen permanente, no la transición)
- Cualquier claim que exceda la evidencia disponible en el repositorio

**Autorizado por:** Integrador

---

### D-F1-005 — Variables prohibidas como predictores

**Fecha:** 2026-06-26  
**Decisión:** Las siguientes columnas nunca pueden aparecer en la lista de predictores de ningún modelo:
- `Timestamp` o cualquier índice temporal absoluto
- `FDD` (etiqueta de clase — target variable)
- `source_file` (metadato de procedencia)
- `run_id` (metadato de procedencia)
- Índice de fila
- Nombres de archivo

Cualquier excepción debe quedar registrada y aprobada explícitamente en este registro con justificación física.  
**Justificación:** Estas variables constituyen fuga de información directa (leakage) o contienen información no disponible en operación real.  
**Autorizado por:** Integrador

---

### D-F1-006 — Criterios de éxito (revisados 2026-07-13 por indicación del tutor)

**Fecha original:** 2026-06-26 | **Revisión:** 2026-07-13

**Corrección:** Los criterios originales mezclaban condiciones de validez metodológica con métricas de desempeño. Se separan en dos categorías distintas.

#### Condiciones de validez metodológica (no negociables — falla = trabajo inválido)

- No usar `Timestamp`, `FDD`, `source_file`, `run_id`, índice de fila ni nombres de archivo como predictores.
- Usar split temporal bloqueado por clase/corrida (sin solapamiento entre train, validation y test).
- Ajustar escalamiento, imputación, selección y tuning exclusivamente con datos de train.
- No abrir el test final antes de congelar el modelo candidato.
- Dataset canónico regenerable desde raw mediante `src/build_dataset.py`.

#### Criterios mínimos de desempeño académico (se confirman en F4 antes del entrenamiento)

| Métrica | Umbral mínimo | Clasificación |
|---|---|---|
| Recall binario de falla | ≥ 0.90 | Binaria |
| Specificity | ≥ 0.90 | Binaria |
| False alarm rate | ≤ 0.10 | Binaria |
| Macro-F1 | ≥ 0.80 | Multiclase |
| Balanced accuracy | ≥ 0.80 | Multiclase |
| Recall por clase (F3–F5 críticas) | ≥ 0.75 | Multiclase |
| Recall y F1 por clase | Reportar todas | Multiclase |
| Comparación vs baseline físico | Obligatoria | Ambas |
| Comparación vs baseline supervisado simple | Obligatoria | Ambas |
| Comparación vs baseline térmico (F6–F8) | Obligatoria | Multiclase |

**Nota importante:** Estos umbrales son criterios de validación interna para una tesis académica, **no** criterios de despliegue industrial. Una tasa de falsas alarmas de 10 % o un recall de 90 % no son aceptables en muchas aplicaciones reales. Las conclusiones deben declarar este alcance explícitamente.

**Nota:** Si algún umbral resulta inalcanzable por limitaciones estructurales del dataset (e.g., confound F6–F8), se documenta como limitación del trabajo en F6/F7. No se relaja el protocolo metodológico.  
**Autorizado por:** Integrador (revisión por tutor 2026-07-13)

**Nota:** Estos umbrales son orientativos y se confirman/ajustan en F4 (gate G2) antes de entrenar. Si los umbrales resultan inalcanzables por limitaciones del dataset, se documenta como limitación del trabajo, no se relaja el protocolo.  
**Autorizado por:** Integrador

---

### D-F1-007 — Limitación estructural de fallas de sobretemperatura (F6–F8)

**Fecha:** 2026-06-26  
**Decisión:** Se declara anticipadamente que las clases F6 (HB1 overheating), F7 (HB1+HB2 overheating) y F8 (HB3 overheating) se registraron durante corridas únicas en las que la temperatura crece monótonamente (~5 min). Existe riesgo de que el modelo clasifique estas condiciones por nivel absoluto de temperatura (confound intra-corrida) en lugar de por la firma de la falla.

Esta limitación se investigará explícitamente en F2 (diagnóstico de confound con AUC univariado) y en F4 (análisis intra-split), y se declarará en las conclusiones independientemente del resultado.  
**Autorizado por:** Integrador

---

### D-F1-008 — Estructura de repositorio adoptada

**Fecha:** 2026-06-26  
**Decisión:** Se adopta la estructura de repositorio definida en `Plan_Maestro_Ejecutar.md` (sección 2). Los directorios `raw_data/` y `processed_data/` existentes se reconocen como equivalentes funcionales de `data/raw/` y `data/processed/`. La migración formal a la nomenclatura canónica se realizará en F3 al construir el dataset canónico mediante `src/build_dataset.py`.

Los directorios `ops/`, `src/`, `outputs/` y `manuscript/` se crean según la regla de creación mínima (solo cuando se genere un artefacto que los requiera).  
**Autorizado por:** Integrador

---

## Historial de Gates

*(Se actualiza al cerrar cada gate)*

| Gate | Fecha | Decisión | Evidencia adjunta |
|------|-------|----------|-------------------|
| G1 — Datos confiables | 2026-07-08 | APROBADO | D-F2-007; QA-F2-01/02 en test_results.md |
| G2 — Protocolo válido | 2026-09-06 | APROBADO | D-F4-008; T4 PASS, T3/T5 PARCIAL documentado en test_results.md |
| G3 — Modelo candidato | 2026-09-06 | APROBADO | D-F5-007; validation_comparison.csv, test aún sin abrir |
| G4 — Cierre científico | 2026-10-16 | APROBADO | D-F7-005; f7_limitations.csv, f7_objective_evidence_map.csv, T1-T8 PASS |

---

### D-F1-009 — Cierre formal de F1

**Fecha:** 2026-07-13  
**Decisión:** F1 se considera completada. Evidencia:

- Alcance congelado: clasificación supervisada *offline*, validación interna temporal.
- Tareas binaria (F0 vs F1–F8) y multiclase (F0–F8) definidas con métricas primarias.
- Claims permitidos y prohibidos registrados formalmente (D-F1-004).
- Variables prohibidas como predictores declaradas (D-F1-005, confirmado en D-F2-005).
- Condiciones de validez metodológica separadas de criterios de desempeño (D-F1-006 revisado).
- Módulo VEX declarado opcional (D-F1-003).
- Matriz de trazabilidad inicial creada (`ops/traceability.csv`).

**Salvedades:**
- Los criterios cuantitativos de desempeño quedan como preliminares y deben confirmarse en F4 antes de cualquier entrenamiento.
- Los criterios no son criterios de despliegue industrial; son umbrales de validación interna para una tesis académica.

**Autorizado por:** Integrador (revisión por tutor 2026-07-13)

---

## F2 — Auditoría Física y de Datos

### D-F2-001 — Mapa de procedencia archivo raw → clase F0–F8

**Fecha:** 2026-07-08  
**Decisión:** Se establece el mapeo definitivo entre archivos raw y clases de falla. El nombre de archivo usa notación HB (half-bridge); `fault_definitions.csv` usa notación de switch (S1–S6). La equivalencia física es:

| Archivo raw | Clase | Switch | Tipo | Componente |
|---|---|---|---|---|
| `NORMAL_OP.csv` | F0 | — | Normal | — |
| `HB2_HIGH_SIDE_OC.csv` | F1 | S3 | OC lado alto | HB2 |
| `HB3_LOW_SIDE_OC.csv` | F2 | S6 | OC lado bajo | HB3 |
| `HB1_LOW_SIDE_SC.csv` | F3 | S2 | SC lado bajo | HB1 |
| `HB2_HIGH_SIDE_SC.csv` | F4 | S3 | SC lado alto | HB2 |
| `HB3_HIGH_SIDE_SC.csv` | F5 | S5 | SC lado alto | HB3 |
| `HB1_OVER_TEMP.csv` | F6 | — | Sobretemperatura | HB1 |
| `HB1&2_OVER_TEMP.csv` | F7 | — | Sobretemperatura | HB1+HB2 |
| `HB3_OVER_TEMP.csv` | F8 | — | Sobretemperatura | HB3 |

Topología de switches: S1=HB1-HS, S2=HB1-LS, S3=HB2-HS, S4=HB2-LS (sin falla en dataset), S5=HB3-HS, S6=HB3-LS.  
**Autorizado por:** Auditor de datos

---

### D-F2-002 — Convención ADC y dirección de los termistores

**Fecha:** 2026-07-08  
**Decisión:** Todas las variables se almacenan en cuentas ADC (0–1023). Los sensores de corriente (ACS712 20A, 100 mV/A) y voltaje DC (ACS712 en serie con 100 Ω, 100 mV/V) se leen directamente como voltaje proporcional. Los termistores (NTCLE413, NTC 10k + divisor de voltaje 10k) producen valores ADC **inversamente proporcionales** a la temperatura real: a mayor temperatura, menor resistencia NTC, menor voltaje, menor ADC.

- T1, T2, T3 en cuentas ADC = temperatura inversa (sin calibración a °C verificada externamente).
- En operación normal: T1≈510, T2≈501, T3≈476 ADC.
- En sobretemperatura: T1≈319 (F6-HB1 caliente), T1≈369 (F7), T3≈376 (F8-HB3 caliente).
- La calibración en `thermistor_calib_data/` existe pero no se aplica en el dataset raw. Se mantienen cuentas ADC en el dataset canónico (decisión de F2).

**Justificación:** La calibración física no ha sido verificada externamente para este banco. Convertir a °C introduciría una transformación monotónica que no cambia la información discriminante. Se documenta como limitación de interpretabilidad.  
**Autorizado por:** Auditor de datos

---

### D-F2-003 — Variables de baja varianza: VDC, IDC, VD

**Fecha:** 2026-07-08  
**Decisión:** Las variables VDC (var=1.5, rango 494–518), IDC (var=1.9, rango 488–517) y VD (var=1.4, rango 494–523) tienen varianza extremadamente baja en comparación con Ia (var=5310), Ib (var=6399), T1 (var=4379). Se **mantienen como predictores en Nivel 1** por las siguientes razones:
1. No son constantes; tienen varianza > 0.
2. Pueden capturar señales de falla sutiles (cambios de 1–5 ADC en bus DC).
3. La eliminación a priori requiere justificación física más sólida que la varianza global.

El análisis de importancia en F5 determinará su contribución real al modelo.  
**Autorizado por:** Auditor de datos

---

### D-F2-004 — Tratamiento de duplicados exactos

**Fecha:** 2026-07-08  
**Decisión:** Se encontraron **17 filas duplicadas exactas** (0.16% de 10 892 muestras). Se eliminarán en `src/build_dataset.py` usando `drop_duplicates()` sobre todas las columnas, manteniendo la primera ocurrencia. Justificación: los duplicados exactos son inconsistentes con un sistema de adquisición continua a ~10 Hz; probablemente artefactos de concatenación o lectura del archivo. El impacto es despreciable (< 0.2%).  
**Autorizado por:** Auditor de datos + Ingeniero de pipeline

---

### D-F2-005 — Variables prohibidas como predictores (confirmación F2)

**Fecha:** 2026-07-08  
**Decisión:** Se confirma y amplía la lista de variables prohibidas como predictores (D-F1-005):
- `Timestamp` (columna implícita en archivos raw — no se transfiere al dataset consolidado, confirmar en build_dataset.py)
- `FDD` — etiqueta de clase (target)
- `source_file` — metadato de procedencia
- `run_id` — metadato de procedencia
- Índice de fila (posición en el CSV)

Adicionalmente: si se generan features `*_MovingAvg` o `*_RateOfChange`, deben calcularse **dentro** de cada partición, nunca sobre la serie completa.  
**Autorizado por:** Revisor metodológico

---

### D-F2-006 — Limitación estructural F6–F8: confound de temperatura absoluta CONFIRMADO

**Fecha:** 2026-07-08  
**Decisión:** El diagnóstico de confound (QA-F2-01 y QA-F2-02 en `ops/test_results.md`) confirma con AUC ≥ 0.998 que la temperatura absoluta (T1, T2 o T3 en cuentas ADC) sola separa casi perfectamente las clases de sobretemperatura entre sí y respecto a F0. El índice temporal también separa perfectamente F6 y F8 del resto de clases OT (AUC = 1.000).

**Implicaciones obligatorias para las siguientes fases:**
1. **F3:** Calcular feature diferencial `Temp_Diff_Max = max(T_ref) - min(T1, T2, T3)` donde `T_ref` es la mediana de temperatura en F0 por sensor. Incluirlo como predictor alternativo en el análisis.
2. **F4:** Verificar que el split temporal no asigne sistemáticamente temperaturas más altas al test set que al train set dentro de las corridas F6–F8.
3. **F5:** Reportar importancia de T1/T2/T3 absolutas vs `Temp_Diff_Max` en el modelo candidato.
4. **F6/F7:** Si el modelo usa temperatura absoluta, declarar explícitamente: *"La clasificación de F6–F8 refleja el nivel térmico de régimen permanente, no la firma diferencial dinámica de la falla."*
5. **Conclusiones:** Esta limitación se declara en la sección de limitaciones del manuscrito, independientemente del resultado.

**Autorizado por:** Integrador

---

### D-F2-007 — Gate G1 — Datos confiables

**Fecha:** 2026-07-08  
**Decisión: APROBADO**

Evidencia verificada:

| Criterio G1 | Estado |
|---|---|
| Cada clase F0–F8 tiene definición física trazable | ✓ (D-F2-001) |
| Cada predictor tiene procedencia y significado conocido | ✓ (D-F2-002, D-F2-003) |
| Archivos defectuosos o derivados corruptos excluidos | ✓ (no se encontraron archivos defectuosos; 17 duplicados se eliminan en build_dataset.py) |
| Timestamp, source_file, run_id e índices no son predictores | ✓ (D-F2-005) |
| Incertidumbres no resueltas declaradas como limitaciones | ✓ (D-F2-002: calibración °C; D-F2-006: confound F6–F8) |

**Los datos pueden entrar al pipeline. F3 puede iniciarse.**  
**Autorizado por:** Integrador

---

### D-F2-007b — Precisión sobre calibración ADC → °C (adición 2026-07-13)

**Fecha:** 2026-07-13  
**Decisión:** Complemento a D-F2-002. La conversión a °C **no se usará como predictor ni como base de claims físicos cuantitativos** en ninguna fase. Las conclusiones térmicas se expresarán en términos relativos de cuentas ADC, salvo que se valide formalmente la calibración con datos independientes. Esto evita afirmaciones del tipo "temperatura de X °C" sin respaldo experimental verificado.  
**Autorizado por:** Integrador (revisión por tutor 2026-07-13)

---

### D-F2-008 — Cierre formal de F2 con salvedad reproducible

**Fecha:** 2026-07-13  
**Decisión:** F2 se considera completada. Evidencia documentada:

- Inventario completo de archivos raw con mapeo a F0–F8 (D-F2-001).
- Diccionario de datos validado: 8 predictores con sensor, principio y rango (D-F2-002, D-F2-003).
- Variables prohibidas confirmadas (D-F2-005).
- Calidad de datos verificada: 0 nulos, 0 infinitos, 17 duplicados a eliminar (D-F2-004).
- Confound F6–F8 confirmado con AUC ≥ 0.998 (D-F2-006; QA-F2-01, QA-F2-02).
- Gate G1 aprobado (D-F2-007).

**Salvedad operativa (indicación del tutor 2026-07-13):**  
F2 está documentada pero aún no completamente reproducible. Antes de iniciar F4:
1. `src/analyze_data.py` debe regenerar automáticamente todas las tablas y figuras de F2.
2. El dataset canónico (`data/processed/dataset_canonical.csv`) debe pasar las pruebas T1–T3.
3. Los resultados de `src/analyze_data.py` deben coincidir con los valores documentados en `ops/test_results.md`.

**Autorizado por:** Integrador (revisión por tutor 2026-07-13)

---

## F3 — Dataset Canónico y Análisis de Pertinencia

### D-F3-001 — Fuente de construcción del dataset canónico y ubicación de `data/processed/`

**Fecha:** 2026-09-06  
**Decisión:** `src/build_dataset.py` construye el dataset canónico a partir de `raw_data/dataset_CSV.csv`, reutilizando el mapeo clase→archivo raw ya auditado y aprobado en G1 (D-F2-001), ahora expresado con rutas relativas a `raw_data/` (p. ej. `fault_scenarios/HB1_OVER_TEMP.csv`). No se renombra ni se mueve `raw_data/` a `data/raw/`: la carpeta permanece de solo lectura en su ubicación original (equivalencia funcional ya declarada en D-F1-008), y únicamente se introduce la carpeta canónica `data/processed/` para el artefacto de salida `dataset_canonical.csv`, tal como exige la estructura mínima del Plan Maestro. Se evita así una reescritura de historial git sobre archivos de datos crudos sin beneficio de reproducibilidad adicional.  
**Autorizado por:** Integrador

---

### D-F3-002 — Implementación de `Temp_Diff_Max` y advertencia de fuga para uso futuro como predictor

**Fecha:** 2026-09-06  
**Decisión:** Se implementa `Temp_Diff_Max = max(mediana_F0(T1,T2,T3)) - min(T1,T2,T3)` exactamente como se definió en D-F2-006, calculando la mediana de referencia de F0 sobre la totalidad del dataset canónico (uso descriptivo/EDA de F3). Se deja registrado explícitamente que este cálculo **no es válido tal cual para modelado**: si `Temp_Diff_Max` se usa como predictor en F5, debe recalcularse en F4 usando únicamente la mediana de F0 del *train* de cada partición, aplicando la misma regla antifuga ya establecida para `*_MovingAvg`/`*_RateOfChange` (Plan Maestro F3, actividad 8). Esta advertencia queda documentada también en `outputs/tables/data_summary.csv`.  
**Justificación:** Calcular la mediana de F0 sobre el dataset completo (incluyendo futuras particiones de validation/test) introduce una fuga leve de información hacia el protocolo de F4/F5 si no se recalcula por partición.  
**Autorizado por:** Revisor metodológico

---

### D-F3-003 — Nivel de representación: Nivel 1 sin ventanas ni calibración física

**Fecha:** 2026-09-06  
**Decisión:** El dataset canónico mantiene las 8 variables originales (Ia, Ib, VDC, IDC, T1, T2, T3, VD) en cuentas ADC sin calibración física (ratifica D-F2-002/D-F2-003/D-F2-007b) y sin features de ventana (`*_MovingAvg`, `*_RateOfChange`). El archivo legado `processed_data/converted_dataset.csv` (generado por `code/data_conversion_script_v4.py`) queda excluido del pipeline canónico: aplica una calibración ADC→unidades físicas no verificada y calcula ventanas móviles sobre la serie completa concatenada, lo cual viola la regla antifuga de features de ventana (Plan Maestro F3.8). No se elimina el archivo (no se justifica una acción destructiva), pero no es fuente de ningún artefacto de F3 en adelante.  
**Autorizado por:** Ingeniero de pipeline

---

### D-F3-004 — Tratamiento de duplicados y etiqueta binaria en el dataset canónico

**Fecha:** 2026-09-06  
**Decisión:** Se eliminan 17 filas duplicadas exactas (`drop_duplicates` sobre Ia,Ib,VDC,IDC,T1,T2,T3,VD,FDD, `keep="first"`), coincidiendo con el conteo documentado en QA-F2-03. El dataset canónico resultante tiene 10 875 filas. Se agrega `label_binary` (F0=0 Normal, F1–F8=1 Falla) como columna de etiqueta adicional a `FDD`, ambas nunca utilizables como predictores.  
**Autorizado por:** Ingeniero de pipeline

---

### D-F3-005 — Cierre formal de F3

**Fecha:** 2026-09-06  
**Decisión: COMPLETADO**

Evidencia verificada:

| Criterio | Estado |
|---|---|
| Dataset regenerable desde raw mediante `src/build_dataset.py` | ✓ (10 875 filas, 0 nulos, 0 infinitos, 0 columnas constantes, 0 duplicados exactos remanentes) |
| `source_file` y `run_id` presentes y no predictivos (T2) | ✓ derivados del mapeo D-F2-001 |
| Timestamp, índice de fila, `source_file`, `run_id`, `FDD` fuera de predictores | ✓ (`outputs/tables/data_summary.csv`) |
| Selección de variables defendible física y estadísticamente | ✓ Nivel 1 (D-F3-003); `Temp_Diff_Max` condicionado (D-F3-002) |
| Series temporales representativas y matriz de correlación | ✓ `outputs/figures/series_temporales.png`, `outputs/figures/correlacion.png` |

**Salvedad para F4:** `Temp_Diff_Max` debe recalcularse por partición si se usa como predictor (D-F3-002). T1 queda PARCIAL→PASS sobre el dataset canónico; T2 pasa a PASS.

**Autorizado por:** Integrador

---

## F4 — Protocolo de Validación y Antífuga

### D-F4-001 — Unidad experimental y estrategia de split

**Fecha:** 2026-09-06  
**Decisión:** La unidad experimental real es la corrida única por clase (D-F1-007): cada clase F0–F8 corresponde a un único archivo/corrida continua sin repeticiones independientes. El split se bloquea por clase y respeta el orden cronológico original preservado en el dataset canónico (no se mezclan filas entre clases ni se reordenan dentro de una clase).  
**Autorizado por:** Revisor metodológico

---

### D-F4-002 — Proporciones de split temporal 60/20/20

**Fecha:** 2026-09-06  
**Decisión:** Para cada clase, el primer 60% de las filas (en orden original) se asigna a train, el siguiente 20% a validation y el último 20% a test (`src/train_models.py::temporal_split`). No hay solapamiento ni mezcla entre particiones (verificado automáticamente: máx(índice train) < mín(índice validation) < mín(índice test) por clase).  
**Justificación:** 60/20/20 preserva suficiente volumen de entrenamiento para las clases minoritarias de cortocircuito (F3, F4, F5) mientras deja validation y test con tamaño razonable para estimar métricas. Proporciones más agresivas de test (p. ej. 70/15/15) degradarían aún más el N efectivo ya límite de F4.  
**Resultado T4 (verificación automática de solapamiento):** PASS para las 9 clases.  
**Autorizado por:** Integrador

---

### D-F4-003 — Métricas fijadas antes de entrenar

**Fecha:** 2026-09-06  
**Decisión:** Se implementan en `src/train_models.py` las funciones `binary_metrics()` (recall de falla, specificity, precision, F1, tasa de falsas alarmas) y `multiclass_metrics()` (macro-F1, balanced accuracy, F1 y recall por clase, matriz de confusión normalizada), exactamente como se definieron en D-F1-002 y el Plan Maestro F4.4. F5 y F6 deben importar y reutilizar estas funciones sin redefinirlas.  
**Autorizado por:** Revisor metodológico

---

### D-F4-004 — Pesos de clase obligatorios, calculados solo con train

**Fecha:** 2026-09-06  
**Decisión:** Se calculan pesos de clase inversamente proporcionales a la frecuencia (fórmula `n_samples / (n_clases * conteo_clase)`), usando ÚNICAMENTE las filas de train (`compute_class_weights()`). Resultado guardado en `outputs/tables/f4_class_weights.csv`:

| Clase | Peso (train) |
|---|---:|
| F0 | 0.282 |
| F1 | 1.746 |
| F2 | 1.078 |
| F3 | 2.970 |
| F4 | 3.623 |
| F5 | 2.946 |
| F6 | 1.415 |
| F7 | 0.697 |
| F8 | 1.169 |

**Justificación:** Cumple la obligatoriedad establecida en el Plan Maestro F4.7 para las clases minoritarias de cortocircuito (F3, F4, F5), que reciben los pesos más altos.  
**Autorizado por:** Integrador

---

### D-F4-005 — Resolución de la advertencia de fuga registrada en D-F3-002 (Temp_Diff_Max)

**Fecha:** 2026-09-06  
**Decisión:** `Temp_Diff_Max` se recalcula en `src/train_models.py::recompute_temp_diff_max()` usando EXCLUSIVAMENTE la mediana de F0 dentro de train (T1=514.0, T2=503.0, T3=474.0 en cuentas ADC), y esa constante fija se aplica por igual a validation y test. Esto reemplaza el cálculo de F3 (D-F3-002), que usaba la mediana global de F0 con fines descriptivos y no era válido para modelado. El dataset resultante con split y `Temp_Diff_Max` corregido se guarda en `data/processed/dataset_split.csv`.  
**Autorizado por:** Revisor metodológico

---

### D-F4-006 — Confirmación de confound térmico F6–F8 en el split

**Fecha:** 2026-09-06  
**Decisión:** Se confirma sesgo térmico intra-corrida en el split para el sensor primario de cada clase de sobretemperatura: F6 (T1: ADC medio train=322.2 → test=320.6, más caliente en test), F7 (T2: ADC medio train=439.0 → test=381.7, más caliente en test; T1 no muestra el mismo sesgo) y F8 (T3: ADC medio train=391.6 → test=342.6, más caliente en test, la diferencia más marcada). Ver `outputs/tables/f4_thermal_confound_split.csv`.  

**Decisión aplicada (según Plan Maestro F4.9):** Dado que el sesgo es consecuencia estructural de una única corrida con calentamiento monótono (D-F1-007) y `Temp_Diff_Max` no elimina la tendencia temporal dentro de una misma clase (solo corrige el nivel base entre clases), **se declara explícitamente que la evaluación de F6, F7 y F8 en F6/G4 refleja un contexto de régimen permanente de temperatura creciente dentro de una corrida, sin evidencia de generalización a corridas nuevas.** Esta limitación se mantiene en las conclusiones independientemente del desempeño observado.  
**Autorizado por:** Integrador

---

### D-F4-007 — N efectivo de test por clase

**Fecha:** 2026-09-06  
**Decisión:** Tras el split 60/20/20, la clase F4 queda con 68 muestras en test (< 80). Se declara como limitación de fiabilidad de la métrica por clase para F4 en F6/F7: el intervalo de confianza del recall/F1 de F4 en test será más ancho que el de las demás clases y debe interpretarse con cautela. Las demás clases (F0, F1, F2, F3, F5, F6, F7, F8) tienen N efectivo ≥ 80 en test. Ver `outputs/tables/split_sizes.csv`.  
**Autorizado por:** Integrador

---

### D-F4-008 — Gate G2 — Protocolo válido

**Fecha:** 2026-09-06  
**Decisión: APROBADO**

Evidencia verificada:

| Criterio G2 | Estado |
|---|---|
| No hay solapamiento entre train, validation y test | ✓ T4 PASS (verificación automática en `train_models.py`) |
| El test final queda blindado | ✓ Ningún script de F4 evalúa métricas de desempeño sobre test; test solo se usa aquí para diagnóstico de confound (D-F4-006), no para selección de modelo |
| Se prohíbe usar metadata como predictor | ✓ Confirmado en `data_summary.csv` (F3) y `f4_leakage_risks.csv` |
| Toda transformación se ajusta usando solo train | ✓ `build_preprocessing_pipeline()` (a ajustar solo con train en F5); pesos de clase (D-F4-004) y `Temp_Diff_Max` (D-F4-005) ya calculados solo con train |
| Las métricas se fijan antes del entrenamiento | ✓ D-F4-003, implementadas en código antes de F5 |

**Salvedades para F5/F6:**
- `Temp_Diff_Max` como predictor debe usar la versión de `dataset_split.csv` (recalculada solo con train), nunca la de `dataset_canonical.csv` (F3, descriptiva).
- La clase F4 tiene N efectivo de test bajo (68 muestras); reportar con cautela (D-F4-007).
- F6–F8 se evalúan bajo el marco de "régimen permanente sin generalización a corridas nuevas" (D-F4-006).

**El protocolo puede comenzar el entrenamiento. F5 puede iniciarse.**  
**Autorizado por:** Integrador

---

## F5 — Baselines y Entrenamiento Secuencial

### D-F5-001 — Diseño del baseline físico (Nivel A, dos reglas)

**Fecha:** 2026-09-06  
**Decisión:** Se implementan exactamente dos reglas físicas, con umbrales calibrados ÚNICAMENTE con train (`src/train_models.py::fit_baseline_fisico`):

1. **Regla térmica (obligatoria para F6–F8):** percentil 1 de T1/T2/T3 en F0 (train) como umbral; por debajo (ADC inverso = más caliente) se activa. El patrón de ramas activadas reproduce literalmente la taxonomía física (D-F2-001): solo T1 → F6 (HB1), T1 y T2 → F7 (HB1+HB2), solo T3 → F8 (HB3).
2. **Regla de desequilibrio de corriente (familia OC/SC):** percentil 10 de `|Ia-Ib|` en F0 (train). Los cortocircuitos y circuitos abiertos reducen la amplitud instantánea de oscilación entre fases medidas. Al no existir base física suficiente para resolver el subtipo exacto (OC vs. SC, ni la rama) con solo dos sensores de corriente, el baseline asigna la clase más frecuente de la familia eléctrica en train como mejor estimación puntual — limitación declarada explícitamente, no oculta.

La regla térmica tiene prioridad sobre la eléctrica en caso de disparo simultáneo (mayor confiabilidad física, AUC≥0.998 en QA-F2-01). Documentado en `outputs/tables/f5_baseline_rules.csv`.  
**Autorizado por:** Auditor de datos y física + Ingeniero de pipeline

---

### D-F5-002 — Selección de modelos supervisados (Nivel B y C)

**Fecha:** 2026-09-06  
**Decisión:** Nivel B: Logistic Regression (`baseline_LR`). Nivel C: Random Forest y HistGradientBoosting (máximo permitido: 3; se implementan 2). Se descarta XGBoost en favor de HistGradientBoosting porque este último es nativo de scikit-learn (ya es dependencia del proyecto) y evita agregar una dependencia externa sin beneficio metodológico claro en este dataset de tamaño moderado (10 875 filas). Se descarta SVM por no aportar contraste adicional relevante frente a los dos modelos de árbol ya incluidos, dado el tamaño y la naturaleza tabular del problema.  
**Semilla:** `RANDOM_STATE = 42` para todos los modelos y el split.  
**Variables:** Nivel 1 (Ia, Ib, VDC, IDC, T1, T2, T3, VD) + `Temp_Diff_Max` (mandatado por D-F2-006 para el análisis de confound de F5, no es una ventana ni una característica ad-hoc).  
**Autorizado por:** Ingeniero de pipeline

---

### D-F5-003 — Pesos de clase aplicados vía sample_weight

**Fecha:** 2026-09-06  
**Decisión:** Los pesos de clase calculados en F4 con solo train (D-F4-004) se aplican a los tres modelos supervisados mediante `sample_weight` en `.fit()`, dentro de un `Pipeline` (`StandardScaler` + clasificador) ajustado únicamente con train. Esto cumple T5 para el pipeline de entrenamiento de F5.  
**Autorizado por:** Revisor metodológico

---

### D-F5-004 — Resultados de comparación en validation y selección del candidato

**Fecha:** 2026-09-06  
**Resultado (`outputs/tables/validation_comparison.csv`, `src/train_models.py`):**

| Modelo | Tipo | Macro-F1 | Balanced Acc. | Recall falla | Specificity | False alarm rate | Tiempo ajuste (s) |
|---|---|---:|---:|---:|---:|---:|---:|
| baseline_fisico | baseline físico | 0.2223 | 0.3098 | 0.9992 | 0.8273 | 0.1727 | 0.000 |
| baseline_LR | baseline supervisado | 0.8990 | 0.9397 | 0.9970 | 0.7981 | 0.2019 | 0.197 |
| RandomForest | candidato | 0.9803 | 0.9843 | 0.9977 | 0.9778 | 0.0222 | 0.736 |
| HistGradientBoosting | candidato | 0.9842 | 0.9854 | 0.9977 | 0.9825 | 0.0175 | 2.993 |

**Aplicación de la regla de decisión (D-F1-006 / Plan Maestro F5.5):**
1. Macro-F1: RandomForest (0.9803) y HistGradientBoosting (0.9842) — diferencia = 0.0039 < 0.01 → **empate**.
2. Desempate por recall de falla: ambos 0.9977 → **empate persiste**.
3. Desempate por tasa de falsas alarmas: HistGradientBoosting (0.0175) < RandomForest (0.0222) → **HistGradientBoosting gana el desempate**.

**Candidato final seleccionado y congelado: `HistGradientBoosting`** (hiperparámetros en `outputs/tables/f5_candidate_hyperparams.csv`; modelo serializado en `outputs/models/HistGradientBoosting.joblib`).

**Conclusión sobre el valor agregado de ML (obligatoria por Plan Maestro §1.2):** El baseline físico alcanza un recall de falla alto (0.999) pero a costa de una tasa de falsas alarmas considerable (17.3%) y una resolución multiclase pobre (macro-F1=0.222, ya que solo puede resolver 5 de 9 clases de forma indirecta). Los modelos de ML mejoran sustancialmente ambas dimensiones: HistGradientBoosting reduce la tasa de falsas alarmas a 1.75% y eleva el macro-F1 a 0.984. **El aprendizaje automático demuestra una mejora clara y medible frente a los baselines físico y supervisado simple**, dentro del alcance de validación interna de este trabajo.  
**Autorizado por:** Integrador

---

### D-F5-005 — Importancia de variables: temperatura absoluta vs. Temp_Diff_Max (resuelve D-F2-006 punto 3)

**Fecha:** 2026-09-06  
**Resultado (`permutation_importance` sobre validation, `outputs/tables/f5_feature_importance.csv`):**

| Feature | Importancia (caída de macro-F1 al permutar) |
|---|---:|
| T1 | 0.4119 |
| T2 | 0.2173 |
| T3 | 0.1754 |
| Ib | 0.0541 |
| Ia | 0.0199 |
| Temp_Diff_Max | 0.0108 |
| IDC | 0.0015 |
| VDC | -0.0002 |
| VD | -0.0004 |

Suma de importancia de T1+T2+T3 (absolutas) = 0.8046, frente a Temp_Diff_Max = 0.0108. **El modelo candidato depende abrumadoramente de la temperatura absoluta, no de la firma diferencial.**

**Declaración obligatoria (D-F2-006 punto 4):** *La clasificación de F6, F7 y F8 por parte de `HistGradientBoosting` refleja el nivel térmico absoluto de régimen permanente alcanzado durante la corrida, no una firma dinámica diferencial de la falla.* Esta declaración se mantiene en las conclusiones del trabajo (F6/F7) independientemente del excelente desempeño observado (macro-F1=1.000 en el subconjunto F6–F8 de validation, ver D-F5-006).  
**Autorizado por:** Revisor metodológico

---

### D-F5-006 — Baseline de temperatura absoluta vs. candidato, restringido a F6–F8

**Fecha:** 2026-09-06  
**Resultado (`outputs/tables/f5_thermal_baseline_vs_candidate.csv`, evaluado solo en F6/F7/F8 de validation):**

| Modelo | Macro-F1 (solo F6–F8) | Balanced accuracy (solo F6–F8) |
|---|---:|---:|
| baseline_temperatura_absoluta | 0.5911 | 0.6535 |
| HistGradientBoosting | 1.0000 | 1.0000 |

**Interpretación:** El baseline de umbral simple (una sola regla por sensor) ya captura una fracción relevante de la separación entre F6/F7/F8 (macro-F1=0.59), pero el modelo de ML resuelve el resto de la ambigüedad (patrones de umbral simultáneo, ruido de sensor) alcanzando una separación perfecta en validation. Esto es consistente con D-F5-005: ambos métodos usan fundamentalmente temperatura absoluta, y la clasificación de F6–F8 debe interpretarse como discriminación por nivel térmico, no por dinámica de falla.  
**Autorizado por:** Revisor metodológico

---

### D-F5-007 — Gate G3 — Modelo candidato

**Fecha:** 2026-09-06  
**Decisión: APROBADO**

Evidencia verificada:

| Criterio G3 | Estado |
|---|---|
| Existe baseline reproducible | ✓ `fit_baseline_fisico`/`predict_baseline_fisico`, umbrales calibrados solo con train (D-F5-001) |
| El modelo candidato se seleccionó sin abrir el test | ✓ Toda la comparación y selección (D-F5-004) usa exclusivamente `validation`; el test permanece sin tocar en F5 (D-F5-006 de esta sección usa `validation`, no test) |
| Se documenta si ML mejora, iguala o no supera las reglas físicas | ✓ ML mejora sustancialmente (D-F5-004) |
| Los modelos no usan variables prohibidas | ✓ `FEATURES` = Nivel 1 + Temp_Diff_Max; sin Timestamp/source_file/run_id/FDD/índice (ver `data_summary.csv`) |
| La configuración del candidato final puede reproducirse | ✓ Semilla fija (42), hiperparámetros en `f5_candidate_hyperparams.csv`, modelo serializado en `outputs/models/` |

**Salvedades para F6:**
- F6–F8 deben reportarse bajo la declaración de D-F5-005/D-F4-006: nivel térmico de régimen permanente, sin generalización a corridas nuevas.
- La clase F4 mantiene N efectivo de test bajo (68 muestras, D-F4-007); sus métricas en test deben reportarse con esa salvedad.
- El test final (nunca visto hasta ahora) se abre por primera vez en F6.

**El test final puede abrirse. F6 puede iniciarse.**  
**Autorizado por:** Integrador

---

## F4-REV — Revisión Metodológica del Tutor (2026-09-07)

**Contexto:** el tutor observó que, si bien el split temporal bloqueado 60/20/20 es metodológicamente válido para evitar mezcla aleatoria de muestras correlacionadas, cada clase F0–F8 proviene de una única corrida experimental. Por tanto, train/validation/test son segmentos de la MISMA realización experimental, no de corridas independientes. La revisión no busca fabricar independencia inexistente, sino documentar correctamente la unidad experimental, cuantificar la dependencia intra-corrida y ajustar el alcance de las conclusiones.

### D-F4-REV-001 — Terminología obligatoria desde esta revisión

**Fecha:** 2026-09-07  
**Decisión:** En todo el repositorio, código, tablas y manuscrito, la validación de este trabajo se describe como **"validación temporal intra-corrida"**, **"validación interna temporal"** o **"evaluación sobre segmentos temporales no solapados de la misma corrida"**. Se evitan las expresiones "validación independiente", "generalización experimental" o "generalización a nuevas corridas" salvo que se activen corridas realmente independientes (módulo VEX, G5-VEX). Esta decisión no reescribe el historial de decisiones previas (D-F1-003, D-F4-006, etc.), que ya usaban formulaciones negadas correctas ("sin generalización a corridas nuevas"); las formaliza y estandariza hacia adelante.  
**Autorizado por:** Integrador (revisión por tutor 2026-09-07)

---

### D-F4-REV-002 — Tabla de unidad experimental real

**Fecha:** 2026-09-07  
**Resultado (`outputs/tables/f4_experimental_unit.csv`, `src/train_models.py::build_experimental_unit_table`):** para las 9 clases, `n_corridas_independientes = 1`. Cada fila deja indicado explícitamente que train/validation/test son segmentos temporales de una sola corrida (columna `misma_realizacion_experimental`). Esta tabla es la evidencia primaria de que el trabajo realiza validación temporal intra-corrida.  
**Autorizado por:** Auditor de datos y física

---

### D-F4-REV-003 — Cuantificación de la dependencia temporal (autocorrelación y N efectivo)

**Fecha:** 2026-09-07  
**Resultado (`outputs/tables/f4_temporal_dependence.csv`, autocorrelación lag-1 y N efectivo vía aproximación AR(1) sobre el segmento train de cada clase):**

| Clase | Variable | ρ(lag 1) | Lag decorrelación | N | N efectivo |
|---|---|---:|---:|---:|---:|
| F0 | Ia | 0.42 | 4 | 2573 | **1059** |
| F1 | Ia | 0.99 | 8 | 415 | **2** |
| F2 | Ia | 0.96 | 9 | 672 | **12** |
| F3 | Ia | 0.98 | 9 | 244 | **2** |
| F4 | Ia | 0.95 | 8 | 200 | **4** |
| F5 | Ia | 0.98 | 9 | 246 | **2** |
| F6 | Ia | 0.96 | 9 | 512 | 11 |
| F6 | T1 | 0.98 | 50 | 512 | 5 |
| F7 | Ia | 0.95 | 9 | 1040 | 24 |
| F7 | T2 | 0.97 | 50 | 1040 | 15 |
| F8 | Ia | 0.93 | 9 | 620 | 23 |
| F8 | T3 | 0.93 | 47 | 620 | 23 |

**Interpretación (soporte metodológico, no nuevo objetivo de tesis):** la autocorrelación lag-1 es muy alta (0.93–0.99) en todas las clases de falla, y notablemente menor en F0 (0.42, señal AC dinámica de operación normal). El N efectivo estimado es **drásticamente menor** que el número bruto de filas: por ejemplo, F1 tiene 415 filas de train pero un N efectivo de aproximadamente **2** observaciones independientes bajo el modelo AR(1). **El número de muestras reportado en este trabajo sobreestima sustancialmente el número de observaciones estadísticamente independientes.** Esto no invalida el uso del dataset (los modelos se entrenan y evalúan sobre las muestras disponibles, como es estándar en series temporales), pero exige interpretar las métricas de desempeño como caracterización de una única realización experimental por clase, no como una estimación con la precisión estadística que sugeriría el N bruto.  
**Autorizado por:** Revisor metodológico

---

### D-F4-REV-004 — Prohibición de validación cruzada aleatoria

**Fecha:** 2026-09-07  
**Decisión:** Queda prohibido aplicar `train_test_split` aleatorio, k-fold aleatorio, stratified k-fold aleatorio o cualquier esquema que reparta muestras temporalmente vecinas entre folds, en cualquier fase futura de este proyecto. Dado el nivel de autocorrelación cuantificado en D-F4-REV-003, dicho esquema produciría fuga de información entre folds y métricas artificialmente infladas. Cualquier prueba interna adicional debe ser una validación bloqueada temporalmente (bloques contiguos por clase/corrida), nunca aleatoria.  
**Autorizado por:** Integrador

---

### D-F4-REV-005 — Prueba de sensibilidad al punto de corte temporal

**Fecha:** 2026-09-07  
**Resultado (`outputs/tables/f4_split_sensitivity.csv`, reentrenando ÚNICAMENTE HistGradientBoosting con los mismos hiperparámetros congelados, bajo cortes alternativos, sin tocar test ni reseleccionar candidato):**

| Split | Macro-F1 | Balanced Acc. | Recall falla | False alarm rate |
|---|---:|---:|---:|---:|
| 50/25/25 | 0.9609 | 0.9642 | 0.9982 | 0.0224 |
| **60/20/20 (original)** | **0.9842** | **0.9854** | **0.9977** | **0.0175** |
| 70/15/15 | 0.9878 | 0.9884 | 1.0000 | 0.0016 |

**Rango de macro-F1 entre cortes:** 0.0269. **Conclusión:** las métricas mejoran levemente con más datos de entrenamiento (70/15/15) y se degradan levemente con menos (50/25/25), pero la conclusión cualitativa central —ML supera ampliamente al baseline físico, con macro-F1 > 0.96 en los tres cortes— **no cambia con el punto de corte**. Esto fortalece la robustez interna del protocolo dentro de esta única corrida por clase; no constituye evidencia de generalización a nuevas corridas. Este experimento es exclusivamente diagnóstico: no se usó para reseleccionar el candidato ni se tocó el test.  
**Autorizado por:** Revisor metodológico

---

### D-F4-REV-006 — Declaración formal de limitación (validación temporal intra-corrida)

**Fecha:** 2026-09-07  
**Decisión:** Se incorpora la siguiente declaración, verbatim, en `Plan_Maestro_Ejecutar.md`, `ops/test_results.md` y el manuscrito:

> Debido a que cada condición F0–F8 está representada esencialmente por una única corrida experimental, la partición train/validation/test se realiza sobre segmentos temporales no solapados de la misma corrida. En consecuencia, las métricas obtenidas cuantifican desempeño intra-corrida y no constituyen evidencia de generalización a nuevas realizaciones experimentales.

**Autorizado por:** Integrador

---

### D-F4-REV-007 — Criterio de cierre de F4 (revisado)

**Fecha:** 2026-09-07  
**Decisión: F4 queda cerrada solo cuando se demuestra:**

| Criterio | Evidencia | Estado |
|---|---|---|
| No existe fuga entre train, validation y test | T4 PASS (verificación automática, `train_models.py`) | ✓ |
| El orden temporal está preservado | max(train) < min(validation) < min(test) por clase, verificado | ✓ |
| La unidad experimental está correctamente documentada | `outputs/tables/f4_experimental_unit.csv` (D-F4-REV-002) | ✓ |
| La dependencia temporal está reconocida | `outputs/tables/f4_temporal_dependence.csv`, autocorrelación y N efectivo (D-F4-REV-003) | ✓ |
| El alcance se limita explícitamente a validación intra-corrida | D-F4-REV-001, D-F4-REV-006 | ✓ |
| No se hacen claims de generalización externa | Terminología estandarizada (D-F4-REV-001); claim prohibido si aparece "generalización" sin calificar | ✓ |

**F4 queda formalmente cerrada bajo el alcance de validación temporal intra-corrida.** Gate G2 se mantiene APROBADO (D-F4-008), con esta revisión incorporada como evidencia adicional, no como reapertura del gate.  
**Autorizado por:** Integrador (revisión por tutor 2026-09-07)

---

## F5 Rama B — Detección One-Class (Revisión del Tutor, 2026-09-07)

**Contexto:** además de los clasificadores supervisados F0–F8 (Rama A), se agrega una segunda línea de comparación: detección de anomalías ajustada ÚNICAMENTE con las muestras F0 de train, sin usar ninguna etiqueta de falla durante el ajuste. Pregunta distinta a la Rama A: *dado un detector que solo conoce "operación normal", ¿distingue normal de falla?*

### D-F5-RB-001 — Regla estricta de entrenamiento (solo F0-train)

**Fecha:** 2026-09-07  
**Decisión:** Isolation Forest, One-Class SVM y PCA (Hotelling T²/SPE-Q) se ajustan exclusivamente con `train_df[train_df.FDD=="F0"]`. El `StandardScaler` de esta rama (`scaler_f0`) se ajusta también solo con F0-train — es un scaler **distinto** del usado en la Rama A (que se ajusta con todo train, incluyendo fallas). Prohibido: usar F1–F8, validation o test para ajuste; usar estadísticas globales del dataset. Las etiquetas F1–F8 se usan únicamente para cuantificar desempeño después del ajuste (`src/train_models.py`, sección "F5 RAMA B").  
**Autorizado por:** Revisor metodológico

---

### D-F5-RB-002 — Hiperparámetros y umbrales (selección solo con validation)

**Fecha:** 2026-09-07  
**Resultado (`outputs/tables/f5_unsupervised_hyperparams.csv`):**

| Modelo | Hiperparámetro | Valor |
|---|---|---|
| Isolation Forest | n_estimators / max_samples / contamination | 200 / auto / auto |
| Isolation Forest | Umbral de score (elegido maximizando F1 en validation) | −0.0461 |
| One-Class SVM | kernel / gamma | rbf / scale |
| One-Class SVM | nu (grid [0.01, 0.05, 0.1] en validation) | 0.1 |
| One-Class SVM | Umbral de score (validation) | 3.1017 |
| PCA_monitoring | n_components (≥90% varianza, F0-train) | 7 (varianza real 97.35%) |
| PCA_monitoring | Percentil de límite T²/SPE (grid [95, 97.5, 99] en validation) | 95 (T²_limit=21.49, SPE_limit=1.10) |

Ningún hiperparámetro ni umbral se seleccionó viendo test.  
**Autorizado por:** Ingeniero de pipeline

---

### D-F5-RB-003 — PCA de monitoreo: componentes y límites (D-F2-006 aplicable, PCA/UMAP no usado como evidencia de generalización)

**Fecha:** 2026-09-07  
**Resultado (`outputs/tables/f5_pca_limits.csv`):** número de componentes elegido por el criterio "mínimo de componentes con varianza acumulada ≥ 90% en F0-train" (fijado a priori, sin usar test). T² de Hotelling calculado sobre los scores retenidos; SPE/Q como error de reconstrucción fuera del subespacio. Límites de T² y SPE calibrados como percentil de la distribución en F0-train, seleccionando entre {95, 97.5, 99} el percentil que maximiza F1 binario en validation. Regla de anomalía: `T2 > T2_limit OR SPE > SPE_limit`.  
**Autorizado por:** Auditor de datos y física

---

### D-F5-RB-004 — Comparación en la tarea binaria común (Normal vs. Falla)

**Fecha:** 2026-09-07  
**Resultado (`outputs/tables/f5_unsupervised_validation_comparison.csv`, `outputs/figures/f5_supervised_vs_unsupervised_binary.png`):**

| Modelo | Tipo | Recall falla | Specificity | F1 | FAR | FNR | Bal. Acc. (bin) | ROC-AUC | PR-AUC |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| baseline_fisico | físico | 0.9992 | 0.8273 | 0.9463 | 0.1727 | 0.0008 | 0.9133 | — | — |
| baseline_LR | supervisado | 0.9970 | 0.7981 | 0.9367 | 0.2019 | 0.0030 | 0.8975 | 0.9884 | 0.9919 |
| RandomForest | supervisado | 0.9977 | 0.9778 | 0.9917 | 0.0222 | 0.0023 | 0.9878 | 0.9998 | 0.9999 |
| HistGradientBoosting | supervisado | 0.9977 | 0.9825 | 0.9932 | 0.0175 | 0.0023 | 0.9901 | 0.9998 | 0.9999 |
| Isolation Forest | one-class | 0.9855 | 0.8051 | 0.9329 | 0.1949 | 0.0145 | 0.8953 | 0.9693 | 0.9789 |
| One-Class SVM | one-class | 0.9931 | 0.9312 | 0.9746 | 0.0688 | 0.0069 | 0.9622 | 0.9871 | 0.9910 |
| PCA_monitoring | one-class | 0.9901 | 0.7981 | 0.9332 | 0.2019 | 0.0099 | 0.8941 | 0.9672 | 0.9774 |

**Recall de anomalía por clase de falla (`outputs/tables/f5_unsupervised_recall_by_fault.csv`):** los tres detectores one-class alcanzan recall ≥ 0.99 en F3–F8, pero es notablemente menor en F1 (OC HB2, 0.96–0.97) y F2 (OC HB3, 0.94–0.98). **Los circuitos abiertos (OC) son más difíciles de detectar como anomalía que los cortocircuitos y las sobretemperaturas**, consistente con su firma eléctrica más sutil.  
**Autorizado por:** Revisor metodológico

---

### D-F5-RB-005 — Conclusión de la comparación supervisado vs. one-class

**Fecha:** 2026-09-07  
**Decisión:** **One-Class SVM es el mejor detector one-class** (F1=0.975, FAR=0.069), notablemente mejor que Isolation Forest y PCA_monitoring, aunque todos los detectores one-class quedan por debajo de los clasificadores supervisados (HistGradientBoosting F1=0.993, FAR=0.018) en la tarea binaria común. Esto es esperado y responde una pregunta distinta y complementaria a la Rama A: **un modelo que nunca vio ninguna etiqueta de falla, solo aprendiendo la distribución de operación normal, logra distinguir normal de falla con F1 > 0.93 en los tres métodos, y > 0.97 con One-Class SVM.** Esto es evidencia adicional (no solo la de los clasificadores supervisados) de que las variables eléctricas y térmicas disponibles contienen información discriminante entre operación normal y condiciones de falla (claim permitido 2 del Plan Maestro).  
**Autorizado por:** Integrador

---

### D-F5-RB-006 — Cierre de la ampliación de F5 (Rama B)

**Fecha:** 2026-09-07  
**Decisión: COMPLETADA.** Verificado: los tres modelos se ajustaron exclusivamente con F0-train; no usaron etiquetas F1–F8 durante el ajuste; el scaler y el PCA se ajustaron exclusivamente con F0-train; hiperparámetros y umbrales se seleccionaron exclusivamente con validation; test permaneció sin abrir; se calcularon todas las métricas binarias incluyendo FNR; se reportaron ROC-AUC y PR-AUC con los scores continuos; se calculó recall de anomalía por clase F1–F8; supervisados y no supervisados se compararon exclusivamente en la tarea binaria común; PCA_monitoring tiene fórmula, número de componentes y límites documentados; los tres modelos son reproducibles (`outputs/models/{IsolationForest,OneClassSVM,PCA_monitoring}.joblib`, cada uno con su scaler y umbral embebidos).  
**No se agregan más modelos a F5 tras esta ampliación**, conforme a la instrucción del tutor.  
**Autorizado por:** Integrador (revisión por tutor 2026-09-07)

---

*Última actualización: 2026-09-07 — Revisión de F4 (unidad experimental, dependencia temporal, sensibilidad de split) y ampliación de F5 con Rama B (one-class) completadas; F1–F5 permanecen con sus gates aprobados (G1, G2, G3).*

---

## F6 — Evaluación Diagnóstica y Robustez

### D-F6-001 — Modelo final congelado antes de apertura del test

**Fecha:** 2026-09-07  
**Decisión: Modelo final congelado antes de apertura del test.**

Se congela formalmente, antes de ejecutar `src/evaluate_models.py` por primera vez:

| Elemento | Valor congelado |
|---|---|
| Modelo | HistGradientBoosting (`outputs/models/HistGradientBoosting.joblib`) |
| Hiperparámetros | `outputs/tables/f5_candidate_hyperparams.csv` (D-F5-004) |
| Variables (features) | `FEATURES` = Nivel 1 (Ia, Ib, VDC, IDC, T1, T2, T3, VD) + `Temp_Diff_Max`, recalculado solo con train (D-F4-005) |
| Pesos de clase | `outputs/tables/f4_class_weights.csv`, calculados solo con train (D-F4-004) |
| Preprocesamiento | `StandardScaler` ajustado (`.fit`) solo con train, dentro del `Pipeline` congelado |
| Umbral de decisión | No aplica (clasificación multiclase por argmax de probabilidad; sin umbral ajustable) |
| Regla de decisión ya aplicada | D-F5-004 (macro-F1 → recall → FAR → complejidad), ya ejecutada en F5 sobre validation |

**A partir de este punto, ningún resultado de test puede usarse para modificar el modelo, sus hiperparámetros, sus variables o sus pesos.** El test se abre exactamente una vez, en `src/evaluate_models.py`. Cualquier análisis adicional (ablación térmica, robustez) reutiliza el mismo tipo de modelo con los mismos hiperparámetros, sin nueva selección.  
**Autorizado por:** Integrador

---

### D-F6-002 — Resultado de la apertura única del test final

**Fecha:** 2026-09-07  
**Resultado (`src/evaluate_models.py`, ejecutado una sola vez sobre 2183 filas de test):**

| Métrica | Validation (F5) | **Test (F6, apertura única)** |
|---|---:|---:|
| Macro-F1 | 0.9842 | **0.9020** |
| Balanced accuracy (multiclase) | 0.9854 | **0.9292** |
| Recall de falla (binaria) | 0.9977 | **0.9985** |
| Tasa de falsas alarmas | 0.0175 | **0.1548** |
| FNR (binaria) | 0.0023 | **0.0015** |

**Hallazgo relevante y declarado sin atenuar:** el desempeño en test es notablemente inferior al de validation, especialmente en tasa de falsas alarmas (17.5% → 15.5%, pero explicada por errores multiclase, ver abajo) y macro-F1 (0.984 → 0.902). Esto es consistente con la naturaleza de validación temporal intra-corrida (D-F4-REV-001): el segmento de test es el tramo final de la misma corrida, con más deriva acumulada respecto a train que el segmento de validation. Este hallazgo **confirma, más que contradice**, la advertencia metodológica del tutor: las métricas de validation eran optimistas por la cercanía temporal al segmento de entrenamiento.  
**Autorizado por:** Integrador

---

### D-F6-003 — Métricas por clase en test, con intervalo de confianza y cautela en F4

**Fecha:** 2026-09-07  
**Resultado (`outputs/tables/final_per_class_metrics.csv`):**

| Clase | N test | Precision | Recall | F1 | IC95% recall |
|---|---:|---:|---:|---:|---|
| F0 | 859 | 0.997 | 0.845 | 0.915 | [0.819, 0.868] |
| F1 | 139 | 0.695 | 0.885 | 0.779 | [0.821, 0.928] |
| F2 | 225 | 0.713 | 0.991 | 0.829 | [0.968, 0.998] |
| F3 | 82 | 0.932 | 0.671 | 0.780 | [0.563, 0.763] |
| **F4** | **68** | 0.717 | 0.971 | 0.825 | [0.899, 0.992] |
| F5 | 82 | 1.000 | 1.000 | 1.000 | [0.955, 1.000] |
| F6 | 172 | 1.000 | 1.000 | 1.000 | [0.978, 1.000] |
| F7 | 348 | 1.000 | 1.000 | 1.000 | [0.989, 1.000] |
| F8 | 208 | 0.981 | 1.000 | 0.991 | [0.982, 1.000] |

**F4 tiene N test = 68, por debajo del umbral interno de 80 (D-F4-007). Su recall/F1 se reporta con intervalo de confianza binomial (Wilson), y ninguna conclusión del trabajo depende exclusivamente de su desempeño.** F3 muestra el recall más bajo del dataset (0.671), con intervalo de confianza amplio [0.563, 0.763] dado su N moderado (82); se interpreta junto con el análisis de confusiones (D-F6-005).  
**Autorizado por:** Revisor metodológico

---

### D-F6-004 — Ablación térmica: cuantificación de la dependencia de F6–F8 en temperatura absoluta

**Fecha:** 2026-09-07  
**Resultado (`outputs/tables/thermal_ablation.csv`, mismo modelo y mismos hiperparámetros congelados, evaluado en test):**

| Configuración | N features | Macro-F1 | Recall F6 | Recall F7 | Recall F8 |
|---|---:|---:|---:|---:|---:|
| **Full** | 9 | 0.9020 | 1.0000 | 1.0000 | 1.0000 |
| **Solo_T** (T1,T2,T3,Temp_Diff_Max) | 4 | 0.8217 | 1.0000 | 1.0000 | 1.0000 |
| **Sin_T** | 5 | 0.4621 | 0.1977 | 0.2759 | 0.2308 |

**Conclusión cuantificada (resuelve D-F2-006/D-F5-005 de forma definitiva):** usando SOLO las temperaturas (4 variables), el modelo mantiene macro-F1=0.822 y recall perfecto (1.000) en F6, F7 y F8. Al eliminar las temperaturas, el recall de F6/F7/F8 colapsa a 0.20–0.28. **Esto confirma cuantitativamente que la clasificación de F6, F7 y F8 depende casi por completo del nivel térmico absoluto, no de una firma dinámica diferencial de la falla.** Esta declaración se mantiene en las conclusiones del trabajo.  
**Autorizado por:** Revisor metodológico

---

### D-F6-005 — Prueba de robustez (ruido de medición, pasada única, sin reentrenar)

**Fecha:** 2026-09-07  
**Resultado (`outputs/tables/robustness_test.csv`, ruido gaussiano añadido una sola vez a test, mismo modelo congelado):**

| Nivel de ruido | Macro-F1 | Recall falla | FAR |
|---:|---:|---:|---:|
| 0% (sin ruido) | 0.9020 | 0.9985 | 0.1548 |
| 1% del rango | 0.8536 | 0.9932 | 0.2841 |
| 5% del rango | 0.6459 | 0.8701 | 0.3679 |
| 10% del rango | 0.5124 | 0.8421 | 0.4633 |

**Interpretación:** el modelo tolera razonablemente un 1% de ruido de medición (macro-F1 cae 5 puntos), pero se degrada sustancialmente con 5–10% de ruido. Se declara como limitación de robustez ante sensores ruidosos o mal calibrados; no se reentrenó el modelo para ningún nivel (análisis de sensibilidad puro).  
**Autorizado por:** Revisor metodológico

---

### D-F6-006 — Análisis de las confusiones principales

**Fecha:** 2026-09-07  
**Resultado (`outputs/tables/top_confusions.csv`, matriz de confusión de test):**

| Real → Predicha | Casos | % de la clase real | Explicación física |
|---|---:|---:|---|
| F0 → F2 | 75 | 8.7% | F2 (OC en HB3, fase C) no se mide directamente; su firma se infiere vía balance de corrientes (Ia, Ib), y es sutil. El segmento final de F0 puede solaparse con ella. |
| F0 → F1 | 53 | 6.2% | F1 (OC en HB2, fase B) tiene una firma en Ia–Ib más estrecha que otras fallas; posible deriva de operación hacia el final de la corrida de F0. |
| **F3 → F4** | **26** | **31.7%** | Ambas son cortocircuitos (SC) en ramas distintas; un SC clampa la corriente de forma similar sin importar la rama exacta, y con solo 2 sensores de corriente la firma es difícil de asignar a la rama correcta. F3 y F4 tienen además los N de test más pequeños del dataset. |

**Limitación estructural reconocida:** con solo 2 sensores de corriente (Ia, Ib) para un sistema trifásico, la fase C (HB3) se infiere indirectamente, lo que reduce la resolución para distinguir fallas OC/SC según la rama exacta. Esto no es un error del modelo sino una limitación de instrumentación del banco experimental.  
**Autorizado por:** Auditor de datos y física

---

### D-F6-007 — Cierre de F6

**Fecha:** 2026-09-07  
**Decisión: F6 COMPLETADA.** Evidencia:

- Test abierto exactamente una vez (D-F6-001, D-F6-002), sin reentrenamiento posterior.
- Métricas binarias y multiclase completas, incluyendo FNR y precisión por clase (D-F6-002, D-F6-003).
- Todas las clases reportadas individualmente, con N test, IC95% y cautela explícita en F4 (D-F6-003).
- Ablación térmica cuantifica la dependencia de F6–F8 en temperatura absoluta (D-F6-004).
- Prueba de robustez única cuantifica la degradación ante ruido de medición (D-F6-005).
- Los 3 pares de clases más confundidos tienen explicación física documentada (D-F6-006).
- La conclusión distingue explícitamente validación temporal intra-corrida (test) de generalización externa (no evaluada, D-F4-REV-001/006).

**Autorizado por:** Integrador

---

*Última actualización: 2026-09-07 — F6 completada: test abierto una única vez, ablación térmica y robustez cuantificadas, confusiones explicadas físicamente. G1–G3 permanecen aprobados; F6 no tiene gate propio en el esquema de 4 gates (su criterio de aceptación de fase queda satisfecho).*

---

## F7 — Cierre, Documentación e Informe

### D-F7-001 — Selección final del resultado y consolidación del pipeline

**Fecha:** 2026-10-16
**Decisión:** Se ratifica como resultado final del trabajo el modelo congelado en F6 (D-F6-001): `HistGradientBoosting`, evaluado una única vez en test (D-F6-002). No se reabre F5 ni F6 para reentrenar, reseleccionar hiperparámetros o buscar un candidato distinto. Los criterios de selección (desempeño multiclase, recall de falla, falsas alarmas, robustez, complejidad, interpretabilidad — Plan Maestro F7.1) ya fueron aplicados en F5/F6 (D-F5-004, D-F6-002/004/005) y no se repiten. El pipeline final consolidado es: `build_dataset.py` → `train_models.py` (split + antifuga + baselines + candidatos) → modelo congelado → `evaluate_models.py` (test, apertura única) → `make_figures.py` → `close_f7.py` (cierre). Documentado en `outputs/figures/f7_pipeline_architecture.png`.
**Autorizado por:** Integrador

---

### D-F7-002 — Consolidación de limitaciones y su efecto sobre las conclusiones

**Fecha:** 2026-10-16
**Decisión:** Se consolidan en una sola tabla trazable (`outputs/tables/f7_limitations.csv`, generada por `src/close_f7.py` a partir de decisiones ya aprobadas, sin recalcular ninguna métrica) las diez limitaciones declaradas a lo largo de F1–F6: unidad experimental única (L1, D-F4-REV-002), dependencia temporal/autocorrelación (L2, D-F4-REV-003), confound térmico F6–F8 (L3, D-F5-005/D-F6-004), calibración ADC→°C no verificada (L4, D-F2-002/D-F2-007b), instrumentación con solo 2 sensores de corriente (L5, D-F6-006), N efectivo de test bajo en F4 (L6, D-F4-007/D-F6-003), degradación ante ruido (L7, D-F6-005), módulo VEX no activado (L8, D-F1-003), régimen permanente sin transición (L9, D-F1-007), y ausencia de búsqueda de hiperparámetros (L10, D-F5-002). Cada limitación queda mapeada a su efecto concreto sobre los claims permitidos.
**Justificación:** El Plan Maestro F7.3 exige documentar limitaciones (número de corridas, dependencia temporal, rango operacional, calibración disponible, generalización no demostrada) antes del cierre; consolidarlas evita que queden dispersas únicamente en `ops/decision_log.md` y facilita su traslado directo a la sección de limitaciones del manuscrito.
**Autorizado por:** Revisor metodológico

---

### D-F7-003 — Mapa objetivo–evidencia–resultado final

**Fecha:** 2026-10-16
**Decisión:** Se genera `outputs/tables/f7_objective_evidence_map.csv` (`src/close_f7.py`), que vincula cada objetivo específico (OE1, OE2, OE3) con su evidencia clave, su resultado final y las limitaciones que lo condicionan (L1–L10 de D-F7-002). Esta tabla es la evidencia directa exigida por Plan Maestro F7 ("Tabla | Mapa objetivo–evidencia–resultado final") y por el criterio de Gate G4 ("los tres objetivos específicos tienen evidencia verificable").
**Autorizado por:** Integrador

---

### D-F7-004 — Cierre de T8 (coherencia de claims) y de las ocho pruebas obligatorias

**Fecha:** 2026-10-16
**Decisión:** Se revisa la matriz de coherencia de claims de T8 (`ops/test_results.md`, completada el 2026-09-07) a la luz de las tablas de cierre de F7 (D-F7-002/003) y no se encuentran contradicciones ni claims adicionales que excedan la evidencia. Se corrige el estado de **T6 (reproducibilidad)** en el resumen de `ops/test_results.md`, que había quedado como "PARCIAL" en el encabezado pese a que el cuerpo de la prueba ya documentaba la verificación completa de F3–F6 (dos corridas independientes con resultados numéricamente idénticos); se actualiza a **PASS**. Las ocho pruebas T1–T8 quedan en estado **PASS**.
**Autorizado por:** Revisor metodológico

---

### D-F7-005 — Gate G4 — Cierre científico

**Fecha:** 2026-10-16
**Decisión: APROBADO**

Evidencia verificada:

| Criterio G4 | Estado |
|---|---|
| Los tres objetivos específicos (OE1–OE3) tienen evidencia verificable | ✓ `outputs/tables/f7_objective_evidence_map.csv` (D-F7-003) |
| Dataset, scripts, tablas y figuras se pueden regenerar | ✓ T6 PASS (D-F7-004); secuencia documentada en `ops/test_results.md`: `build_dataset.py` → `analyze_data.py` → `train_models.py` → `evaluate_models.py` → `make_figures.py` → `close_f7.py` |
| El texto no excede el alcance | ✓ T8 PASS; sin claims prohibidos encontrados (búsqueda de texto en `ops/test_results.md`); claims permitidos limitados a clasificación F0–F8 bajo validación interna (D-F1-004) |
| Se distinguen resultados internos y externos | ✓ Terminología estandarizada "validación temporal intra-corrida" (D-F4-REV-001); módulo VEX declarado NO ACTIVADO (D-F1-003); ninguna métrica se presenta como generalización a corridas nuevas |
| Las limitaciones están explícitas | ✓ `outputs/tables/f7_limitations.csv`, 10 limitaciones con efecto sobre conclusiones (D-F7-002) |
| El Integrador registra una decisión final | ✓ Esta decisión (D-F7-005) |

**Decisión de cierre (Plan Maestro §11, sin módulo VEX):**

> Aprobado con salvedades para un estudio de clasificación diagnóstica *offline* con validación interna temporal (validación temporal intra-corrida). Las conclusiones se limitan al banco, sensores, clases y condiciones observadas en el dataset Bacha et al. (2025). No se afirma generalización a otros sistemas PMSM, mantenimiento predictivo industrial validado, ni detección temprana de fallas. La clasificación de las condiciones de sobretemperatura (F6–F8) refleja nivel térmico absoluto de régimen permanente, no una firma dinámica diferencial de la falla.

**F1–F7 quedan formalmente cerradas. Gates G1, G2, G3 y G4 aprobados. Módulo G5-VEX permanece opcional y no activado.**
**Autorizado por:** Integrador

---

### D-F7-006 — Cierre formal del repositorio y de la matriz de trazabilidad

**Fecha:** 2026-10-16
**Decisión:** Se actualiza `ops/traceability.csv`, fila OE3/F7, de `PENDIENTE` a `COMPLETADO`. No se crean carpetas ni artefactos adicionales a los ya generados (`outputs/tables/f7_limitations.csv`, `outputs/tables/f7_objective_evidence_map.csv`, `outputs/figures/f7_pipeline_architecture.png`, `manuscript/informe_F6_F7.md`, sección 17 de `Plan_Maestro_Ejecutar.md`), conforme a la regla de creación mínima (§1.4 del Plan Maestro): cada artefacto nuevo corresponde a un requisito explícito de F7 o del Gate G4. La redacción del capítulo de resultados en inglés para la tesis/artículo (estilo IEEE/Elsevier) queda como tarea posterior, fuera del alcance de este cierre, y no condiciona la aprobación de G4.
**Autorizado por:** Integrador

---

*Última actualización: 2026-10-16 — F7 completada: limitaciones consolidadas, mapa objetivo–evidencia–resultado generado, T1–T8 en PASS, Gate G4 APROBADO. El proyecto queda cerrado bajo el alcance de validación interna temporal (sin módulo VEX activado).*

---

### D-F7-007 — Redacción de `manuscript/documento_tesis.md` (Introducción, Planteamiento, Marco teórico/Estado del arte, Justificación, Objetivos)

**Fecha:** 2026-11-04
**Decisión:** Con los gates G1–G4 ya aprobados (D-F7-005), se autoriza al rol Redactor/auditor final a convertir la evidencia aprobada en texto de manuscrito (`AGENTS.md`, rol Redactor/auditor final). Se crea `manuscript/documento_tesis.md`, un nuevo documento que parte de `Propuesta/Anteproyecto_Juan_Alejo_variadores_Maestria.md` (2025) sin modificarlo, y ajusta Introducción, Planteamiento del problema, Justificación y Objetivos a la evidencia reunida en F1–F7, y completa el Marco teórico y Estado del arte (ausente/esbozado en la propuesta original) con fundamentos de: topología y fallas del inversor, taxonomía F0–F8, validación temporal y fuga de información, métodos de ensamble (Random Forest / Gradient Boosting), desbalance de clases, métricas multiclase, confound térmico, explicabilidad por permutación y reproducibilidad computacional — cada subsección trazada a una decisión o resultado ya registrado en `ops/decision_log.md`, `ops/test_results.md` o `outputs/`.

Dos decisiones de alcance fueron tomadas explícitamente por el autor, no por el agente:
1. **Ubicación:** nuevo documento en `manuscript/`, no edición in situ del anteproyecto aprobado (preserva el registro histórico de la propuesta).
2. **Lenguaje de la pregunta de investigación y los objetivos:** se conserva el texto original aprobado ("mejora de la confiabilidad operativa", "mantenimiento predictivo"), entendido como motivación/problema, no como resultado demostrado. Se dejó una nota explícita en el documento (sección 2.3) señalando que el Capítulo de Resultados no mide confiabilidad de planta (MTBF/MTTR/disponibilidad) y que esa discrepancia entre lenguaje motivacional y evidencia disponible debe resolverse con el director antes de la versión final de grado. Ningún texto de Resultados/Conclusiones fue alterado; las secciones añadidas no afirman mejora de confiabilidad ni mantenimiento predictivo validado como hallazgo propio.

**Referencias bibliográficas nuevas [14]–[22]** (métodos de ensamble, validación temporal, desbalance de clases, reproducibilidad computacional) no provienen de la propuesta original ni fueron verificadas contra la fuente primaria (DOI) en esta sesión; se citan por ser ampliamente reconocidas en la literatura de aprendizaje automático, pero quedan marcadas explícitamente como `PENDING_EVIDENCE` en el propio documento y en `ops/traceability.csv`, conforme a la regla de evidencia de `AGENTS.md` ("no inventar referencias... si falta evidencia crítica, registrar PENDING_EVIDENCE"). Deben verificarse antes de incluirse en la versión final de grado.

Ningún archivo de `src/`, `outputs/`, `ops/test_results.md` ni los informes de cierre (`manuscript/informe_*.md`) fue modificado; esta es una actividad de redacción, no de reentrenamiento ni reevaluación.
**Autorizado por:** Redactor/auditor final; pendiente de revisión del director (Dr. Gabriel Eduardo Mejía Ruiz) y de verificación bibliográfica antes de cierre de esta actividad.

---

### D-F7-008 — Actualización de referencias de `documento_tesis.md` a fuentes 2023+ verificadas por búsqueda web

**Fecha:** 2026-11-04
**Decisión:** A solicitud explícita del autor ("los artículos... los necesito de unos años más recientes mínimo 2023"), se reemplazan las referencias del anteproyecto anteriores a 2023 ([1] Deng et al. 2021, [3] Krishnan 2017 —libro—, [7] UTC 2021, [9] Osorio-Cucalón y Ramírez-Perdomo 2016, [10] Mejía-Hernández et al. 2021, [12] Pietrzak y Wolkiewicz 2022) y la totalidad de los papers metodológicos agregados en D-F7-007 (antes [14]–[22], citados de memoria) por fuentes 2023–2025 localizadas y verificadas mediante búsqueda web en esta sesión (título, autores, venue, año y DOI/arXiv ID confirmados contra al menos una fuente: DOAJ, MDPI, Springer, IEEE o arXiv):

| Ref. | Reemplaza a | Fuente nueva |
|---|---|---|
| [1] | Deng et al. 2021 | Chu et al., *World Electric Vehicle Journal* 15(2):71, 2024 (OC en PMSM, redes neuronales) |
| [3] | Krishnan 2017 (libro) | Mohammed et al., *E3S Web of Conferences* 542:01011, 2024 (revisión FOC/DTC en PMSM) |
| [7] | UTC 2021 | Sun et al., *Applied Sciences* 15(2):1001, 2025 (revisión de diagnóstico de rodamientos) |
| [9] | Osorio-Cucalón y Ramírez-Perdomo 2016 | Li et al., *IEEE Trans. Industry Applications*, 2025 (OC en PMSM, 1D-CNN) |
| [10] | Mejía-Hernández et al. 2021 | Soomro et al., *Results in Engineering* 23:102700, 2024 (revisión ML en rodamientos) |
| [12] | Pietrzak y Wolkiewicz 2022 | Hsu et al., *IEEE Trans. Energy Conversion* 39(4):2412-2424, 2024 (RF/XGBoost en motores de inducción) |
| [14]–[18] | Breiman 2001, Friedman 2001, Chen&Guestrin 2016, Ke et al. 2017, Pedregosa 2011, Kaufman et al. 2012, Bergmeir&Benítez 2012, He&Garcia 2009, Sandve et al. 2013 (9 refs) | Apicella et al. 2024 (fuga de información); Hespeler et al. 2025 (validación temporal, *preprint*); Chen et al. 2024 (desbalance de clases); Brusa et al. 2023 (explicabilidad, **nueva**, antes sin cita en 3.1.12); Semmelrock et al. 2024 (reproducibilidad) (5 refs) |

Como consecuencia directa de este cambio, se reescribieron los párrafos de la sección 3.2 (Estado del arte) correspondientes a [1], [7], [9], [10] y [12] para describir el contenido real de las fuentes nuevas (no se limitó a sustituir el nombre del autor bajo el texto antiguo, que habría tergiversado el aporte de cada fuente); se actualizó la tabla comparativa y el párrafo de síntesis de 3.3; se corrigieron dos citas de [3] en 3.1.1/3.1.3 para reflejar el contenido real de Mohammed et al. (FOC vs. DTC) en vez de Krishnan; y se eliminó un señalamiento en 3.1.3 que apuntaba a [12] como antecedente de fallas de devanado de estator, dato que ya no aplica al nuevo contenido de esa referencia. La sección 3.1.7 se reescribió para no atribuir la invención de Random Forest/Gradient Boosting a papers de 2023-2025 (serían faltas de precisión histórica); en su lugar cita Hsu et al. [12] como evidencia de aplicación reciente de ambos métodos a diagnóstico de motores eléctricos. `scikit-learn`/`HistGradientBoostingClassifier` queda sin cita numerada (herramienta de software, no literatura a actualizar por recencia), tratada igual que el DOI de Bacha et al. [2] (fuente de datos, exenta del criterio de recencia porque es la base empírica del trabajo, no literatura de respaldo).

**Advertencia de verificación pendiente, sin cambios respecto a D-F7-007:** la búsqueda web confirma la existencia, autoría y metadatos básicos de cada fuente contra al menos un agregador, pero ningún integrante del equipo del proyecto ha verificado el texto completo ni el DOI resuelto de forma independiente. [15] (Hespeler et al.) y [18] (Semmelrock et al.) son *preprints* de arXiv; [18] está aceptado en *AI Magazine* pero no publicado en versión final al momento de esta revisión. Todas permanecen `PENDING_EVIDENCE` en `ops/traceability.csv` hasta verificación formal antes de la versión de grado.
**Autorizado por:** Redactor/auditor final, a solicitud explícita del autor; pendiente de verificación bibliográfica formal y de revisión del director.

---

### D-F7-009 — Reversión de D-F7-008: `documento_tesis.md` vuelve a las referencias originales del anteproyecto

**Fecha:** 2026-11-04
**Decisión:** El autor reconsidera la actualización de referencias de D-F7-008 y pide explícitamente mantener las referencias que ya tenía ("no las referencias que tenía seguir manteniendo"). Se revierte `manuscript/documento_tesis.md` al estado inmediatamente posterior a D-F7-007 (commit `314ac1c`), restaurando las 13 referencias originales del anteproyecto —incluyendo las anteriores a 2023 ([1] Deng et al. 2021, [3] Krishnan 2017, [7] UTC 2021, [9] Osorio-Cucalón y Ramírez-Perdomo 2016, [10] Mejía-Hernández et al. 2021, [12] Pietrzak y Wolkiewicz 2022)— y descartando las 18 referencias 2023-2025 localizadas por búsqueda web en D-F7-008, junto con los párrafos de la sección 3.2 (Estado del arte) y las citas en 3.1.1/3.1.3/3.1.7 reescritas para esas fuentes.

D-F7-008 **no se elimina** de este registro: queda como historial de lo que se intentó y por qué se descartó (`ops/decision_log.md` es append-only por jerarquía de verdad del repositorio; `AGENTS.md`, "Eliminar artefactos sin registrar la razón"). El archivo en disco, sin embargo, ya no refleja ese contenido: `manuscript/documento_tesis.md` vuelve a tener las referencias del anteproyecto original, verificado por diff contra el commit `314ac1c`.

Ningún otro archivo se modifica. `Propuesta/Anteproyecto_Juan_Alejo_variadores_Maestria.md` permanece sin tocar desde el commit inicial del repositorio (confirmado con `git log`), como en D-F7-007/008.
**Autorizado por:** Autor (decisión explícita); ejecutado por Redactor/auditor final.

---

### D-F7-010 — `documento_tesis.md`: se añaden las referencias 2023+ de D-F7-008 junto a las originales (unión, no reemplazo)

**Fecha:** 2026-11-04
**Decisión:** El autor aclara su pedido tras D-F7-009: no quería elegir entre las referencias originales y las 2023+, sino **mantener ambas** ("añadir todas las que sea necesaria incluyendo las del 2001 que eran conceptos y poner las nuevas de 2023 en adelante"). Se añaden como referencias [23]–[33] las 11 fuentes 2023–2025 localizadas y verificadas por búsqueda web en D-F7-008 (Chu et al. 2024; Mohammed et al. 2024; Sun et al. 2025; Soomro et al. 2024; Li et al. 2025; Hsu et al. 2024; Apicella et al. 2024; Hespeler et al. 2025; Chen et al. 2024; Brusa et al. 2023; Semmelrock et al. 2024), conservando íntegras las 13 referencias originales del anteproyecto [1]–[13] y los 9 papers metodológicos de 2001-2013 citados de memoria en D-F7-007 [14]–[22] (Breiman, Friedman, Chen&Guestrin, Ke et al., Pedregosa, Kaufman et al., Bergmeir&Benítez, He&Garcia, Sandve et al.).

Las referencias nuevas se insertaron como citas **adicionales** junto a las existentes (no sustituyendo ningún texto previo) en: 3.1.1 y 3.1.3 (control PMSM, [24] junto a Krishnan [3]); 3.1.7 (ensamble de árboles, [28] junto al texto de Breiman/Friedman ya presente); 3.1.8 (fuga de información y validación temporal, [29]/[30] junto a [19]/[20]); 3.1.9 (desbalance de clases, [31] junto a [21]); 3.1.12 (explicabilidad, [32], sección que antes no tenía cita numerada); 3.1.13 (reproducibilidad, [33] junto a [22]); y 3.2 (Estado del arte, nuevo párrafo con [23], [25], [26], [27] como antecedentes recientes adicionales a los ya presentes, más 5 filas nuevas en la tabla comparativa y referencias cruzadas ampliadas en la síntesis de 3.3). El documento queda con **33 referencias** [1]–[33], ninguna eliminada.

D-F7-008 y D-F7-009 se conservan íntegros como historial (reemplazo intentado y luego revertido); D-F7-010 es la decisión vigente sobre el contenido final de `documento_tesis.md`.
**Autorizado por:** Autor (aclaración explícita); ejecutado por Redactor/auditor final.

---

### D-F7-011 — Renombrar sección 3 a "Antecedentes y marco teórico" (nomenclatura del anteproyecto)

**Fecha:** 2026-11-05
**Decisión:** A pedido del autor, se renombra la sección 3 de `documento_tesis.md` de "Marco teórico y estado del arte" a **"Antecedentes y marco teórico"**, y la subsección 3.2 de "Estado del arte" a **"Antecedentes"**, igualando la nomenclatura usada en `Propuesta/Anteproyecto_Juan_Alejo_variadores_Maestria.md` (sección "3. Antecedentes y marco teórico", con 3.1 Marco teórico y 3.2 Antecedentes). Solo cambian los títulos de sección y dos menciones del nombre en prosa (nota introductoria y cierre de la Introducción); el orden de las subsecciones (3.1 Marco teórico primero, 3.2 Antecedentes después), el contenido técnico, las 33 referencias [1]–[33] y la subsección 3.3 (Síntesis, adición de esta revisión sin equivalente en el anteproyecto) no se modifican.
**Autorizado por:** Autor (solicitud explícita); ejecutado por Redactor/auditor final.

---

### D-F7-012 — Separar Marco teórico de metodología/resultados (observación del director de tesis)

**Fecha:** 2026-11-07
**Decisión:** El director de tesis observa que la sección 3.1 "Marco teórico" mezclaba conceptos generales con metodología y resultados propios de este trabajo (decisiones de D-F5-004, tabla comparativa RF/HistGradientBoosting con métricas de validación, cifras de confound térmico, resultados de ablación y robustez, hiperparámetros congelados, referencias a archivos del repositorio). Esta mezcla es un error de género textual: un Marco teórico expone conceptos y definiciones respaldados por literatura, no los hallazgos propios del autor.

Se reescribe íntegramente la sección 3.1 para contener **únicamente** teoría general citada ([1]–[33] según corresponda), eliminando: la tabla comparativa de resultados de validación (macro-F1, FAR por modelo); las cifras del experimento de confound térmico y de ablación (T1+T2+T3 = 0,80, recall 0,20–0,28, etc.); las cifras de la prueba de robustez a ruido (macro-F1 0,902→0,512); las cifras de las métricas finales de prueba (macro-F1 = 0,9020, etc.); la descripción del protocolo de partición temporal F4 y su resultado de autocorrelación; la afirmación de qué modelo fue "seleccionado y congelado en este trabajo"; y toda referencia a `ops/decision_log.md`, `outputs/tables/`, `Plan_Maestro_Ejecutar.md` y similares dentro de la prosa teórica. Esa evidencia permanece intacta y trazable en `Plan_Maestro_Ejecutar.md` (secciones 13–17), `ops/decision_log.md`, `ops/test_results.md` y `manuscript/informe_F6_F7.md`; no se perdió, solo se retiró de donde no correspondía.

La subsección 3.1.4 "Taxonomía de condiciones F0–F8 del dataset experimental" (incluyendo el resultado de diagnóstico de confound con AUC ≥ 0,998) se elimina de Marco teórico por ser descripción específica del dataset de este trabajo, no teoría general; queda pendiente de ubicarse en un futuro capítulo de Metodología. Las subsecciones se renumeran 3.1.1–3.1.11 (antes 3.1.1–3.1.13); los conceptos de *confound* y de importancia por permutación, antes en subsecciones separadas (3.1.11 y 3.1.12), se fusionan en una sola subsección teórica (3.1.10). Todas las referencias cruzadas internas a subsecciones 3.1.x, en 3.1, 3.2 y 3.3, se corrigieron para apuntar a la numeración nueva. Las 33 referencias [1]–[33] no se modifican; no se elimina ninguna cita, solo el contenido de resultados que las acompañaba indebidamente.

La sección 3.2 "Antecedentes" y 3.3 "Síntesis" no se reescriben en esta decisión (quedan para una próxima revisión, a solicitud del autor, quien pidió abordar primero el Marco teórico); solo se corrigieron en ellas las referencias cruzadas rotas por la renumeración.
**Autorizado por:** Autor, transmitiendo observación del director de tesis; ejecutado por Redactor/auditor final.

---

### D-F7-013 — Retirar narración de estudios específicos del Marco teórico (seguía pareciendo Antecedentes)

**Fecha:** 2026-11-07
**Decisión:** Tras D-F7-012, el autor observa que, aunque ya no había resultados propios del trabajo, el Marco teórico seguía incluyendo oraciones con forma de Antecedentes: "Autor et al. [N] compararon/reportaron/mostraron/confirman X", es decir, narración de lo que hizo y encontró un estudio específico, en vez de la definición de un concepto. Esa distinción de género (concepto con cita de respaldo vs. reseña de un estudio) es la que corresponde exactamente a la separación Marco teórico / Antecedentes.

Se retiran de la sección 3.1 siete oraciones con esa forma (sobre Mohammed et al. [24], Hsu et al. [28], Apicella et al. [29], Hespeler et al. [30], Chen et al. [31], Brusa et al. [32] y Semmelrock et al. [33]), dejando en su lugar la cita como respaldo bibliográfico adjunto a la definición del concepto (p. ej. "...no es representativo de lo que el modelo lograría frente a datos genuinamente nuevos [19], [29]." en vez de narrar qué propusieron Apicella et al.). Esas siete referencias no se eliminan: su contenido narrativo se trasladó a `## 3.2. Antecedentes`, en un nuevo párrafo "antecedentes metodológicos" (distinto de los antecedentes de aplicación sobre PMSM ya presentes), que sí es el lugar correcto para reseñar qué hizo cada estudio.

Las 33 referencias [1]–[33] siguen presentes y sin cambios en su numeración. Esta decisión completa, por ahora, el ajuste del Marco teórico pedido por el autor; Antecedentes (3.2) y Síntesis (3.3) quedan con una adición (el párrafo metodológico) pero sin una revisión completa, que se abordará en una siguiente iteración si el autor lo solicita.
**Autorizado por:** Autor (observación directa sobre el documento); ejecutado por Redactor/auditor final.

---

### D-F7-014 — Citas en formato LaTeX/BibTeX para compilar en Overleaf

**Fecha:** 2026-11-07
**Decisión:** El autor solicita que las referencias queden en un formato que compile en Overleaf, porque los marcadores de texto plano `[N]` no se integran con un flujo de trabajo LaTeX real. Se crea `manuscript/referencias.bib` con las 33 referencias como entradas BibTeX (una clave por fuente, p. ej. `breiman2001`, `chu2024`), y se reemplazan los 86 marcadores `[N]` en el cuerpo de `manuscript/documento_tesis.md` por comandos `\cite{clave}` (76 comandos tras fusionar citas adyacentes consecutivas, p. ej. `\cite{krishnan2017,mohammed2024}`), mediante un script de sustitución verificado (conteo exacto de marcadores reemplazados, y verificación cruzada de que las 33 claves citadas en el texto existen en el `.bib` y viceversa, sin huérfanas en ningún sentido).

La lista manual de 33 referencias en `# Referencias` se reemplaza por una nota breve con las instrucciones de compilación (`\bibliographystyle{ieeetr}`, `\bibliography{referencias}`) y se conserva la nota de verificación pendiente (`PENDING_EVIDENCE`), ahora referida a las claves del `.bib` en vez de a los números `[14]–[33]`. No se perdió ni se modificó el contenido bibliográfico de ninguna de las 33 fuentes, solo su formato de cita.

El documento sigue siendo Markdown (no `.tex` completo): encabezados, negrita, listas y tablas en formato Markdown, y fórmulas en `$...$`/`$$...$$`, no compilarán tal cual en Overleaf. Esta decisión resuelve específicamente el formato de citas, que era la solicitud explícita del autor; la conversión completa a `.tex` queda pendiente si se solicita.
**Autorizado por:** Autor (solicitud explícita); ejecutado por Redactor/auditor final.

---

### D-F7-015 — Eliminación de `manuscript/referencias.bib`

**Fecha:** 2026-11-08
**Decisión:** A solicitud explícita del autor, se elimina `manuscript/referencias.bib`. Se le consultó si también debían revertirse los comandos `\cite{clave}` del cuerpo de `manuscript/documento_tesis.md` a corchetes `[N]`, dado que sin el `.bib` quedan sin bibliografía asociada para compilar en Overleaf; el autor pidió explícitamente dejar los `\cite{clave}` tal como están, sin revertirlos. El texto de la sección "# Referencias" sigue apuntando a `manuscript/referencias.bib` como si existiera; queda pendiente de ajuste si el autor no reconstruye ese archivo por otra vía (por ejemplo, gestionándolo directamente en Overleaf).
**Autorizado por:** Autor (solicitud explícita, sin motivo registrado); ejecutado por Redactor/auditor final.

---

### D-F7-016 — Alinear claves de cita con el `.bib` que el autor ya tiene en Overleaf

**Fecha:** 2026-11-08
**Decisión:** El autor comparte el contenido exacto de `referencias.bib` que ya usa en su proyecto de Overleaf (33 entradas, claves con mayúscula inicial y abreviadas, p. ej. `Deng2021`, `Sierra`, `UTC`, `Mafla`, `ChenW2024`, en vez de las claves `autor+año` en minúscula usadas en D-F7-014). Se recrea `manuscript/referencias.bib` con ese contenido exacto (sin modificarlo), y se actualizan los 75 comandos `\cite{...}` del cuerpo de `manuscript/documento_tesis.md` para usar esas mismas claves, de modo que el texto cite exactamente igual que el `.bib` que el autor ya tiene en Overleaf. Verificado por script: las 33 claves usadas en el texto coinciden una a una con las 33 entradas del `.bib`, sin huérfanas en ningún sentido. También se corrigieron las menciones textuales de claves en la nota explicativa de la sección "# Referencias" (ejemplos y rango `Deng2021`–`Semmelrock2024`), que habían quedado con el formato anterior.

Esto no cambia el contenido bibliográfico de ninguna de las 33 fuentes (autores, títulos, venues, años, DOI); solo el nombre de la clave con la que se referencian, ahora bajo control del autor vía su propio archivo `.bib` de Overleaf.
**Autorizado por:** Autor (compartió su `.bib` de Overleaf); ejecutado por Redactor/auditor final.

---

### D-F7-017 — Separar Justificación de resultados/metodología (mismo error de género que D-F7-012)

**Fecha:** 2026-11-08
**Decisión:** Por iniciativa propia, se revisa la sección 4 "Justificación" ante la misma observación que motivó D-F7-012 en Marco teórico: mezclaba argumentación de necesidad/relevancia con resultados ya obtenidos (macro-F1 = 0,222 vs. 0,984) y con la descripción de la secuencia metodológica ejecutada (F2 a F7). El autor confirma reescribirla solo como argumentación de necesidad/relevancia.

Se reescriben los párrafos 3 y 4: se retiran las cifras de macro-F1 y la enumeración de fases F2-F7; en su lugar, el texto argumenta (a) que las variables eléctricas/térmicas contienen, en principio, información diagnóstica relevante por la física de cada mecanismo de falla (premisa, no resultado confirmado), (b) que aplicar ML sin protocolo riguroso conlleva riesgo de sobreestimar su utilidad (citando el concepto de fuga de información ya definido en 3.1.7 y la brecha de antecedentes de 3.2), y (c) que por eso un trabajo así se justifica solo si incorpora un protocolo explícito contra ese riesgo desde el diseño. El párrafo de utilidad práctica/académica se reformula en términos prospectivos ("podría apoyar", "independientemente del desempeño cuantitativo que finalmente se obtenga") en vez de reportar entregables ya producidos.

Consistente con D-F7-007, la Justificación conserva el mismo tono motivacional/prospectivo que la pregunta de investigación y los objetivos (sección 2.3), por lo que esta corrección es además coherente con esa decisión previa.
**Autorizado por:** Autor (confirmó el enfoque vía pregunta de aclaración); ejecutado por Redactor/auditor final.

---

### D-F7-018 — Nueva sección "6. Metodología" (etapa 2 del cronograma, por observación del director)

**Fecha:** 2026-11-10
**Decisión:** El autor comparte la observación de su director en reunión del 2026-11-10: la siguiente parte del documento ("desarrollo"/metodología) debe dejar claro la configuración de experimentos y los datos utilizados, en el orden: análisis de datos → preprocesamiento → selección de modelos → modelos utilizados → validación; los resultados se redactan después, por separado. Se agrega `# 6. Metodología` a `manuscript/documento_tesis.md` (entre Objetivos y Referencias) con subsecciones 6.1–6.6 en ese orden exacto.

El contenido se redacta exclusivamente como descripción de diseño/procedimiento, trazable a `Plan_Maestro_Ejecutar.md` §13–15 y a `ops/decision_log.md` (D-F5-001 a D-F5-004, D-F4-001 a D-F4-007), **sin incluir ninguna cifra de desempeño de los modelos** (macro-F1, recall, FAR, etc. de los modelos ya entrenados): esas cifras se reportan en el capítulo de Resultados, que corresponde a la etapa 3 del cronograma del autor, aún no abordada. Se verificó por `grep` que no quedó ninguna cifra de desempeño filtrada en el capítulo.

Contenido cubierto: 6.1 enfoque general (diseño por etapas con gate); 6.2 análisis del conjunto de datos (fuente, tabla de procedencia archivo→clase→falla, diccionario de variables con rangos ADC, auditoría de calidad, diagnóstico de confound térmico como hallazgo de auditoría, no de modelo); 6.3 preprocesamiento (construcción del dataset canónico, niveles de representación, variables excluidas por fuga, regla de recálculo de variables de ventana dentro de cada partición, ajuste de transformaciones solo con train); 6.4 selección de modelos (niveles A/B/C, modelos descartados y por qué, regla de decisión de 4 criterios fijada antes de ver resultados, rama complementaria no supervisada); 6.5 modelos utilizados (tabla de hiperparámetros fijos de Regresión Logística, Random Forest e HistGradientBoosting, semilla 42); 6.6 protocolo de validación (partición temporal bloqueada, tabla de tamaños train/val/test por clase, validación interna temporal intra-corrida, verificación de sensibilidad al punto de corte y de sesgo térmico en el split, mencionadas como chequeos de diseño cuyos resultados numéricos se reportan después).

Ningún otro archivo se modifica. Las tablas de tamaños de split y de procedencia de datos (que incluyen conteos de muestras) se consideran descripción del dataset/diseño experimental, no resultados de desempeño de modelos, consistente con el criterio de separación ya aplicado en D-F7-012/D-F7-017.
**Autorizado por:** Autor, transmitiendo instrucción del director de tesis; ejecutado por Redactor/auditor final.

---

### D-F7-019 — Traslapar "6. Metodología" con la estructura aprobada en el anteproyecto

**Fecha:** 2026-11-10
**Decisión:** El autor pide traslapar (superponer) el capítulo de Metodología recién escrito (D-F7-018, subsecciones propias 6.1–6.6) con la metodología ya aprobada en `Propuesta/Anteproyecto_Juan_Alejo_variadores_Maestria.md` (sección 6: Etapa 1/A1.1–A1.4, Etapa 2/A2.1–A2.4, Etapa 3/A3.1–A3.4). Se reescribe el capítulo bajo esa estructura original exacta, reorganizando el contenido ya redactado en D-F7-018 (sin perder ninguno) dentro de los encabezados A1.1–A2.4.

Se declaran explícitamente dos diferencias entre lo propuesto y lo ejecutado, en vez de ocultarlas bajo los encabezados originales:
1. **A2.1:** la propuesta consideraba Random Forest, XGBoost y SVM; la ejecución reemplazó XGBoost por HistGradientBoosting (nativo de scikit-learn, sin dependencia externa) y descartó SVM (sin contraste adicional relevante para datos tabulares de este tamaño) — documentado en D-F5-002.
2. **A2.4 ("Ajuste y optimización de desempeño"):** la propuesta planteaba optimizar hiperparámetros; la ejecución NO realizó búsqueda de hiperparámetros (grid/random search), usando configuraciones fijas — limitación L10 ya declarada en F7.

Etapa 3 (A3.1–A3.4) se deja con A3.1 resuelto por referencia a la sección 3.1.9 (ya redactada) y A3.2–A3.4 marcados explícitamente como "pendiente, capítulo de Resultados", consistente con la instrucción del director de escribir primero la metodología y después los resultados (D-F7-018). Verificado que ninguna cifra de desempeño de los modelos quedó filtrada en el capítulo tras la reorganización.
**Autorizado por:** Autor (solicitud explícita); ejecutado por Redactor/auditor final.

---

### D-F7-020 — Nueva sección "7. Resultados" (etapa 3 del cronograma)

**Fecha:** 2026-11-11
**Decisión:** Se redacta `# 7. Resultados` en `manuscript/documento_tesis.md`, desarrollando A3.2–A3.4 (dejadas pendientes en D-F7-019), con las cifras reales de F5/F6 ya aprobadas en `Plan_Maestro_Ejecutar.md` §15–16 y `outputs/tables/` (sin recalcular nada): comparación de los 4 modelos en validación y selección del candidato (7.1.1); rama no supervisada (7.1.2); métricas finales de test frente a validación y por clase, con N efectivo bajo de F4 señalado (7.1.3–7.1.4); ablación térmica cuantificando el confound F6–F8 (7.2.1); robustez a ruido (7.2.2); confusiones principales con explicación física (7.2.3); sensibilidad al punto de corte temporal (7.2.4); y cierre frente a los tres objetivos específicos (OE1–OE3) respetando los claims permitidos de `AGENTS.md` (7.3).

El capítulo solo reporta resultados ya producidos y aprobados en fases anteriores (F5/F6, Gate G3/criterios de G4); no se ejecutó ni reentrenó nada nuevo para esta redacción. Se referencian las figuras ya existentes (`confusion_matrix.png`, `f1_per_class.png`, `robustness.png`) sin regenerarlas.
**Autorizado por:** Autor (solicitud explícita de continuar con "los resultados"); ejecutado por Redactor/auditor final.

---

### D-F7-021 — Resumen/Abstract, Conclusiones, Trabajo futuro y Anexos (etapa 4 del cronograma)

**Fecha:** 2026-11-11
**Decisión:** Se completa la etapa 4 del cronograma del autor (acordado con el director): se agregan `# Resumen` y `# Abstract` (insertados antes de la Introducción, tras la Ficha resumen), `# 8. Conclusiones`, `# 9. Trabajo futuro` y `# 10. Anexos` a `manuscript/documento_tesis.md`, inmediatamente después de `# 7. Resultados` y antes de `# Referencias`.

- **Resumen/Abstract:** síntesis de objetivo, método, resultado cuantitativo principal (macro-F1 0,984 validación / 0,902 prueba) y limitaciones clave, en español e inglés, sin exceder los claims permitidos de `AGENTS.md`.
- **Conclusiones:** retoma explícitamente la nota metodológica de la sección 2.3 (la pregunta de investigación original pide "mejora de confiabilidad operativa", no medida en este trabajo) y cierra distinguiendo qué se demuestra (clasificación bajo validación interna temporal) de qué no (generalización, confiabilidad de planta, mantenimiento predictivo industrial, detección temprana), resumiendo las 10 limitaciones de `outputs/tables/f7_limitations.csv` sin inventar ninguna nueva.
- **Trabajo futuro:** 8 líneas de continuación, cada una derivada directamente de una limitación ya documentada (activar VEX, más corridas, tercer sensor de corriente, desacoplar confound térmico, calibración de termistores, robustez a ruido, búsqueda de hiperparámetros, datos de transición normal→falla). Ninguna idea nueva sin anclaje en el repositorio.
- **Anexos:** enlace al repositorio de GitHub (`https://github.com/juanalejo-oss/PMSM-inverter-fault-diagnosis-3.0`, verificado contra `git remote -v`), referencia a las tablas extra en `outputs/tables/` y a los informes internos de fase (`manuscript/informe_F1.md`, `informe_F3_F4_F5.md`, `informe_F6_F7.md`).

Con esto quedan cubiertas las cuatro etapas del cronograma compartido por el autor (Introducción/Planteamiento/Objetivos/Justificación/Marco teórico — Metodología — Resultados — Conclusiones/trabajo futuro/resumen/anexos). Pendiente: revisión de formato y corrección final que el propio cronograma reserva para el cierre de la etapa 4.
**Autorizado por:** Autor (continuación acordada del cronograma); ejecutado por Redactor/auditor final.

---

## REV-GM (revisión del director, 2026-11)

**Contexto:** el director de tesis (profesor Gabriel) revisó los resultados cerrados en F5/F6/F7 (Gates G3 y G4 ya aprobados, ver sección "Estado de Gates") y pidió 5 correcciones metodológicas puntuales sobre `src/train_models.py` y `src/evaluate_models.py`, con cambios mínimos y sin reestructurar el proyecto. Se trabaja en la rama `correcciones-gabriel` (creada desde `master` en el commit `a0d16d4`), un cambio a la vez, con aprobación del autor entre cada uno.

**Por qué se reabre el test ya evaluado en F6/D-F6-001:** el test se reevalúa exclusivamente porque el *protocolo* de partición y de evaluación cambia por instrucción del director (gap antifuga entre particiones, umbral de decisión fijado solo en validation, robustez corregida, Wilson CI retirado por autocorrelación). **No se reevalúa el test para ajustar, reentrenar ni reseleccionar el modelo candidato a mano** — la regla de decisión de D-F5-004 (macro-F1 → recall de falla → FAR → tiempo de ajuste) no se modifica ni se vuelve a abrir el test para "elegir" nada; simplemente se re-ejecuta la MISMA regla, ya fijada antes de ver resultados, sobre el split corregido. Si esa regla, aplicada de nuevo, selecciona un candidato distinto al de F5/F6 (D-F6-001), eso se declara explícitamente como consecuencia de la corrección de protocolo, no como una nueva búsqueda de modelo; esto no reabre G3 (ya aprobado) ni contradice la prohibición de AGENTS.md de evaluar en test antes de G3, ni la de reentrenar para "elegir" (aquí se reentrena para corregir el protocolo, con la regla de selección ya fijada, no para probar más modelos).

**Preservación de resultados previos:** antes de ejecutar ningún cambio, se copió `outputs/` completo a `outputs/legacy_v1/` (51/51 archivos verificados) para poder comparar "antes vs. después" en `outputs/RESUMEN_CAMBIOS_GM.md` al cierre de esta revisión.

### D-REVGM-000 — Preparación de la revisión

**Fecha:** 2026-11-25
**Decisión:** Se crea la rama `correcciones-gabriel`; se copia `outputs/` a `outputs/legacy_v1/` (tablas, figuras y modelos previos a esta revisión, intactos); se abre esta sección del log. Ningún archivo de `src/`, `data/` ni `outputs/` (fuera de la copia) se modifica en este paso.
**Autorizado por:** Autor, transmitiendo instrucción del director de tesis; ejecutado por Ingeniero de pipeline / Revisor metodológico.

---

### D-REVGM-001 — CAMBIO 1: brecha (GAP) antifuga entre particiones

**Fecha:** 2026-11-25
**Decisión:** Se agrega `GAP = 50` (constante, `src/train_models.py`) y se modifica `temporal_split()` para aceptar un parámetro `gap`: dentro de cada clase, se descartan 50 muestras contiguas entre train y validation, y otras 50 entre validation y test (marcadas `split='gap'`, excluidas de todo entrenamiento/evaluación posterior por construcción, ya que ningún filtro del pipeline selecciona esa etiqueta). Las proporciones 60/20/20 se aplican sobre el resto (`n - 2*GAP`), no sobre `n`. El valor 50 es el `lag_decorrelacion` observado para las variables térmicas en `f4_temporal_dependence.csv` (T1/T2/T3: 50, 50, 47), el más conservador de los disponibles, consistente con la instrucción del director.

Se agrega una verificación automática (estilo T4) que confirma, para las 9 clases, que hay al menos GAP muestras de separación en ambas fronteras (train/validation y validation/test): **PASS**. `split_sizes.csv` ahora incluye la columna `n_gap`. `f4_split_diagram.png` dibuja el segmento de gap (gris) en su posición real dentro de cada barra. Se ejecutó `python src/train_models.py` completo.

**Resultado observado (consecuencia de la corrección, no buscado):**
1. Con el gap aplicado, `n_test` cae por debajo de 80 en **tres** clases en vez de una: F3 (82→62), F4 (68→48, ya declarada en D-F4-007) y **F5 (82→62, nueva)**. Esto deberá reflejarse al actualizar `f7_limitations.csv`/L6 al cierre de esta revisión.
2. **El candidato seleccionado por la regla de D-F5-004 cambia de HistGradientBoosting a RandomForest** (macro-F1 validation: RandomForest=0.9762 vs. HistGradientBoosting=0.9581; diferencia=0.0181, mayor al margen de empate de 0.01, por lo que no es un desempate — RandomForest gana directamente en macro-F1). La regla de selección no se modificó; el cambio de split sí. Esto es exactamente el tipo de resultado que esta revisión busca exponer, no ocultar.
3. `outputs/models/RandomForest.joblib` y `outputs/models/HistGradientBoosting.joblib` quedan ambos actualizados con el nuevo split; `f5_candidate_hyperparams.csv` ahora describe los hiperparámetros de RandomForest, no de HistGradientBoosting.

**Pendiente, NO resuelto en este paso (fuera del alcance declarado de CAMBIO 1):** `src/evaluate_models.py` sigue con `CHAMPION_NAME = "HistGradientBoosting"` hardcodeado; si se ejecutara tal cual, evaluaría en test el modelo que ya NO es el campeón de validation bajo el split corregido. Esto se señala al autor antes de tocar `evaluate_models.py` (CAMBIO 4/5), para que decida cómo proceder (los próximos cambios del plan ya tocan ese archivo).
**Autorizado por:** Autor, transmitiendo instrucción del director de tesis; ejecutado por Ingeniero de pipeline / Revisor metodológico. Resultado (cambio de candidato) reportado al autor; autor confirmó continuar ("si seguir por favor") asumiendo RandomForest como candidato vigente.

---

### D-REVGM-002 — CAMBIO 2: umbrales one-class sin etiquetas de falla

**Fecha:** 2026-11-25
**Decisión:** Hasta esta revisión, `select_best_threshold()` elegía el umbral de Isolation Forest, One-Class SVM y PCA maximizando F1 binario en `validation` usando `y_val_bin` (etiquetas de falla F1–F8), y `fit_one_class_svm()` elegía `nu` con una rejilla `[0.01, 0.05, 0.1]` por el mismo criterio. Eso contradice la premisa de Rama B (un detector que nunca ve ninguna etiqueta de falla). Se corrige así, en `src/train_models.py`:

1. Se elimina `select_best_threshold()` (dependía de `y_val_bin`) y se agrega `select_threshold_far_target()`: el umbral de Isolation Forest y One-Class SVM es el percentil 95 (`FAR_TARGET_PERCENTILE`) del score calculado **solo sobre las muestras F0 de validation** (tasa de falsas alarmas objetivo = 5 %); nunca se evalúa el score de una muestra F1–F8 para fijar el umbral.
2. `fit_one_class_svm()` ya no recibe `X_val_scaled`/`y_val_bin` ni hace rejilla: `nu` queda fijo en `OCSVM_NU = 0.05`.
3. El bucle de PCA que probaba percentiles `[95, 97.5, 99]` eligiendo por F1 en validation se reemplaza por un percentil fijo = 95, aplicado sobre `t2_train`/`spe_train` (ya exclusivamente F0-train, sin cambios ahí) — a diferencia de Isolation Forest/OCSVM, para PCA el director pidió explícitamente calibrar el límite con F0-**train**, no F0-validation.

Se ejecutó `python src/train_models.py` completo. `f5_unsupervised_hyperparams.csv`, `f5_pca_limits.csv` y `f5_unsupervised_validation_comparison.csv` quedan regenerados con los hiperparámetros fijos y una columna que documenta el nuevo criterio (en vez de "elegido en validation por F1").

**Resultado observado (tarea binaria, validation, con GAP de D-REVGM-001 ya aplicado):**

| Modelo | Recall falla (antes→ahora) | FAR (antes→ahora) |
|---|---|---|
| Isolation Forest | 0.9532 → 0.7814 | 0.1804 → **0.0502** |
| One-Class SVM | 0.9965 → 0.9055 | 0.0729 → **0.0502** |
| PCA_monitoring | 0.9931 → 0.9931 (sin cambio) | 0.1971 → 0.1971 (sin cambio) |

Isolation Forest y One-Class SVM alcanzan el objetivo de FAR≈5 % (por construcción, al fijar el umbral en el percentil 95 de F0-validation), a costa de perder recall de falla frente a la versión anterior (que lo inflaba usando las etiquetas F1–F8 para maximizar F1). PCA no cambia: su percentil óptimo por F1 ya coincidía con 95 antes de esta corrección, así que fijarlo en 95 no altera su resultado; su FAR (19,7 %) sigue siendo alto porque su límite se calibra con F0-**train**, por instrucción explícita del director, y no con F0-validation como los otros dos.

**Autorizado por:** Autor, transmitiendo instrucción del director de tesis; ejecutado por Ingeniero de pipeline / Revisor metodológico. Pendiente de aprobación del autor para continuar con CAMBIO 3.

---

### D-REVGM-003 — CAMBIO 3: sensibilidad al punto de corte sin tocar el test

**Fecha:** 2026-11-25
**Decisión:** `split_sensitivity_check()` recalculaba el split 50/25/25 y 70/15/15 sobre **todo** el dataset, usando `temporal_split(d, train_frac=tf, val_frac=vf)` sobre `df_full` completo. Con fracciones distintas a 60/20/20, el tramo final de la corrida que `temporal_split` asigna como "test" alternativo ya no coincide con el test oficial; en particular, con 70/15/15 el 15% final de la corrida (la "validation" alternativa) se solapaba con observaciones que en el split oficial (60/20/20) pertenecían al **test oficial** — es decir, la prueba de sensibilidad miraba indirectamente datos de test sin haberlo declarado.

Se reescribe la función: el corte alternativo se aplica **únicamente dentro del bloque `train ∪ validation` del split oficial ya congelado** (`df_full[df_full["split"].isin(["train","validation"])]`); el test oficial y los tramos `gap` oficiales de D-REVGM-001 quedan completamente fuera de la función, nunca se leen. Dentro de ese bloque, por clase, se aplica un GAP=50 propio entre el nuevo train y la nueva validation (mismo criterio de D-REVGM-001). `alt_splits` ahora son fracciones del bloque (deben sumar 1.0): `50/50`, `70/30`, `80/20`, y `75/25_original` (equivalente exacto a la proporción oficial 60/20 dentro del bloque, usado como punto de referencia). Se ejecutó `python src/train_models.py` completo; `f4_split_sensitivity.csv` queda regenerado con columnas `train_frac_del_bloque`, `val_frac_del_bloque`, `gap`, `n_train`, `n_validation` (antes: fracciones del dataset completo y una columna `test_frac` que ya no aplica).

**Resultado:** macro-F1 entre 0,9664 (50/50) y 0,9712 (75/25, proporción oficial); rango = 0,0048 → **conclusiones estables ante el punto de corte**, incluso más estable que con la versión anterior (rango 0,0075), ahora sin la fuga hacia el test oficial.
**Autorizado por:** Autor, transmitiendo instrucción del director de tesis; ejecutado por Ingeniero de pipeline / Revisor metodológico. Pendiente de aprobación del autor para continuar con CAMBIO 4.

---

### D-REVGM-004 — CAMBIO 4: umbral de decisión fijado en validation (FAR≤5%)

**Fecha:** 2026-11-25
**Decisión:** Para cada modelo supervisado (baseline_LR, RandomForest, HistGradientBoosting) se agrega una regla de decisión binaria alternativa a la de `argmax` por defecto: "falla" si `1 − P(F0) > t`; si es falla, la clase predicha es la de mayor probabilidad entre F1–F8, si no, F0. `t` se elige **solo con validation**, como el menor valor cuya tasa de falsas alarmas en validation sea ≤5% — equivalente al percentil 95 del score `1-P(F0)` sobre las muestras **F0 de validation** (mismo criterio que D-REVGM-002, implementado reutilizando `select_threshold_far_target()`).

Se agrega `predict_with_threshold()` en `src/train_models.py` y se extiende `fit_and_evaluate()` para calcular, además de las métricas con el umbral por defecto, las métricas con `t` ajustado. `t` se guarda junto al modelo congelado en `outputs/models/{modelo}_decision_config.json` (umbral, FAR objetivo, regla, criterio de elección). Nueva tabla `outputs/tables/f5_threshold_adjusted_comparison.csv` compara ambos criterios para los 3 modelos. **La regla de selección del candidato (D-F5-004) sigue usando las métricas por defecto (argmax), sin cambios**; este cambio solo agrega una forma adicional de reportar desempeño, no reabre la selección.

**Resultado (validation):**

| Modelo | t | FAR por defecto → ajustado | macro-F1 por defecto → ajustado |
|---|---:|---|---|
| baseline_LR | 0,8364 | 23,06% → **5,02%** | 0,8708 → **0,9158** (mejora clara) |
| RandomForest (candidato actual) | 0,2687 | 2,39% → 5,02% (sube) | 0,9762 → 0,9680 (baja ligeramente) |
| HistGradientBoosting | 0,0009 | 2,03% → 5,02% (sube) | 0,9581 → 0,9486 (baja ligeramente) |

Para baseline_LR (cuyo FAR por defecto ya excedía el 5%), el ajuste es una mejora clara. Para RandomForest y HistGradientBoosting, cuyo FAR por defecto ya estaba por debajo del objetivo, forzar el umbral a dar exactamente ~5% de FAR empeora levemente el macro-F1 (aunque en RandomForest el recall de falla sube a 1,0): el umbral ajustado es un techo de FAR, no una mejora garantizada cuando el modelo ya cumplía el objetivo por defecto. Esto se reporta tal cual, sin elegir a mano el resultado que "se ve mejor".
**Autorizado por:** Autor, transmitiendo instrucción del director de tesis; ejecutado por Ingeniero de pipeline / Revisor metodológico. Pendiente de aprobación del autor para continuar con CAMBIO 5.

---

### D-REVGM-005 — CAMBIO 5: evaluación completa en test y robustez corregida

**Fecha:** 2026-11-25
**Decisión:** Se reescribe `src/evaluate_models.py` (antes evaluaba únicamente `CHAMPION_NAME = "HistGradientBoosting"` hardcodeado). Requisito técnico previo: `src/train_models.py` ahora guarda `outputs/models/champion.json` con el nombre del candidato vigente (hoy `RandomForest`, por D-REVGM-001), para que `evaluate_models.py` no vuelva a asumir un nombre fijo.

**(a) Evaluación única de todos los modelos congelados:** nueva función `evaluate_all_models()`, reutilizada sobre `validation` y `test`, evalúa baseline físico, los 3 supervisados (umbral por defecto y el umbral `t` ajustado de D-REVGM-004) y los 3 one-class (umbral congelado de D-REVGM-002) con las mismas métricas. Nuevas tablas `final_test_comparison.csv` y `validation_vs_test_by_model.csv`. El resto del script (matriz de confusión, por-clase, ablación, robustez, confusiones) sigue reportando en detalle solo el modelo campeón (criterio por defecto), igual que antes, pero leído dinámicamente desde `champion.json` en vez de hardcodeado.

**(b) Robustez corregida:** antes el ruido se aplicaba a las 8 variables medidas Y a `Temp_Diff_Max` por separado, con una escala tomada de los rangos del propio **test**. Ahora el ruido gaussiano se aplica únicamente a `Ia, Ib, VDC, IDC, T1, T2, T3, VD`, con desviación = nivel × desviación estándar de cada variable en **train**; después `Temp_Diff_Max` se recalcula con `T1-T3` ya ruidosas y la referencia congelada de F4 (D-F4-005). Se agrega una aserción que verifica, en cada nivel de ruido, que `Temp_Diff_Max` ruidoso es exactamente `t_ref_max - min(T1,T2,T3)` ya ruidosas (nunca falló).

**(c) Wilson CI eliminado:** se retira `wilson_ci()` y las columnas `recall_ic95_low/high` de `final_per_class_metrics.csv` (suponían independencia, que D-REVGM-001 ya demostró falsa). Se agrega la columna informativa `n_efectivo_train_ia`, tomada de `f4_temporal_dependence.csv` (fila `variable=="Ia"` de cada clase, la única variable común a las 9 clases en esa tabla).

**(d) Ablación con fallas eléctricas:** `thermal_ablation.csv` ahora incluye `recall_F1` a `recall_F5` además de `recall_F6-F8`, para las tres configuraciones (Full/Sin_T/Solo_T).

**Resultado (test, modelo campeón = RandomForest; recordar: con GAP de D-REVGM-001, F3/F4/F5 tienen N test <80, D-F4-007/D-REVGM-001):**

| Métrica | Validation | Test |
|---|---:|---:|
| Macro-F1 (umbral por defecto) | 0,9762 | **0,9319** |
| Recall de falla | 0,9974 | 0,9983 |
| FAR (umbral por defecto) | 0,0239 | **0,0965** |

- **Todos los modelos evaluados en test** (`final_test_comparison.csv`): baseline físico macro-F1=0,2147; baseline_LR 0,7174 (defecto)/0,8046 (ajustado); RandomForest 0,9319/0,8636; HistGradientBoosting 0,8789/0,8144; one-class recall_falla=0,787 (IF), 0,893 (OCSVM), 0,977 (PCA), FAR=0,085/0,083/0,143.
- **Hallazgo importante del umbral ajustado (D-REVGM-004) en test:** para RandomForest y HistGradientBoosting, el umbral `t` calibrado en validation para dar FAR≤5% produce en test un FAR de **45,6%** y **47,4%** respectivamente (frente a 9,6%/16,4% con el umbral por defecto) — el umbral ajustado **no generaliza** de validation a test, de forma mucho más severa que el propio modelo. Esto debe declararse como limitación explícita al redactar Resultados: el umbral fijo calibrado en validation es frágil frente al mismo corrimiento temporal que ya afecta al modelo. Para baseline_LR sí ayuda en ambas particiones (defecto→ajustado: validation 23,1%→5,0%; test 63,8%→12,8%).
- **Ablación térmica (ahora con F1-F5):** Full macro-F1=0,9319; Sin_T=0,4315 (recall F6-F8 colapsa a 0,14-0,30, recall F1-F5 también baja); Solo_T=0,9018 (recall F1-F5 cae moderadamente — 0,61-1,00 — pero F6-F8 se mantiene en 1,00). Confirma que la dependencia térmica fuerte sigue siendo específica de F6-F8; las fallas eléctricas F1-F5 dependen más de Ia/Ib, como es físicamente esperable.

  **Nota de corrección (2026-11-30, observación del autor sobre este párrafo):** la frase anterior generaliza en exceso. `outputs/tables/thermal_ablation.csv` muestra que la dependencia térmica fuerte **no se limita a F6-F8**: también afecta a fallas eléctricas, en especial **F2** (recall Full=0,990 → Sin_T=0,224, pero Solo_T=0,956 — casi todo el recall de F2 viene de las variables térmicas) y **F3** (recall Full=0,935 → Sin_T=0,435, Solo_T=0,935 — idéntico a Full solo con variables térmicas). F4 muestra un patrón intermedio (Full=0,958, Sin_T=0,750, Solo_T=0,875). Solo F1 y F5 se ajustan a la lectura original de "dependen más de Ia/Ib" (F1: Full=0,706, Sin_T=0,555, Solo_T=0,613 — degradación moderada y simétrica; F5: Full=1,0, Sin_T=0,871 — recall aceptable sin variables térmicas). Esto es consistente con la sección de Resultados de la tesis y debe tenerse en cuenta en cualquier redacción futura que cite esta ablación: la dependencia térmica es un fenómeno más amplio que solo F6-F8.
- **Robustez corregida:** macro-F1 cae de 0,9319 (0%) a 0,8061 (10% de la desviación de train); FAR sube de 9,7% a 36,2%. No es comparable número a número con la prueba anterior (la escala del "nivel" cambió de "% del rango de test" a "nivel × desviación de train"), pero la conclusión cualitativa se mantiene: el modelo congelado no es robusto sin reentrenamiento a ruido de medición creciente.

**Autorizado por:** Autor, transmitiendo instrucción del director de tesis; ejecutado por Ingeniero de pipeline / Revisor metodológico. Pendiente de aprobación del autor para los pasos "AL FINAL" (ejecución completa del flujo, exportación LaTeX, `RESUMEN_CAMBIOS_GM.md`, actualización de `Plan_Maestro_Ejecutar.md`/`ops/test_results.md`).

---

## REV-DEISY (revisión de la profesora codirectora, 2026-11)

### D-REVDEISY-001 — Rediseño de la figura de ablación térmica (leyenda y recall por falla)

**Fecha:** 2026-11-30
**Decisión:** La profesora Deisy observó, en su revisión de noviembre de 2026, que `outputs/figures/thermal_ablation.png` tenía dos paneles sin leyenda explícita de qué representaba cada color ("Full"/"Solo_T"/"Sin_T") y que el panel izquierdo (macro-F1) no mostraba el desglose por falla individual, dejando el panel derecho limitado a F6-F7-F8 únicamente.

Se reescribe `make_thermal_ablation_figure()` en `src/make_figures.py`: una sola gráfica de barras agrupadas con el recall de **cada** clase de falla (F1 a F8) más el macro-F1, para las tres configuraciones (Todas las variables / Solo variables térmicas / Sin variables térmicas), con leyenda explícita arriba del gráfico y eje y en coma decimal. Se ejecutó `python src/make_figures.py`: termina sin errores; `confusion_matrix.png`, `f1_per_class.png` y `robustness.png` se regeneran sin cambios de contenido (verificado por `git status`, sin diferencias); solo `thermal_ablation.png` cambia. No se modificó ninguna tabla de `outputs/tables/`, ningún modelo ni ningún dato: la figura solo lee `thermal_ablation.csv`, ya generado por `evaluate_models.py` (D-REVGM-005d).
**Autorizado por:** Autor, transmitiendo observación de la profesora codirectora; ejecutado por Redactor/auditor final.

---

## Revisión GM-2 (diciembre 2026)

### D-V3-000 — Protocolo v3 congelado

**Fecha y hora:** 2026-12-01 07:42:52 (hora local del equipo del autor; ver `outputs/v3/ENTORNO.md`)
**Decisión:** El Prof. Gabriel Mejía entrega un protocolo pre-registrado v3 (respuesta a observaciones R1–R21 del repositorio y D1–D52 del documento, revisión de diciembre de 2026). Siguiendo la instrucción explícita del propio protocolo ("CONGELADO... se registra ANTES de ejecutar cualquier análisis de los bloques V2 a V10"), se mueve el archivo de la raíz del repositorio a `ops/protocolo_v3.md` **sin modificar su contenido**, y se calcula su hash SHA-256 para dejar constancia verificable de la versión exacta que queda congelada.

- **Archivo congelado:** `ops/protocolo_v3.md`
- **Hash SHA-256:** `8b4e09cc225ec2f9d1576aaf902f874c77e86affcf512b4cb5d631a52f493eec`
- **Entorno registrado en este mismo paso:** `requirements-lock.txt` (raíz, vía `pip freeze`) y `outputs/v3/ENTORNO.md` (Python 3.14.4; Windows 11 Home Single Language, build 10.0.26200; semillas del protocolo: 42, y {0,…,9} para variabilidad algorítmica, sección 7.3 del protocolo).
- **Rama de trabajo:** `rev-gm2`, creada desde `master` en el commit vigente a la fecha de este registro.

**Ningún análisis de V2–V10 se ejecutó antes de este registro.**

**Autorizado por:** Autor, transmitiendo protocolo pre-registrado del director de tesis; ejecutado por Ingeniero de pipeline / Revisor metodológico.

### Historial de aperturas del bloque de prueba

*Reconstruido desde `ops/decision_log.md` (entradas D-F6-001/002 y D-REVGM-003/005), los commits de git y `outputs/RESUMEN_CAMBIOS_GM.md`. Exigido por el protocolo v3 §3.1 antes de cualquier apertura futura bajo V5–V9.*

| Fecha y hora | Versión / commit | Qué se miró |
|---|---|---|
| 2026-09-07 20:30:12 -0500 | Protocolo original — cierre de F6 (commit `790b4ac`) | Apertura única del test final (D-F6-001/D-F6-002) tras congelar HistGradientBoosting: métricas finales binarias/multiclase, matriz de confusión, métricas por clase con IC de Wilson, ablación térmica (Full/Sin_T/Solo_T, solo F6–F8), robustez a ruido (escala = % del rango del propio test), confusiones principales. |
| 2026-09-07 20:30:12 -0500 a 2026-11-25 11:33:49 -0500 | **Contacto accidental con el test, no una apertura deliberada** — `split_sensitivity_check()` con el corte 70/15/15 | El corte 70/15/15 recalculaba el split sobre *todo* el dataset, lo que metía observaciones del test oficial dentro de la "validation" alternativa de esa prueba de sensibilidad (nunca se usó para seleccionar modelo ni se reportó como resultado de test). Corregido en D-REVGM-003 (commit `42cda79`, 2026-11-25 11:33:49 -0500). Se incluye aquí por transparencia ante el protocolo v3, no porque haya sido una apertura intencional. |
| 2026-11-25 11:53:07 -0500 | REV-GM — revisión del director, ronda 1 (D-REVGM-005, commit `3b9e107`) | Reapertura del test por corrección de protocolo, no por reentrenamiento/reselección manual: GAP=50 en los splits (D-REVGM-001), evaluación de los 7 modelos congelados (físico + 3 supervisados ×2 políticas de umbral + 3 one-class) en una sola tabla (`final_test_comparison.csv`), robustez corregida (ruido escalado por desviación de train, `Temp_Diff_Max` recalculado), Wilson CI retirado, ablación térmica ampliada a F1–F5. |
| 2026-12-01 (V5, protocolo v3) | **Apertura del bloque de prueba v3 — primera vez bajo el protocolo v3** (commit vigente `08d2898`) | Motivo: **"reevaluación exploratoria v3"** (protocolo §3.1). Verificado ANTES de abrir: hashes de los 10 modelos congelados en `outputs/v3/models/` coinciden uno a uno con `v4_modelos_hashes.csv`/D-V3-023; hash de `outputs/v3/manifiesto_particiones.csv` = `5c1ae4bd59af7de0ff4a8f122471fe573157d5d57ed95078a3b652770dfbda60` (coincide con D-V3-009/023) — **PASS, nada desajustado**. Se predice con los 10 modelos congelados (elegido RandomForest, competidor HistGradientBoosting, B0–B4, 3 detectores), políticas P1/P2 y persistencia k=1, sobre el bloque de prueba completo; se calculan las métricas de la sección 8 para validación (pliegue 3) y prueba, lado a lado. **Nada de lo congelado en V4 se modifica** como consecuencia de este resultado. |
| 2026-12-01 (V6, protocolo v3) | Ablación de conjuntos de variables y confusión térmica (protocolo §9) | Motivo: **"ablación y confusión térmica"** (protocolo §9), como reevaluación exploratoria del bloque de prueba. Se evalúan 12 conjuntos de variables (S_RAW, S_ELEC, S_CORR, S_BUS, S_TABS, S_T1, S_T2, S_T3, S_TREL, S_ELEC_TREL, S_HIST, S_CTRL) en las tareas T1–T5, cada uno con un RandomForest **nuevo** (mismos hiperparámetros y semilla que el elegido en D-V3-023, pero reentrenado solo porque cambia el conjunto de variables — nunca se toca `elegido_RF.joblib`). **Ningún modelo congelado en V4 se modifica.** Sanidad verificada: S_RAW reproduce exactamente las cifras de D-V3-023/024 (macro-F1(T3) validación=0,9814/prueba=0,9383, FAR=2,66 %/11,76 %). |
| 2026-12-01 (V7, protocolo v3) | Detectores de una clase, calibración común (protocolo §5.4, §6.2) | Motivo: evaluar los 3 detectores **ya congelados** (IsolationForest, OneClassSVM, PCA_monitoring, D-V3-020/023) en validación-pliegue3 y prueba, como reevaluación exploratoria. **Ningún detector se reentrena ni se recalibra**: se reusan las predicciones ya generadas en V5 (`outputs/v3/predicciones/*_binario_*.csv`) y el modelo PCA congelado, solo para recalcular T²/Q y aplicar (a modo de referencia histórica) la regla OR de dos límites de D-REVGM-002. |
| 2026-12-01 (V6, commit `b210d5d`) | S_RAW — ablación exploratoria, sin decisión | Conjunto de variables S_RAW evaluado en el bloque de prueba dentro de la ablación de 12 conjuntos (protocolo §9); motivo: "ablación exploratoria, sin decisión" — no se elige ni se descarta ningún conjunto con este resultado. |
| 2026-12-01 (V6, commit `b210d5d`) | S_ELEC — ablación exploratoria, sin decisión | Ídem, conjunto S_ELEC. |
| 2026-12-01 (V6, commit `b210d5d`) | S_CORR — ablación exploratoria, sin decisión | Ídem, conjunto S_CORR. |
| 2026-12-01 (V6, commit `b210d5d`) | S_BUS — ablación exploratoria, sin decisión | Ídem, conjunto S_BUS. |
| 2026-12-01 (V6, commit `b210d5d`) | S_TABS — ablación exploratoria, sin decisión | Ídem, conjunto S_TABS. |
| 2026-12-01 (V6, commit `b210d5d`) | S_T1 — ablación exploratoria, sin decisión | Ídem, conjunto S_T1. |
| 2026-12-01 (V6, commit `b210d5d`) | S_T2 — ablación exploratoria, sin decisión | Ídem, conjunto S_T2. |
| 2026-12-01 (V6, commit `b210d5d`) | S_T3 — ablación exploratoria, sin decisión | Ídem, conjunto S_T3. |
| 2026-12-01 (V6, commit `b210d5d`) | S_TREL — ablación exploratoria, sin decisión | Ídem, conjunto S_TREL. |
| 2026-12-01 (V6, commit `b210d5d`) | S_ELEC_TREL — ablación exploratoria, sin decisión | Ídem, conjunto S_ELEC_TREL. |
| 2026-12-01 (V6, commit `b210d5d`) | S_HIST — ablación exploratoria, sin decisión | Ídem, conjunto S_HIST. |
| 2026-12-01 (V6, commit `b210d5d`) | S_CTRL — ablación exploratoria, sin decisión | Ídem, conjunto S_CTRL (control negativo). |
| 2026-12-01 (V7, commit `8a2564b`) | Detectores de una clase — reutiliza las predicciones de V5, sin nueva inferencia | Los 3 detectores congelados (IsolationForest, OneClassSVM, PCA_monitoring) se evalúan en el bloque de prueba reusando los archivos de predicción ya generados en V5 (`outputs/v3/predicciones/*_binario_prueba.csv`); la única inferencia nueva sobre el bloque de prueba es la recalculada de T²/Q del PCA ya congelado, para la referencia histórica del PASO 3. |
| 2026-12-01 (V8, protocolo v3) | Umbral (P1/P2) y deriva de scores (protocolo §6) | Motivo: reportar las políticas P1 y P2 del modelo elegido y competidor, **ya congelados** en D-V3-023, en validación-pliegue3 y en el bloque de prueba, como reevaluación exploratoria. **No se reentrena ni se recalibra nada**: se reusan las predicciones P1/P2 ya guardadas en V5 (`outputs/v3/predicciones/`); solo se recalculan N0/m/empates del umbral P2 (no guardados en V5), verificados contra el valor de t ya fijado en `v5_umbrales_p2.json`. |
| 2026-12-01 (V9, protocolo v3) | Sensibilidad a perturbaciones sintéticas (protocolo §10) | Motivo: evaluar el modelo elegido **ya congelado** (S_RAW, D-V3-023) y dos modelos adicionales entrenados solo por cambio de conjunto de variables (S_ELEC, S_ELEC_TREL, mismos hiperparámetros y semilla, mismo criterio que V6) frente a 7 escenarios de perturbación sintética de la tabla del protocolo §10, en validación-pliegue3 y en el bloque de prueba, como reevaluación exploratoria. **Ningún modelo se reentrena como consecuencia de la perturbación**; las perturbaciones se aplican solo a las entradas, antes de predecir. |
| 2026-12-02 (V10, `run_all_v3.py --verificar`, 3 ejecuciones: 2 de prueba de humo + 1 oficial en entorno limpio) | Verificación de reproducibilidad (protocolo §11) — regeneración completa del pipeline, incluida la predicción sobre el bloque de prueba (`v5_predicciones.py`) | Motivo: "verificación de reproducibilidad en entorno limpio" (D-V3-033), no una nueva decisión. Cada ejecución regenera el pipeline completo V1-V10 **en un directorio temporal aislado** (`V3_OUTPUT_ROOT`), compara contra `outputs/v3/` ya guardado y **borra el directorio temporal al terminar**; nada de lo congelado ni de lo ya reportado se sobreescribe ni se usa para decidir nada. Resultado: los 10 hashes de modelos y 58/59 tablas comparables se reproducen exactamente (tolerancia 1e-9) en la ejecución oficial (entorno virtual nuevo desde `requirements-lock.txt`); las dos ejecuciones de prueba de humo (entorno de desarrollo) encontraron y permitieron corregir dos bugs de ruta en `src/v7_detectores.py` y la falta de script para `v6_ctrl_predicciones.csv`, sin cambiar ningún número ya reportado. |

**Nota sobre precisión de fecha/hora:** las fechas y horas de las dos primeras filas son las del commit de git que registra el trabajo correspondiente; no existe, para ese período, un registro de ejecución más granular que el propio commit. Ninguna fila queda con "fecha no determinable" — las tres aperturas/contactos conocidos tienen fecha y commit identificables.
**Autorizado por:** Autor; ejecutado por Ingeniero de pipeline / Revisor metodológico.

### Problemas de implementabilidad detectados al leer `ops/protocolo_v3.md` completo (sin modificar nada)

**Problema 1 (bloqueante) — Metadatos de §4.1 no existen en la fuente de datos actual.** `src/build_dataset.py` lee `raw_data/dataset_CSV.csv`, un archivo ya consolidado **sin columna de timestamp**. Los archivos originales por corrida (`raw_data/fault_scenarios/*.csv`, `raw_data/normal_operation/NORMAL_OP.csv`) sí tienen marcas de tiempo reales (formato `HH:MM:SS.mmm -> v1 v2 ... v8`, sin encabezado, ~0,1 s entre lecturas), pero el pipeline actual no los parsea: `SOURCE_MAP` solo los usa como etiqueta de procedencia, no como fuente de ingesta. Para cumplir §4.1 (`timestamp_raw`, `row_id`, `t_s`, `dt_s`, banderas de calidad) habría que reescribir la ingesta para leer esos 9 archivos originales en su formato propio, no el CSV consolidado. Esto afecta en cascada: la nueva regla de duplicado de §4.1 ("mismo `timestamp_raw` y mismos 8 valores") no se puede evaluar sin esos timestamps — no se puede saber hoy si los 17 "duplicados exactos" ya eliminados (D-F2-004) lo eran bajo esa definición o no; la latencia de ventanas de §4.3 y la frecuencia efectiva `f_s` de §8 (persistencia) necesitan `t_s`/`dt_s` medidos, no asumidos; el diagnóstico de historia térmica de §9 necesita `t_s` por corrida.
**Problema 2 (no bloqueante, de recursos) — Costo computacional de la búsqueda en rejilla completa de §5.2.** SVM RBF con `probability=True` dispara validación cruzada interna (Platt scaling) en cada ajuste; combinado con 3 pliegues × rejilla completa de 4 modelos (~58 configuraciones) más 10 semillas de variabilidad algorítmica (§7.3) y 1000 réplicas de bootstrap por bloques (§7.3), el tiempo total de cómputo en este equipo (sin GPU/cluster) puede ser considerable. No es una imposibilidad, pero conviene decidir de antemano si se acota (p. ej. subrejilla para SVM) antes de lanzar V2 en serio.
**Problema 3 (aclaración, no bloqueante) — Coincidencia exacta de `row_id` con el bloque de prueba anterior (§3.1).** Si la ingesta se reescribe para resolver el Problema 1, el orden/conteo de filas por clase podría cambiar ligeramente (la regla de duplicado cambia, el formato de parseo es distinto), lo que podría desplazar en unas pocas filas el límite del "último 20 %" respecto al bloque de prueba histórico. La coincidencia por `row_id` que pide §3.1 deberá verificarse explícitamente una vez exista `row_id`, no darse por hecha.

Ningún archivo de `src/`, `data/` ni `outputs/` (fuera de lo descrito en D-V3-000) se modificó para producir esta lista.
**Autorizado por:** Autor; ejecutado por Revisor metodológico. Pendiente de decisión del autor sobre cómo resolver el Problema 1 antes de iniciar V1 (ingesta v3).

---

### D-V3-001 — Resolución del Problema 1: no se reescribe la ingesta, secciones dependientes quedan "no evaluables"

**Fecha:** 2026-12-01
**Decisión:** El autor decide, ante el Problema 1 señalado en D-V3-000, **no reescribir** `src/build_dataset.py` para parsear los 9 archivos originales por corrida con tiempo real ("si los datos no tienen esos datos, sáltalo y déjalo como estaba"). `build_dataset.py` sigue leyendo `raw_data/dataset_CSV.csv` exactamente como antes de este protocolo; no se modificó ningún script ni dato en esta decisión.

Consecuencia directa, registrada como enmienda fechada en `ops/protocolo_v3.md` §13 (nunca motivada por resultados del bloque de prueba, que sigue sin abrirse): las partes de §4.1 (`timestamp_raw`, `row_id`, `t_s`, `dt_s`, banderas de calidad), §4.3 (latencia medida de ventanas), §8 (frecuencia efectiva `f_s` y latencia de persistencia) y §9 (diagnóstico de historia térmica con `t_s`) que dependen de tiempo real **no se implementan**; se marcan explícitamente "no evaluable con los datos actuales" en los entregables de V1 en adelante, en vez de aproximarse con un `dt_s` asumido o inventado. El resto del protocolo (particiones por fila sin tiempo real, conjuntos de variables, métodos, políticas de decisión, métricas sin latencia, ablación sin diagnóstico térmico temporal, perturbaciones sintéticas) no se ve afectado y se implementa según lo congelado en D-V3-000.

**Hash de `ops/protocolo_v3.md` tras la enmienda:** `765c5dc87574b36f52a12eab1918c6732f526b0b8d93ed61a50e6f66d4c12281` (el hash original de D-V3-000, `8b4e09cc225ec2f9d1576aaf902f874c77e86affcf512b4cb5d631a52f493eec`, queda como registro histórico de la versión congelada antes de esta enmienda; ambos hashes son válidos para su propio momento, no se sobrescribe ninguno).
**Autorizado por:** Autor (instrucción explícita); ejecutado por Ingeniero de pipeline / Revisor metodológico.

---

### D-V3-002 — Se deja sin efecto D-V3-001: el Problema 1 no era bloqueante

**Fecha:** 2026-12-01
**Decisión:** Se deja sin efecto D-V3-001 (no se borra; queda como registro histórico de la decisión intermedia). Se verificó que los 9 archivos originales se leen sin errores con el formato `HH:MM:SS.mmm -> 8 valores` y que sus filas son idénticas en orden y valores a `raw_data/dataset_CSV.csv`. Reconstruir la ingesta no cambia ningún dato y agrega el tiempo real requerido por las observaciones R5 y R6. Las secciones 4.1, 4.3, 8 y 9 se implementan completas. El bloque de prueba no se ha abierto.

**Verificación técnica realizada** (script de verificación, lector provisto por el autor, ejecutado sobre los 9 archivos de `raw_data/fault_scenarios/` y `raw_data/normal_operation/`):

| Verificación | Resultado |
|---|---|
| Líneas no interpretables (9 archivos) | **0** |
| Filas por clase (F0…F8) | 4295, 692, 1122, 407, 341, 412, 854, 1735, 1034 — exactas |
| Filas y valores idénticos en orden a `dataset_CSV.csv`, por clase | **Sí**, las 9 clases |
| Mediana de `dt_s` (todas las corridas) | 0,1010 s (≈9,9 Hz) |
| HB1_OVER_TEMP.csv (F6): timestamps distintos / `dt` nulos / `dt` máximo | 817 / 37 / 3,9210 s |

Coincide exactamente con el resultado esperado indicado por el autor; ninguna discrepancia encontrada.
**Hash de `ops/protocolo_v3.md` tras esta enmienda:** `1d81cfb521fc51951c1943d8022f06ec4e3d4a763df934ca6d01b4855c148c0e` (hashes previos: `8b4e09cc225ec2f9d1576aaf902f874c77e86affcf512b4cb5d631a52f493eec` en D-V3-000, `765c5dc87574b36f52a12eab1918c6732f526b0b8d93ed61a50e6f66d4c12281` en D-V3-001; los tres quedan como registro histórico de cada versión del documento, ninguno se sobrescribe).
**Autorizado por:** Autor (instrucción explícita, con verificación técnica); ejecutado por Ingeniero de pipeline / Revisor metodológico.

---

### D-V3-003 — V1 PASO 1: ingesta con procedencia temporal real

**Fecha:** 2026-12-01
**Decisión:** Se crea `src/config_v3.py` (lista explícita de predictores permitidos, `PRED_COLS` = S_RAW, y `METADATA_COLS`, que nunca deben usarse como predictor) y `src/ingest_raw.py`, que ingesta los 9 archivos originales por corrida (`raw_data/normal_operation/`, `raw_data/fault_scenarios/`) con el lector verificado en D-V3-002, en vez de `raw_data/dataset_CSV.csv`. Se genera `data/processed/dataset_v3.csv` (10 892 filas, 8 señales + `FDD` + metadatos de procedencia/calidad temporal, **sin** `Temp_Diff_Max`).

**Resultado:** 0 líneas no interpretables en los 9 archivos; las 9 clases son idénticas en orden y valores a `raw_data/dataset_CSV.csv` (`v1_correspondencia_por_clase.csv`). Manifiesto de los 9 archivos originales con SHA-256, tamaño y líneas en `v1_manifiesto_archivos.csv`; se anota el DOI del dataset (`10.5281/zenodo.14482932`) y se declara explícitamente que **no se intentó verificar la versión contra el registro de Zenodo** en esta ejecución (sin consulta de red); no se asume coincidencia.
**Autorizado por:** Autor, transmitiendo protocolo v3; ejecutado por Ingeniero de pipeline.

---

### D-V3-004 — V1 PASO 3: política de duplicados nueva — 0 filas afectadas

**Fecha:** 2026-12-01
**Decisión:** Se reconstruyen una por una las 17 filas que `src/build_dataset.py` eliminaba como "duplicados exactos" (`duplicated(subset=PRED_COLS+["FDD"])`, política vieja D-F2-004) en `v1_duplicados_previos.csv`, con su `row_id`, `timestamp_raw` y la fila con la que coincidían en valores. Se aplica la política nueva del protocolo v3 (duplicado de **registro** = mismo `run_id` + mismo `timestamp_raw` + mismos 8 valores) en `v1_duplicados_politica_nueva.csv`.

**Resultado:** de las 17 filas marcadas por la política vieja, **ninguna** comparte `timestamp_raw` con la fila de valores idénticos que la "duplicaba" — son lecturas con los mismos 8 valores pero en instantes distintos (coincidencia esperable dado que los valores son cuentas ADC de rango acotado, no un error de registro). Bajo la política nueva, **0 filas se eliminan**; `dataset_v3.csv` se mantiene en 10 892 filas (ninguna fila se quitó de PASO 1 por este motivo). Se verifica la nueva aserción "no hay `row_id` repetidos dentro de un `run_id`": **PASS** (0 repetidos).
**Autorizado por:** Autor, transmitiendo protocolo v3; ejecutado por Ingeniero de pipeline.

---

### D-V3-005 — V1 PASO 4: corrección de `sensor_specs.csv` y diccionario de datos

**Fecha:** 2026-12-01
**Decisión:** Revisando `code/dataAcq.cpp`, se confirma que el pin 7 (octava señal, `VD`) corresponde a la variable de código `Driver_voltage`, no "tensión diferencial"/"Differential voltage" como declaraba `metadata/sensor_specs.csv` antes de esta revisión. Se corrige esa fila (sensor_type y description quedan como "no confirmable"/"Driver_voltage", en vez de inventar un valor), preservando la codificación original del archivo (UTF-16LE). Se crea `docs/diccionario_datos.md` con la tabla completa de las 8 variables (nombre en código, pin, sensor declarado, ubicación, rango observado real tomado de `v1_descriptivos_por_clase.csv`, resolución, unidad, polaridad, función de transferencia), y una sección explícita de "lo que no se puede confirmar" (V_ref, sensibilidad real calibrada, circuito exacto de `VD`) — sin inventar ningún valor.

**Hallazgo adicional (origen del timestamp, R6):** `code/dataAcq.cpp` no contiene ninguna llamada a una función de tiempo (`millis()`, RTC); solo `delay(100)` entre lecturas y un `Serial.println` sin campo de tiempo. Se concluye, de forma confirmada (no supuesta): el timestamp `HH:MM:SS.mmm` de los archivos originales **no puede provenir del dispositivo** — debe haberlo agregado el programa que registró el puerto serie en el equipo de adquisición, usando el reloj de ese equipo. No se puede confirmar cuál programa exacto fue, ni si hay un retardo de buffer entre la lectura real y el registro.
**Autorizado por:** Autor, transmitiendo protocolo v3; ejecutado por Ingeniero de pipeline.

---

### D-V3-006 — V1 PASO 5: auditoría descriptiva global (integridad, no selección de variables)

**Fecha:** 2026-12-01
**Decisión:** Se genera `v1_descriptivos_por_clase.csv` (N, media, desviación estándar, mediana, IQR, MAD, percentiles 1/5/95/99, mín, máx, saturados en 0/1023, repetidos consecutivos, atípicos >3,5 MAD marcados sin eliminar) y `v1_variacion_intra_entre.csv` (varianza intraclase promedio vs. varianza entre clases, sin p-valores), por las 8 variables. Cuatro figuras en PDF vectorial y PNG (`v1_series_temporales`, `v1_perfiles_termicos`, `v1_distribuciones_por_clase`, `v1_cronologia_corridas`), fuente ≥10pt, en español.

**Se deja explícito: esta es una auditoría de integridad de los datos (valores plausibles, sin saturación generalizada, sin atípicos masivos), no una selección de variables para modelado.** Ninguna variable se descarta ni se prioriza aquí; la selección de conjuntos de variables es tarea de V3/V4. Hallazgo descriptivo notable (sin inferir causalidad): T1 en F6 y T2 en F7 muestran una caída inicial seguida de una leve recuperación hacia el final de la corrida (ver `v1_perfiles_termicos`), en vez de una tendencia monótona; se deja como observación para quien redacte el capítulo de resultados, no como conclusión.
**Autorizado por:** Autor, transmitiendo protocolo v3; ejecutado por Ingeniero de pipeline.

---

### D-V3-007 — V2 PASO 1: bloque de prueba v3 y coincidencia con la versión anterior

**Fecha:** 2026-12-01
**Decisión:** Para cada clase, el **último 20%** de las filas de `dataset_v3.csv` (10 892 filas, sin deduplicar) se define como bloque de prueba v3 (`DEV_FRAC=0,80`, piso). Se reconstruye el bloque de prueba de la **versión anterior** (REV-GM: `src/train_models.py::temporal_split`, `GAP=50`, sobre el dataset deduplicado con la política vieja D-F2-004) aplicando la misma función sobre la secuencia de `dataset_v3.csv` tras excluir, por clase, los `row_id` ya identificados en `v1_duplicados_previos.csv` (D-V3-004) — esto reconstruye exactamente `dataset_canonical.csv`. Se compara por `row_id`.

**Resultado** (`v2_coincidencia_prueba_anterior.csv`): coincidencia entre 69,6% (F4) y 97,7% (F0), según la clase — esperable, porque el bloque de prueba v3 se calcula sobre 10 892 filas (sin deduplicar) mientras que el de REV-GM se calculaba sobre 10 875 (deduplicadas) con su propio `GAP=50`; el límite del "último 20%" se desplaza unas pocas filas por esa diferencia de base, no por un error. Los tamaños de prueba reconstruidos de la versión anterior coinciden exactamente con `data/processed/dataset_split.csv` (`split=='test'`) por clase, confirmando que la reconstrucción es correcta.
**Autorizado por:** Autor, transmitiendo protocolo v3; ejecutado por Ingeniero de pipeline.

---

### D-V3-008 — V2 PASO 2 y 3: ACF hasta h=200 y elección de G=50 (decorrelación no alcanzada)

**Fecha:** 2026-12-01
**Decisión:** Se calcula la ACF sesgada estándar para los 8 canales × 9 clases, h=1…200, sobre el desarrollo provisional (antes de restar la brecha final). Se aplica la regla del protocolo v3 §3.3 sobre G∈{25,50,100}: ningún candidato decorrelaciona (|ρ(G)|<1/e) en **todos** los canales y clases dentro de h≤200 (24-25 combinaciones canal×clase sin decorrelar con G=25/50; con G=100, 20 combinaciones sin decorrelar, y además deja de ser viable por soporte en F3/F4/F5, con soporte de pliegue 1 negativo en F4). **Se elige G=50** (regla del protocolo cuando ningún candidato decorrelaciona: usar G=50 y declarar "decorrelación no alcanzada dentro del horizonte evaluado"), y así se declara explícitamente.

**Hallazgo relevante (no inventado, visible directamente en `v2_acf_curvas.png`):** Ia e Ib muestran un patrón **periódico** en su ACF (picos que vuelven a ρ≈1 cada ~45-50 muestras, en vez de una decadencia monótona), en casi todas las clases. Dado el muestreo efectivo de ~9,9 Hz (confirmado en V1), esto es compatible con **aliasing** de la frecuencia eléctrica real de las corrientes de fase del motor (muy por encima de la frecuencia de muestreo) — **no se puede confirmar la frecuencia eléctrica real sin un dato adicional que no está en este repositorio**; se declara como hipótesis compatible con la evidencia, no como hecho confirmado. Esto explica por qué `|ρ(50)|` puede ser alto en Ia/Ib incluso lejos del origen: no es "memoria larga" en el sentido usual, sino una componente periódica. Las variables térmicas (T1-T3) en F6-F8 sí muestran la decadencia lenta y monótona esperada de una deriva térmica (sin periodicidad), consistente con el mecanismo físico de sobrecalentamiento ya documentado en REV-GM.

Se comparó explícitamente con la función vieja `estimate_autocorrelation_and_neff()` (`train_models.py`, `max_lag=50`): para el canal Ia, el "lag_decorrelacion" que devolvía coincide con el `primer_h` de la función nueva en las 9 clases (ambos ≈8-9), por lo que en este canal el tope de 50 NO estaba censurando nada (la decorrelación real ocurre antes de h=50); el riesgo de censura señalado en D-V3-000/protocolo solo se manifiesta en los canales térmicos de F6-F8 (T1, T2, T3), donde la función nueva (h hasta 200) sí revela decorrelación mucho más lenta de lo que el tope de 50 podía mostrar.
**Autorizado por:** Autor, transmitiendo protocolo v3; ejecutado por Ingeniero de pipeline.

---

### D-V3-009 — V2 PASO 4, 5 y 6: manifiesto de particiones, tamaño efectivo y sensibilidad al soporte

**Fecha:** 2026-12-01
**Decisión:** Se construye `outputs/v3/manifiesto_particiones.csv` (23 293 filas; `run_id`, `row_id`, `clase`, `partición` train/gap/val/dev_gap/test, `pliegue` 1/2/3/final) con G=50 (D-V3-008), 3 pliegues hacia adelante (`V=floor(D/6)`) más el bloque de prueba único. Verificado: ningún `row_id` en dos particiones del mismo pliegue; validación siempre posterior a entrenamiento en `t_s`; la brecha tiene exactamente G=50 filas en cada pliegue y en la brecha final; el bloque de prueba es único (no varía por pliegue); la suma pliegue 3 + brecha final + prueba = total por clase — las 5 verificaciones en `tests/test_particiones_v3.py`, **PASS**. Hash SHA-256 del manifiesto: `5c1ae4bd59af7de0ff4a8f122471fe573157d5d57ed95078a3b652770dfbda60`.

Tamaño efectivo (`v2_tamano_efectivo.csv`, fórmula del protocolo §7.2, corte en el primer cambio de signo de ρ(h) o h=200): en la validación del pliegue 3, N efectivo del canal Ia va de 2,8 (F5) a 38,8 (F0); en el bloque de prueba, de 5,4 (F4) a 58,9 (F0). **Se elimina el umbral fijo `N_EFFECTIVE_MIN=80`** del código nuevo; donde se mencione, se llama "soporte bruto orientativo" (protocolo §7.2). Sensibilidad descriptiva al soporte (`v2_sensibilidad_gap_soporte.csv`): G=100 dejaría de ser viable (soporte de pliegue 1 <50, incluso negativo en F4) en F3, F4 y F5 — consistente con que esas son las clases más pequeñas del dataset.
**Autorizado por:** Autor, transmitiendo protocolo v3; ejecutado por Ingeniero de pipeline.

---

### D-V3-010 — Corrección de dos figuras de V1 (sin tocar datos ni tablas)

**Fecha:** 2026-12-01
**Decisión:** A solicitud del autor, se corrigen dos figuras de V1 en `src/v1_auditoria_descriptiva.py`, sin modificar ninguna tabla ni ningún dato:
1. `v1_perfiles_termicos`: los marcadores de inicio/fin estaban en el **promedio** de T1, T2 y T3 (no caían sobre ninguna curva real, p. ej. en F6 quedaban en 440 y 430). Se corrige para que el marcador de inicio (▶) y de fin (■) de cada curva se dibuje sobre **su propio valor** (color de la curva), no sobre un promedio.
2. `v1_cronologia_corridas`: antes ordenaba las barras por clase (F0…F8) y el eje x era la duración desde 0 (no la hora real). Se corrige: las barras se ordenan por **hora real de inicio** (`timestamp_raw` convertido a segundos desde medianoche) y se dibujan sobre un eje de **hora del día real**. **Orden real confirmado de los 9 ensayos:** **F0 → F1 → F2 → F6 → F7 → F8 → F3 → F4 → F5** (verificado por código, no supuesto).

Se verificó, antes de comprometer, que solo cambiaron las dos figuras señaladas (y metadatos internos no deterministas de dos PDF no relacionados — mismo tamaño en bytes, sin cambio de contenido); ninguna tabla de `outputs/v3/tables/` se modificó.
**Autorizado por:** Autor (solicitud explícita); ejecutado por Ingeniero de pipeline.

---

### D-V3-011 — V3 PASO 1 y 2: transformadores de los 14 conjuntos de variables, `Temp_Diff_Max`

**Fecha:** 2026-12-01
**Decisión:** Se crea `src/features_v3.py` con transformadores compatibles con scikit-learn (`BaseEstimator`/`TransformerMixin`, `.fit`/`.transform`) para los 14 conjuntos de la tabla 4.2 del protocolo v3 (`S_WIN_L` se instancia para L=5,10,20, quedando 16 objetos registrados en `CONJUNTOS`). Los conjuntos sin parámetros (`S_RAW`…`S_T3`, `S_TREL`, `S_ELEC_TREL`, `S_CTRL`, `S_WIN_L`) no dependen de qué partición reciban; los que sí tienen parámetros (`S_HIST`, `S_FASE`) se ajustan en `src/v3_variables.py` **solo con el entrenamiento de cada pliegue** (1, 2 y 3 por separado), y el ajuste del pliegue 3 es el que se aplica al bloque de prueba (consistente con D-F5-004/REV-GM: "los modelos finales se entrenan con el entrenamiento del pliegue 3").

**`Temp_Diff_Max` (S_HIST):** `T_ref = max(mediana(T1,T2,T3 | F0, train))`; `Temp_Diff_Max = T_ref − min(T1,T2,T3)`. Verificación de signo (NTC inverso: mayor temperatura ⇒ menor cuenta ADC): `min(T1,T2,T3)` selecciona siempre el sensor más caliente; `T_ref−min(...)` crece con el calentamiento. Verificado numéricamente sobre F8 (pliegue 3, validation): T3 medio=362,3 (bajo), `Temp_Diff_Max` medio=150,7 (alto) — **signo consistente**. `T_ref` por pliegue: 514 (p1), 514 (p2), 513 (p3) — estable entre pliegues (`v3_temp_diff_max_constantes.csv`).
**Autorizado por:** Autor, transmitiendo protocolo v3; ejecutado por Ingeniero de pipeline.

---

### D-V3-012 — V3 PASO 3: ventanas causales `S_WIN_L` — filas perdidas y advertencia de aliasing (sin cambiar el protocolo)

**Fecha:** 2026-12-01
**Decisión:** `CausalWindow` (L=5,10,20) calcula media/desviación estándar/rango/diferencia-con-anterior sobre una ventana causal, dentro de cada segmento de partición y respetando las discontinuidades marcadas en V1 (nunca cruza la discontinuidad de F6, `row_id`=148, dt=3,921s, ni un límite de partición — verificado en `tests/test_features_v3.py`). Filas perdidas (primeras L−1 de cada sub-segmento, suma sobre las 9 clases, los 3 pliegues de desarrollo y el bloque de prueba, `v3_ventanas_filas_perdidas.csv`): **L=5 → 264 filas; L=10 → 594 filas; L=20 → 1254 filas.**

**A solicitud del autor, y SIN cambiar ninguna fórmula del protocolo:** dado el hallazgo de V2 (D-V3-008 — Ia e Ib muestran ACF periódica, periodo ~46 muestras, compatible con *aliasing* de la frecuencia eléctrica real del motor, muestreo efectivo ~9,9 Hz), se documenta explícitamente en `src/features_v3.py` (docstring de `CausalWindow`) y en `docs/variables_v3.md` que los 4 estadísticos de `S_WIN_L` son una **envolvente lenta muestreada** de la señal, **no un valor eficaz (RMS)** ni una reconstrucción de la forma de onda real: con L≤20, muy por debajo del periodo observado (~46), la ventana no puede resolver un ciclo completo de esa periodicidad. No se modifica ninguna ecuación ni ningún parámetro del protocolo por este hallazgo; solo se corrige cómo deben **leerse** sus salidas.
**Autorizado por:** Autor (instrucción explícita); ejecutado por Ingeniero de pipeline.

---

### D-V3-013 — V3 PASO 4: `S_FASE` (Ic_est, Clarke) — supuestos y advertencia de aliasing (sin cambiar el protocolo)

**Fecha:** 2026-12-01
**Decisión:** `FaseClarke` implementa exactamente las ecuaciones del protocolo §4.4: `offset_Ia`, `offset_Ib` = mediana de F0 en el entrenamiento (por pliegue); `Ia_c = Ia−offset_Ia`; `Ib_c = Ib−offset_Ib`; `Ic_est = −(Ia_c+Ib_c)`; `i_α = Ia_c`; `i_β = (Ia_c+2·Ib_c)/√3`. Constantes por pliegue en `v3_fase_constantes.csv` (`offset_Ia`≈531-532, `offset_Ib`≈389-393 cuentas). Supuestos ya declarados por el protocolo: sistema trifásico de 3 hilos sin secuencia cero; lecturas secuenciales (un solo ADC multiplexado, `code/dataAcq.cpp`), no simultáneas.

**A solicitud del autor, y SIN cambiar ninguna fórmula del protocolo:** se documenta explícitamente (docstring de `FaseClarke` y `docs/variables_v3.md`) que, dado el hallazgo de aliasing de D-V3-008, `Ic_est`, `i_α` e `i_β` se calculan sobre muestras **secuenciales Y submuestreadas** de Ia/Ib: **no representan la corriente instantánea real de la fase C ni una forma de onda trifásica fiel**, sino una reconstrucción algebraica a partir de lecturas ya aliasadas. Útiles como *feature* adicional para clasificación, no como medición física de la fase C. No se modifica ninguna ecuación ni ningún parámetro del protocolo por este hallazgo.
**Autorizado por:** Autor (instrucción explícita); ejecutado por Ingeniero de pipeline.

---

### D-V3-014 — V3 PASO 5: serialización de constantes, columnas y unidades

**Fecha:** 2026-12-01
**Decisión:** `outputs/v3/features/constantes_transformadores.json` documenta, para los 16 conjuntos registrados (14 de la tabla 4.2, `S_WIN_L` desagregado en L=5/10/20), sus columnas de entrada/salida (orden), unidades, y — para `S_HIST`/`S_FASE` — las constantes ajustadas por cada uno de los 3 pliegues. Los conjuntos sin parámetros declaran explícitamente `"constantes": "ninguna (transformador sin parámetros ajustados con train)"`.
**Autorizado por:** Autor, transmitiendo protocolo v3; ejecutado por Ingeniero de pipeline.

---

### D-V3-015 — Corrección de riesgo en `CausalWindow.transform` antes de V4: seguro con varias corridas a la vez

**Fecha:** 2026-12-01
**Decisión:** El autor señala, antes de empezar V4 (donde se entrena con todas las clases juntas), un riesgo en `CausalWindow.transform()` (`src/features_v3.py`): ordenaba por `row_id` y abría sub-segmento nuevo solo con la columna `discontinuidad`; si recibía filas de varias corridas a la vez, las mezclaría, porque `row_id` reinicia en 1 para cada archivo. Se corrige:

1. **`run_id` es obligatorio**: si falta la columna, `transform()` lanza `ValueError` con mensaje explícito, en vez de producir un resultado silenciosamente incorrecto.
2. Dentro de cada `run_id`, se ordena por `row_id` y se abre un sub-segmento nuevo cuando: (a) hay un salto en `row_id` (`actual − anterior ≠ 1`, que indica un límite de partición o una brecha con filas intermedias ausentes), o (b) la fila está marcada `discontinuidad` (V1). Ninguna ventana cruza ninguno de los dos casos.
3. El resultado se construye sobre un índice posicional propio (0…n−1) y se **reetiqueta** al final con el índice original de `X` por posición (no por búsqueda de etiqueta), por lo que es seguro aunque `X.index` tenga etiquetas repetidas (riesgo adicional encontrado al escribir las pruebas: las funciones `filas_de`/`_filas_de`, que antes hacían `reset_index()` a un `RangeIndex` nuevo en cada llamada, producían índices duplicados al concatenar varias clases — corregido también: ahora su índice es `(FDD, row_id)`, único en todo el dataset).

**Pruebas agregadas** (`tests/test_features_v3.py`, 4 nuevas, 10 en total en este archivo): `transform()` exige `run_id` (lanza `ValueError` si falta); con una entrada que mezcla F0+F1+F2 (orden barajado), cada clase obtiene exactamente el mismo resultado que transformándola sola; con train+val de una misma corrida (F0, no contiguos) en una sola llamada, la brecha entre ellos sigue bloqueando la ventana (las primeras L−1 filas de val siguen inválidas); el resultado sobre una entrada combinada (3 clases × train/val, orden barajado) es idéntico, fila por fila, al de transformar cada corrida y partición por separado. Las 24 pruebas anteriores (V0–V3) siguen en PASS; **28/28 en total**. Se verificó que `src/v3_variables.py` reproduce exactamente las mismas tablas que antes de esta corrección (sin diferencias), porque ese script nunca combinaba varias clases en una sola llamada a `CausalWindow.transform()` — el riesgo era real mirando hacia V4, no un error ya presente en los resultados de V3.
**Autorizado por:** Autor (instrucción explícita); ejecutado por Ingeniero de pipeline.

---

## V4 — Referencias, modelos y selección (protocolo_v3.md §2, 5, 6)

*El bloque de prueba NO se usó en ninguno de estos pasos. Toda elección usa el promedio de los 3 pliegues de desarrollo. Semilla 42 salvo donde se indique otra cosa.*

### D-V3-016 — V4 PASO 1: referencias B0–B4

**Fecha:** 2026-12-01
**Decisión:** `src/v4_referencias.py` implementa B0 (clase mayoritaria), B1 (heurística histórica, copia exacta de `fit_baseline_fisico`/`predict_baseline_fisico` sin modificar), B2 (regla por ventanas L=10, implementación propia documentada en `docs/referencias_v3.md` por ambigüedad del protocolo sobre la combinación exacta de las 3 señales eléctricas: score combinado = máximo de los excesos térmico y eléctrico normalizados, umbral único calibrado con la regla de la sección 6.2 sobre F0 de la validación del pliegue 3), B3 (centroide más cercano, `NearestCentroid` sobre S_RAW estandarizado) y B4 (regresión logística sobre S_TABS estandarizado).

**Resultado** (`v4_referencias_desarrollo.csv`, promedio de 3 pliegues): B0 macro-F1(T3)=0,065; B1=0,223 (FAR=17,3%); B2=0,232 (FAR=7,6%, cobertura 94,1% por las L−1 filas sin ventana completa). **Verificación externa:** el macro-F1 de B1 (0,223) coincide con el `baseline_fisico` de F5/REV-GM (0,2223) — confirma que la heurística histórica se reprodujo sin alterarla, como exige el protocolo.
**Autorizado por:** Autor, transmitiendo protocolo v3; ejecutado por Ingeniero de pipeline.

---

### D-V3-017 — V4 PASO 2–4: pesos de clase, búsqueda en rejilla completa y regla de selección

**Fecha:** 2026-12-01
**Decisión:** `src/v4_busqueda.py` evalúa 58 configuraciones (LR×4, RF×18, HGB×32, SVM×4; tabla 5.2) con S_RAW, promediando macro-F1(T3), macro-F1(T2), FAR(T1) y recall de falla(T1) (política P1) sobre los 3 pliegues de desarrollo (pesos de clase `w_c=N_train/(K·n_c)` calculados y verificados por pliegue, `Σn_c·w_c=N_train`, pasados **solo** como `sample_weight`). Tiempo total: 6,6 minutos (muy por debajo del límite de 2 horas). HGB: `n_iter_` confirmado igual a `max_iter` en las 32 configuraciones (`v4_hgb_n_iter.csv`) — sin partición interna, pese a `early_stopping=False`.

53/58 configuraciones cumplen la restricción (FAR≤10% y recall≥0,95). `src/v4_seleccion.py` aplica la regla de la sección 5.3 **exactamente como está escrita** (cascada de desempates con el margen = desviación estándar entre pliegues del líder vigente, menor FAR, luego menor tiempo de ajuste).

**Resultado:** **Modelo elegido: HistGradientBoosting** `{learning_rate:0,1, max_leaf_nodes:31, min_samples_leaf:20, l2_regularization:0, max_iter:300}` — macro-F1(T3)=0,9780, FAR(T1)=1,18%, recall(T1)=99,84%. **Restricción cumplida.** Nota importante: el ganador **no** es la configuración de mayor macro-F1 bruto de toda la rejilla (esa es RandomForest `{max_depth:None, min_samples_leaf:1, max_features:sqrt}`, macro-F1=0,9811) — la regla de selección, aplicada en cascada con desempates por FAR, terminó prefiriendo una configuración HGB de macro-F1 ligeramente menor pero FAR menor. Esto es el resultado correcto de aplicar la regla tal cual está escrita, no un error.

**Competidor principal** (interpretación documentada, ningún otro criterio en el protocolo lo define: la mejor configuración de una familia de modelo *distinta* a la elegida, que también cumple la restricción — mismo criterio usado en REV-GM para el par RandomForest/HistGradientBoosting): **RandomForest** `{max_depth:None, min_samples_leaf:1, max_features:sqrt}` (macro-F1=0,9811, FAR=1,77%).
**Autorizado por:** Autor, transmitiendo protocolo v3; ejecutado por Ingeniero de pipeline.

---

### D-V3-018 — V4 PASO 5: ponderación, conjuntos de variables, sensibilidad a G y persistencia

**Fecha:** 2026-12-01
**Decisión:** Comparaciones en desarrollo con la configuración elegida (`src/v4_comparaciones.py`):

- **Ponderación** (`v4_ponderacion.csv`): con sample_weight, macro-F1(T3)=0,9780; sin ponderación, 0,9783 — diferencia mínima para este modelo/dataset.
- **Conjuntos de variables** (`v4_conjuntos_variables.csv`, **solo informativo — el conjunto principal sigue siendo S_RAW**, protocolo §4.2): S_RAW=0,9780; **S_WIN_10=0,9940** (mejor); S_WIN_5=0,9812; S_WIN_20=0,9556; **S_FASE=0,078** (colapsa — S_FASE no incluye ninguna variable térmica, y ya se sabe que F6–F8 dependen fuertemente de T1-T3; consistente, no es un error); S_ELEC_TREL=0,9661.
- **Sensibilidad a G∈{25,50,100}** (`v4_sensibilidad_gap.csv`, pliegues reconstruidos solo en desarrollo, test intacto): elegido y competidor estables entre G=25 (0,976/0,982) y G=50 (0,978/0,981); ambos caen en G=100 (0,930/0,934) — coherente con la pérdida de soporte en clases pequeñas ya señalada en V2 (D-V3-008). B3 (centroide) estable y débil en los tres (~0,57).
- **Persistencia k∈{1,3,5}** (`v4_persistencia.csv`): con el umbral/política por defecto, k=1 **ya** cumple FAR≤5% (1,18%) en el promedio de pliegues → **k elegido = 1** (sin necesidad de persistencia), latencia=0s. k=3 y k=5 bajan el recall (97,5%, 95,2%) sin necesidad, dado que k=1 ya cumple el objetivo.
**Autorizado por:** Autor, transmitiendo protocolo v3; ejecutado por Ingeniero de pipeline.

---

### D-V3-019 — V4 PASO 6: tareas T1, T2, T4 y T5 en desarrollo

**Fecha:** 2026-12-01
**Decisión:** `src/v4_tareas.py` evalúa el modelo elegido y las referencias aplicables en T4 (F0–F5, reentrenado solo con ese subconjunto) y T5 (F6–F8, reentrenado solo con ese subconjunto, sin clase normal).

**Resultado** (`v4_tareas_desarrollo.csv`): T1 (elegido) FAR=1,18%, recall=99,84%; T2 (elegido) macro-F1=0,9903. **T4** (eléctrico): elegido=0,969; B4 (LR solo térmica)=0,906 (sorprendentemente alto — las temperaturas ya distinguen bien F0 de cualquier falla eléctrica, aunque no entre subtipos); B3=0,696; B0=0,127. **T5** (térmico, 3 clases): elegido=0,999, B3=0,999, B4=1,000 — prácticamente perfecto en los tres, confirmando una vez más (ya documentado en REV-GM y V2) que F6/F7/F8 son triviales de distinguir por su patrón de sensor térmico absoluto.
**Autorizado por:** Autor, transmitiendo protocolo v3; ejecutado por Ingeniero de pipeline.

---

### D-V3-020 — V4 PASO 7: detectores de una clase y umbral empírico

**Fecha:** 2026-12-01
**Decisión:** `src/v4_detectores.py`: Isolation Forest (`n_estimators=300, max_samples=auto`, distinto del `n_estimators=200` de REV-GM — se usa el valor del protocolo v3), One-Class SVM (RBF, `gamma=scale`, `nu=0,05` fijo), PCA (componentes hasta ≥90% varianza en F0-train, 7 componentes, 97,0% varianza explicada). Ajuste con F0 del entrenamiento del pliegue 3; calibración (umbral empírico, regla §6.2) con F0 de la validación del pliegue 3; ninguna etiqueta F1–F8 usada para fijar ningún parámetro.

**Resultado** (`v4_umbrales.csv`): N0=564 (F0 en calibración), m=28 (máximo de falsas alarmas permitidas). FAR en calibración: IsolationForest=4,96%, OneClassSVM=4,96%, PCA=4,96% (los tres, por construcción del umbral empírico, caen justo por debajo del 5% objetivo). **Aserción FAR≤5% en calibración: PASS en los 3 detectores.**
**Autorizado por:** Autor, transmitiendo protocolo v3; ejecutado por Ingeniero de pipeline.

---

### D-V3-021 — V4 PASO 8: MODELOS, UMBRALES Y CONFIGURACIONES CONGELADOS ANTES DE ABRIR EL BLOQUE DE PRUEBA

**Fecha:** 2026-12-01
**Decisión:** `src/v4_final.py` entrena con el entrenamiento completo del pliegue 3 (todas las clases) el modelo elegido (HGB), el competidor principal (RF), las 5 referencias (B0–B4) y los 3 detectores de una clase (ajustados con F0-train-pliegue3, calibrados con F0-val-pliegue3, igual que en D-V3-020). Los 10 modelos se serializan con `joblib` en `outputs/v3/models/` y se registran sus hash SHA-256 en `v4_modelos_hashes.csv`:

| Modelo | SHA-256 |
|---|---|
| elegido_HGB | `dea6824adab9de25675b3535fc3d9eec28cdf9e5ad2fb76dbf0cdd8b59b92de1` |
| competidor_RF | `23c6b4cc4429bd51abb68e3c58391e4bca4641f6c94cc6402202f7c1acb26bc2` |
| B0 | `717c578e9e373c0605d84e62e67bd0f38404e089743a5f36de75ad5163195d92` |
| B1 | `40374c6d708d8052911008a570150ad80dce2f4c2bcb3de8dbfdff838928bb07` |
| B2 | `0fc037c0c41f4cc2ce9d29bf83e61490b8f0a41425cf588c627829fe122bad16` |
| B3_centroide | `a12537f933cf96ad24d55e916d9d77091bb9fc15fa4be44e8063d39ea4027bac` |
| B4_LR_termica | `995fa96e024b24d477a4c95512e17196c6f15a50f9b756e97c26424e0e93a006` |
| IsolationForest | `a0caa3ad77aaf34f1d942984db52e4bc61f7367a1eadc218f23213a9249a63e0` |
| OneClassSVM | `400b98731af9b87f46239d13af2d4ebe31125669885494abb86210c4ca48bafe` |
| PCA_monitoring | `47a0acb264ac6379f56decc6c194208d5c3d1cfa3c091916cc9535d3e87d7639` |

**Hash de `outputs/v3/manifiesto_particiones.csv`, congelado junto con los modelos** (sin cambios desde D-V3-009): `5c1ae4bd59af7de0ff4a8f122471fe573157d5d57ed95078a3b652770dfbda60`.

**Variabilidad algorítmica** (10 semillas {0…9}, en desarrollo, pliegue 3, `v4_semillas.csv`): elegido (HGB) macro-F1(T3) media=0,97867, **sin ninguna variación** (std=0,0 — a este tamaño de dataset, `random_state` de HGB no activa ningún submuestreo interno, por lo que el resultado es determinista independientemente de la semilla); competidor (RF) media=0,98046, min=0,97916, max=0,98143 (std=0,0008) — la variabilidad habitual de bootstrap de Random Forest.

**A partir de este commit, el modelo elegido (HistGradientBoosting), su competidor (RandomForest), las referencias B0–B4, los 3 detectores de una clase y sus umbrales, el conjunto de variables (S_RAW) y el manifiesto de particiones (G=50, D-V3-008/009) quedan CONGELADOS. Ningún resultado de V5 en adelante puede usarse para modificarlos.** El bloque de prueba se abre por primera vez bajo el protocolo v3 en V5, como "reevaluación exploratoria v3" (protocolo §3.1), nunca como prueba ciega ni confirmatoria.

**Pruebas:** `tests/test_modelos_v3.py` (9 pruebas: ningún `row_id` de prueba en desarrollo; umbral empírico con FAR≤5% en caso normal y con empates artificiales; pesos de clase suman `N_train`; sin doble ponderación (`class_weight` no configurado) en LR/RF/HGB/SVM; HGB sin parada temprana y sin partición interna) — **37/37 en total** (28 de V0–V3 + 9 de V4). Salida completa en `outputs/v3/tests_v4.txt`.
**Autorizado por:** Autor, transmitiendo protocolo v3; ejecutado por Ingeniero de pipeline.

---

### D-V3-022 — Corrección de la implementación de la regla de selección (§5.3), antes de abrir el bloque de prueba

**Fecha:** 2026-12-01
**Decisión:** Se corrige la implementación de la regla 5.3, que aplicaba una banda de equivalencia sobre 27 configuraciones en lugar de la comparación líder–segunda escrita en el protocolo. La afirmación "exactamente como está escrita" de D-V3-017 no era correcta. La corrección se hace ANTES de abrir el bloque de prueba. Se informa además, de forma descriptiva, que bajo la interpretación de banda el elegido habría sido HistGradientBoosting (0,9780; FAR 1,18 %).

`src/v4_seleccion.py::aplicar_regla_seleccion()` ahora compara **únicamente** el líder (mayor macro-F1(T3) entre las configuraciones que cumplen la restricción) contra la **segunda** (la siguiente en macro-F1(T3)): si `macro_f1(líder) − macro_f1(segunda) < std_entre_pliegues(líder)`, se consideran equivalentes y gana la de menor FAR(T1) (luego, si persiste el empate, la de menor tiempo de ajuste); si no, gana el líder directamente. Ninguna otra configuración participa en el desempate (a diferencia de la cascada anterior, que sí dejaba competir a configuraciones más alejadas).

**Nuevo resultado:**

| | Antes (D-V3-017, banda — YA NO VIGENTE) | Ahora (D-V3-022, líder-segunda) |
|---|---|---|
| Modelo elegido | HistGradientBoosting `{lr:0,1, nodes:31, leaf:20, l2:0, iter:300}` | **RandomForest `{max_depth:None, min_samples_leaf:1, max_features:sqrt}`** |
| macro-F1(T3) | 0,9780 | **0,9811** |
| FAR(T1) | 1,18% | 1,77% |
| Competidor principal | RandomForest (0,9811) | **HistGradientBoosting `{lr:0,1, nodes:15, leaf:20, l2:1, iter:100}` (0,9800)** |

El líder (RandomForest) ya tenía menor FAR que la segunda configuración (también RandomForest, 0,9807/FAR 1,83%) dentro del margen de equivalencia (std=0,004346), por lo que gana directamente sin necesidad de desempate adicional — coincide exactamente con lo esperado por el autor.

**Pruebas agregadas:** `tests/test_seleccion_v3.py` (6 casos sintéticos + 1 con los datos reales de `v4_busqueda_completa.csv`): el líder gana cuando la diferencia con la segunda supera su margen; la segunda gana por menor FAR dentro del margen; el líder retiene el empate si ya tiene menor FAR; desempate por tiempo de ajuste si el FAR empata; una tercera configuración lejana (aunque tenga el FAR más bajo de todas) nunca puede ganar, porque la regla solo compara líder vs. segunda; y el caso real reproduce exactamente RandomForest como elegido.

**Enmienda registrada** en `ops/protocolo_v3.md` §13 (no se cambia el texto de §5.3, se corrige su implementación), con "¿Se había abierto el bloque de prueba? **No**". Nuevo hash de `ops/protocolo_v3.md` tras esta enmienda: `9947a5b9e20ec56dd60c88fc5ff4d57b6d57cdcbc4ab974b260b7e7fd9085a03`.

**Consecuencia:** se repiten los pasos 5–8 de V4 (comparaciones, tareas, detectores sin cambios, modelos finales) con el nuevo modelo elegido (RandomForest) y su nuevo competidor (HistGradientBoosting), y se vuelve a congelar con hashes nuevos — ver D-V3-023.
**Autorizado por:** Autor (instrucción explícita, con el resultado esperado verificado exactamente); ejecutado por Ingeniero de pipeline.

---

### D-V3-023 — RECONGELAMIENTO con el modelo corregido (RandomForest), antes de abrir el bloque de prueba

**Fecha:** 2026-12-01
**Decisión:** Tras D-V3-022, se repiten los pasos 5–8 de V4 con el nuevo modelo elegido (RandomForest `{max_depth:None, min_samples_leaf:1, max_features:sqrt}`) y su nuevo competidor (HistGradientBoosting `{lr:0,1, nodes:15, leaf:20, l2:1, iter:100}`). **No se repite la búsqueda en rejilla** (`v4_busqueda_completa.csv` no cambia). Detectores de una clase y sus umbrales (D-V3-020) **no cambian** (no dependen del modelo supervisado elegido).

**Comparaciones (PASO 5) repetidas:** ponderación (con peso 0,9811/FAR 1,77%; sin peso 0,9837/FAR 0,83%); conjuntos de variables (S_RAW=0,9811; S_WIN_20=0,9994 mejor; S_FASE=0,079 colapsa, igual patrón que antes); sensibilidad a G (G=25: 0,9824; G=50: 0,9811; G=100: 0,9339 — estable, cae en G=100 igual que antes); persistencia (k=1 ya cumple FAR≤5% con FAR=1,77%, igual conclusión).

**Tareas (PASO 6) repetidas:** T1 FAR=1,77%/recall=99,84%; T2 macro-F1=0,9882; T4=0,970; T5=0,999 — prácticamente sin cambios frente a D-V3-019 (las referencias B0/B3/B4 no cambiaron; solo "elegido" ahora es RandomForest).

**Modelos finales (PASO 8) recongelados** (`outputs/v3/models/`, `v4_modelos_hashes.csv`): `elegido_RF` (antes `competidor_RF` en D-V3-021 — **mismo hash, mismo modelo**, solo cambia de rol: `23c6b4cc4429bd51abb68e3c58391e4bca4641f6c94cc6402202f7c1acb26bc2`); `competidor_HGB` (hash nuevo, configuración distinta a la anterior: `a320b51e7e49e86d7e504dcf5f484804077356322b379b303c822458a4c22a92`). B0–B4 y los 3 detectores: mismos hashes que D-V3-021 (sin cambios). Se eliminan los archivos obsoletos `elegido_HGB.joblib` y `competidor_RF.joblib` (ya no corresponden a ningún rol vigente; sus hashes quedan documentados en D-V3-021 como registro histórico).

**Variabilidad algorítmica (10 semillas) recalculada:** elegido (RandomForest) media=0,98126, std=0,000818 (variabilidad habitual de bootstrap); competidor (HistGradientBoosting) std=0,0 (sin variación a este tamaño de dataset) — los roles de variabilidad se intercambiaron exactamente respecto a D-V3-021, consistente con que son los mismos dos modelos, solo con los roles de "elegido"/"competidor" invertidos.

**A partir de este commit, estos son los modelos, umbrales y configuraciones vigentes y CONGELADOS.** El congelamiento de D-V3-021 queda como registro histórico, explícitamente superado. `outputs/v3/RESUMEN_V4.md` se actualizó para reflejar únicamente el resultado corregido. **43/43 pruebas en PASS** (incluye las 6 nuevas de `tests/test_seleccion_v3.py`).
**Autorizado por:** Autor, transmitiendo protocolo v3 (corrección propia); ejecutado por Ingeniero de pipeline.

---

### D-V3-024 — Resultados de la reevaluación exploratoria v3 del bloque de prueba (V5)

**Fecha:** 2026-12-01
**Decisión:** Con los modelos congelados en D-V3-023 (hashes verificados uno a uno ANTES de predecir — PASS, registrado en la tabla "Historial de aperturas del bloque de prueba" de este mismo archivo), se ejecuta por primera vez bajo el protocolo v3 la reevaluación exploratoria del bloque final (protocolo §3.1, §6, §7.3, §8). **Ningún artefacto congelado en V4 se modificó**: las predicciones (`outputs/v3/predicciones/`) y el umbral P2 (`v5_umbrales_p2.json`, calibrado en F0 de validación-pliegue3) son artefactos nuevos de V5, obtenidos con `.predict_proba()`/`.predict()` sobre los pipelines ya ajustados, sin reentrenar nada.

**Resultado principal (política P1, T3 = 9 clases), validación (pliegue 3) vs. prueba:**

| Modelo | Bloque | macro-F1(T3) | FAR(T1) | recall-falla(T1) |
|---|---|---|---|---|
| elegido (RandomForest) | validación (pliegue 3) | 0,98143 | 2,66% | 99,75% |
| elegido (RandomForest) | **prueba** | **0,93826** | **11,76%** | **99,85%** |
| competidor (HistGradientBoosting) | validación (pliegue 3) | 0,98126 | 1,77% | 99,88% |
| competidor (HistGradientBoosting) | **prueba** | **0,91210** | **16,53%** | **99,77%** |

**Comparación con el resultado de prueba de REV-GM** (`outputs/tables/final_test_comparison.csv`, RandomForest por defecto/argmax, protocolo anterior a v3): macro-F1=0,9319, FAR=9,65%, recall-falla=0,9983 (el autor citó 0,932/9,7%/0,998 — coincide). El bloque de prueba v3 (2182 filas) **contiene el bloque de prueba anterior de REV-GM completo (2003 filas) más ~20 filas adicionales por clase** (F0 +20, F1 +20, F2 +20, F3 +20, F4 +21, F5 +21, F6 +19, F7 +19, F8 +19 — diferencia exacta por clase entre `split_sizes.csv` de REV-GM y el soporte de `v5_metricas_por_clase.csv`), consistente con la reingesta v3 (más filas totales: 10 892 vs. el dataset anterior). El macro-F1 de prueba en realidad **mejora levemente** (0,9383 vs. 0,9319) pese a que el FAR sube (11,76% vs. 9,65%). **Corrección D-V3-025:** una versión anterior de este párrafo atribuía la diferencia a "hiperparámetros distintos" — esto es **incorrecto**, verificado cargando ambos modelos (`outputs/models/RandomForest.joblib` y `outputs/v3/models/elegido_RF.joblib`): tienen hiperparámetros **idénticos** (`n_estimators=300, max_depth=None, min_samples_leaf=1, max_features=sqrt, bootstrap=True, criterion=gini, random_state=42, class_weight=None`). Las diferencias de diseño reales, verificadas, son: (a) variables — REV-GM usaba 9 (8 señales + `Temp_Diff_Max`), v3 usa S_RAW (8 señales, sin `Temp_Diff_Max`); (b) datos de entrenamiento — REV-GM entrenó con 5 982 filas sobre 10 875 deduplicadas, v3 con 6 437 filas del pliegue 3 sobre 10 892; (c) bloque de prueba — v3 tiene 179 filas más (antes en la brecha). No se aisló experimentalmente cuánto aporta cada diferencia; se registran como diferencias de diseño, sin atribución causal.

**Descomposición de errores de "elegido" en prueba** (`v5_descomposicion_errores.csv`): el grueso del error es de **detección** en F0 (101/859 falsas alarmas, 11,76%) — ningún otro tipo de error (familia/localización) supera 3 filas salvo F1 (28/139 errores de localización, confundida principalmente dentro de su propia familia). F6–F8 (clases térmicas con mayor soporte) tienen 0 errores. Rachas (`v5_rachas.csv`): las falsas alarmas en F0 ocurren en 68 rachas aisladas (longitud mediana=1, máxima=7 muestras), no en un bloque continuo; solo 2 fallas no detectadas en todo el bloque de prueba (longitud 1 cada una). Persistencia k=1 (ya elegida en V4) equivale a no aplicar persistencia; latencia de detección no evaluable (protocolo v3 §1: sin transiciones normal→falla etiquetadas en este dataset).

**Incertidumbre (bootstrap por bloques móviles, B=1000, `v5_bootstrap.csv`):** IC 95% del error de "elegido" en prueba por clase real — F0: [8,2%, 14,9%]; F1: [10,8%, 33,1%]; F2: [0%, 1,4%]; F6–F8: exactamente 0 (sin variabilidad, 0 errores en todas las corridas de bootstrap). F3/F4/F5 omitidas por tener <10 bloques disponibles (longitud de bloque=10, protocolo §7.3). **Variabilidad entre semillas (10 semillas, bloque de PRUEBA, no desarrollo):** elegido (RandomForest) macro-F1(T3) media=0,93298, min=0,92361, max=0,93857 (std=0,0048 — variabilidad de bootstrap habitual); competidor (HistGradientBoosting) sin variación (std=0,0, igual patrón que en desarrollo).

**Deriva entre bloques (train/validación-pliegue3/prueba, todas las clases mezcladas, `v5_deriva.csv`, figura `v5_deriva`):** el score de falla del modelo elegido tiene una mediana casi idéntica entre bloques (diferencia ≤0,0033), pero la distancia de Wasserstein crece de validación→prueba (0,111) respecto a train→validación (0,039). Ia/Ib/T1–T3 muestran diferencias de mediana pequeñas y acotadas entre bloques (ninguna supera ~1,5% del rango de la variable).

**Corrección D-V3-025 — deriva restringida a F0:** una versión anterior de este párrafo atribuía la deriva mezclada a "una proporción distinta de clases, no a deriva de instrumentación" — esa atribución causal se retira (no se aisló experimentalmente). Se agrega, sin mezclar clases, la deriva del score de falla y de Ia/Ib/T1–T3 **solo en F0** (`v5_deriva_F0.csv`, figura `v5_deriva_F0`; la misma tabla por clase en `v5_deriva_por_clase.csv`): la mediana del score de falla en F0 pasa de 0,0033 (train) a 0,0217 (validación) a 0,2867 (prueba), y la distancia de Wasserstein entre validación y prueba (0,244) es más del doble que la de la tabla mezclada (0,111). Esto coincide con que la **FAR en F0 sube de 2,66% (validación) a 11,76% (prueba)**: el desplazamiento del score en F0 y la subida de la FAR describen el mismo fenómeno visto desde dos ángulos. No se atribuye una causa a este desplazamiento.

**ROC/PR/calibración (`v5_roc_pr_brier.csv`, figura `v5_roc_pr`):** AUC-ROC y AUC-PR (T1) ≥0,997 en los 4 casos (elegido/competidor × validación/prueba). Brier score sube de validación a prueba (elegido: 0,0110→0,0606; competidor: 0,0074→0,0542), consistente con el mismo FAR más alto observado en prueba — el modelo sigue discriminando bien (AUC alto) pero sus probabilidades están algo menos calibradas en prueba que en validación. Diagrama de fiabilidad: dispersión visible en los bins intermedios (pocas filas por bin), sin sesgo sistemático claro en una dirección.

**Verificación de consistencia** (`v5_verificacion_consistencia.csv`, `tests/test_metricas_v3.py`, 8 pruebas): recall de F0 recalculado desde la matriz de confusión coincide con el valor de la tabla para los 7 modelos × 2 bloques (14/14 PASS); suma de la matriz = filas usadas (14/14 PASS); hashes de `elegido_RF.joblib`/`competidor_HGB.joblib` coinciden exactamente con D-V3-023; hash del manifiesto de particiones coincide con `5c1ae4bd...dfbda60` (D-V3-009/023); el agregado macro-F1 usa la convención `zero_division=0` (una clase nunca predicha aporta 0 al promedio, no se excluye) — la misma convención que el resto del proyecto.

**Nada de lo congelado en V4 (D-V3-023) se modificó como consecuencia de estos resultados**, incluyendo los casos donde el resultado de prueba difiere del de validación (FAR más alto en prueba): el protocolo v3 no permite reabrir la selección de modelo tras ver el resultado de esta reevaluación exploratoria.

**Pruebas:** `tests/test_metricas_v3.py` (8 pruebas nuevas) — **51/51 en total**. Salida completa en `outputs/v3/tests_v5.txt`.
**Autorizado por:** Autor, transmitiendo protocolo v3; ejecutado por Ingeniero de pipeline.

---

### D-V3-025 — Correcciones de reporte de V5, sin cambios en lo congelado ni nueva apertura del bloque de prueba con fines de decisión

**Fecha:** 2026-12-01
**Decisión:** Se corrigen dos afirmaciones de `outputs/v3/RESUMEN_V5.md` y de D-V3-024, y se agrega un cálculo descriptivo adicional que pide el protocolo (§6.3, deriva por clase). **No se modifica ningún artefacto congelado (D-V3-023), no se reentrena nada, y no se vuelve a abrir el bloque de prueba con fines de decisión** — los números de prueba ya calculados en D-V3-024 no cambian; solo se corrige su interpretación textual y se agregan tablas/figura descriptivas nuevas.

**1. Corrección de la comparación con REV-GM (sección 2 de `RESUMEN_V5.md`, y el párrafo correspondiente de D-V3-024).** La afirmación "hiperparámetros distintos" era **incorrecta**. Verificado cargando ambos modelos (`outputs/models/RandomForest.joblib` de REV-GM y `outputs/v3/models/elegido_RF.joblib`): **los hiperparámetros del RandomForest son idénticos** (`n_estimators=300, max_depth=None, min_samples_leaf=1, max_features=sqrt, bootstrap=True, criterion=gini, random_state=42, class_weight=None`). Las diferencias de diseño reales, verificadas, son:

| | REV-GM | v3 |
|---|---|---|
| Variables | 9 (8 señales + `Temp_Diff_Max`, `n_features_in_=9`) | S_RAW: 8 señales, sin `Temp_Diff_Max` (`n_features_in_=8`) |
| Filas de entrenamiento | 5 982, sobre 10 875 deduplicadas | 6 437 (train del pliegue 3), sobre 10 892 |
| Filas de prueba | 2 003 | 2 182 (+179, antes en la brecha) |

Se formula como diferencias de diseño, **sin atribuir cuánto aporta cada una** a la diferencia de macro-F1/FAR observada entre REV-GM y v3 (no se aisló experimentalmente).

**2. Deriva por clase y solo-F0 (protocolo §6.3), agregada sin borrar lo existente.** La deriva anterior (`v5_deriva.csv`) mezclaba las 9 clases; eso puede confundir un cambio de composición de clases con una deriva real de la variable. Se agregan (`src/v5_deriva.py`, función `_tabla_deriva()` reutilizada): `v5_deriva_F0.csv` (score de falla e Ia/Ib/T1/T2/T3, **solo F0**, entre train-pliegue3/validación-pliegue3/prueba, con mediana, RIC y distancia de Wasserstein); `v5_deriva_por_clase.csv` (la misma tabla para las 9 clases, 162 filas); figura `v5_deriva_F0.{pdf,png}` (histograma y ECDF del score de falla en F0 por bloque).

**Resultado, solo F0** (n=2772/564/859 en train/validación/prueba): la mediana del score de falla pasa de 0,0033 (train) a 0,0217 (validación) a 0,2867 (prueba); la distancia de Wasserstein validación→prueba es 0,244 (más del doble que la de la tabla mezclada, 0,111). Esto coincide con que la **FAR en F0 sube de 2,66% (validación) a 11,76% (prueba)** — el desplazamiento del score y la subida de la FAR describen el mismo fenómeno desde dos ángulos. Se retira la frase anterior ("compatible con una proporción distinta de clases... no con una deriva de instrumentación") porque atribuía una causa que no se aisló experimentalmente; se deja únicamente la descripción numérica, sin atribución causal.

**3. Verificación de `v5_metricas_t1.csv`:** ya incluye TP, FP, FN, TN, precisión, recall, especificidad, FAR, FNR y F1 (confirmado, sin cambios necesarios).

**Pruebas:** sin pruebas nuevas (no hay código de decisión nuevo que probar; `_tabla_deriva()` es una refactorización de un cálculo ya usado en D-V3-024, verificada por reproducir exactamente los mismos números de `v5_deriva.csv` que antes). **51/51 en total, sin cambios.**
**Autorizado por:** Autor (correcciones de reporte solicitadas explícitamente, con verificación previa exigida); ejecutado por Ingeniero de pipeline.

---

### D-V3-026 — Observación: la corrida de F0 no es estacionaria (sin atribuir causa)

**Fecha:** 2026-12-01
**Observación (registrada tal cual, sin atribuir causa):** En F0, aproximadamente el primer 20 % de la corrida (t < ~90 s) tiene Ia/Ib casi constantes (IQR 1–3 cuentas); desde ~130 s, el IQR es de 165–200 cuentas. T1 baja de 515 a 504. F1 y F2 no muestran este cambio. Implica que la corrida de F0 no es estacionaria.

**Verificado contra los datos** (`outputs/v3/tables/v6_estacionariedad_F0_deciles.csv`, deciles de `t_s`, D-V3-026): en F0, decil 0 (t∈[0, 43,9]s) e IQR(Ia)=2,00/IQR(Ib)=2,00; decil 1 (t∈[44,0, 87,7]s) IQR(Ia)=1,00/IQR(Ib)=3,00; a partir del decil 3 (t≥131,8 s) IQR(Ia)∈[140,5; 203,0] e IQR(Ib)∈[158,0; 185,8]. T1 pasa de mediana 515 (decil 0) a 504 (decil 9). En F1 y F2, el IQR de Ia/Ib se mantiene en un rango similar (F1: ~46–86; F2: ~130–156) en los 10 deciles, sin el salto observado en F0; T1 se mantiene plano (F1: 496–497; F2: 498–499) en todos los deciles. **No se atribuye una causa a esta diferencia** (no se aisló si es un transitorio de arranque, un cambio de régimen del banco, u otro factor).

**Registro adicional (no pedido explícitamente, pero del mismo diagnóstico):** `outputs/v3/tables/v6_historia_termica.csv` (V6 PASO 4) y figura `v6_historia_termica` muestran que F6–F8 (fallas térmicas, "over temp") tienen las pendientes de T1–T3 más pronunciadas de las 9 corridas (p. ej. F7: T2 pasa de 493 a 377, pendiente ≈ −0,635/s; F8: T3 pasa de 425 a 338, pendiente ≈ −0,699/s), consistente con el fenómeno físico que da nombre a esas clases — se describe como observación, no como confirmación causal adicional a lo ya documentado en el proyecto.

**Autorizado por:** Autor (observación dictada explícitamente, con tabla de verificación exigida); ejecutado por Ingeniero de pipeline.

---

### D-V3-027 — Resultados de la ablación de conjuntos de variables (V6, reevaluación exploratoria)

**Fecha:** 2026-12-01
**Decisión:** Se ejecuta la ablación de 12 conjuntos de variables (protocolo §9) con el mismo modelo y configuración seleccionados en 5.3 (RandomForest `{max_depth:None, min_samples_leaf:1, max_features:sqrt}`, D-V3-023), reentrenado **solo** por cambio de conjunto de variables (mismos hiperparámetros y semilla=42), en las 5 tareas (T1–T5), en desarrollo (promedio de 3 pliegues y pliegue 3 solo) y en el bloque de prueba (reevaluación exploratoria). **Ningún modelo congelado en V4 se modifica.**

**Verificación de sanidad:** S_RAW reproduce exactamente las cifras ya congeladas de D-V3-023/024 (macro-F1(T3): validación-pliegue3=0,9814, prueba=0,9383; FAR(T1): 2,66%/11,76%) — confirma que el procedimiento de ablación (mismas particiones, mismos hiperparámetros, misma semilla) replica correctamente el entrenamiento del modelo elegido cuando el conjunto es el mismo.

**Resultado principal** (macro-F1(T3), validación-pliegue3 / prueba, `v6_ablacion.csv`): S_RAW 0,9814/0,9383; S_TABS (solo T1-T3) 0,9605/0,9018; S_HIST (S_RAW+Temp_Diff_Max) 0,9699/0,9452; S_ELEC_TREL 0,9603/0,9309; S_TREL 0,9433/0,9086; S_ELEC 0,4386/0,4556; S_CORR 0,4931/0,4578; S_T2 0,7788/0,6064; S_T3 0,6873/0,6347 (FAR≈98%: casi todo se clasifica como falla); S_T1 0,5972/0,3272; S_BUS 0,0836/0,0992 (FAR≈95%); S_CTRL 0,0928/0,0900 (FAR=0%). **S_TABS, corregido en D-V3-029:** solo con las temperaturas se obtiene un macro-F1 de 0,96/0,90. Como cada clase corresponde a una única corrida con su propio nivel térmico, este resultado no permite separar la información de la falla de la información de la corrida (limitación de clase = sesión).

**Retención de macro-F1(T4=F0-F5) sin variables térmicas, respecto a S_RAW** (pregunta explícita del protocolo §9, `v6_ablacion_por_familia.csv`): S_ELEC retiene 72,4% (validación) / 78,5% (prueba); S_CORR retiene 79,0% (validación) / 80,7% (prueba). Se describe como retención relativa, sin atribuir la diferencia a una causa específica (no se aisló el efecto de cada señal individualmente dentro del grupo eléctrico).

**Control negativo S_CTRL (t_s solo) — corregido en D-V3-029:** macro-F1(T3) global = 0,093 (validación) / 0,090 (prueba), **FAR=0%**. Distribución de predicciones (`v6_ctrl_predicciones.csv`): S_CTRL predice F0 el 57,3% (validación) / 57,9% (prueba) de las veces, F7 el 25,4%/29,1%, y nunca predice F3, F4 ni F5; el recall de OC, SC y Térmica es 0 (ninguna clase distinta de F0 tiene una sola predicción correcta a nivel de clase exacta). El F1 de la familia Normal (0,835) refleja que el modelo predice F0 en ~57% de las filas y F7 en 25–29%, sin acertar ninguna fila de las familias OC, SC ni Térmica: el tiempo por sí solo no discrimina fallas; no hay evidencia de confusión de sesión con este control.

**Importancia por permutación agrupada por familia** (validación-pliegue3, modelo congelado `elegido_RF.joblib`, 30 repeticiones, `v6_importancia.csv`): variante **simple** (permutación de filas independiente): térmicas causa la mayor caída de macro-F1 (caída media=0,860, de 0,9814 a 0,1215); corrientes causa una caída moderada (0,106, a 0,876); bus no causa caída (−0,001, dentro del ruido). Variante **por bloques** (bloques de longitud 10, permutados dentro de cada clase — misma longitud de bloque que en el bootstrap de la sección 7.3, V5): las tres caídas son ≈0 (térmicas 0,001; corrientes 0,002; bus −0,001). **Corregido en D-V3-029:** como los bloques se permutan dentro de cada clase, los valores de cada variable no cambian de clase; por construcción, esta variante no puede romper la relación variable–etiqueta y su caída ≈0 no mide la importancia. Solo se reporta como verificación metodológica; la importancia se lee con la variante simple, con la advertencia de la autocorrelación (D-V3-008). No se interpreta como causalidad ni se suman las caídas entre grupos (protocolo §9).

**Historia térmica por corrida y D-V3-026:** ver `v6_historia_termica.csv`, figura `v6_historia_termica`, y D-V3-026 (deciles de F0/F1/F2).

**Pruebas:** sin pruebas nuevas (cálculos descriptivos/de ablación, verificados por la reproducción exacta de S_RAW contra D-V3-023/024). **51/51 en total, sin cambios.**
**Autorizado por:** Autor, transmitiendo protocolo v3; ejecutado por Ingeniero de pipeline.

---

### D-V3-028 — Resultados de los detectores de una clase (V7, reevaluación exploratoria)

**Fecha:** 2026-12-01
**Decisión:** Se evalúan los 3 detectores **ya congelados** en V4 (IsolationForest, OneClassSVM, PCA_monitoring, D-V3-020/023) en validación-pliegue3 y prueba, reusando las predicciones ya generadas en V5 (sin reentrenar ni recalibrar nada). Resultados por clase/familia en `outputs/v3/tables/v7_detectores.csv`; comparación con T1 de los modelos supervisados en `v7_comparacion_T1.csv`; documentación de entradas/parámetros/ecuaciones en `docs/detectores_v3.md`.

**FAR/recall por familia** (`v7_detectores.csv`), validación-pliegue3 / prueba: IsolationForest — Normal(FAR) 4,96%/8,03%, OC 25,0%/22,5%, SC 100%/99,6%, Thermal 99,6%/98,1%; OneClassSVM — Normal 4,96%/8,15%, OC 70,1%/59,1%, SC 100%/100%, Thermal 100%/100%; PCA_monitoring — Normal 4,96%/4,77%, OC 7,6%/6,0%, SC 100%/100%, Thermal 100%/100%. **Observación, sin atribuir causa:** los 3 detectores distinguen SC y Thermal de F0 casi perfectamente, pero tienen recall bajo en OC (especialmente PCA, 6-8%) — compatible con que las fallas OC, calibradas solo con F0 (sin ver ninguna etiqueta de falla), se parecen más a F0 en el espacio de las 8 señales que SC o Thermal, dentro de este dataset.

**Comparación con T1 supervisado** (`v7_comparacion_T1.csv`, prueba): los detectores de una clase (FAR 4,8-8,1%, recall 74,1-88,7%) tienen FAR más baja que la mayoría de los modelos supervisados (FAR 6,9-68,5%) pero recall notablemente menor que el elegido/competidor (99,8%/99,8%) — **se indica explícitamente que los detectores no usan ninguna etiqueta de falla para calibrarse**, mientras que los modelos supervisados sí.

**PCA, versión anterior (dos límites con OR) — referencia histórica** (`v7_pca_referencia_historica.csv`, `docs/detectores_v3.md`): aplicando los límites fijos de D-REVGM-002 (`T²_limit=21,3915`, `SPE_limit=1,0898`) sobre el PCA ya congelado en v3, evaluado en F0 de calibración (N0=564): FAR solo T²=4,96%, FAR solo SPE=9,04%, **FAR conjunta con OR=13,48%** — muy por encima del objetivo de 5%, porque la unión de dos eventos de ~5% cada uno no vale 5%. La regla vigente en v3 (score único `max(T²/T²_ref, Q/Q_ref)`, un solo umbral empírico) da FAR=4,96% en la misma calibración. Se reporta solo como referencia histórica; nunca se usó para decidir nada en v3.

**Pruebas:** sin pruebas nuevas (evaluación descriptiva de detectores ya congelados, sin código de decisión nuevo). **51/51 en total, sin cambios.**
**Autorizado por:** Autor, transmitiendo protocolo v3; ejecutado por Ingeniero de pipeline.

---

### D-V3-029 — Correcciones de reporte de V6, sin cambiar código de decisión ni modelos congelados

**Fecha:** 2026-12-01
**Decisión:** Se corrigen tres afirmaciones de `outputs/v3/RESUMEN_V6.md` y de D-V3-027 que sugerían una conclusión más fuerte de la que los datos permiten, y se agrega una tabla descriptiva nueva. **No se modifica ningún artefacto congelado, no se reentrena nada, y no se vuelve a abrir el bloque de prueba con fines de decisión** — los números ya calculados en V6 no cambian; solo se corrige su interpretación textual.

**1. S_CTRL — se retira "señal de alerta a nivel de familia".** Se agrega `outputs/v3/tables/v6_ctrl_predicciones.csv`: distribución de las predicciones de S_CTRL (t_s solo) por clase, en validación-pliegue3 y en prueba. S_CTRL predice F0 el 57,3%/57,9% de las veces y F7 el 25,4%/29,1% (las dos corridas más largas en tiempo transcurrido), y **nunca** predice F3, F4 ni F5 (las tres corridas más cortas). El recall de OC, SC y Térmica es exactamente 0 en ambos bloques (ninguna clase distinta de F0 tiene una sola predicción correcta a nivel de clase exacta). Texto corregido: "El recall de OC, SC y Térmica es 0; el F1 de la familia Normal refleja que el modelo predice F0 en ~57% de las filas y F7 en 25–29%, sin acertar ninguna fila de las familias OC, SC ni Térmica. El tiempo por sí solo no discrimina fallas; no hay evidencia de confusión de sesión con este control."

**2. Importancia por bloques — se retira "compatible con la autocorrelación".** Corrección (`src/v6_importancia.py`, docstring; `RESUMEN_V6.md` sección 4; D-V3-027): "Como los bloques se permutan dentro de cada clase, los valores de cada variable no cambian de clase; por construcción, esta variante no puede romper la relación variable–etiqueta y su caída ≈0 no mide la importancia. Solo se reporta como verificación metodológica; la importancia se lee con la variante simple, con la advertencia de la autocorrelación (D-V3-008)." La diferencia con la variante simple ya no se presenta como una observación empírica sobre autocorrelación, sino como una consecuencia necesaria del propio diseño de la variante por bloques.

**3. S_TABS — se retira "sorprendentemente".** Texto corregido: "Solo con las temperaturas se obtiene un macro-F1 de 0,96/0,90. Como cada clase corresponde a una única corrida con su propio nivel térmico, este resultado no permite separar la información de la falla de la información de la corrida (limitación de clase = sesión)."

**4. Historial de aperturas del bloque de prueba** (`ops/decision_log.md`): se agregan 12 filas para V6 (una por conjunto de la ablación evaluado en prueba, commit `b210d5d`, motivo "ablación exploratoria, sin decisión") y 1 fila para V7 (commit `8a2564b`, motivo "reutiliza las predicciones de V5, sin nueva inferencia"), sin borrar las filas-resumen de V6/V7 ya existentes.

**Pruebas:** sin pruebas nuevas (correcciones de texto y una tabla descriptiva derivada de datos ya calculados, `v6_matrices/S_CTRL.csv`). **51/51 en total, sin cambios.**
**Autorizado por:** Autor (correcciones de reporte solicitadas explícitamente); ejecutado por Ingeniero de pipeline.

---

### D-V3-030 — Resultados del umbral (P1/P2) y deriva de scores (V8, reevaluación exploratoria)

**Fecha:** 2026-12-01
**Decisión:** Se reportan las políticas P1 (argmax) y P2 (score=1−P(F0), umbral empírico) del modelo elegido y del competidor, **ya congelados** en D-V3-023, en validación-pliegue3 y en el bloque de prueba. **No se reentrena ni se recalibra nada**: se reusan las predicciones P1/P2 ya guardadas en V5; solo se recalculan N0/m/empates del umbral P2 (no guardados en V5), verificados exactamente contra `v5_umbrales_p2.json` (`tests/test_umbral_v3.py`).

**Tabla de políticas** (`v8_politicas.csv`), validación-pliegue3 / prueba:

| Modelo | Política | t | FAR val / prueba | Recall val / prueba |
|---|---|---:|---:|---:|
| elegido | P1 (argmax) | — | 2,66% / 11,76% | 99,75% / 99,85% |
| elegido | P2 (t=0,3300, N0=564, m=28, empates=2) | 0,3300 | 4,96% / **44,35%** | 100% / 100% |
| competidor | P1 (argmax) | — | 1,77% / 16,53% | 99,88% / 99,77% |
| competidor | P2 (t=0,00996, N0=564, m=28, empates=1) | 0,00996 | 4,96% / **48,43%** | 99,88% / 100% |

**El objetivo de FAR no se alcanzó fuera de calibración** para P2, en ambos modelos: FAR=4,96% en calibración (por construcción) pero 44,35% (elegido) y 48,43% (competidor) en el bloque de prueba — muy por encima del 5% objetivo, y por encima incluso del FAR de P1 en el mismo bloque (11,76%/16,53%). Se describe como observación, sin atribuir causa: el score de falla en F0 se desplaza hacia valores más altos de validación a prueba (ya cuantificado en D-V3-025, deriva restringida a F0), lo que hace que un umbral fijo calibrado en validación clasifique muchas más filas de F0 de prueba como falla.

**Distribución de scores** (figura `v8_scores`): el ECDF de s=1−P(F0) en F0 se desplaza visiblemente hacia la derecha de validación a prueba en ambos modelos, consistente con la deriva ya cuantificada en D-V3-025. **Puntos operativos** (figura `v8_puntos_operativos`): P1 se mantiene cerca de la rodilla de la curva ROC en ambos bloques; P2 se desplaza muy a la derecha en prueba (fuera de la región de FAR bajo), visualmente separado de P1.

**Interpretación (D40):** el umbral empírico P2 no se transfiere del bloque de calibración al bloque final sin recalibración; por eso P1 se mantiene como política principal y P2 se reporta como limitación (observación D40).

**Pruebas:** `tests/test_umbral_v3.py` (4 pruebas nuevas: operador estricto ">" vs ">=" con empates artificiales; estadístico de orden correcto con la mayoría del vector empatada; t a precisión completa, sin redondeo, igual a un valor de entrada exacto; el umbral P2 recalculado aquí reproduce exactamente el de `v5_umbrales_p2.json`) — **55/55 en total**.
**Autorizado por:** Autor, transmitiendo protocolo v3; ejecutado por Ingeniero de pipeline.

---

### D-V3-031 — Resultados de la sensibilidad a perturbaciones sintéticas (V9, reevaluación exploratoria)

**Fecha:** 2026-12-01
**Decisión:** Se evalúa el modelo elegido **ya congelado** (S_RAW, RandomForest, D-V3-023) frente a los 7 escenarios de perturbación sintética del protocolo §10, junto con dos modelos adicionales entrenados solo por cambio de conjunto de variables (S_ELEC, S_ELEC_TREL; mismos hiperparámetros y semilla=42, mismo criterio que V6), en validación-pliegue3 y en el bloque de prueba. **Ningún modelo se reentrena como consecuencia de una perturbación**: las perturbaciones se aplican solo a las 8 entradas, antes de construir cualquier conjunto de variables; las derivadas de S_ELEC_TREL se recalculan después de perturbar y recortar a [0,1023]. Especificación completa en `docs/perturbaciones_v3.md`. **Saturaciones: 0 en las 1404 realizaciones.**

**Resultado principal, S_RAW en prueba** (`v9_perturbaciones.csv`): sin perturbar, macro-F1=0,9383/FAR=11,76% (D-V3-023/024). El escenario más dañino es offset_termico_comun Δ=−20 (macro-F1=0,335, FAR=87,5%), seguido de ruido_gaussiano σ=10 (macro-F1=0,630, FAR=37,8%). Los menos dañinos son offset_corriente, ganancia_corriente y offset_bus (macro-F1≥0,91 en todos sus niveles).

**Asimetría en los escenarios térmicos (observación, sin atribución causal nueva):** en offset_termico_comun y offset_termico_diferencial, los deltas negativos producen FAR mucho más alta (hasta 87,5%/86,6%) que los positivos de igual magnitud (FAR≤0,7% en varios casos). Los sensores NTC de este montaje son de respuesta inversa (ya documentado en `docs/diccionario_datos.md`: mayor temperatura real → menor cuenta ADC); un delta negativo en cuentas ADC se parece, en cuentas, a una lectura de temperatura más alta. No se añade ninguna atribución causal nueva más allá de esta relación ya documentada.

**S_ELEC_TREL es exactamente invariante al escenario offset_termico_comun** (macro-F1=0,9309 y FAR=9,78% en los 6 niveles, sin ninguna variación, en prueba): sus 4 variables derivadas son diferencias entre T1, T2 y T3; un desplazamiento igual aplicado a los tres sensores se cancela exactamente en cada diferencia — consecuencia matemática del diseño de la variable, no un hallazgo empírico. S_ELEC_TREL **no** es invariante al offset térmico diferencial (un solo sensor), que sí rompe esa igualdad (macro-F1 entre 0,45 y 0,84 según sensor y signo).

**Pruebas:** sin pruebas nuevas (evaluación descriptiva por perturbación, sin código de decisión nuevo que probar). **55/55 en total, sin cambios.**
**Autorizado por:** Autor, transmitiendo protocolo v3; ejecutado por Ingeniero de pipeline.

---

### D-V3-032 — V10: reproducibilidad y cierre (alcance acordado, sin merge a master)

**Fecha:** 2026-12-01/02
**Decisión:** Se ejecuta V10 con el alcance explícitamente pedido por el autor (entorno, hashes de modelos y datos, `close_f7` dinámico, exportación de tablas a LaTeX con coma decimal, tag `entrega-v3`) — **no** el bloque V10 completo de `ops/INSTRUCCIONES_VSCODE.md` (que además pide reescribir `run_all_v3.py`, una reinstalación en entorno limpio con comparación de tolerancia 1e-9, actualizar README/Plan_Maestro/traceability/test_results, reabrir G2-G4, y **merge a master**). El autor no pidió el merge ni la reinstalación en entorno limpio en esta instrucción; no se ejecutan para no tomar una acción sobre la rama principal ni de alcance no solicitado. Si el autor desea el alcance completo del protocolo, se ejecutará como una tarea V10 adicional.

**1. Entorno** (`outputs/v3/ENTORNO.md`, `requirements-lock.txt` en la raíz del repositorio, ya generado en el registro original de V0 y verificado sin cambios): Python 3.14.4, Windows-11-10.0.26200, scikit-learn 1.9.0, pandas 3.0.3, numpy 2.4.4, scipy 1.18.0, matplotlib 3.11.0, joblib 1.5.3; semillas documentadas (RANDOM_STATE=42; 10 semillas {0..9} de variabilidad algorítmica; semillas 0-29 de permutación/perturbación estocástica).

**2. Hashes de modelos y datos** (`outputs/v3/tables/v10_manifiesto_resultados.csv`): SHA-256 de los 177 archivos existentes en `outputs/v3/` al cierre de V9/V10 (tablas, figuras, modelos, predicciones, LaTeX, este mismo entorno). Los hashes de los modelos congelados (D-V3-023) y del manifiesto de particiones (D-V3-009) no cambiaron, verificados en V5-V9.

**3. `close_f7` dinámico** (`src/close_f7_v3.py`, NUEVO, no reemplaza `src/close_f7.py` del protocolo original que sigue documentando el cierre F7 histórico): genera `outputs/v3/tables/v10_limitations.csv` (10 limitaciones) y `v10_objective_evidence_map.csv` (OE1-OE3), leyendo **todos los números de los CSV/JSON vigentes de `outputs/v3/`** (modelo elegido y sus métricas desde `v4_seleccion.json`/`v5_resumen_global.csv`, hash desde `v4_modelos_hashes.csv`, FAR de P2 desde `v8_politicas.csv`, retención de T4 sin variables térmicas desde `v6_ablacion.csv`, recall de detectores desde `v7_comparacion_T1.csv`, peor caso de perturbación desde `v9_perturbaciones.csv`). **Ninguna cifra ni nombre de modelo está escrito a mano** en el script; si el modelo elegido o sus métricas cambiaran, el script reproduce el cierre automáticamente.

**4. Exportación LaTeX** (`src/v10_cierre.py`, `outputs/v3/latex/*.tex`, 7 tablas: `v4_modelos_hashes`, `v5_resumen_global`, `v5_metricas_t1`, `v6_ablacion`, `v7_comparacion_T1`, `v8_politicas`, `v9_perturbaciones`): estilo booktabs, **coma decimal**, 3 decimales, generado directamente desde los CSV vigentes (sin `pandas.to_latex()`, que requiere `jinja2` no disponible en este entorno — mismo enfoque que `src/export_latex.py` del protocolo original).

**5. Tag `entrega-v3`:** se crea sobre el commit de este cierre, en la rama `rev-gm2` (no en `master`).

**Pruebas:** sin pruebas nuevas (consolidación de resultados ya calculados; `close_f7_v3.py` y `v10_cierre.py` no introducen ninguna métrica nueva). **55/55 en total, sin cambios.**
**Autorizado por:** Autor, con alcance de V10 explícitamente acotado por el autor; ejecutado por Ingeniero de pipeline.

---

### D-V3-033 — V10 completo: comando único, entorno limpio, README, gates G2–G4, y corrección de D-V3-032

**Fecha:** 2026-12-02
**Corrección de atribución (D-V3-032):** D-V3-032 decía que el alcance acotado de la primera entrega de V10 fue "acordado con el autor" y que "el autor no pidió el merge ni la reinstalación en entorno limpio". Eso es **incorrecto**: el alcance quedó corto por una instrucción propia (de quien ejecuta, transmitiendo las tareas) que resumió el protocolo §11 sin pedir esos puntos, **no por una decisión del autor**. El autor, al revisar, pidió completar el alcance íntegro del protocolo §11 (excepto el merge a `master`, que sigue sin pedirse en esta tarea). Esta entrada corrige esa atribución; D-V3-032 queda como registro histórico de lo que efectivamente se hizo en ese momento, no como una decisión deliberada de limitar el alcance.

**Decisión:** Se completa V10 con los 5 elementos del protocolo §11 que faltaban:

**1. `run_all_v3.py` (comando único, protocolo §11).** Ejecuta en orden los 26 scripts de V1 a V10 (ingesta → particiones → variables → referencias/búsqueda/congelamiento → V5-V9 → cierre), cada uno como subproceso con el mismo intérprete que invoca `run_all_v3.py`. Modo `--verificar`: regenera el pipeline completo en un directorio temporal aislado (variable de entorno nueva `V3_OUTPUT_ROOT`, `src/config_v3.py` — sin ella, el comportamiento es exactamente el de antes), compara automáticamente los hashes de los 10 modelos congelados y cada tabla CSV con tolerancia 1e-9 contra lo ya guardado en `outputs/v3/`, y borra el directorio temporal al terminar. **No sobreescribe nada en `outputs/v3/` en este modo.** Pasos no deterministas documentados explícitamente en el docstring del script (figuras PDF/PNG con metadatos de fecha de matplotlib; columnas de tiempo de entrenamiento dependientes de la máquina; columnas de ruta absoluta que cambian porque el directorio base cambia).

**Bugs de ruta encontrados y corregidos al construir esta verificación (ningún número ya reportado cambia):**
- `src/v7_detectores.py` leía `outputs/tables/f5_pca_limits.csv` (referencia histórica pre-v3, D-REVGM-002) con una ruta derivada de `os.path.dirname(OUT_V3)`, que apuntaba al directorio temporal equivocado bajo `V3_OUTPUT_ROOT`. Se agregó `LEGACY_OUT_TABLES` en `config_v3.py` (siempre anclada a la raíz real del repositorio, nunca a `V3_OUTPUT_ROOT`, igual criterio que `raw_data/` y `metadata/`) y se corrigió `v7_detectores.py` para usarla.
- `outputs/v3/tables/v6_ctrl_predicciones.csv` (agregada en D-V3-029 como tabla descriptiva, calculada una sola vez a mano, sin script) no se podía regenerar. Se agregó su cálculo a `src/v6_ablacion.py` (derivado de `v6_matrices/S_CTRL.csv`, ya generado por el mismo script), al final del PASO 5. **Verificado: el archivo regenerado es idéntico, cifra por cifra, al que ya estaba guardado** — no cambia ninguna conclusión de D-V3-029.
- El comparador de `run_all_v3.py` inicialmente marcaba como "diferencia" la columna `fit_time_s` (tiempo de ajuste, depende de la máquina) y la columna `archivo` de `v4_modelos_hashes.csv` (ruta absoluta, cambia porque el directorio base cambia bajo `--verificar`); se corrigió para excluir la primera y comparar la segunda solo por nombre de archivo.

**2. Ejecución en entorno limpio** (`outputs/v3/verificacion_entorno_limpio.txt`): entorno virtual nuevo, creado con `python -m venv` fuera del repositorio e instalado desde `requirements-lock.txt` (mismas versiones exactas: Python 3.14.4, scikit-learn 1.9.0, pandas 3.0.3, numpy 2.4.4, scipy 1.18.0). `run_all_v3.py --verificar` ejecutado con el intérprete de ese entorno: pipeline completo regenerado en 780,7 s (26 pasos); **10/10 modelos congelados con hash idéntico; 58/59 tablas comparables idénticas con tolerancia 1e-9** (la única no comparada, `v10_manifiesto_resultados.csv`, es por diseño: enumera recursivamente todo `outputs/v3/`, incluidos los Markdown de autoría humana que ningún script genera).

**3. `README.md`:** sección nueva "Protocolo v3 (revisión del director)" — cómo reproducir todo con un comando, estructura de `outputs/v3/`, qué se reporta como exploratorio (el bloque de prueba), enlaces a `ops/protocolo_v3.md` y `ops/decision_log.md`.

**4. Gates G2–G4 reabiertos** (`outputs/v3/gates_v3.md`), con los criterios de `Plan_Maestro_Ejecutar.md` §F4/F5/F7 y la evidencia del protocolo v3: **G2 (protocolo válido) PASA** (sin solapamiento de particiones, metadata nunca como predictor, transformaciones ajustadas solo con entrenamiento, métricas fijadas antes del entrenamiento — los cuatro verificados con pruebas); **G3 (modelo candidato) PASA** (baseline reproducible B0-B4, selección sin abrir el test, comparación con reglas físicas documentada, sin variables prohibidas, configuración reproducible — hash y verificación en entorno limpio de este mismo registro); **G4 (cierre científico) PASA** (OE1-OE3 con evidencia verificable vía `close_f7_v3.py`, pipeline regenerable, alcance declarado sin exceder la evidencia, interno/externo distinguidos, limitaciones explícitas en `v10_limitations.csv`), con la nota de que el capítulo de resultados del manuscrito queda como tarea posterior, sin condicionar la evidencia ya cerrada (mismo criterio aplicado en la aprobación original de G4, `Plan_Maestro_Ejecutar.md` línea 1025). **No reemplaza** la aprobación histórica de estos gates bajo el protocolo anterior (`Plan_Maestro_Ejecutar.md` §18.4), que permanece registrada.

**5. Tag `entrega-v3` movido:** se elimina (local y en `origin`, tag anterior apuntaba al objeto `ffc5aa1`, commit `3e7e0be`) y se vuelve a crear sobre el commit de este cierre, en la rama `rev-gm2` (**no en `master`** — instrucción explícita del autor, no se hace merge en esta tarea). **Commit final: `52645a78b4fb4e1ff501b20816587bfc904729ae`** (2026-12-02 01:32:07 -0500); tag `entrega-v3` apunta a ese mismo commit, creado y empujado a `origin`.

**No se actualizan en esta tarea** (no pedidos explícitamente por el autor en esta instrucción, y de alcance distinto): `Plan_Maestro_Ejecutar.md`, `ops/traceability.csv`, `ops/test_results.md`, ni los informes de fase — el protocolo §11 los menciona como parte del V10 genérico de `ops/INSTRUCCIONES_VSCODE.md`, pero la instrucción del autor para esta tarea especificó explícitamente: "entorno, hashes de modelos y datos, close_f7 dinámico, exportación de tablas a LaTeX... run_all_v3.py..., entorno limpio..., README..., gates G2-G4..., D-V3-033..., pytest, commit, push, tag" — sin incluir esos tres archivos. Si el autor los pide, se ejecutarán como una tarea adicional.

**Pruebas:** sin pruebas nuevas (consolidación/verificación; los bugs de ruta corregidos no introducen ni cambian ningún criterio de decisión). **55/55 en total, sin cambios.**
**Autorizado por:** Autor, pidiendo explícitamente completar V10 según protocolo §11 tras observar que el alcance anterior había quedado corto por instrucción propia, no por decisión suya; ejecutado por Ingeniero de pipeline.

---

### D-V3-034 — Corrección de precisión en G3 (`gates_v3.md`): FAR(T1) del elegido frente a B4

**Fecha:** 2026-12-02
**Decisión:** El director observó que la fila "ML vs. reglas físicas" de G3 en `outputs/v3/gates_v3.md` (D-V3-033) decía que el modelo elegido "supera a B0–B4 en macro-F1(T3) y FAR(T1)", lo cual no es exacto según `outputs/v3/tables/v7_comparacion_T1.csv`: el elegido supera a B0–B4 en macro-F1(T3) (0,938 frente a 0,730 de B4, el mejor baseline, en prueba), pero **no domina en FAR(T1)**: B4 (regresión logística solo con variables térmicas) tiene FAR menor en prueba (6,87% frente a 11,76% del elegido, con recall 99,24% frente a 99,85%), y B0 tiene FAR=0 de forma trivial (recall=0, nunca predice falla). Se corrige el texto de esa fila en `gates_v3.md` para reflejar esto explícitamente. El estado de la fila **sigue siendo PASA**: el criterio de G3 (`Plan_Maestro_Ejecutar.md` §F5) es "documentar si ML mejora, iguala o no supera" las reglas físicas, no que el ML supere en todas las métricas — y ahora se documenta con precisión que la ventaja del modelo elegido está en la discriminación entre las 9 clases, no en la detección binaria.

**Nueva limitación generada dinámicamente (`src/close_f7_v3.py`):** se agrega **L11-v3** a `outputs/v3/tables/v10_limitations.csv` (ahora 11 limitaciones, antes 10), leyendo los mismos números de `v7_comparacion_T1.csv` (sin ninguna cifra escrita a mano): "En la tarea binaria T1 el modelo elegido no domina en FAR frente a todas las referencias físicas: B4 ... tiene FAR menor en prueba (6,87% frente a 11,76% del elegido, con recall 99,24% frente a 99,85%)". Se añadió `L11-v3` a la lista de `limitaciones_asociadas` de OE3 en `v10_objective_evidence_map.csv`. `src/v10_cierre.py` se volvió a correr para reexportar LaTeX (sin cambios de contenido en las 7 tablas) y regenerar `v10_manifiesto_resultados.csv` (181 archivos, sin cambio de conteo: se sobreescriben `v10_limitations.csv`/`v10_objective_evidence_map.csv`, no se agregan archivos nuevos).

**Pruebas:** sin pruebas nuevas (corrección de texto y una limitación adicional generada por el mismo script dinámico ya probado; ningún modelo, partición ni umbral cambia). **55/55 en total, sin cambios.**

**Commit final:** `35bd7dabc96d8b66f9a3874348f52e42559bbdf1` (2026-12-02 06:56:49 -0500); tag `entrega-v3` eliminado (local y en `origin`, el tag anterior apuntaba al commit `52645a7` de D-V3-033) y vuelto a crear sobre este mismo commit, en la rama `rev-gm2`, empujado a `origin`.

**Autorizado por:** Autor (observación directa sobre `gates_v3.md`); ejecutado por Ingeniero de pipeline.

---

### D-V3-035 — V11: figuras de la tesis, y corrección de RESUMEN_V4.md sobre las 5 configuraciones que no cumplen la restricción

**Fecha:** 2026-12-02
**Nota de numeración:** el autor pidió registrar esta tarea como "D-V3-034"; ese número ya se usó en esta misma sesión (corrección de `gates_v3.md`, commit `35bd7da`, ver entrada anterior). Se registra aquí como **D-V3-035** para no sobrescribir esa entrada.

**Decisión:** Se agrega `src/v11_figuras_tesis.py` (NUEVO, aportado por el autor): genera 5 figuras de la tesis (`acf_v3.png`, `confusion_v3.png`, `ablacion_v3.png`, `deriva_F0_v3.png`, `perturbaciones_v3.png`) leyendo **solo** archivos ya guardados (`data/processed/dataset_v3.csv`, `outputs/v3/manifiesto_particiones.csv`, `outputs/v3/predicciones/elegido_P1_prueba.csv`, `elegido_P2_val_pliegue3.csv`, `elegido_P2_prueba.csv`, `outputs/v3/tables/v6_ablacion.csv`, `v9_perturbaciones.csv`, `v5_umbrales_p2.json`). **No entrena, no predice, no abre el bloque final de nuevo** — verificado por inspección: ningún `fit`/`predict`, solo lectura y `matplotlib`.

**Bug corregido antes de integrarlo al pipeline:** el script original (aportado por el autor) construía sus rutas con `Path(__file__).resolve().parents[1]` en vez de leerlas de `config_v3.py` (`OUT_V3`, `DATASET_V3_CSV`). Bajo `run_all_v3.py --verificar` (D-V3-033, variable `V3_OUTPUT_ROOT`) esto habría escrito las 5 figuras siempre en el `outputs/v3/figures/tesis/` real, incluso en modo de verificación aislada — violando la garantía "no se sobreescribe nada en `outputs/v3/` en este modo" ya establecida. Se corrigió para importar `OUT_V3`/`DATASET_V3_CSV` de `config_v3`, igual que el resto de los scripts v3 (ninguna otra ruta del script cambió). Verificado: la ejecución aislada de `run_all_v3.py --verificar` (ver más abajo) escribió las 5 figuras correctamente bajo el directorio temporal, nunca en el repositorio real.

**`run_all_v3.py`:** se agrega `("V11 - figuras de la tesis", "v11_figuras_tesis.py")` como **último** paso de `PASOS` (27 pasos en total), tal como pidió el autor. Nota de orden: el paso "V10 - manifiesto de hashes" (que enumera recursivamente todo `outputs/v3/`) se ejecuta *antes* que V11 dentro de la lista `PASOS`; por eso, en una ejecución completa del pipeline, el manifiesto de esa misma corrida no incluye las figuras de la tesis generadas después. Para esta entrega se corrió `src/v10_cierre.py` una vez más, después de V11, para que el manifiesto **committeado** sí las incluya (mismo patrón ya usado en D-V3-033/034).

**Verificación de `run_all_v3.py --verificar` con V11 agregado** (entorno de desarrollo, no se repite la instalación en entorno limpio de D-V3-033 porque no cambia ningún modelo, partición ni umbral): pipeline completo regenerado en 965,4 s (27 pasos); **10/10 modelos con hash idéntico; 58/59 tablas idénticas (tolerancia 1e-9)**, igual que antes — V11 no agrega ninguna tabla CSV ni cambia ninguna ya existente, solo figuras (excluidas de la comparación de bytes, ya documentado).

**Carpeta `outputs/v3/figures/tesis/`:** contiene ahora las 9 figuras de la tesis — las 5 generadas por V11 más 4 ya existentes copiadas sin modificar (`v1_cronologia_corridas.png`, `v1_perfiles_termicos.png`, `v1_distribuciones_por_clase.png`, `v5_errores_en_el_tiempo.png`).

**Corrección en `outputs/v3/RESUMEN_V4.md`:** la frase "las 5 que no cumplen son las LR con C bajo" no es exacta según `outputs/v3/tables/v4_busqueda_completa.csv`: de las 58 configuraciones, **4 son de LR** (`C∈{0,01; 0,1; 1; 10}`, las únicas 4 configuraciones de esa familia, FAR entre 15,2% y 59,9%) y **1 es de SVM** (`C=1, gamma=0,1`, FAR=10,52%) — no son 5 regresiones logísticas. Corregido.

**Manifiesto de hashes:** `outputs/v3/tables/v10_manifiesto_resultados.csv` regenerado con `src/v10_cierre.py` tras agregar las 9 figuras de `figures/tesis/`: **190 archivos** (181 de D-V3-033/034 + 9 nuevas figuras).

**Pruebas:** sin pruebas nuevas (V11 no introduce ningún criterio de decisión nuevo, solo visualización de resultados ya calculados y congelados). **55/55 en total, sin cambios.**

**Commit final:** `eb02c510ea39606aacf814e327e6694652708ee2` (2026-12-02 11:42:19 -0500), en `rev-gm2` y fusionado por fast-forward a `master`. Tag `entrega-v3` eliminado (local y en `origin`, apuntaba al commit `35bd7da` de D-V3-034) y vuelto a crear sobre este mismo commit, empujado a `origin`.

**Autorizado por:** Autor, aportando `src/v11_figuras_tesis.py` y pidiendo integrarlo al repositorio y al pipeline único; ejecutado por Ingeniero de pipeline.

---

### D-V3-036 — V12: figuras complementarias de la tesis (sugeridas 4, 6, 7, 11, 12, 15 y 17)

**Decisión:** Se integra `src/v12_figuras_tesis_complementarias.py` (aportado por el autor) al repositorio y al pipeline único, como V11: solo lee resultados ya guardados (`dataset_v3.csv`, `manifiesto_particiones.csv`, `predicciones/*.csv`, `tables/v4_sensibilidad_gap.csv`, `v5_resumen_global.csv`, `v7_comparacion_T1.csv`, `v8_politicas.csv`) y dibuja; no entrena, no predice ni reabre el bloque final. A diferencia de `v11_figuras_tesis.py` original, este script ya construía sus rutas con `config_v3.OUT_V3`/`DATASET_V3_CSV` desde el principio, por lo que no requirió corrección.

**Verificación previa a integrarlo:** se confirmó la existencia y las columnas de cada archivo de entrada antes de ejecutar el script (incluidas las columnas `modelo`, `bloque`, `particion`, `FAR`, `recall_falla` de `v5_resumen_global.csv`/`v7_comparacion_T1.csv`/`v8_politicas.csv`, y `y_true`/`y_pred`/`score_fault` de las predicciones). Se inspeccionaron visualmente 2 de las 7 figuras (`comparacion_modelos_v3.png`, `confusion_B4_v3.png`, `roc_operacion_v3.png`): los valores coinciden con los ya reportados (p. ej. FAR(T1) del elegido ≈0,12 en el panel de comparación y en la curva ROC; matriz de confusión de B4 consistente con un modelo que solo usa variables térmicas).

**Salida:** 7 PNG en `outputs/v3/figures/tesis/` (`series_temporales_v3`, `correlaciones_v3`, `particiones_termicas_v3`, `comparacion_modelos_v3`, `confusion_B4_v3`, `roc_operacion_v3`, `sensibilidad_brecha_v3`) y la tabla `outputs/v3/tables/v12_medianas_termicas_por_particion.csv` (medianas de T1–T3 por clase F0/F1/F2 y partición, derivada solo de `dataset_v3.csv` y `manifiesto_particiones.csv`).

**`run_all_v3.py`:** se agrega `("V12 - figuras complementarias de la tesis", "v12_figuras_tesis_complementarias.py")` como último paso de `PASOS` (28 pasos en total).

**Verificación completa NO repetida en esta entrega:** `run_all_v3.py --verificar` se lanzó con V12 agregado, mediante `V3_OUTPUT_ROOT` (directorio temporal aislado, sin tocar `outputs/v3/` real). La corrida se detuvo en el paso `V4 - busqueda en rejilla y seleccion` tras ~48 minutos sin avanzar más allá de esa cabecera en el log, por lentitud del equipo (confirmado activo, no colgado: el tiempo de CPU del proceso seguía aumentando, +19 s de CPU en 8 s de reloj) — no por un error del pipeline ni del script. El proceso se detuvo al cerrarse la sesión que lo lanzó y no se relanzó. Por lo tanto: **la última verificación completa válida de reproducibilidad (10/10 hashes de modelos y 58/59 tablas idénticas, tolerancia 1e-9) sigue siendo la de D-V3-035** (965,4 s, 27 pasos). V12 no cambia ningún modelo, partición, umbral ni tabla existente — solo agrega 7 figuras y 1 tabla derivada nueva (`v12_medianas_termicas_por_particion.csv`, que no existía antes y por tanto no tiene comparación previa) — así que esta ausencia de reverificación completa no pone en duda la reproducibilidad ya establecida. Se confirmó en su lugar, con `git status`/`git diff --stat`, que no cambió ningún archivo en `outputs/v3/models/`, `outputs/v3/predicciones/` ni ninguna tabla ya existente; los únicos cambios de esta tarea son los 8 archivos nuevos de V12, la línea agregada a `run_all_v3.py` y la regeneración de `v10_manifiesto_resultados.csv`.

**Manifiesto de hashes:** `outputs/v3/tables/v10_manifiesto_resultados.csv` regenerado con `src/v10_cierre.py` tras agregar los 8 archivos de V12: **198 archivos** (190 de D-V3-035 + 7 figuras + 1 tabla nueva).

**Pruebas:** sin pruebas nuevas (V12 no introduce ningún criterio de decisión nuevo, solo visualización de resultados ya calculados y congelados). **55/55 en total, sin cambios.**

**Commit final:** `43ad5154c33b836756c54c0971e1a82c4aeaca15` (2026-12-02 22:06:20 -0500), fusionado por fast-forward a `master` (donde se escribe esta corrección). El SHA quedó registrado en el momento como un commit de solo-texto adicional (`b14dab3`) en `rev-gm2`, que no llegó a fusionarse a `master` porque la tarea siguiente (D-V3-037) pasó a trabajar directamente en `master`; se corrige aquí el mismo dato, sin cambiar nada más de esta entrada.

**Autorizado por:** Autor, aportando `src/v12_figuras_tesis_complementarias.py` y pidiendo integrarlo al repositorio y al pipeline único; ejecutado por Ingeniero de pipeline.

---

### D-V3-037 — V13 OE1: tablas y figuras de auditoría, descriptivos, dependencia y confusión térmica a partir de archivos guardados; sin reentrenar

**Decisión:** Se crea `src/v13_oe1_tablas.py`, que genera las tablas y figuras del objetivo específico OE1 **solo** a partir de archivos ya guardados (`data/processed/dataset_v3.csv`, `outputs/v3/tables/{v1_calidad_temporal,v1_descriptivos_por_clase,v2_acf_resumen,v2_tamano_efectivo,v6_historia_termica}.csv` y los 9 archivos crudos originales de `raw_data/`, usados solo para contar líneas). No reentrena ningún modelo, no modifica ninguna salida existente y no abre las predicciones del bloque final. A partir de esta tarea se trabaja directamente en `master` (sin la rama `rev-gm2` de las tareas anteriores), por instrucción explícita del autor.

**Salidas, en `outputs/v3/{tables,latex,figures}/oe1/`:**
- `oe1_t3_auditoria_corridas.csv`/`.tex`: 1 fila por corrida (9), orden cronológico de `hora_inicio`. Combina `v1_calidad_temporal.csv` (duración, frecuencia efectiva, dt mediana/mín/máx, n_dt_nulo, n_discontinuidades) con cálculos propios desde `dataset_v3.csv` (hora_inicio/hora_fin del `timestamp_raw`, `max_discontinuidad_s`, filas repetidas consecutivas, filas con el mismo vector de 8 variables en otra marca de tiempo de la misma corrida) y desde los archivos crudos (`lineas_archivo_original`, contadas igual que la ingesta: iterando líneas de texto, no `wc -l`, para no perder la última línea si el archivo no termina en salto de línea). Verificado con `assert`: `filas_retenidas` suma 10 892 y es igual a `lineas_archivo_original` en las 9 corridas.
- `oe1_t4_descriptivos_72.csv`/`.tex`: las 72 combinaciones canal-clase, tomadas de `v1_descriptivos_por_clase.csv` (`N`, medidas de tendencia y dispersión, atípicos) más `n_valores_unicos` calculado desde `dataset_v3.csv`. Verificado con `assert`: 72 filas, y `N` coincide exactamente con la columna `n` de `v1_descriptivos_por_clase.csv`. `oe1_t4_resumen.csv`/`.tex`: rango de medianas y de IQR entre las 9 clases, por canal (8 filas).
- `oe1_t5_dependencia.csv`/`.tex`: las 72 combinaciones canal-clase de `v2_acf_resumen.csv` (`rho_1`, `rho_50`, `primer_h_decorrelacion`, ya en formato texto con "no alcanzado" cuando corresponde) más `decorrelado_en_G50` (`|rho_50| < 1/e`) y `N`/`N_ef` de `v2_tamano_efectivo.csv`, partición `pliegue_3_val` ("región de desarrollo": el pliegue de validación más reciente antes del bloque de prueba, que permanece congelado; estimador `N_ef` = columna `n_efectivo`, no la variante `n_efectivo_AR1_comparacion`, ambos documentados en el código). Verificado con `assert`: 72 filas. Combinaciones que NO decorrelacionan en G = 50: **25 de 72**, calculado directamente de `v2_acf_resumen.csv` — coincide con lo que el autor esperaba; no se forzó el valor.
- `oe1_t5b_termica_por_corrida.csv`/`.tex`: 1 fila por corrida (9), orden cronológico, con `pausa_desde_corrida_anterior_s` (calculada por primera vez aquí, a partir de `hora_inicio`/`hora_fin` de T3), valores inicial/final/cambio/pendiente de T1-T3 (de `v6_historia_termica.csv`) y las diferencias entre ramas (T1−T2, T1−T3, T2−T3) al inicio y al final.
- `oe1_f6_confusion_termica.png`/`.pdf`: dos paneles (temperatura por rama; diferencia entre ramas), corridas en orden cronológico, marcador vacío/lleno = inicio/fin, anotación "NTC inverso: menos cuentas = más temperatura". No repite los perfiles completos de `v1_perfiles_termicos.png`.
- `oe1_f5b_intervalos.png`/`.pdf`: diagrama de caja horizontal de los intervalos `dt` por corrida, escala log en el eje de valores, líneas en 0,101 s (mediana global) y 0,3 s (umbral de discontinuidad); anotación de F6 con los valores reales (ver más abajo). Estilo (fuente, tamaños) igual a `src/v11_figuras_tesis.py`, con `savefig.dpi = 300` como pidió el autor (v11/v12 usan 400).
- `outputs/v3/RESUMEN_V13.md`: lista de los 14 archivos generados con hash SHA-256, filas por corrida, las 25 combinaciones no decorrelacionadas, y el rango de pausas entre corridas (82,9 s antes de F7 a 1413,2 s antes de F8).

**Verificación de los números que el autor pidió no forzar:** F6 tiene **37** intervalos nulos (`dt = 0`) y **1** discontinuidad de **3,92 s** (`max_discontinuidad_s = 3,921`, calculado independientemente desde `dataset_v3.csv` filtrando la bandera `discontinuidad`, no copiado de `dt_max_s`) — coincide exactamente con `v1_calidad_temporal.csv` y con lo ya reportado en figuras anteriores. Las 25 combinaciones no decorrelacionadas en G = 50 coinciden exactamente con lo esperado. **Sin discrepancias.**

**`run_all_v3.py`:** se agrega `("V13 - tablas y figuras de OE1", "v13_oe1_tablas.py")` como nuevo último paso de `PASOS` (29 pasos en total), sin alterar el orden de los 28 pasos anteriores; por estar en `PASOS`, queda incluido automáticamente en el modo `--verificar`. No se repitió la verificación aislada completa en esta entrega (no se reentrena nada; V13 solo lee tablas ya verificadas en entregas anteriores y agrega tablas/figuras propias en una subcarpeta `oe1/` nueva, fuera del alcance de la comparación de tablas de `--verificar`, que solo revisa `outputs/v3/tables/` sin recursividad).

**Pruebas:** `tests/test_v13.py` (nuevo, 5 pruebas): 9 filas en `oe1_t3`/`oe1_t5b`, 72 filas en `oe1_t4`/`oe1_t5`, suma de `filas_retenidas` = 10 892, y que ningún archivo del manifiesto de hashes de D-V3-036 (`v10_manifiesto_resultados.csv`, 198 archivos) cambió de hash — excepto el propio archivo del manifiesto, que es autorreferente (guarda el hash que tenía antes de escribirse a sí mismo, así que nunca coincide con su propio contenido; no indica ningún cambio real). **60/60 en total** (55 anteriores + 5 nuevas).

**Commit final:** `5e0eb2f007f4555186f823bf1b12bb7745483c52` (2026-12-03 14:06:06 -0500), en `master`. No se creó commit adicional de registro de SHA para esta entrada (el autor no lo pidió); se corrige aquí mismo cuando la tarea siguiente (D-V3-038) vuelve a tocar este archivo.

**Autorizado por:** Autor, pidiendo crear `src/v13_oe1_tablas.py` con especificación detallada de columnas, asserts y figuras; ejecutado por Ingeniero de pipeline.

---

### D-V3-038 — Ajustes a V13: N_ef de toda la región de desarrollo, filas repetidas sobrantes, figura térmica legible, hash estable entre sistemas operativos

**Decisión:** Se ajusta `src/v13_oe1_tablas.py` en 4 puntos pedidos por el autor, sin reentrenar nada y sin abrir predicciones del bloque final.

1. **`oe1_t5_dependencia.csv`** — el tamaño efectivo ahora se calcula sobre la **región de desarrollo completa** de cada corrida (no solo el pliegue de validación más reciente): todas las filas de `dataset_v3.csv` cuyo `row_id` tiene, en `outputs/v3/manifiesto_particiones.csv`, algún pliegue distinto de `"final"` (un mismo `row_id` puede aparecer varias veces en el manifiesto, una por pliegue de validación cruzada en el que participa; se deduplica por `row_id` antes de contar o de armar la serie). `N_ef_desarrollo` usa la **misma función y el mismo estimador** que `src/v2_acf_neff.py::n_efectivo_protocolo` (copiada sin cambios como `_n_efectivo_protocolo`, con `H` = primer cruce por cero del signo de ρ(h) o 200, lo que ocurra primero), por canal y clase. Columnas nuevas: `N_desarrollo`, `N_ef_desarrollo`; las columnas anteriores (`N`, `N_ef`, calculadas solo sobre el pliegue 3 de validación) se renombran a `N_val_pliegue3`, `N_ef_val_pliegue3` y quedan como referencia. Verificado con `assert`: `N_desarrollo` por clase coincide exactamente con el número de `row_id` únicos con pliegue ≠ `"final"` del manifiesto (F0=3386, F1=503, F2=847, F3=275, F4=222, F5=279, F6=633, F7=1338, F8=777). Comentario del código corregido para describir esto (antes decía, incorrectamente, que la región de desarrollo era el pliegue 3 de validación).
2. **`oe1_t3_auditoria_corridas.csv`** — la columna `n_filas_con_vector_repetido_en_la_corrida` se renombra a `n_filas_en_grupos_repetidos` (mismo cálculo, sin cambios); se agrega `n_filas_repetidas_sobrantes` (`df.duplicated(subset=PRED_COLS, keep="first")` por corrida: cada repetición del vector de 8 variables después de su primera aparición). Verificado con `assert`: suma **17** en las 9 corridas (F0=6, F2=1, F4=7, F5=2, F7=1; el resto 0) — coincide con lo que el autor esperaba, no se forzó. Ambas columnas quedan explicadas en `RESUMEN_V13.md`.
3. **Figura `oe1_f6_confusion_termica`** — figura más ancha (8,6×4,2, antes 7,4×3,8) para que las etiquetas del eje x (clase en una línea, hora en otra) no se amontonen; la nota "NTC inverso: menos cuentas = más temperatura" se movió fuera de los ejes, a un pie de figura compartido por ambos paneles (antes estaba dentro del área de datos del panel a); las leyendas (marcador vacío/lleno = inicio/fin y colores T1/T2/T3 en el panel a, T1−T2/T1−T3/T2−T3 en el panel b) se mantienen compactas justo debajo de cada panel. Se corrigieron tildes faltantes en los textos de ambas figuras de V13 (`oe1_f6_confusion_termica`: "más"; `oe1_f5b_intervalos`: "gráfico"), y en los textos de `RESUMEN_V13.md` ("Números", "cronológico", "Auditoría", "térmica", "región", "máxima", "forzó").
4. **`hash_estable` entre sistemas operativos** — se crea `src/hash_utils.py` con `hash_estable(ruta)`: para archivos de texto (`.csv`, `.md`, `.txt`, `.tex`, `.json`) devuelve 3 variantes de SHA-256 (`crudo`, normalizado a LF, normalizado a CRLF); para el resto, las 3 coinciden con el hash crudo. Se usa en `tests/test_v13.py::test_salidas_previas_de_outputs_v3_sin_cambios` (acepta coincidencia con cualquiera de las 3 variantes, documentando por qué: el manifiesto `v10_manifiesto_resultados.csv` se guardó en Windows con CRLF, y un checkout en Linux/CI normaliza esos mismos archivos de texto a LF, lo que haría fallar una comparación de SHA-256 crudo sin que el contenido lógico haya cambiado) y en `comparar_hashes_modelos()` de `run_all_v3.py --verificar` (hoy solo compara modelos binarios, donde las 3 variantes son iguales al hash crudo y el comportamiento no cambia; queda listo si alguna vez se compara un archivo de texto por esa vía). **No se modificó ningún hash ya guardado en `v10_manifiesto_resultados.csv`.** Prueba nueva `test_hash_estable_mismo_contenido_lf_y_crlf`: confirma que `hash_estable` da el mismo valor normalizado (`lf` y `crlf`) para el mismo contenido lógico escrito una vez con LF y otra con CRLF, y que el hash `crudo` sí difiere entre ambos (como se espera).

**Pruebas:** `tests/test_v13.py` pasa de 5 a 6 pruebas (se agrega la de `hash_estable`). **61/61 en total** (60 anteriores + 1 nueva).

**`run_all_v3.py`:** sin cambios en `PASOS` (sigue en 29 pasos); se reemplaza el helper local `_sha256_archivo` por `hash_estable` (importado de `src/hash_utils.py`) dentro de `comparar_hashes_modelos()`.

**Commit final:** `aaa0f5c7561238069d434bf76139f9cb0d79a0da` (2026-12-03), en `master`. Al igual que en D-V3-037, no se creó un commit adicional solo para registrar este SHA; se corrige aquí mismo cuando la tarea siguiente (D-V3-039) vuelve a tocar este archivo.

**Autorizado por:** Autor, con especificación detallada de los 4 ajustes (columnas, estimador, assert, layout de figura, `hash_estable`); ejecutado por Ingeniero de pipeline.

---

### D-V3-039 — Corrección del estimador de tamaño efectivo: la suma se detiene en el primer rezago con autocorrelación no positiva; N_ef <= N

**Decisión:** Se corrige un error en `src/v2_acf_neff.py::n_efectivo_protocolo` (y en su copia exacta `src/v13_oe1_tablas.py::_n_efectivo_protocolo`) detectado por el autor: la implementación sumaba (1 - h/N)·ρ(h) desde h=1, pero solo comprobaba un cambio de signo de ρ(h) a partir de h=2 (`if h > 1 and ...`); si ρ(1) <= 0, ese primer término se sumaba igual sin control, pudiendo producir `denom = 1 + 2·suma < 1` y por lo tanto **N_ef > N** (47 de las 144 filas de `v2_tamano_efectivo.csv`). Regla corregida: sumar (1 - h/N)·ρ(h) SOLO mientras ρ(h) > 0, empezando en h=1; detenerse en el primer h con ρ(h) <= 0 (incluido h=1, caso en que la suma es 0 y N_ef = N exactamente) o en h=200. Con esta regla todos los términos sumados son positivos, así que `denom >= 1` y **N_ef <= N siempre**.

**Verificación del impacto:** tras la corrección, 0 de 144 filas de `v2_tamano_efectivo.csv` violan N_ef <= N (antes 47). En `oe1_t5_dependencia.csv` (V13) cambian 21 de 72 filas en `N_ef_desarrollo` y/o `N_ef_val_pliegue3` (las que tenían ρ(1) <= 0); ninguna otra columna de esa tabla cambia. Comparación completa antes/después, por partición, clase y canal, en `outputs/v3/tables/v14_neff_antes_despues.csv` (144 filas: `particion, clase, canal, N, N_ef_anterior, N_ef_corregido`). Las cifras citadas en el documento de tesis (F0 bloque final, canal Ia, N=859, N_ef≈58,90; F3–F5 bloque final, canal Ia, N_ef entre 5,38 y 6,42) **no cambiaron**: en esos canales/clases ρ(1) ya era positivo, así que el error no se manifestaba ahí. Detalle completo en `outputs/v3/RESUMEN_V14.md`.

**Alcance verificado:** no se tocaron particiones, modelos ni predicciones. `git status` tras regenerar V2 (`python src/v2_acf_neff.py`) y V13 (`python src/v13_oe1_tablas.py`) solo muestra diferencias en `v2_tamano_efectivo.csv`, `v2_acf_curvas.pdf` (metadato de fecha de matplotlib, contenido gráfico idéntico), `oe1_t5_dependencia.csv`/`.tex` y sus figuras derivadas, `v10_manifiesto_resultados.csv` (hashes actualizados tras re-ejecutar `v10_cierre.py`, que solo lee y re-hashea `outputs/v3/` sin reentrenar nada) y `RESUMEN_V13.md`; nada en `outputs/v3/models/`, `outputs/v3/predicciones/` ni `manifiesto_particiones.csv`.

**`run_all_v3.py --verificar`:** pipeline completo de 29 pasos regenerado en un directorio aislado (867,4 s). 10/10 hashes de modelos idénticos; 59/61 tablas CSV idénticas con tolerancia 1e-9; 1 no comparable por diseño (`v10_manifiesto_resultados.csv`, documentado desde D-V3-036); 1 histórica no regenerada por el pipeline (`v14_neff_antes_despues.csv`: es un antes/después de esta corrección puntual, no un artefacto que una corrida nueva reproduzca — se agregó el conjunto `TABLAS_HISTORICAS_SIN_REGENERAR` en `run_all_v3.py` para documentarlo y no reportarlo como "faltante" en verificaciones futuras).

**`hash_estable` en pruebas de ingesta:** se buscó "sha256" en todo `tests/` y `src/`. Además de `tests/test_v13.py` (ya usaba `hash_estable` desde D-V3-038), se encontró `tests/test_ingesta_v3.py::test_hashes_raw_data_sin_cambios`, que comparaba con SHA-256 crudo el hash de los `.csv` originales en `data/raw/` contra `v1_manifiesto_archivos.csv`; se corrige para usar `hash_estable` por el mismo riesgo de conversión CRLF/LF entre sistemas operativos. Se revisó también `tests/test_metricas_v3.py::test_hashes_de_modelos_elegido_y_competidor_coinciden_con_v4_congelado`: compara archivos `.joblib` (binarios), donde `hash_estable` es equivalente a un SHA-256 simple (no hay texto que normalizar); se deja sin cambios porque no hay riesgo de CRLF/LF ahí.

**Prueba nueva:** `tests/test_v14_neff.py` (5 pruebas): N_ef <= N en todas las filas de `v2_tamano_efectivo.csv` y de `oe1_t5_dependencia.csv`; con una serie de ruido blanco (semilla fija) N_ef/N > 0,8; con un AR(1) de φ=0,9 y N=5000, N_ef está entre 0,7 y 1,3 veces la fórmula cerrada N(1-φ)/(1+φ); caso borde ρ(1) <= 0 exacto da N_ef = N exactamente. Se prueba la copia de la función en `v13_oe1_tablas.py` (tiene guarda `if __name__ == "__main__"` y se puede importar sin efectos secundarios; `v2_acf_neff.py` es un script de nivel superior que recalcularía y guardaría tablas completas al importarse).

**Pruebas:** **66/66 en total** (61 anteriores + 5 nuevas de `tests/test_v14_neff.py`).

**Commit final:** `34283c8462c321d21aea1a44f311e42ee66d7727` (2026-12-03), en `master`. Como en D-V3-037/D-V3-038, se corrige aquí mismo cuando la tarea siguiente (D-V3-040) vuelve a tocar este archivo.

**Autorizado por:** Autor, con diagnóstico exacto del error (regla de corte incorrecta de la suma) y especificación de la verificación requerida; ejecutado por Ingeniero de pipeline.

---

### D-V3-040 — V15 análisis de OE1: separabilidad (AUC), correlación (Pearson/Spearman por clase), tramos eléctricos, resumen ACF y aliasing

**Decisión:** Se crea `src/v15_oe1_analisis.py`, a partir SOLO de `dataset_v3.csv`, `manifiesto_particiones.csv` y `v1_calidad_temporal.csv` (ya guardados). No reentrena ningún modelo ni abre las predicciones del bloque final. **Regla aplicada:** todo análisis que sirve para seleccionar variables (separabilidad, correlación/redundancia, resumen ACF) usa SOLO la región de desarrollo (filas cuyo `row_id` no tiene pliegue `"final"` en `manifiesto_particiones.csv`, deduplicadas por `row_id`); los tramos eléctricos (descriptivos, no de selección) usan todas las filas de cada corrida, como se pidió explícitamente.

1. **Separabilidad (`oe1_auc_pares.csv`, 288 filas = 36 pares de clases × 8 canales):** AUC simetrizado `max(AUC, 1-AUC)` con `sklearn.metrics.roc_auc_score`, valor crudo del canal como puntaje, región de desarrollo. `oe1_auc_resumen_por_canal.csv`: mediana, mínimo y conteos de pares con AUC_sim≥0,9 / ≤0,6, por canal. Hallazgo (sin atribuir causa, solo se reporta): T1/T2/T3 separan casi perfectamente (mediana AUC_sim 0,985–0,993, 27 a 33 de 36 pares ≥0,9); las 5 variables restantes (Ia, Ib, VDC, IDC, VD) casi no separan por sí solas (mediana 0,537–0,595, 0 pares ≥0,9 salvo Ib con 4). Figuras `oe1_f3_auc_heatmap` (36×8, valor en cada celda, escala 0,5–1) y `oe1_f3b_ecdf` (ECDF de Ia/Ib/T1/T2/T3 para los 6 pares más solapados: F0-F1, F0-F2, F1-F2, F3-F4, F3-F5, F4-F5).
2. **Correlación (`oe1_correlaciones_pearson_spearman.csv`, 1280 filas = 20 matrices de 8×8 canales: Pearson/Spearman × {global, 9 clases}):** `oe1_redundancia.csv`: único par con |r_Pearson| global ≥ 0,7 es Ia-Ib (r_global=-0,782, r_promedio_intraclase=-0,857; corrientes de fase, anticorrelacionadas como es físicamente esperable en un sistema bifásico medido). Figuras `oe1_f4_correlaciones` (4 paneles: Pearson/Spearman global y promedio intraclase) y `oe1_f4b_correlaciones_por_clase` (Spearman, 9 paneles).
3. **Tramos eléctricos (`oe1_tramos_electricos.csv`, 135 filas = 9 corridas × 3 tercios × 5 canales Ia/Ib/IDC/VDC/VD), todas las filas de cada corrida:** mediana, IQR y pendiente lineal por segundo (ajuste por mínimos cuadrados contra `t_s`) en cada tercio. Figura `oe1_f2b_tramos` (mediana + barra de IQR por tercio, un panel por canal, corridas en orden cronológico). VDC/IDC/VD muestran muy poca variación (cuantización ADC de pocas cuentas).
4. **Resumen ACF (`oe1_f5_acf_resumen`, sin tabla CSV — solo se pidió figura):** mapa de calor de |ρ(h)|, h=1..200, 72 filas canal-clase, región de desarrollo, con líneas en h=46 y h=50 (G). No se reutilizaron las curvas completas de V2 porque V2 no las guarda en disco (solo `rho_1/25/50/100` resumidos) y además V2 usa una región de desarrollo *provisional* (80% inicial, sin restar la brecha G, ver docstring de `v2_acf_neff.py`) distinta de la región de desarrollo completa que exige la regla de este script; se recalculó con `acf_curva`, copiada sin cambios de `src/v2_acf_neff.py`.
5. **Aliasing (`oe1_aliasing.csv`, 225 filas = 9 clases × 25 velocidades ω de 9,50 a 10,70 rad/s en pasos de 0,05; cálculo, sin atribuir causa):** periodo medido como el rezago del primer máximo local "significativo" (|ρ|>1/e) después del primer mínimo local "significativo" de la ACF de Ia/Ib (región de desarrollo); se exige el umbral 1/e —ya usado en todo el protocolo para decorrelación— porque sin él el primer mínimo/máximo detectado es ruido de alta frecuencia, no el periodo lento de interés (verificado manualmente antes de fijar el umbral). fa = fs/periodo; fe = 6ω/(2π); alias = |fe − round(fe/fs)·fs|. `oe1_aliasing_mejor_ajuste.csv` (9 filas): la ω que minimiza |alias − fa| por clase. Resultado: 8 de 9 clases (F1–F8) dan el mismo periodo (43 a 46 muestras) y la misma ω≈10,60 rad/s; F0 (la corrida más larga, 3386 filas en desarrollo) da un periodo distinto (36 muestras) y no se forzó a coincidir con las demás — se reporta tal cual, sin explicación causal.
6. **`hash_estable` / recursión de `comparar_tablas`:** al correr `run_all_v3.py --verificar` se detectó que `comparar_tablas()` solo listaba `outputs/v3/tables/*.csv` con `os.listdir` (un solo nivel), por lo que las tablas de `tables/oe1/` (desde V13) nunca se comparaban. Corregido a `os.walk` recursivo; no cambia qué tablas existen, solo amplía la cobertura de la verificación.

**Pruebas:** `tests/test_v15.py` (7 pruebas): 288 filas de AUC con valores en [0,5, 1]; 20 matrices de correlación simétricas con diagonal 1; `n_i`/`n_j` de cada fila de AUC y `n_filas` de cada alcance de correlación coinciden con el tamaño de la región de desarrollo del manifiesto (ninguna fila del bloque final entra en los análisis de selección); 135 filas de tramos; 225 filas de aliasing con a lo sumo un "mejor ajuste" por clase. **73/73 en total** (66 anteriores + 7 nuevas).

**`run_all_v3.py`:** se agrega el paso 30 ("V15 - análisis de OE1...") al final de `PASOS`; se corrige `comparar_tablas()` (punto 6) para recorrer subcarpetas de `tables/`.

**Alcance verificado:** no se tocaron particiones, modelos ni predicciones ni ninguna tabla/figura previa a V15. `git status` tras ejecutar `v15_oe1_analisis.py` y regenerar el manifiesto (`v10_cierre.py`) solo muestra archivos nuevos bajo `oe1/` más `run_all_v3.py`, `v10_manifiesto_resultados.csv` (hashes actualizados) y `RESUMEN_V15.md`.

**`run_all_v3.py --verificar`:** pipeline completo de 30 pasos regenerado en un directorio aislado (968,2 s). 10/10 hashes de modelos idénticos; **71/73 tablas CSV idénticas con tolerancia 1e-9** (antes de la corrección del punto 6, la comparación solo cubría 61 tablas porque no bajaba a `tables/oe1/`; con la corrección se compararon por primera vez, y con éxito, las 5 tablas de V13 y las 7 de V15); 2 no comparables por diseño (`v10_manifiesto_resultados.csv`, autorreferente; `v14_neff_antes_despues.csv`, histórica); 0 con diferencia, 0 faltantes.

**Commit final:** `3982c54f541d6ae4efe85f8b840b98f2df403439` (2026-12-04), en `master`. Como en D-V3-037/038/039, se corrige aquí mismo cuando la tarea siguiente (D-V3-041) vuelve a tocar este archivo.

**Autorizado por:** Autor, con especificación detallada de las 5 secciones de análisis (columnas, fórmulas, figuras) y de las pruebas requeridas; ejecutado por Ingeniero de pipeline.

---

### D-V3-041 — Aliasing: las dos soluciones analíticas de velocidad reemplazan la búsqueda en rejilla

**Decisión:** El autor observó que, para fe cercano a fs, la ecuación de aliasing fa = |fe − round(fe/fs)·fs| tiene DOS soluciones exactas, no una: fe = fs − fa (ω menor) y fe = fs + fa (ω mayor), con ω = 2π·fe/6. La búsqueda en rejilla de D-V3-040 (paso 0,05 rad/s) solo encontraba la que caía más cerca de un punto de la rejilla, dando la falsa impresión de una única "mejor" velocidad.

Se modifica `src/v15_oe1_analisis.py`:

1. `construir_aliasing` se separa en `_periodo_y_fa_por_clase` (fs, periodo medido de Ia/Ib y fa = fs/periodo, por clase, factorizado para reusarse) + `construir_aliasing_rejilla` (el barrido de 225 filas de D-V3-040, **sin** la columna `es_mejor_ajuste`: se conserva solo como referencia visual, ya no para elegir una velocidad) + `construir_aliasing_analitico` (nueva, 9 filas): calcula `omega_menor_rad_s`/`fe_menor_hz` y `omega_mayor_rad_s`/`fe_mayor_hz` de forma cerrada, más `pct_omega_menor_respecto_10` y `pct_omega_mayor_respecto_10` = (ω/10 − 1)·100.
2. `oe1_aliasing_mejor_ajuste.csv` (9 filas, una por clase) reemplaza la columna de "mejor ajuste" por las dos soluciones y una columna `nota`: `"los datos no permiten elegir entre las dos; no se atribuye causa"` para 8 clases (F1–F8), y para F0 específicamente `"periodo no representativo: el primer tercio de F0 no oscila"` (instrucción explícita del autor, no verificada computacionalmente por este script).
3. `oe1_aliasing.csv` (225 filas, barrido en rejilla) se conserva sin cambio de contenido salvo la columna `es_mejor_ajuste` eliminada; se documenta en el código que es solo referencia.
4. `RESUMEN_V15.md`, sección de aliasing reescrita con la tabla de dos soluciones.

Resultado: en 8 de 9 clases, ω_menor ≈ 10,13–10,14 rad/s (+1,27 a +1,43 % vs. 10 rad/s) y ω_mayor ≈ 10,59–10,61 rad/s (+5,94 a +6,09 % vs. 10 rad/s); F0 da ω_menor=10,08 (+0,80 %) y ω_mayor=10,66 (+6,56 %), marcada como no representativa.

**Pruebas:** `tests/test_v15.py` se actualiza: se quita `test_aliasing_225_filas_y_un_mejor_ajuste_por_clase` (dependía de `es_mejor_ajuste`, eliminada) y se agregan `test_aliasing_rejilla_225_filas` (225 filas, sin `es_mejor_ajuste`) y `test_aliasing_dos_soluciones_analiticas_por_clase` (9 filas, ω_mayor > ω_menor donde ambas existen, nota de F0 distinta de las demás). **74/74 en total** (73 anteriores − 1 + 2).

**Alcance verificado:** no se ejecutó `run_all_v3.py --verificar` (no se pidió). Se ejecutaron solo `v15_oe1_analisis.py` y `v10_cierre.py` (para refrescar `v10_manifiesto_resultados.csv` con los hashes nuevos de los archivos de aliasing/figuras/RESUMEN que sí cambiaron). `git status` muestra cambios únicamente en los archivos de aliasing (`oe1_aliasing.csv`, `oe1_aliasing_mejor_ajuste.csv`/`.tex`), las 6 figuras de V15 (metadato de fecha de los PDF; su contenido gráfico no depende del aliasing salvo que ninguna de ellas lo grafica, así que no cambiaron en sustancia), `RESUMEN_V15.md`, `v10_manifiesto_resultados.csv`, `src/v15_oe1_analisis.py` y `tests/test_v15.py`; nada en `outputs/v3/models/`, `outputs/v3/predicciones/`, `manifiesto_particiones.csv` ni en ninguna otra tabla previa.

**Commit final:** `a6a6e7ac82fbc1bf9686ae34ecc9f4f17577c06b` (2026-12-04), en `master`. Como en D-V3-037/038/039/040, se corrige aquí mismo cuando la tarea siguiente (D-V3-042) vuelve a tocar este archivo.

**Autorizado por:** Autor, con el diagnóstico exacto (las dos soluciones de la ecuación de aliasing) y la especificación de las columnas y la nota de F0; ejecutado por Ingeniero de pipeline.

---

### D-V3-042 — Auditoría del director: corrección de B2 (fuga de calibración, bypass del umbral por la rama térmica, cobertura incompleta)

**Decisión:** El director (vía el autor) auditó `src/v4_referencias.py`/`v4_final.py` y encontró 3 problemas en B2 (referencia física por ventanas L=10), corregidos sin reentrenar `elegido`/`competidor` (hashes verificados idénticos, ver abajo):

**a) Fuga de calibración en desarrollo.** `b2_calibrar_umbral` se llamaba con la MISMA validación del pliegue (`val`) con la que luego se evaluaba B2 (`evaluar_b2_en(val, ...)`) — el umbral se ajustaba a los datos sobre los que se medía la FAR. Se cambió la firma a `b2_calibrar_umbral(params, calib_df)` (un solo argumento de datos) y, en `v4_referencias.py::main()`, se calibra con **F0 del entrenamiento del mismo pliegue** (`train`), nunca con `val`. En el modelo **congelado** (`v4_final.py`) se mantiene la calibración con F0 de la validación del pliegue 3 — igual que los detectores de una clase (D-V3-023) — porque ahí la calibración (val-pliegue3) y la evaluación (bloque de prueba, en V5) son particiones distintas: no hay fuga.

**b) La rama térmica bypaseaba el umbral.** `b2_predict` asignaba F6/F7/F8 a CUALQUIER fila con el patrón térmico (T1/T2/T3 bajo su percentil 1 de F0-train), sin pasar por `score > umbral` — por eso la FAR real de B2 en desarrollo (6,85–8,11% según el pliegue, `v4_referencias_desarrollo.csv` antes de esta corrección) superaba el 5% declarado por la calibración. Se corrigió: una fila es falla **solo si `score > umbral`**; entre las filas declaradas falla, la familia (térmica F6/F7/F8, o `electrical_mode` si ninguna rama térmica coincide) se asigna después, por el patrón de rama. El puntaje combinado (`score = max(exceso_térmico, exceso_eléctrico)`) no cambió — el error estaba solo en que la rama térmica no pasaba por `> umbral`.

**c) Cobertura incompleta.** Las primeras L−1=9 filas de cada corrida/partición (sin ventana `CausalWindow` de L=10 completa) quedaban `no_disponible` y se excluían de la evaluación (~94,1% de cobertura, `docs/referencias_v3.md` D-V3-REV anterior). Se corrigió `b2_score`: para esas filas, el exceso eléctrico no existe (se fija a 0, no NaN) y el puntaje usa solo el exceso térmico; `b2_predict` ya nunca devuelve `no_disponible` y devuelve además una bandera `sin_ventana_electrica` por fila (guardada como columna adicional en `outputs/v3/predicciones/B2_P1_*.csv`). B2 se evalúa ahora sobre las MISMAS filas que los demás modelos (cobertura=1,0 en `v4_referencias_desarrollo.csv`; se conserva `cobertura_antigua_con_ventana` como referencia de lo que antes se exigía).

**d) `docs/referencias_v3.md`** reescrito: fórmula exacta del puntaje de B2, la calibración sin fuga (train en desarrollo / val-pliegue3 en el modelo congelado), la regla "falla solo si score>umbral", la cobertura completa, y la asignación de `electrical_mode` (clase eléctrica más frecuente del entrenamiento) — sin cambios en esta última.

**Efecto verificado (datos reales, `outputs/v3/tables/v16_auditoria_antes_despues.csv`):** el hash de `B2.joblib` (modelo congelado) **no cambió** — coincidencia explicable: en `val`-pliegue3, las 9 filas por segmento antes excluidas por falta de ventana tienen un exceso térmico muy por debajo del percentil 95, así que no alteran qué valor ocupa el rango `N0−m` de la calibración (el umbral congelado resultó ser el mismo número exacto). Pero la PREDICCIÓN sí cambió (bug b, antes NO estaba ligado al umbral): en el bloque de prueba, FAR(B2) bajó de 12,94% a 7,33% y recall de 99,76% a 93,12% — bajar el recall es el precio correcto de ya no declarar falla sin pasar por el umbral; en desarrollo (pliegue 3), el recall bajó de 99,73% a 79,36%, la caída más marcada, consistente con que el pliegue 3 (el más usado como calibración/val) es donde el bypass térmico inflaba más artificialmente el recall. B2 sigue teniendo menor FAR que el modelo elegido en prueba (7,33% vs. 11,76%), ahora sobre una base metodológicamente correcta.

**Alcance verificado:** `git status` confirma que `outputs/v3/models/elegido_RF.joblib`, `competidor_HGB.joblib`, `B0.joblib`, `B1.joblib`, `B3_centroide.joblib`, los 3 detectores de una clase, y `outputs/v3/manifiesto_particiones.csv` NO cambiaron (hashes idénticos, verificados con `v4_modelos_hashes.csv` antes/después). Solo cambiaron `B2.joblib` (contenido idéntico, mismo hash, ver arriba — en realidad el ARCHIVO no cambió en absoluto) y las tablas/predicciones derivadas de B2.

**Pruebas:** `tests/test_v16_auditoria.py` (nuevo, compartido con D-V3-043/044, ver D-V3-044 para el resto): `test_b2_calibracion_usa_f0_de_calib_df_no_de_otra_particion`, `test_b2_falla_solo_si_score_mayor_que_umbral_rama_termica_no_bypasea`, `test_b2_filas_sin_ventana_completa_no_quedan_no_disponible`, `test_b2_score_filas_sin_ventana_usa_solo_exceso_termico` (datos sintéticos, 2 corridas F0/F1 con `CausalWindow`).

**Autorizado por:** Autor (auditoría del director, diagnóstico exacto de los 3 problemas de B2); ejecutado por Ingeniero de pipeline.

---

### D-V3-043 — Auditoría del director: B4 (LR solo térmica) entrenado con los mismos pesos de clase que RF/HGB; se conserva B4_sin_pesos para mostrar el efecto

**Decisión:** El director observó que B3 (`NearestCentroid`) y B4 (`LogisticRegression` solo térmica) se entrenaban SIN pesos de clase, mientras RF (elegido) y HGB (competidor) sí usan `sample_weight = w_c = N/(K·n_c)` — la comparación no era equivalente. Se corrigió:

- **B4** se entrena ahora CON `sample_weight=w_c` en los 3 lugares donde se ajusta: `src/v4_tareas.py` (subproblemas T4/T5 por pliegue, `con_peso=True` para `B4_LR_termica`), `src/v4_final.py` (modelo congelado, `pipe_b4.fit(..., clf__sample_weight=sw3)`), y se agregó una evaluación de B4 por pliegue en `src/v4_referencias.py::main()` (no existía antes en ese script). Se conserva en los 3 lugares una versión **sin pesos**, `B4_sin_pesos` (misma arquitectura, mismo `random_state`, sin `sample_weight`), como fila/artefacto congelado adicional — es, de hecho, bit-a-bit el B4 anterior a esta corrección (mismo hash que el `B4_LR_termica.joblib` de antes, verificado en `v16_auditoria_antes_despues.csv`).
- **B3** (`NearestCentroid`) se deja documentado explícitamente (código y `docs/referencias_v3.md`): su `.fit()` de scikit-learn NO acepta `sample_weight` (no existe ese parámetro), así que sigue sin ponderar — no es una omisión, es una limitación de la implementación de scikit-learn.

**Resultado (bloque final/prueba, `v7_comparacion_T1.csv`, `v5_resumen_global.csv`):** ponderar por clase mejora notablemente la discriminación de B4 entre las 9 clases (macro-F1 T3: 0,730→0,742 en prueba, pero sobre todo 0,753→0,912 en validación-pliegue3) y su macro-F1(T2, familia) en validación (0,972→0,940 — baja ligeramente), **pero empeora mucho su FAR fuera de calibración**: FAR(T1) en prueba sube de 6,87% (sin pesos) a **49,48%** (con pesos) — muy por encima del 11,76% del modelo elegido; en validación-pliegue3 sube de 3,90% a 10,99%. Recall de falla mejora marginalmente en ambos casos (prueba: 99,24%→99,77%). Se reporta tal cual, sin forzar una lectura favorable: hacer la comparación "equivalente" en el criterio de ponderación no implica que el resultado favorezca a B4; aquí lo empeora sustancialmente en la métrica que más le favorecía antes (FAR).

**Consecuencia textual corregida (no pedida explícitamente, pero necesaria para no dejar una afirmación falsa):** `src/close_f7_v3.py` generaba dinámicamente la limitación `L11-v3` citando a `B4_LR_termica` como el baseline con "FAR menor" que el elegido (cierto con el B4 sin pesos, 6,87% vs. 11,76%). Con B4 ahora ponderado, esa cifra pasó a 49,48% (MAYOR que el elegido) — la frase "B4 tiene FAR menor" se habría vuelto falsa si no se corregía el script. Se cambió `L11-v3` para citar a **B2** (FAR=7,33% en prueba, aún menor que el elegido tras la corrección D-V3-042) como la referencia que sostiene el hallazgo original, y se agregó una frase adicional, generada igual de forma dinámica (sin cifras escritas a mano), que reporta el efecto de ponderar B4 (sube a 49,48%). Se corrigió también el texto equivalente, escrito a mano, en `outputs/v3/gates_v3.md` (fila "ML vs. reglas físicas" de G3, y la mención de B4 en la fila "Limitaciones explícitas" de G4) con los mismos números.

**Pruebas:** `tests/test_v16_auditoria.py::test_b4_con_pesos_de_clase_difiere_de_sin_pesos` (dataset térmico sintético desbalanceado 10:1; confirma que `sample_weight=w_c` cambia los coeficientes de la regresión logística frente a no usarlo).

**Autorizado por:** Autor (auditoría del director: equivalencia de la ponderación de clase entre B3/B4 y RF/HGB); ejecutado por Ingeniero de pipeline.

---

### D-V3-044 — Auditoría del director: predicciones fuera del subconjunto en la vista T4/T5 cuentan como error; F1 de metricas_t1 ya no es NaN cuando TP=0

**Decisión:** El director encontró 2 problemas de cómputo de métricas:

**1. Vista filtrada T4 (F0-F5) / T5 (F6-F8), `src/v5_metricas.py`.** El modelo congelado (`elegido`/`competidor`) predice entre las 9 clases; al filtrar por la clase REAL para construir la vista T4/T5, una predicción fuera del subconjunto (p. ej. `y_true` en F0-F5 pero `y_pred`=F6) se descartaba en silencio: `matriz_confusion(y_true, y_pred, labels)` solo incrementa la matriz si AMBOS `yt` y `yp` están en `labels`, así que esa fila no contaba ni como acierto ni como error, en ningún denominador. Se agregó `matriz_confusion_con_otra(y_true, y_pred, labels)`: matriz K×(K+1), con una columna adicional `"otra"` para las predicciones fuera de `labels`, que cuenta como FN de la clase real (igual que cualquier otro error de esa fila); `metricas_por_clase_con_otra`/`macro_f1_balanced_acc_con_otra` calculan TP/FP solo entre las K columnas reales pero FN incluyendo `"otra"`, y el macro-F1 se calcula sobre las K clases del subconjunto. Se usa SOLO en la vista T4/T5 (`matriz_confusion` original, sin cambios, sigue usándose para T2/T3, donde el universo de predicción ya cubre todas las clases posibles). Se agregaron las columnas `n_filas_fuera_del_subconjunto_T4`/`_T5` a `v5_resumen_global.csv` (en prueba: 2 filas para `elegido`, 4 para `competidor`; 0 en validación-pliegue3 en ambos casos). Efecto: `macro_f1_T4_vista_filtrada` en prueba bajó de 0,90926 a 0,90819 (elegido) y de 0,87101 a 0,86975 (competidor) — cambio pequeño pero real, nunca reportado antes.

**2. F1 de `metricas_t1`, `src/v4_comun.py`.** La expresión `precision and recall and not isnan(...)` trataba `precision=0.0` como "falso" (Python evalúa `0.0 and x` como `0.0`, que es falsy), así que cualquier fila con TP=0 (pero con FP>0 y FN>0, es decir, con precision=0 y recall=0 bien DEFINIDOS, no indefinidos) daba F1=NaN en vez de F1=0 — la convención correcta y estándar (si TP=0, F1=0, salvo que el denominador mismo sea 0/0). Se corrigió a una comprobación explícita de `np.isnan`: F1=NaN solo si `precision` o `recall` están genuinamente indefinidos (ambos denominadores 0); si están definidos pero su suma es 0 (TP=0), F1=0,0. Esta función es la usada en desarrollo (`v4_referencias.py`, `v4_comparaciones.py`); no se tocó la función análoga de `src/v5_metricas.py` (`metricas_t1_desde_matriz_binaria`, `metricas_por_clase_desde_matriz`) porque no fue parte de lo pedido — se deja constancia aquí de que tiene el mismo patrón de redondeo a NaN cuando TP=0 con denominador definido (vía `(precision+recall)>0`), sin corregirla, para no exceder el alcance de esta auditoría.

**Pruebas:** `tests/test_v16_auditoria.py` (9 pruebas en total, D-V3-042/043/044 juntas): las 4 de B2 (D-V3-042), `test_b4_con_pesos_de_clase_difiere_de_sin_pesos` (D-V3-043), y las 4 de esta entrada (`test_metricas_t1_f1_cero_cuando_tp_es_cero_y_hay_denominador`, `test_metricas_t1_f1_nan_cuando_precision_indefinida`, `test_matriz_confusion_con_otra_cuenta_prediccion_fuera_de_subconjunto_como_fn`, `test_macro_f1_con_otra_penaliza_frente_al_descarte_silencioso`). **83/83 en total** (74 anteriores + 9 nuevas de `tests/test_v16_auditoria.py`).

**Regeneración completa (orden del pipeline, D-V3-042/043/044 juntas):** `v4_referencias.py` → `v4_tareas.py` → `v4_final.py` → `v5_predicciones.py` → `v5_metricas.py` → `v7_detectores.py` → `close_f7_v3.py` → `v12_figuras_tesis_complementarias.py` (3 de sus 7 figuras leen predicciones/comparación de B4) → `v10_cierre.py` (re-exporta las 7 tablas LaTeX y refresca `v10_manifiesto_resultados.csv`, 241 archivos). **NO se reejecutaron** (verificado que sus entradas no cambian, ver abajo): `v4_comparaciones.py`, `v4_detectores.py`, `v5_eventos.py`, `v5_incertidumbre.py`, `v5_deriva.py`, `v6_ablacion.py`, `v8_umbral_deriva.py`, `v9_perturbaciones.py`, `v11_figuras_tesis.py` — todos dependen únicamente de `elegido`/`competidor` (hash y partición sin cambios, ver D-V3-042) o de B3/detectores/variables ajenas a B2/B4; `git status` confirma que ninguno de sus archivos de salida cambió. **NO se ejecutó `run_all_v3.py --verificar`** (no se pidió); se corrió cada script afectado de forma individual y se verificó `git status --short` para confirmar que solo cambiaron los archivos esperados (ningún modelo ajeno a B2/B4, ninguna predicción de `elegido`/`competidor`/B0/B1/B3/detectores, `manifiesto_particiones.csv` sin cambios).

**Tabla de auditoría:** `outputs/v3/tables/v16_auditoria_antes_despues.csv` (386 filas: tabla, fila, columna, antes, después — cubre `v4_referencias_desarrollo.csv`, `v4_b2_umbral.csv`, `v4_tareas_desarrollo.csv`, `v4_modelos_hashes.csv`, `v5_metricas_t1.csv`, `v5_metricas_por_clase.csv`, `v5_resumen_global.csv`, `v7_comparacion_T1.csv`, `v10_limitations.csv`).

**Commit final (D-V3-042/043/044 juntas):** `eedfe4cfe4758aa7ad474ce5bf59da36a380f83b` (2026-12-04), en `master`.

**Autorizado por:** Autor (auditoría del director: columna "otra" en T4/T5, corrección de F1 en `metricas_t1`); ejecutado por Ingeniero de pipeline.

---

### D-V3-045 — Estimador SESGADO estándar de la ACF (numerador y denominador normalizados por el mismo n)

**Decisión:** El protocolo (`ops/protocolo_v3.md` Sec. 7.1) y el texto de la tesis describen el estimador sesgado estándar de la autocorrelación, ρ(h) = [Σ_{t=1}^{n-h}(x_t−x̄)(x_{t+h}−x̄)] / [Σ_{t=1}^{n}(x_t−x̄)²] — numerador y denominador normalizados por el MISMO n (equivalente a dividir la suma cruzada entre `dot(x, x)`, ya que las n se cancelan; por Cauchy-Schwarz, |ρ(h)| ≤ 1 siempre). El código dividía la suma cruzada entre `(n - h)` y la "varianza" (`dot(x, x)/n`) entre `n` — normalización DISTINTA en numerador y denominador, equivalente a multiplicar el ρ correcto por `n/(n-h)` > 1 — lo que podía dar |ρ| > 1, imposible para una correlación. El efecto crece con `h/n`: para `h` pequeño frente a `n` (p. ej. G=25/50/100 sobre el desarrollo completo, miles de filas por clase) la inflación es mínima; para `h` grande frente a `n` (el bucle de N_ef, que recorre hasta `H_MAX=200` sobre bloques pequeños como el pliegue de validación o el bloque de prueba, con `n` de apenas decenas) la inflación puede ser sustancial.

**Corregido a `ρ(h) = dot(x[:-h], x[h:]) / (n * var0)`** (con `var0 = dot(x, x) / n`, sin cambios; equivalente a dividir entre `dot(x, x)` directamente) en TODAS las funciones que estiman esta ACF:
- `src/v2_acf_neff.py::acf_curva` y `::n_efectivo_protocolo` (ambas instancias internas de ρ(h), incluyendo ρ(1) del AR(1) comparativo).
- `src/v2_particiones.py::acf_sesgado` (usada para la elección de G, Paso 3).
- `src/v13_oe1_tablas.py::_n_efectivo_protocolo` (copia documentada de la función de `v2_acf_neff.py`, corregida junto con el original, mismo patrón que D-V3-039).
- `src/v15_oe1_analisis.py::acf_curva` (copia documentada de `v2_acf_neff.py::acf_curva`, corregida junto con el original).
- `src/v5_incertidumbre.py::acf_h1` y `::longitud_bloque_por_clase` (ρ(1) para el resumen de autocorrelación del bootstrap, y la búsqueda de la longitud de bloque por clase).

**Búsqueda exhaustiva** (`grep -rn "var0\|(n - h)\|(n-h)" src/`) encontró además 2 funciones NO corregidas, por decisión explícita documentada aquí (no por omisión):
- `src/train_models.py::estimate_autocorrelation_and_neff` — es la función "VIEJA" (REV-GM, pre-v3) que `v2_acf_neff.py` importa deliberadamente SIN cambios, únicamente para una comparación cualitativa impresa en consola ("Comparación con estimate_autocorrelation_and_neff(), tope censurado en h=50") que NO se guarda en ningún CSV ni se usa en ningún número reportado; el punto de esa comparación es contrastar el truncamiento a `max_lag=50` de la versión vieja, no su estimador. Corregirla alteraría el propósito de la comparación (deja de ser "la función vieja") sin afectar ningún resultado del repositorio.
- `src/v2_particiones.py` fue SÍ corregido (ver arriba) — se cita aquí solo para aclarar que es la única excepción deliberada entre los 2 archivos hallados por la búsqueda que no coincidían ya con una de las 5 funciones explícitamente nombradas por el autor.

**Verificación de que particiones/modelos/predicciones NO cambian (requisito explícito de esta tarea):**
- `outputs/v3/manifiesto_particiones.csv`: hash SHA-256 idéntico antes/después (`5c1ae4bd...dfbda60`). `G_ELEGIDO` sigue siendo 50, por la misma regla de reserva del protocolo ("ningún candidato {25,50,100} decorrelaciona en todos los canales/clases") — esa conclusión no cambia con el estimador corregido. Único cambio en `v2_eleccion_gap.csv`: `n_canales_clase_sin_decorrelar` de G=100 pasó de 20 a 15 (G=100 ya no es viable por soporte de todas formas, `viable_por_soporte_pliegue1_min50=False`, así que esto no afecta la elección); G=25 y G=50 NO cambiaron (24 y 25 combinaciones sin decorrelar, respectivamente, igual que antes).
- Los 11 modelos congelados (`elegido_RF`, `competidor_HGB`, `B0`, `B1`, `B2`, `B3_centroide`, `B4_LR_termica`, `B4_sin_pesos`, `IsolationForest`, `OneClassSVM`, `PCA_monitoring`) tienen hash SHA-256 idéntico antes/después (no dependen de ninguna función ACF).
- `outputs/v3/predicciones/` y `outputs/v3/models/`: `git status --short` no reporta ningún cambio en ninguno de los dos directorios.

**Cifras antes/después (lo explícitamente pedido):**
- Combinaciones canal-clase que NO decorrelocan en G=50: **25 de 72, sin cambio** (igual antes y después; la corrección del sesgo no altera esta conclusión porque, con miles de filas de desarrollo por clase frente a h=50, la inflación `n/(n-h)` es demasiado pequeña para mover algún ρ(50) a través del umbral 1/e).
- Máximo |ρ| observado: con el estimador VIEJO (recomputado para este reporte, no guardado en ningún artefacto porque nunca se almacenaba ese máximo), hasta 9,61 en el recorrido completo de `acf_curva` sobre bloques pequeños (p. ej. F1/T3 en el bloque de prueba, n=139, h cercano a n) y 1,21 en el recorrido real de `n_efectivo_protocolo` (que se detiene en el primer ρ(h)≤0, p. ej. F5/Ia en validación-pliegue3, n=46). Con el estimador NUEVO, |ρ| ≤ 1 en todos los casos verificados (garantizado matemáticamente por Cauchy-Schwarz; ver `tests/test_v17_acf_sesgada.py`).
- N_ef de F0/Ia en el bloque final (prueba): **59,19** (antes 58,90). N_ef de F3/Ia: 6,73 (antes 6,42). N_ef de F4/Ia: 5,71 (antes 5,38). N_ef de F5/Ia: 6,31 (antes 5,99). (Ver `outputs/v3/tables/v2_tamano_efectivo.csv` y `v17_auditoria_antes_despues.csv` para las 144 filas completas, los 8 canales × 9 clases × 2 particiones.)
- Longitudes de bloque del bootstrap (`v5_bootstrap.csv`) e intervalos IC95: **sin cambios** — las 9 clases ya tocaban el piso `min_l=10` con el estimador viejo (decorrelación alcanzada en h≤10 en todas), así que la corrección del sesgo (que solo importa para h grande) no las mueve.

**Pruebas:** `tests/test_v17_acf_sesgada.py` (nuevo, 16 pruebas, 4 omitidas por no tener `statsmodels` instalado): |ρ(h)|≤1 para todo h en series aleatorias y reales (vía las copias con guarda `__main__` de `v13_oe1_tablas.py`/`v15_oe1_analisis.py`/`v5_incertidumbre.py`, y una copia local verbatim de `v2_particiones.py::acf_sesgado`, documentando por qué no se importa directamente — mismo patrón que `tests/test_v14_neff.py`, D-V3-039); coincidencia con la fórmula directa (`dot(x[:-h],x[h:])/dot(x,x)`); coincidencia con `statsmodels.tsa.stattools.acf(adjusted=False)` si está instalado (se omite si no, como se pidió); N_ef sigue acotado por N (invariante de D-V3-039, debe seguir valiendo tras este cambio).

**Autorizado por:** Autor; ejecutado por Ingeniero de pipeline.

---

### D-V3-046 — Vista filtrada T4/T5 de la ablación (V6) usa `matriz_confusion_con_otra`, igual que V5

**Decisión:** `src/v6_ablacion.py::calcular_fila` calculaba la vista filtrada T4 (F0-F5)/T5 (F6-F8) del modelo de 9 clases reentrenado por conjunto de variables con la función VIEJA `matriz_confusion` (filtra por la clase REAL pero descarta en silencio cualquier predicción fuera del subconjunto — el mismo bug corregido en D-V3-044 para `src/v5_metricas.py`, señalado en esa entrada como "pre-existente, fuera del alcance" y ahora corregido explícitamente). Se cambió a `matriz_confusion_con_otra`/`macro_f1_balanced_acc_con_otra` (ya definidas en `src/v5_metricas.py`, D-V3-044, sin cambios), y se agregaron las columnas `n_filas_fuera_del_subconjunto_T4`/`_T5` a `v6_ablacion.csv`, igual que `v5_resumen_global.csv`.

**Búsqueda de otros scripts con el mismo patrón** (`grep -rn "matriz_confusion(\|T4_CLASES\|T5_CLASES" src/`): además de `v5_metricas.py` (ya corregido en D-V3-044) y `v6_ablacion.py` (corregido aquí), aparecen `src/v4_tareas.py` y `src/v9_perturbaciones.py`. **Ninguno de los dos tiene el bug:** `v4_tareas.py::evaluar_subproblema` reentrena un modelo DESDE CERO filtrando `train`/`val` al subconjunto de clases ANTES de ajustar (`train[train["FDD"].isin(clases_subset)]`), así que ese modelo solo puede predecir clases del subconjunto — no existe una predicción "fuera de rango" que descartar, y de hecho no usa `matriz_confusion` en absoluto (usa `macro_f1`/`balanced_accuracy` de `v4_comun.py` sobre `y_va`/`y_pred`, ambos ya restringidos al subconjunto); `v9_perturbaciones.py` usa `matriz_confusion` solo para T3 (las 9 clases completas, `CLASS_ORDER`), nunca para una vista T4/T5. No se modificó ninguno de los dos.

**Efecto verificado (macro-F1 T4/T5, bloque "prueba", los 12 conjuntos de la ablación):**

| Conjunto | T4 antes | T4 después | T5 antes | T5 después |
|---|---:|---:|---:|---:|
| S_RAW | 0,9093 | 0,9082 | 1,0000 | 1,0000 |
| S_ELEC | 0,7137 | 0,6306 | 0,4092 | 0,3021 |
| S_CORR | 0,7338 | 0,6247 | 0,4485 | 0,3323 |
| S_BUS | 0,1346 | 0,1201 | 0,3185 | 0,1457 |
| S_TABS | 0,8540 | 0,8531 | 1,0000 | 1,0000 |
| S_T1 | 0,3172 | 0,1904 | 1,0000 | 0,6885 |
| S_T2 | 0,7364 | 0,7243 | 0,5844 | 0,4453 |
| S_T3 | 0,6793 | 0,6246 | 0,9546 | 0,9269 |
| S_TREL | 0,8644 | 0,8642 | 1,0000 | 1,0000 |
| S_ELEC_TREL | 0,8973 | 0,8971 | 1,0000 | 1,0000 |
| S_HIST | 0,9197 | 0,9186 | 1,0000 | 1,0000 |
| S_CTRL | 0,1613 | 0,1613 | 0,0000 | 0,0000 |

El efecto es mayor en los conjuntos sin variables eléctricas completas (S_ELEC, S_CORR, S_T1-S_T3), donde el modelo reentrenado de 9 clases predice más frecuentemente familias térmicas fuera del subconjunto cuando la clase real es eléctrica (y viceversa) — esas predicciones ya no se descartan, cuentan como error. S_RAW, S_TREL, S_ELEC_TREL, S_HIST (conjuntos con información eléctrica y/o térmica completa) casi no cambian porque casi no tienen predicciones fuera de rango.

**Consecuencia textual corregida (no pedida explícitamente, necesaria para no dejar una cifra desactualizada):** `src/close_f7_v3.py` calcula dinámicamente la limitación `L7-v3` ("retención de macro-F1(T4) sin variables térmicas") desde `v6_ablacion.csv` (S_ELEC/S_RAW, bloque prueba); al cambiar esos valores (D-V3-046), la retención pasó de 78,5% a **69,4%**. Se reejecutó `close_f7_v3.py` (lee los números de archivo, no hay texto escrito a mano que corregir aparte) y `v10_cierre.py` (reexporta las 7 tablas LaTeX y refresca `v10_manifiesto_resultados.csv`, 243 archivos).

**Pruebas:** no se agregaron pruebas nuevas para este punto — el patrón (`matriz_confusion_con_otra` cuenta una predicción fuera de subconjunto como FN) ya está cubierto por `tests/test_v16_auditoria.py::test_matriz_confusion_con_otra_cuenta_prediccion_fuera_de_subconjunto_como_fn` y `test_macro_f1_con_otra_penaliza_frente_al_descarte_silencioso` (D-V3-044), que prueban las mismas funciones que ahora también usa `v6_ablacion.py`.

**Regeneración completa (orden del pipeline, D-V3-045/046 juntas):** `v2_particiones.py` → `v2_acf_neff.py` → `v13_oe1_tablas.py` → `v15_oe1_analisis.py` → `v5_incertidumbre.py` (sin cambios en sus salidas, ver arriba) → `v6_ablacion.py` → `v11_figuras_tesis.py` (lee `v6_ablacion.csv`) → `close_f7_v3.py` (L7-v3) → `v10_cierre.py`. **NO se ejecutó `v12_figuras_tesis_complementarias.py`** (verificado que no lee ninguna tabla afectada por D-V3-045/046). **NO se ejecutó `run_all_v3.py --verificar`** (instrucción explícita de esta tarea).

**Tabla de auditoría:** `outputs/v3/tables/v17_auditoria_antes_despues.csv` (1007 filas: tabla, fila, columna, antes, después — cubre `v2_acf_resumen.csv`, `v2_eleccion_gap.csv`, `v2_tamano_efectivo.csv`, `v6_ablacion.csv`, `v6_ablacion_por_familia.csv`, `oe1/oe1_t5_dependencia.csv`, `v10_limitations.csv`; no incluye `v10_manifiesto_resultados.csv`, que por construcción cambia su hash en cada archivo tocado y no es una "cifra" comparable fila a fila).

**Commit final (D-V3-045/046 juntas):** `250bb0f6776b9da058b5545ae348448e6ff4458f` (2026-12-04), en `master`.

**Autorizado por:** Autor; ejecutado por Ingeniero de pipeline.

---

### D-V3-047 — Legibilidad impresa de las figuras del capítulo 3 (OE1): solo tamaño, letra, número de paneles y anotaciones

**Decisión:** El autor pidió que las figuras del capítulo 3 (objetivo específico 1) sean legibles impresas: ancho de página completo (6,9 pulgadas), ningún texto por debajo de 7 pt, sin `suptitle` dentro de la figura (la tesis ya tiene pie de figura), PNG a dpi=300. **Sin cambiar ningún cálculo, dato, tabla CSV ni nombre de archivo de figura** — verificado con `git diff --name-only -- '*.csv'` (sin salida) tras regenerar.

**`src/v1_auditoria_descriptiva.py`:**
- `v1_cronologia_corridas`: `figsize=(6.9, 3.0)`; se quitó `ax.set_title(...)` (la cronología ya no lleva título dentro de la figura); `xlabel` a 8 pt, ticks de ambos ejes a 7 pt.
- `v1_distribuciones_por_clase`: `figsize=(6.9, 8.5)`, 4×2 paneles (sin cambio); se quitó `fig.suptitle(...)`; títulos de panel de 10→8 pt; marcas (`tick_params`) a 7 pt.
- `v1_perfiles_termicos`: `figsize=(6.9, 7.0)`, 3×3 paneles (sin cambio); se quitó `fig.suptitle(...)`; marcas a 7 pt; la leyenda de T1/T2/T3 (antes en el panel `[0,0]`) se movió a `fig.legend(...)` una sola vez, debajo de la figura.
- Las 3 figuras: PNG guardado con `dpi=300` (antes 150). `v1_series_temporales` (NO pedida) no se tocó.

**`src/v15_oe1_analisis.py`:** se subió la constante de ancho `W` de 6,3 a 6,9 pulgadas (usada por `figura_tramos` y `figura_acf_resumen`).
- `figura_tramos` (`oe1_f2b_tramos`): `figsize=(6.9, 8.0)`; ticks del eje x (clase y hora) de 6→7 pt; leyenda ya estaba en 7 pt.
- `figura_auc_heatmap` (`oe1_f3_auc_heatmap`): `figsize=(6.9, 9.0)`; se quitaron los números dentro de las celdas (ya están en `oe1_auc_pares.csv`) y se reemplazaron por un punto negro en las celdas con AUC simetrizado ≥ 0,9 (anotación añadida a la etiqueta de la barra de color, para no perder esa información); ticks y `xlabel` a 7 pt.
- `figura_ecdf` (`oe1_f3b_ecdf`): reducida a 4 pares (F0-F1, F0-F2, F1-F2, F3-F4) y 3 canales (Ia, Ib, T1) → 3×4 paneles, `figsize=(6.9, 6.0)`; se quitó el texto «Azul: primera clase...; naranja: segunda clase.» y se reemplazó por una leyenda (`ax.legend`) con el nombre real de las 2 clases de cada par, puesta una vez por columna (fila superior) en lugar de repetirla en los 12 paneles; marcas y leyenda a 7 pt.
- `figura_correlaciones` (`oe1_f4_correlaciones`): `figsize=(6.9, 6.9)`; números en celdas de 5→7 pt; ticks de 6→7 pt; etiqueta de la barra de color a 7 pt.
- `figura_correlaciones_por_clase` (`oe1_f4b_correlaciones_por_clase`): `figsize=(6.9, 7.6)` (esta figura nunca tuvo números en las celdas, solo color + barra de color, así que no había nada que quitar); ticks de 5→7 pt; etiqueta de la barra de color a 7 pt.
- `figura_acf_resumen` (`oe1_f5_acf_resumen`): `figsize=(6.9, 8.0)`; etiquetas del eje y (72 combinaciones canal-clase) de 3,6→7 pt, como se pidió explícitamente.

**`src/v13_oe1_tablas.py`:** constante `W` de 6,3 a 6,9 pulgadas.
- `figura_confusion_termica` (`oe1_f6_confusion_termica`): `figsize=(6.9, 4.2)` (antes 8,6 de ancho); leyendas de 6,5→7 pt; nota a pie de figura de 6,5→7 pt.
- `figura_intervalos` (`oe1_f5b_intervalos`): ancho a 6,9 pulgadas (vía `W`); nota (`ax.text`) de 6,5→7 pt; leyenda ya estaba en 7 pt.

**Interpretación necesaria, no especificada literalmente (judgment call, documentado):** la instrucción pedía "leyenda única con el nombre de las clases" para `figura_ecdf`, pero cada panel de la cuadrícula reducida corresponde a un par de clases distinto (los colores C1/C2 codifican "primera/segunda clase del par", no una clase fija) — una sola leyenda global no puede nombrar clases específicas sin ser incorrecta en algún panel. Se optó por una leyenda por columna (4 en total, una por par, en la fila superior) con los 2 nombres reales de clase de ese par, en vez de 12 leyendas repetidas o de un texto genérico "primera/segunda clase". Se deja constancia por si el autor prefiere otra solución.

**Regeneración:** `v1_auditoria_descriptiva.py` → `v13_oe1_tablas.py` → `v15_oe1_analisis.py`, en ese orden, como se pidió. `v10_cierre.py` (no pedido explícitamente, pero necesario: refresca `v10_manifiesto_resultados.csv`, que es solo un hash de archivos, no un resultado científico) para que `tests/test_v13.py::test_salidas_previas_de_outputs_v3_sin_cambios` no fallara contra el manifiesto anterior a este cambio deliberado de figuras.

**Verificación:** `git diff --name-only -- '*.csv'` sin salida (ningún CSV cambió); ningún nombre de archivo de figura cambió; `v1_series_temporales.pdf` cambió de hash sin que se tocara su código — metadato de fecha embebido por matplotlib al reejecutar el script (su `.png`, sin esa metadata variable, no cambió), no determinismo ya documentado (`outputs/v3/gates_v3.md`, G4). pytest: 95/95 (74 + 12 nuevas de D-V3-045, 4 omitidas por falta de `statsmodels`; sin pruebas nuevas en esta tarea, es un cambio puramente visual).

**Commit final:** `c51e3de4bae0031cb675bafb98ce80266da74e4f` (2026-12-06), en `master`.

**Autorizado por:** Autor; ejecutado por Ingeniero de pipeline.

---

### D-V3-048 — Cuantificación de la firma eléctrica por falla (observación 6) y banda de control para el régimen no estacionario de F0 (observación 7), solo en la región de desarrollo

**Decisión:** Responder a las observaciones 6 ("firmas eléctricas sin cuantificar") y 7 ("no estacionariedad") del director con un análisis descriptivo nuevo (`src/v18_oe1_firmas.py`), sin tocar ningún resultado ni modelo existente. Reutiliza `region_desarrollo` de `src/v15_oe1_analisis.py` sobre el mismo `dataset_v3.csv` y `manifiesto_particiones.csv`.

**Qué se midió:** para cada canal eléctrico (Ia, Ib, IDC, VDC, VD), "amplitud" = desviación estándar móvil CAUSAL en una ventana W=46 filas (un periodo del patrón aliasado reportado en `oe1_aliasing_mejor_ajuste`), con `ddof=1`, calculada dentro de cada segmento contiguo de row_id de la región de desarrollo (la ventana nunca cruza un salto de row_id); las primeras 45 filas de cada segmento quedan sin valor y se excluyen de medianas y AUC. Es una envolvente de la señal submuestreada, no un valor eficaz (RMS).

**Regla del régimen de F0:** F0 arranca con una rampa de velocidad (transitorio) y luego entra en un régimen estable. `t_reg` = primer `t_s` de la región de desarrollo de F0 en el que la amplitud de Ia supera 20 cuentas (111,4 s); `F0_en_régimen` = filas de F0 con `t_s >= t_reg` (1090 filas antes, 2296 después; mediana de amplitud de Ia de 1,4 antes y 85,2 después). Esa parte estable es la referencia "sin falla eléctrica" del resto del análisis.

**Banda de control y por qué F6–F8 son control:** la banda por canal se forma con las medianas de amplitud de seis bloques sin falla eléctrica conocida: los tres tercios de `F0_en_régimen` (por orden de row_id, partidos con `np.array_split` DESPUÉS de calcular la amplitud sobre la región contigua, sin reiniciar la ventana en cada tercio: 766/765/765 filas) y las regiones de desarrollo completas de F6, F7 y F8, que son corridas con falla térmica o mecánica pero SIN falla eléctrica — por eso sirven de control para esta cuantificación, igual que F0 en régimen. `banda_min`/`banda_max` = mínimo/máximo de esas seis medianas: Ia 77,0–89,2; Ib 77,5–93,0. (Nota: el valor de verificación original para `banda_max` de Ia era 89,4; se confirmó que ese número se había calculado reiniciando la ventana de amplitud dentro de cada tercio en vez de calcularla sobre la región contigua y luego partir en tercios — lo segundo, 89,2, es lo que corresponde al protocolo y es el valor usado aquí.)

**Criterio de 1 cuenta:** para F1–F8 y cada canal, `firma_concluyente` = True si la mediana de amplitud de la falla cae fuera de la banda con un margen de 1 cuenta ADC (`< banda_min-1` o `> banda_max+1`); para F6–F8 se escribe la cadena `"control"` en vez de True/False, porque esas corridas son el propio control, no fallas a clasificar.

**Resultado:** firma eléctrica concluyente en Ia e Ib para F1, F3 y F4 (reducción de amplitud) y F5; F2 no se distingue de la variación normal entre corridas (su amplitud cae dentro de la banda de control en Ia e Ib); los canales de continua (IDC, VDC, VD) no muestran firma por encima del margen de 1 cuenta en ninguna falla F1–F5.

**Alcance:** todo el cálculo se hace sobre la región de desarrollo; no cambia ningún resultado, tabla, figura ni modelo anterior del repositorio.

**Salidas:** `outputs/v3/tables/oe1/{oe1_firmas_electricas,oe1_regimen_F0}.csv`, `outputs/v3/figures/oe1/oe1_f7_firmas.{png,pdf}`.

**Commit final:** `0247f846c8ee22e07ff3f52e1242f6fc88a16066` (2026-12-06), en `master`.

**Autorizado por:** Autor; ejecutado por Ingeniero de pipeline.

---

### D-V3-049 — Figuras del capítulo 3 rediseñadas según las observaciones del director (puntos 13–20), sin cambios en cálculos ni en tablas

**Decisión:** Generar las figuras nuevas y reemplazar dos existentes que pidió el director en su documento de observaciones (puntos 13, 14, 15, 16, 18, 19, 20), sin tocar ningún cálculo ni tabla CSV. Las 4 figuras nuevas se añadieron en `src/v19_oe1_figuras_capitulo3.py`; los puntos 16 y 18 se resolvieron reemplazando `figura_correlaciones` y `figura_auc_heatmap` dentro de `src/v15_oe1_analisis.py` (mismos nombres de archivo de salida).

**`src/v19_oe1_figuras_capitulo3.py`** (nuevo; reutiliza `region_desarrollo` y `acf_curva` de `v15_oe1_analisis.py` y `amplitud_causal`/`construir_regimen_f0` de `v18_oe1_firmas.py`, sin copiar los cálculos):
- `oe1_f8_regimen_f0` (punto 13): fila superior, Ia e Ib de F0 completa (región de desarrollo) frente a t_s, con línea vertical en t_reg = 111,4 s; fila inferior, ventanas de 30 s de Ia en F0 en régimen (desde t_reg+60 s), F4 y F2, con el mismo eje y.
- `oe1_f9_cajas` (punto 14): diagramas de caja (sin atípicos) de los 8 canales en dos bloques («Variables eléctricas», «Variables térmicas»), con F0 dividida en «F0 antes» / «F0 régimen» seguida de F1–F8.
- `oe1_f10_termica` (puntos 15 y 19): 4 paneles con eje x compartido (las 9 corridas en orden cronológico, leído de `oe1_t5b_termica_por_corrida.csv` ya guardada, sin recalcular); paneles 1–3 con una flecha por corrida (valor inicial → final) de T1, T2, T3; panel 4 con el rango entre ramas (máx−mín de T1/T2/T3) al inicio y al final.
- `oe1_f11_acf_ejemplos` (punto 20): ACF (estimador sesgado ya usado en el repositorio) hasta el rezago 100 de Ia y T1 en F0, F4 y F7, con línea en 1/e y en el rezago 50 («brecha G = 50»).

**`src/v15_oe1_analisis.py`:**
- `figura_correlaciones` (punto 16, mismo archivo `oe1_f4_correlaciones`): se redujo a 2 paneles (Pearson y Spearman globales de la región de desarrollo, antes 4 con el promedio intraclase); `figsize=(6.9, 3.6)`; una sola barra de color.
- `figura_auc_heatmap` (punto 18, mismo archivo `oe1_f3_auc_heatmap`): las 36 filas de pares se reordenaron en tres grupos con una línea horizontal y una etiqueta a la izquierda: «F0 frente a cada falla» (8 pares), «Entre fallas eléctricas» (F1–F5, 10 pares), «Resto» (18 pares); dentro de cada grupo se conserva el orden natural de `PARES_CLASES`; `figsize=(6.9, 8.5)`. Se mantiene el punto negro en AUC simetrizado >= 0,9 y la barra de color.

**Interpretación no especificada literalmente (judgment call, documentado):** el enunciado fija el inicio de la ventana de 30 s de F0 en régimen (t_reg + 60 s) pero no dice dónde empieza la ventana de Ia en F4 y F2 (`oe1_f8_regimen_f0`, panel inferior); se usaron los primeros 30 s de la región de desarrollo de cada una, al no tener un transitorio de arranque que saltar como F0.

**Regeneración:** `cd src && python v19_oe1_figuras_capitulo3.py && python v15_oe1_analisis.py`, en ese orden.

**Verificación:** `git status` tras regenerar solo mostró archivos de figuras (PNG/PDF, nuevos o modificados), `src/v15_oe1_analisis.py`, `src/v19_oe1_figuras_capitulo3.py` y `outputs/v3/RESUMEN_V15.md` — ningún CSV cambió (`git diff --name-only -- '*.csv'` sin salida). `RESUMEN_V15.md` cambió porque su lista de hashes SHA-256 se arma recorriendo toda la carpeta `figures/oe1/` (incluye también las figuras nuevas de D-V3-048/049 que comparten esa carpeta), no por ningún cálculo nuevo; varios PDF no tocados por este cambio (`oe1_f2b_tramos`, `oe1_f3b_ecdf`, `oe1_f4b_correlaciones_por_clase`, `oe1_f5_acf_resumen`) cambiaron de hash solo por el metadato de fecha que matplotlib incrusta al reejecutar el script (sus PNG no cambiaron), mismo fenómeno ya documentado en D-V3-047. pytest: 94/95 pasan, 4 omitidas; la única falla (`test_salidas_previas_de_outputs_v3_sin_cambios`) es la esperada porque `v10_manifiesto_resultados.csv` aún no se ha refrescado contra estas figuras rediseñadas deliberadamente (mismo patrón que D-V3-047/048: se corrige al refrescar el manifiesto con `v10_cierre.py`, no antes de que el autor revise las figuras).

**Alcance:** todo el cálculo reutilizado (t_reg, ACF, historia térmica) viene de scripts y tablas ya existentes; no se reentrena ningún modelo ni se cambia ningún resultado.

**Commit final:** `c543b569fd2ce99eb8d96cbcb0bac4bf0380e8e8` (2026-12-09), en `master`.

**Autorizado por:** Autor; ejecutado por Ingeniero de pipeline.

---

### D-V3-050 — Ajuste de S_FASE solo con entrenamiento y comparación de conjuntos sobre las mismas filas (V4 5b; puntos 11 y 13 del director)

**Hallazgo:** en src/v4_comparaciones.py, S_FASE se ajustaba también con la validación (FaseClarke.fit(val): la mediana de F0 usaba las etiquetas de validación). Además, S_WIN_5/10/20 se evaluaban con menos filas que los demás conjuntos (n_val_prom 1337/1292/1202 frente a 1373), porque la ventana descarta las primeras filas de cada segmento.

**Corrección:** todo transformador se ajusta solo con el entrenamiento del pliegue y se aplica sin reajustar a la validación. Todos los conjuntos se evalúan sobre las mismas filas: las válidas para la ventana más larga (L = 20) en entrenamiento y validación (n_train_prom 4874, n_val_prom 1202). ElecTRel y CausalWindow no estiman parámetros, por lo que no tenían fuga.

**Cifras** (macro-F1 T3, promedio de los 3 pliegues de desarrollo; el bloque final no se usa):
antes -> solo ajuste corregido -> ajuste corregido + mismas filas
S_RAW 0,9811 -> 0,9811 -> 0,9759
S_WIN_5 0,9849 -> 0,9849 -> 0,9840
S_WIN_10 0,9948 -> 0,9948 -> 0,9899
S_WIN_20 0,9994 -> 0,9994 -> 0,9994
S_FASE 0,0786 -> 0,4587 -> 0,4411
S_ELEC_TREL 0,9565 -> 0,9565 -> 0,9563
FAR T1 con mismas filas: S_RAW 1,71%; S_WIN_5 3,79%; S_WIN_10 2,81%; S_WIN_20 0,18%; S_FASE 37,25%; S_ELEC_TREL 3,91%.
Tablas: v4_conjuntos_variables.csv y v4_conjuntos_sin_filas_comunes.csv. v17_auditoria_antes_despues.csv no se modifica (registra el estado anterior).

**Efecto en las conclusiones:** corregido el ajuste, S_FASE sube a 0,44–0,46 y sigue muy por debajo de S_RAW porque no incluye temperaturas. Con filas comunes, las ventanas siguen por encima de S_RAW. No cambian el conjunto principal (S_RAW), el modelo elegido, la regla de selección ni las demás tablas de V4.

**Commit final:** `469c6721a693389d6af2d97be90478fb40f2cc5e` (2026-12-09), en `master`.

**Autorizado por:** Autor; ejecutado por Ingeniero de pipeline.

---

### D-V3-051 — Verificación de reproducibilidad estricta (run_all_v3.py --verificar)

**Hallazgo (revisión del director):** la verificación terminaba con código 0 aunque hubiera diferencias; un NaN en un solo lado no se detectaba; no se detectaban tablas nuevas; v18_oe1_firmas.py y v19_oe1_figuras_capitulo3.py no formaban parte del flujo; la opción --reporte documentada no existía.

**Cambio:** run_all_v3.py incluye V18 y V19; compara NaN, infinitos, tipos y valores finitos (tolerancia 1e-9); normaliza rutas; detecta tablas nuevas; compara también data/processed/dataset_v3.csv; escribe el reporte en archivo siempre; termina con código 1 ante cualquier discrepancia. Pruebas en tests/test_run_all_verificacion.py. v16/v17_auditoria_antes_despues.csv se declaran históricas (registros de antes/después que ningún script regenera). No cambia ningún cálculo ni ninguna tabla.

**Resultado** (entorno virtual nuevo desde requirements-lock.txt, Python 3.14.4, Windows-11-10.0.26300): 32 pasos en 13,6 min (818,2 s); modelos 11 de 11 con hash idéntico; tablas CSV 74 idénticas, 4 no comparables (históricas o manifiesto), 0 con diferencia, 0 faltantes, 0 nuevas; conjunto de datos idéntico (10892 filas). VERIFICACION SUPERADA. Reporte: outputs/v3/verificacion_entorno_limpio.txt.

**Commit final:** `2488792a8c78d0c8049100fc8746a78d0f7db690` (2026-12-09), en `master`.

**Autorizado por:** Autor; ejecutado por Ingeniero de pipeline.

---

### D-V3-052 — Alternativas a la dependencia del nivel térmico absoluto (solo desarrollo)

**Motivación:** observación del director sobre sensibilidad térmica y falsas alarmas: el conjunto elegido (S_RAW) usa el nivel absoluto de T1, T2, T3 como predictor, lo que puede generar falsas alarmas si el nivel térmico ambiente o de operación se desplaza (deriva de sensor, calibración distinta entre sesiones). Se evalúan, de forma informativa y solo en desarrollo, conjuntos de variables que reducen esa dependencia.

**Diseño:** script nuevo `src/v20_alternativas_termicas.py` (reutiliza `filas_de`, `pesos_clase`, `metricas_t1`, `macro_f1` de `v4_comun`; `construir_pipeline`/`factory_elegido`/`ESTANDARIZAR_ELEGIDO` con el mismo patrón que `v4_comparaciones.py`; `recortar` y `construir_x_elec_trel` importados de `v9_perturbaciones.py`, sin copiarlos). Ningún modelo congelado se modifica; la configuración elegida (RF, `PARAMS_ELEGIDOS`, semilla 42) y la regla de selección no cambian.

Cinco conjuntos, todos con los 5 canales eléctricos (Ia, Ib, VDC, IDC, VD): S_RAW (8 canales, referencia), S_ELEC (solo eléctricos), S_ELEC_TREL (eléctricos + T1−T2, T1−T3, T2−T3, rango_T, igual que V9), S_TBASE (eléctricos + ΔT_i = T_i − b_i, con b_i = mediana de T_i en las primeras B=50 filas de la corrida por row_id) y S_TBASE_TREL (S_TBASE + las 4 variables térmicas relativas de S_ELEC_TREL). Las primeras B filas de cada corrida se excluyen del entrenamiento en los 5 conjuntos por igual (para comparar sobre las mismas filas); la validación no cambia. Se verifica con un assert que esas B filas están siempre en el entrenamiento de los 3 pliegues (normalización causal con referencia inicial fija por corrida).

Desarrollo (`v20_alternativas_desarrollo.csv`): para cada conjunto y pliegue (1, 2, 3), se entrena y evalúa en la validación del pliegue; se agregan promedio/mínimo/máximo entre pliegues de macro-F1 (T3), FAR y recall de falla (T1) y macro-F1 por familia (T2).

Sensibilidad (`v20_alternativas_perturbaciones.csv`): un modelo por conjunto, entrenado una sola vez con el entrenamiento completo del pliegue 3 sin las primeras B filas; se evalúa en la validación del pliegue 3 bajo desplazamiento térmico común (δ ∈ {−20,−10,−5,5,10,20} en T1, T2, T3) y diferencial (δ ∈ {−10,10} en un solo termistor), sobre las 8 entradas crudas recortadas a [0,1023]. Para S_TBASE y S_TBASE_TREL se distinguen dos variantes (columna "aplicacion"): "solo_evaluacion" (la perturbación no afecta las filas de referencia b_i, como una deriva de sensor durante la corrida) y "toda_la_corrida" (b_i se recalcula con los valores perturbados, como una calibración distinta de la sesión); para los demás conjuntos la columna vale "no_aplica".

**Resultados — Desarrollo (`v20_alternativas_desarrollo.csv`, promedio de 3 pliegues):**

| conjunto | n_features | macro_f1_T3 (prom/min/max) | FAR_T1 (prom/min/max) | recall_falla_T1 (prom) | macro_f1_T2 (prom) |
|---|---|---|---|---|---|
| S_RAW | 8 | 0,9758 / 0,9623 / 0,9859 | 0,0177 / 0,0071 / 0,0266 | 0,9984 | 0,9857 |
| S_ELEC | 5 | 0,3800 / 0,2846 / 0,4278 | 0,4143 / 0,1684 / 0,7943 | 0,9530 | 0,5377 |
| S_ELEC_TREL | 9 | 0,9465 / 0,9221 / 0,9593 | 0,0426 / 0,0319 / 0,0603 | 0,9872 | 0,9672 |
| S_TBASE | 8 | 0,8234 / 0,6984 / 0,8876 | 0,1478 / 0,0284 / 0,3688 | 0,9967 | 0,8933 |
| S_TBASE_TREL | 12 | 0,9652 / 0,9352 / 0,9822 | 0,0106 / 0,0053 / 0,0142 | 0,9885 | 0,9872 |

n_train_prom = 4614, n_val_prom = 1373 para los 5 conjuntos (mismas filas de entrenamiento y validación).

**Resultados — Sensibilidad (`v20_alternativas_perturbaciones.csv`, validación pliegue 3, 84 filas):** bajo `offset_termico_comun` (δ de −20 a 20), S_RAW varía entre macro_f1_T3=0,314 (δ=−20) y 0,753 (δ=5); S_TBASE con aplicacion="toda_la_corrida" permanece constante en macro_f1_T3=0,8876, FAR_T1=0,0284 para todo δ (ΔT_i no cambia bajo un desplazamiento común con b_i recalculado); la misma variante "solo_evaluacion" varía entre 0,167 y 0,551; S_TBASE_TREL "toda_la_corrida" permanece en 0,9822/0,0053 para todo δ. S_ELEC y S_ELEC_TREL (no dependen de b_i) no varían con "aplicacion" porque esa columna no les aplica; S_ELEC_TREL si varía con el nivel de δ (0,959 a 0,533-0,770 según sensor/δ en `offset_termico_diferencial`) porque sus diferencias de T se recalculan después de la perturbación. En 0 de las 84 filas hubo saturaciones (n_saturaciones=0 en todas).

**Controles de consistencia:** 5a (S_RAW sin excluir las primeras B filas, 3 pliegues) reproduce `v4_conjuntos_sin_filas_comunes.csv`: macro_f1_T3=0,9811, FAR_T1=0,0177 (4 decimales) — OK. 5b (entrenamiento completo del pliegue 3, sin excluir filas) reproduce `v9_perturbaciones.csv` para bloque=validacion_pliegue3, escenarios offset_termico_comun y offset_termico_diferencial, con S_RAW y S_ELEC_TREL: macro_f1_T3_mediana y FAR_T1_mediana coinciden con tolerancia 1e-9 en todas las filas — OK. Control 5b usa las mismas funciones de `v5_metricas.py` (`matriz_confusion`, `macro_f1_balanced_acc`, `metricas_t1_desde_matriz_binaria`, convención zero_division=0) que generaron `v9_perturbaciones.csv`, y no `v4_comun.macro_f1`/`metricas_t1` (convención zero_division=nan) que sí se usan en el resto de V20 (Secciones 3 y 4, como pide el protocolo de este paso) — ambas convenciones son del propio repositorio (documentadas en `v4_comun.py` y `v5_metricas.py`), pero no son numéricamente equivalentes en general; se usó en cada control la misma convención que generó la tabla objetivo, para una comparación consistente.

**Efecto en las conclusiones:** el modelo elegido (S_RAW, RF, `PARAMS_ELEGIDOS`) y el protocolo de selección no cambian. Los resultados anteriores son informativos: documentan, en desarrollo, cómo varía el desempeño si se reduce la dependencia del nivel térmico absoluto, sin reemplazar el conjunto principal ni alterar ninguna tabla previa.

**Pruebas:** `tests/test_v20_alternativas.py` (3 pruebas: cálculo de b_i solo con las primeras B filas y su presencia en el entrenamiento de los 3 pliegues; invarianza exacta de ΔT_i bajo "toda_la_corrida" con desplazamiento común; el script nunca usa filas del bloque final). `pytest -q`: 103 passed, 4 skipped.

**Commit final:** `b280eacbcd3189808500961093867d60d3c7663f` (2026-12-09), en `master`.

**Autorizado por:** Autor; ejecutado por Ingeniero de pipeline.

---

### D-V3-053 — Verificación final de reproducibilidad (incluye V20)

**Commit verificado:** `eb7b2ee431923afa4a42edf9ca0ba21541b9d457` (2026-12-09), en `master`.

**Entorno:** mismo entorno virtual limpio de D-V3-051 (creado desde requirements-lock.txt), Python 3.14.4, Windows-11-10.0.26300.

**Resultado:** pipeline completo regenerado en 1036,1 s (33 pasos, incluye V20). Modelos: 11 con hash idéntico, 0 con hash distinto, 0 faltantes (de 11). Tablas CSV: 76 idénticas (tolerancia 1e-9), 0 con diferencia, 0 faltantes, 4 no comparables (históricas o manifiesto: v10_manifiesto_resultados.csv, v14_neff_antes_despues.csv, v16_auditoria_antes_despues.csv, v17_auditoria_antes_despues.csv), 0 no legibles, 0 nuevas (de 80 ya versionadas). Conjunto de datos: data/processed/dataset_v3.csv idéntico (tolerancia 1e-9), 10892 filas.

**VERIFICACION SUPERADA: 0 discrepancias.**

**Reporte:** outputs/v3/verificacion_entorno_limpio.txt.

**Commit final:** `b784ab8e149ecfaf187d46c5f783fe06c72e4fd0` (2026-12-10), en `master`.

**Autorizado por:** Autor; ejecutado por Ingeniero de pipeline.

---

### D-V3-054 — Verificación de figuras y verificación final

**Motivación:** observación del director: las comprobaciones deben fallar explícitamente ante inconsistencias entre datos, modelos, métricas, tablas **y figuras**; `run_all_v3.py --verificar` no comparaba figuras.

**Cambio:** `run_all_v3.py` fija `SOURCE_DATE_EPOCH=0` en el entorno de cada subproceso (modo normal y `--verificar`), para que matplotlib incruste una fecha de creación fija en los PDF (misma figura → mismo archivo). Se añadió `comparar_figuras()`: recorre `outputs/v3/figures/` con subcarpetas; un PNG se compara por su arreglo de píxeles RGBA vía Pillow (ignora metadatos embebidos, p. ej. "Software"); un PDF, por el SHA-256 de sus bytes. Figuras faltantes en la regeneración o nuevas no versionadas también cuentan como discrepancia y se suman al total (código de salida 1 si hay alguna). El docstring del módulo se actualizó para reflejar que las figuras ya se comparan (se quitó la nota de que no se comparaban). Pruebas nuevas en `tests/test_run_all_verificacion.py`: un PNG con un píxel distinto, un PNG idéntico con metadatos distintos (no debe contar como diferencia), un PDF distinto, una figura faltante y una figura nueva no versionada.

**Figuras regeneradas (paso 5 del protocolo, entorno virtual limpio D-V3-051, modo normal):** `python run_all_v3.py` regeneró los 32 PDF de `outputs/v3/figures/` (con fecha fija) y el manifiesto `v10_manifiesto_resultados.csv`. `git diff --name-only -- '*.csv' '*.joblib' data/processed` mostró además `v4_busqueda_completa.csv`, `v4_ponderacion.csv` y `v4_seleccion_top10.csv`, en las que la única columna distinta era `fit_time_s` (tiempo de entrenamiento, ya documentado como no determinista); se restauraron con `git checkout`. `outputs/v3/RESUMEN_V13.md` y `RESUMEN_V15.md` también cambiaron, solo en los hashes SHA-256 listados de las figuras PDF regeneradas (ninguna cifra de resultado); se regeneraron con SOURCE_DATE_EPOCH=0 para que listen los hashes de los PDF con fecha fija; solo cambiaron esos hashes y se verificó que coinciden con los archivos. Ningún PNG, modelo, métrica ni el conjunto de datos cambiaron.

**Primera ejecución de la verificación con figuras:** FALLIDA, 4 discrepancias. Eran 4 PNG en `outputs/v3/figures/tesis/` que ningún script genera: copias manuales incorporadas en el commit `af772b6`. Tres eran versiones antiguas de las figuras v1 y la cuarta, una copia idéntica de `figures/v5_errores_en_el_tiempo.png`. Ningún script ni documento las citaba y la tesis no las usa, así que se eliminaron del repositorio. Segunda ejecución: **VERIFICACION SUPERADA: 0 discrepancias.**

**Resultado (entorno virtual limpio de D-V3-051, Python 3.14.4, Windows-11-10.0.26300):** pipeline completo regenerado en 819,3 s (33 pasos). Modelos: 11 con hash idéntico, 0 con hash distinto, 0 faltantes (de 11). Tablas CSV: 76 idénticas (tolerancia 1e-9), 0 con diferencia, 0 faltantes, 4 no comparables (históricas o manifiesto), 0 no legibles, 0 nuevas (de 80 ya versionadas). Figuras: 76 idénticas (PNG por píxeles, PDF por SHA-256), 0 con diferencia, 0 faltantes, 0 nuevas (de 76 ya versionadas). Conjunto de datos: `data/processed/dataset_v3.csv` idéntico (tolerancia 1e-9), 10892 filas.

**VERIFICACION SUPERADA: 0 discrepancias.**

**Reporte:** outputs/v3/verificacion_entorno_limpio.txt.

**Commit final:** `549c1c64ab72b324e4c44509fa703e77754d444d` (2026-12-10), en `master`.

**Autorizado por:** Autor; ejecutado por Ingeniero de pipeline.

---

### D-V3-055 — Verificación de sobreajuste en desarrollo

**Motivación:** observación de la codirectora: no era claro cómo se verifica que no haya sobreajuste durante el entrenamiento.

**Diseño:** script nuevo `src/v21_sobreajuste.py` (reutiliza de `v4_comun`: `filas_de`, `pesos_clase`, `macro_f1`, `familia_de`, `metricas_t1`, `obtener_factory`, `construir_pipeline`, `PRED_COLS`, `CLASS_ORDER`, `FAMILIA_ORDER`; no importa `v4_busqueda.py`). Solo desarrollo (pliegues 1, 2 y 3; el bloque final nunca se carga, verificado con `assert_no_bloque_final`). Para cada una de las 58 configuraciones de `outputs/v3/tables/v4_busqueda_completa.csv` (estandarización por familia: LR y SVM con ella, RF y HGB sin ella) y cada pliegue, se ajusta el modelo exactamente como `evaluar_configuracion` (mismos pesos de clase del entrenamiento del pliegue, semilla 42) y se calculan macro-F1 T3, macro-F1 T2, FAR T1 y recall de falla T1 (política P1) tanto en ESE entrenamiento como en la validación del mismo pliegue. No se modifica ningún script ni tabla existente; ningún modelo congelado cambia. Tablas: `v21_sobreajuste_pliegues.csv` (174 filas, una por configuración y pliegue) y `v21_sobreajuste_resumen.csv` (58 filas, una por configuración, ordenada como `v4_busqueda_completa.csv`).

**Control de consistencia:** macro_f1_T3_val_prom de cada una de las 58 configuraciones coincide con macro_f1_T3 de `v4_busqueda_completa.csv` (máxima diferencia absoluta 1,11e-16, tolerancia 1e-9) — **OK**.

**Resultados (`v21_sobreajuste_resumen.csv` y `v21_sobreajuste_pliegues.csv`):**

Random Forest elegido (`{'max_depth': None, 'min_samples_leaf': 1, 'max_features': 'sqrt'}`): macro_f1_T3_train_prom = 0,9994, macro_f1_T3_val_prom = 0,9811, brecha_T3_prom = 0,0182 (mín. 0,0137, máx. 0,0234). Macro-F1 de validación por pliegue: pliegue 1 = 0,9766, pliegue 2 = 0,9853, pliegue 3 = 0,9814.

Mejor HistGradientBoosting (`{'learning_rate': 0.1, 'max_leaf_nodes': 15, 'min_samples_leaf': 20, 'l2_regularization': 1, 'max_iter': 100}`): macro_f1_T3_train_prom = 1,0000, macro_f1_T3_val_prom = 0,9800, brecha_T3_prom = 0,0200 (mín. 0,0148, máx. 0,0264).

Brecha_T3_prom mínima / mediana / máxima por familia (de las 58 configuraciones): LR 0,0337 / 0,0640 / 0,0729; RF 0,0100 / 0,0193 / 0,0301; HGB 0,0200 / 0,0224 / 0,0253; SVM 0,0073 / 0,0178 / 0,0265.

**Efecto en las conclusiones:** ningún modelo congelado ni la regla de selección cambian. Los resultados anteriores son informativos: la brecha train-validación del modelo elegido (≈0,018 en macro-F1 T3) es del mismo orden que la del resto de las 58 configuraciones evaluadas (incluida la mejor HGB, con brecha ligeramente mayor, 0,020, pese a ajustar perfectamente el entrenamiento) y no sugiere un sobreajuste distintivo frente a las demás.

**Verificación completa (entorno virtual limpio de D-V3-051, Python 3.14.4, Windows-11-10.0.26300):** pipeline completo regenerado en 1283,0 s (34 pasos, incluye V21). Modelos: 11 con hash idéntico, 0 con hash distinto, 0 faltantes (de 11). Tablas CSV: 78 idénticas (tolerancia 1e-9), 0 con diferencia, 0 faltantes, 4 no comparables (históricas o manifiesto), 0 no legibles, 0 nuevas (de 82 ya versionadas). Figuras: 76 idénticas (PNG por píxeles, PDF por SHA-256), 0 con diferencia, 0 faltantes, 0 nuevas (de 76 ya versionadas). Conjunto de datos: data/processed/dataset_v3.csv idéntico (tolerancia 1e-9), 10892 filas.

**VERIFICACION SUPERADA: 0 discrepancias.** Reporte: outputs/v3/verificacion_entorno_limpio.txt.

**Commit final:** `1082401efb1b0c87ec4fdbbae8b254bbb0251b2c` (2026-12-14), en `master`.

**Autorizado por:** Autor; ejecutado por Ingeniero de pipeline.

---

### D-V3-056 — Observaciones del director sobre el capítulo 3 (aliasing, ACF, firmas)

**Motivación:** observaciones del director (2026-12-15) sobre el capítulo 3 (OE1): (A) la ventana móvil de amplitud podía cruzar la discontinuidad de 3,92 s de F6; (B) la banda de control de la firma eléctrica usaba un margen fijo arbitrario (1 cuenta ADC) sin justificación estadística; (C) la figura de amplitud no distinguía bien control de falla; (D) la figura de ACF no mostraba el periodo medido ni separaba el régimen transitorio de F0 del estable; (E) el aliasing solo se había calculado con una frecuencia de muestreo (la mediana) y en rejilla de ω, no con los tiempos reales. Solo región de desarrollo (`region_desarrollo` de `v15_oe1_analisis.py`); no se reentrenó ningún modelo; no cambia ninguna tabla de V0–V17 ni de V20–V21; semilla 42 en todo remuestreo; `SOURCE_DATE_EPOCH=0` antes de escribir figuras.

**Cambio A (ventanas móviles, `src/v18_oe1_firmas.py::amplitud_causal`):** el sub-segmento de la ventana causal (W=46) ahora se corta cuando hay un salto de `row_id` **o** cuando la fila está marcada `discontinuidad` (dt > 0,3 s), con el mismo patrón ya usado en `features_v3.py::CausalWindow` (D-V3-015). Antes solo se cortaba por salto de `row_id`, por lo que la ventana de F6 podía cruzar su discontinuidad de 3,92 s. Docstring del módulo y de la función actualizados.

**Cambio B (banda de control, `construir_banda`/`construir_firmas`):** se reemplazó el margen fijo de 1 cuenta ADC por una banda con justificación estadística: para los seis bloques de control (los tres tercios de F0 en régimen + F6, F7, F8) y para cada condición F1–F8, mediana e IC95% por bootstrap de bloques móviles (bloque = 92 filas = 2W, 2000 réplicas, semilla 42, sobre filas válidas en orden de `row_id`). `banda_inf`/`banda_sup` = mínimo de los límites inferiores / máximo de los límites superiores de los 6 bloques. `oe1_firmas_electricas.csv`: la columna `firma_concluyente` se reemplazó por `resultado_banda` ("por debajo de la banda" / "por encima de la banda" / "solapa la banda", "control" para F6–F8); se añadieron `mediana, ic95_inf, ic95_sup, q1, q3, banda_inf, banda_sup, auc_vs_control` (este último, AUC simetrizado de la condición frente al conjunto de los bloques de control, excluyendo el propio bloque cuando la condición es F6/F7/F8). La palabra "concluyente" no aparece en ningún archivo de salida (verificado con un assert en `construir_firmas`).

**Cambio C (figura, `oe1_f7_firmas`):** se rehizo como dos diagramas de caja (Ia, Ib) con la misma escala vertical (`sharey`): Q1–Q3, mediana y bigotes en percentiles 5/95 (sin atípicos, `whis=(5,95)`), orden F0 régimen inicial, F0 en régimen, F1–F5, F6–F8, banda de control en franja gris, cajas de control (F0 ambos regímenes, F6, F7, F8) en gris y cajas de falla (F1–F5) en color.

**Cambio D (ACF, `src/v19_oe1_figuras_capitulo3.py::figura_acf_ejemplos`):** dos paneles (corrientes: Ia; térmicas: T1) con la misma escala vertical [−1, 1]; líneas +1/e y −1/e; en el panel de corrientes, una línea vertical (agrupando condiciones cuyo periodo difiere en ≤2 muestras) con el periodo aparente medido (`_primer_periodo`), anotado en muestras; se añadieron las curvas de Ia y T1 de F0 separadas por régimen (inicial, t<111,4 s; estable, t≥111,4 s; estilos punteado/raya-punto), sin quitar la curva de F0 completo ya existente. Tabla nueva `oe1_acf_regimenes_F0.csv` (16 filas = 8 canales × 2 regímenes).

**Cambio E (aliasing con las dos fs y tiempos reales, `src/v15_oe1_analisis.py`, sección 5b):** tabla nueva `oe1_aliasing_fs.csv` (9 filas, una por condición, sin atribuir causa): `fs_mediana_hz` (de `oe1_t3_auditoria_corridas`), `fs_duracion_hz=(n-1)/duración`, `periodo_medido_muestras` (ya calculado), `fe_nominal_hz=6·10/(2π)=9,5493`, periodo aparente predicho por cada fs (`periodo_pred_fs_mediana`, `periodo_pred_fs_duracion`, con su `k` = entero más cercano a fe/fs) y, para cada fs, las dos ramas de fe compatibles con el periodo medido. Lomb-Scargle sobre los tiempos reales `t_s` (sin asumir muestreo uniforme; F0 restringido al régimen estable; se eliminan marcas de tiempo repetidas, se centra la señal, rejilla 0,01–15 Hz paso 0,001 Hz): tabla nueva `oe1_lombscargle_picos.csv` (54 filas = 9 condiciones × 2 canales × 3 picos), con una columna descriptiva que indica si el pico está a menos de 0,05 Hz de fe_nominal o de su alias con cada fs.

**Cifras nuevas:**

`oe1_firmas_electricas.csv` (antes/después, canales Ia/Ib): el patrón de separación de las 5 fallas eléctricas no cambia (F1, F3, F4, F5 fuera de la banda tanto con el margen fijo anterior como con la banda bootstrap; F2 solapa la banda en ambos métodos). La banda bootstrap sí distingue señal adicional en los canales de bus que antes quedaban todos "False": en IDC, F5 queda "por debajo de la banda" (auc_vs_control=0,8385); en VDC, F3 y F4 quedan "por debajo de la banda" (auc_vs_control=0,6705 y 0,9504); en VD, F5 queda "por debajo de la banda" (auc_vs_control=0,932). F6/F7/F8 quedan "control" en los 5 canales, como antes. Banda de control resultante: Ia [76,782, 89,690], Ib [77,327, 94,208], IDC [1,043, 1,754], VDC [1,027, 1,486], VD [0,771, 1,354].

`oe1_aliasing_fs.csv`: fs_mediana_hz = 9,901 Hz (igual en las 9 condiciones, es la fs global de muestreo); fs_duracion_hz varía por condición entre 9,7801 (F3) y 9,7843 (F1); fe_nominal_hz = 9,5493 Hz; periodo_pred_fs_mediana = 28,15 muestras (igual para las 9, ya que fs_mediana es la misma); periodo_pred_fs_duracion entre 41,63 (F1) y 42,38 (F3); ninguno coincide con el periodo medido real (36–46 muestras según condición).

`oe1_lombscargle_picos.csv`: en las 9 condiciones y ambos canales (Ia, Ib), los 3 picos principales caen todos entre 0,212 y 0,214 Hz (potencia normalizada entre 0,39 y 0,98 según condición), marcados "cerca_de_fe_nominal_o_alias=True" en todos los casos (están a menos de 0,05 Hz del alias de fe_nominal con fs_duracion, ≈0,21–0,23 Hz según condición). Es descriptivo: no se atribuye causa; se observa que esta frecuencia coincide aproximadamente con fa=fs/periodo≈9,901/46≈0,215 Hz, ya reportado en `oe1_aliasing_mejor_ajuste.csv` (D-V3-041).

`oe1_acf_regimenes_F0.csv`: régimen inicial (n=1090 filas): Ia y Ib no tienen periodo aparente definido (NaN, consistente con la nota ya existente "el primer tercio de F0 no oscila"); primer rezago con |ρ|<1/e en 16 (Ia) y 21 (Ib) muestras. Régimen estable (n=2296 filas): periodo aparente = 36,0 muestras en Ia y en Ib (igual al periodo medido ya reportado para F0 completo en `oe1_aliasing_mejor_ajuste.csv`/`oe1_aliasing_fs.csv`); primer rezago con |ρ|<1/e en 9 muestras (ambos canales). T3 muestra la mayor autocorrelación residual de las térmicas (ρ(50)=0,397 en ambos regímenes); las demás térmicas y de bus decorrelacionan antes del rezago 2.

**Efecto en las conclusiones:** ningún modelo cambia (no se reentrenó nada; no se tocó ninguna tabla de V0–V17 ni de V20–V21). Las observaciones A–E son correcciones y ampliaciones descriptivas del capítulo 3 (OE1): la ventana causal ya no cruza discontinuidades conocidas, la banda de control tiene ahora justificación estadística explícita (y revela algo más de señal en los canales de bus sin cambiar la conclusión sobre los 5 canales eléctricos principales), y los análisis de ACF/aliasing/Lomb-Scargle quedan más completos y transparentes, sin atribuir causa.

**Commit final:** `9634b4ddd69357d8c4e81b9e190f0c8230a200a2` (2026-12-15), en `master`.

**Autorizado por:** Autor; ejecutado por Ingeniero de pipeline.

---

### D-V3-057 — Desviación estándar móvil de las corrientes como predictor (solo desarrollo)

**Motivación:** el director observó que el capítulo 3 (OE1) ya identifica la desviación estándar móvil de Ia/Ib como discriminativa (D-V3-048/056), pero esa característica nunca se incorporó al aprendizaje (V4–V9 solo usan S_RAW y otros conjuntos sin esta variable). Pidió incluirla con una ventana coherente con la periodicidad observada, analizar su sensibilidad a la longitud de ventana y cuantificar su capacidad discriminativa, solo con los datos de desarrollo.

**Diseño:** script nuevo `src/v22_std_movil.py` (reutiliza de `v4_comun`: `filas_de`, `pesos_clase`, `macro_f1`, `familia_de`, `metricas_t1`, `obtener_factory`, `construir_pipeline`, `FAMILIA_ORDER`, `RANDOM_STATE`, `df`, `manifiesto`; de `config_v3`: `PRED_COLS`, `CLASS_ORDER`; y `region_desarrollo` de `v15_oe1_analisis`; no reutiliza `evaluar_configuracion` ni `promedio_pliegues`, para controlar directamente el subconjunto de filas y columnas de cada W). La configuración de Random Forest (semilla 42) se lee de `outputs/v3/tables/v4_seleccion.json`, igual que `v4_comparaciones.py`, no se reescribe a mano.

Variable: desviación estándar móvil CAUSAL (ddof=1) de Ia y de Ib, ventana W, calculada POR CORRIDA (`run_id`) ANTES de partir en pliegues (usa solo filas anteriores de la misma corrida: es causal, sin fuga); el sub-segmento se corta cuando salta `row_id` o cuando la fila está marcada `discontinuidad`, el mismo criterio de D-V3-056. Ventanas evaluadas: W ∈ {10, 20, 28, 42, 46, 60, 92} (28 y 42 son los periodos aparentes predichos con cada fs, oe1_aliasing_fs.csv; 46 es la ventana ya usada en el capítulo 3; 92 = 2·46).

Dos tablas: `v22_std_auc.csv` (capacidad discriminativa por AUC simetrizado, solo región de desarrollo, por W y canal) y `v22_std_desarrollo.csv` (desempeño en desarrollo con el Random Forest elegido, comparando S_RAW frente a S_RAW + std_Ia_W + std_Ib_W, sobre las filas comunes válidas para W=92 y, por separado, sobre las filas propias de cada W). No se reentrena ningún modelo congelado ni se cambia ninguna tabla de V0–V17 ni de V20–V21.

**Control:** S_RAW con todas las filas (sin restricción de W) reproduce macro_f1_T3=0,9811 y FAR_T1=0,0177 de `v4_conjuntos_sin_filas_comunes.csv`, a 4 decimales — **OK**.

**Resultados:** `v22_std_auc.csv` — la mediana del AUC simetrizado de los 36 pares de condiciones sube con W: 0,7186/0,7485 (Ia/Ib) en W=10, 0,8968/0,9427 en W=28, y llega a 1,0 en Ia y en Ib desde W=42 en adelante (número de pares con AUC_sim≥0,9 (Ia/Ib): 9/8 en W=10, 18/21 en W=28, 22/22 en W=42, 25/25 en W=46, 24/24 en W=60, 25/25 en W=92). El AUC de F0 frente a cada falla eléctrica (F1–F5) es más moderado (0,50–0,76 según W y canal) porque aquí F0 es TODA la región de desarrollo (incluye el transitorio inicial de arranque, con amplitud variando de ~0 a ~90 cuentas), a diferencia de `oe1_firmas_electricas.csv` (que usa solo F0_en_régimen como referencia); los pares que no involucran a F0 (en particular, fallas eléctricas frente a F6–F8) son los que llevan la mediana a 1,0.

`v22_std_desarrollo.csv` — bajo las filas comunes (las válidas para W=92, usadas igual para los 7 W), S_RAW es idéntico en las 7 filas (macro_f1_T3_prom=0,8548, FAR_T1_prom=0,0142, control de consistencia interno), y S_RAW_STD_W mejora con W hasta macro_f1_T3_prom=0,8723 y FAR_T1_prom=0,0 en W=46/92. Bajo las filas propias de cada W (más datos en W chico, menos en W grande), la mejora es más clara: en W=46, S_RAW_STD_W alcanza macro_f1_T3_prom=0,9997 (mín. 0,9992, máx. 1,0) y FAR_T1_prom=0,0 frente a S_RAW=0,9729/0,0183 en las mismas filas; en W=42, S_RAW_STD_W=0,9978 frente a S_RAW=0,9803; en W=60, S_RAW_STD_W=0,9996 frente a S_RAW=0,9778. En W=10 y W=20 (menores que el periodo real) la mejora es marginal o nula (W=10: S_RAW_STD_W=0,9797 vs S_RAW=0,9814, ligeramente peor). Latencia mínima añadida (W/9,78 s): 1,02 s (W=10) a 9,41 s (W=92); en W=46 (el mejor resultado), 4,70 s.

**Efecto:** informativo para el capítulo 4; el modelo congelado (RF elegido, S_RAW, protocolo vigente) no cambia. El resultado sugiere que una ventana coherente con la periodicidad observada (W≈42–46) sí aporta capacidad discriminativa adicional sobre S_RAW en desarrollo, mientras que ventanas mucho más cortas (W=10) no la aportan; no se modifica ningún modelo congelado ni ninguna tabla de V0–V17/V20–V21 a partir de este hallazgo.

**Verificación completa:** entorno virtual limpio de D-V3-051 (Python 3.14.4, Windows-11-10.0.26300); pipeline completo regenerado en 1670,9 s (35 pasos, incluye V22). Modelos: 11 con hash idéntico, 0 con hash distinto, 0 faltantes (de 11). Tablas CSV: 83 idénticas (tolerancia 1e-9), 0 con diferencia, 0 faltantes, 4 no comparables (históricas o manifiesto), 0 no legibles, 0 nuevas (de 87 ya versionadas). Figuras: 76 idénticas (PNG por píxeles, PDF por SHA-256), 0 con diferencia, 0 faltantes, 0 nuevas (de 76 ya versionadas). Conjunto de datos: `data/processed/dataset_v3.csv` idéntico (tolerancia 1e-9), 10892 filas.

**VERIFICACION SUPERADA: 0 discrepancias.** Reporte: outputs/v3/verificacion_entorno_limpio.txt.

**Commit final:** `02a55d23eea71c6eb1895a87b850487cdadb77e4` (2026-12-15), en `master`.

**Autorizado por:** Autor; ejecutado por Ingeniero de pipeline.

---

### D-V3-058 — Bootstrap circular y legibilidad de la figura de autocorrelación

**Motivación:** dos observaciones del director (2026-12-15) sobre lo entregado en D-V3-056: (1) en `oe1_firmas_electricas.csv`, la mediana de F4/Ib (9,748) quedaba FUERA de su propio IC95% [9,655; 9,724]; (2) la figura `oe1_f11_acf_ejemplos` tenía la leyenda dentro de los paneles y las etiquetas de periodo/brecha en una posición que podía confundirse con las curvas.

**Problema (bootstrap):** `bootstrap_mediana_ic` (D-V3-056) usaba un bootstrap de bloques MÓVILES NO circular (los bloques de 92 filas solo podían empezar en posiciones 0..n−92), que submuestrea sistemáticamente los extremos de una serie corta. En F4/Ib (serie corta) esto produjo un IC95% que no contenía la propia mediana muestral, un resultado estadísticamente inválido.

**Cambio (bootstrap):** se reemplazó por un bootstrap de bloques CIRCULAR (Politis y Romano, 1992): cada réplica concatena bloques de 92 filas cuyo inicio se elige con reemplazo entre TODAS las posiciones 0..n−1 (no solo 0..n−92) y que continúan desde el inicio de la serie al pasar el final (índices módulo n), hasta cubrir ≥n filas, recortando a las primeras n. Mismo bloque (92 filas = 2W), mismo número de réplicas (2000) y misma semilla (42) que en D-V3-056. Se añadió a `tests/test_v18_firmas.py` un caso sintético (serie normal de 300 valores, semilla 7) que comprueba que la mediana muestral queda dentro del IC95% de 2000 réplicas del bootstrap circular — pasa.

**Verificación del paso 3 (las 40 filas de `oe1_firmas_electricas.csv`):** con el bootstrap circular, las 40 filas cumplen `ic95_inf <= mediana <= ic95_sup` (0 filas fuera). En particular, F4/Ib ahora es mediana=9,748, IC95%=[9,655; 9,885] (la mediana queda dentro).

**Cambio en `resultado_banda` respecto a D-V3-056:** de las 40 filas, 1 cambia: F3/VDC pasa de "por debajo de la banda" (IC95% antes=[0,911; 1,009], banda=[1,027; 1,486]) a "solapa la banda" (IC95% después=[0,922; 1,198], banda=[1,030; 1,390]) — el bootstrap circular ensancha el límite superior del IC de F3/VDC lo suficiente para que ahora se solape con la banda de control. No cambia ninguna otra fila ni la conclusión sobre los 5 canales eléctricos principales (Ia, Ib siguen separando F1, F3, F4, F5 de la banda; F2 sigue solapando; F6–F8 siguen "control").

**Tabla de firmas antes (D-V3-056, bootstrap móvil no circular) y después (D-V3-058, bootstrap circular)** — columnas `mediana, ic95_inf, ic95_sup, resultado_banda`:

| Falla | Canal | Mediana | IC95 antes | IC95 después | Resultado antes | Resultado después |
|---|---|---|---|---|---|---|
| F1 | Ia | 52,003 | [51,899; 52,230] | [51,837; 52,226] | por debajo de la banda | por debajo de la banda |
| F1 | Ib | 38,723 | [38,570; 38,882] | [38,507; 38,862] | por debajo de la banda | por debajo de la banda |
| F1 | IDC | 1,129 | [1,024; 1,181] | [1,024; 1,187] | solapa la banda | solapa la banda |
| F1 | VDC | 0,973 | [0,928; 1,084] | [0,910; 1,079] | solapa la banda | solapa la banda |
| F1 | VD | 0,710 | [0,688; 1,128] | [0,655; 1,120] | solapa la banda | solapa la banda |
| F2 | Ia | 77,393 | [77,110; 77,700] | [77,119; 77,713] | solapa la banda | solapa la banda |
| F2 | Ib | 77,846 | [77,563; 78,165] | [77,571; 78,167] | solapa la banda | solapa la banda |
| F2 | IDC | 1,068 | [0,987; 1,142] | [0,990; 1,159] | solapa la banda | solapa la banda |
| F2 | VDC | 1,022 | [0,967; 1,073] | [0,974; 1,140] | solapa la banda | solapa la banda |
| F2 | VD | 0,930 | [0,786; 1,148] | [0,810; 1,149] | solapa la banda | solapa la banda |
| F3 | Ia | 48,235 | [48,047; 48,514] | [48,078; 48,381] | por debajo de la banda | por debajo de la banda |
| F3 | Ib | 42,615 | [42,499; 43,434] | [42,510; 42,687] | por debajo de la banda | por debajo de la banda |
| F3 | IDC | 1,263 | [1,032; 1,550] | [1,050; 1,354] | solapa la banda | solapa la banda |
| F3 | VDC | 0,994 | [0,911; 1,009] | [0,922; 1,198] | por debajo de la banda | **solapa la banda (cambia)** |
| F3 | VD | 1,021 | [0,586; 1,223] | [0,604; 1,500] | solapa la banda | solapa la banda |
| F4 | Ia | 9,875 | [9,844; 9,932] | [9,830; 9,945] | por debajo de la banda | por debajo de la banda |
| F4 | Ib | 9,748 | [9,655; 9,724] (mediana fuera) | [9,655; 9,885] | por debajo de la banda | por debajo de la banda |
| F4 | IDC | 0,947 | [0,806; 1,293] | [0,806; 1,293] | solapa la banda | solapa la banda |
| F4 | VDC | 0,880 | [0,851; 0,918] | [0,851; 0,924] | por debajo de la banda | por debajo de la banda |
| F4 | VD | 0,714 | [0,706; 1,166] | [0,691; 1,166] | solapa la banda | solapa la banda |
| F5 | Ia | 17,461 | [17,407; 17,556] | [17,396; 17,544] | por debajo de la banda | por debajo de la banda |
| F5 | Ib | 16,341 | [16,334; 16,371] | [16,288; 16,367] | por debajo de la banda | por debajo de la banda |
| F5 | IDC | 0,988 | [0,916; 0,998] | [0,929; 1,010] | por debajo de la banda | por debajo de la banda |
| F5 | VDC | 1,016 | [0,899; 1,124] | [0,947; 1,090] | solapa la banda | solapa la banda |
| F5 | VD | 0,657 | [0,657; 0,690] | [0,622; 0,690] | por debajo de la banda | por debajo de la banda |
| F6 | Ia | 76,945 | [76,782; 77,140] | [76,744; 77,137] | control | control |
| F6 | Ib | 77,474 | [77,327; 77,623] | [77,327; 77,636] | control | control |
| F6 | IDC | 1,162 | [1,043; 1,506] | [1,072; 1,506] | control | control |
| F6 | VDC | 1,128 | [1,082; 1,205] | [1,088; 1,220] | control | control |
| F6 | VD | 1,084 | [0,935; 1,233] | [0,957; 1,227] | control | control |
| F7 | Ia | 77,135 | [77,034; 77,286] | [77,014; 77,275] | control | control |
| F7 | Ib | 77,663 | [77,580; 77,793] | [77,562; 77,786] | control | control |
| F7 | IDC | 1,133 | [1,087; 1,223] | [1,088; 1,225] | control | control |
| F7 | VDC | 1,201 | [1,149; 1,286] | [1,142; 1,282] | control | control |
| F7 | VD | 1,019 | [0,906; 1,354] | [0,910; 1,354] | control | control |
| F8 | Ia | 82,134 | [81,877; 82,392] | [81,896; 82,392] | control | control |
| F8 | Ib | 82,379 | [82,205; 82,567] | [82,224; 82,549] | control | control |
| F8 | IDC | 1,164 | [1,088; 1,394] | [1,086; 1,355] | control | control |
| F8 | VDC | 1,164 | [1,110; 1,241] | [1,107; 1,273] | control | control |
| F8 | VD | 0,934 | [0,840; 1,186] | [0,847; 1,163] | control | control |

**Problema (figura `oe1_f11_acf_ejemplos`):** la leyenda de las 5 curvas estaba dentro del área de los paneles, y las etiquetas de periodo/brecha podían quedar cerca de las curvas.

**Cambio (figura):** la leyenda de las 5 curvas se movió DEBAJO de los dos paneles, en una sola fila compartida (`fig.legend(loc="lower center", ncol=5)`), fuera del área de las curvas. Las etiquetas "brecha G = 50" y las del periodo aparente agrupado se mantienen en la parte inferior de cada panel; como la brecha (G=50) y el periodo agrupado F7/F4 (≈45-46 muestras) quedan a solo ~4 muestras de distancia, se detectó en la revisión visual que al dejarlas al mismo nivel (y=−0,99) el fondo blanco de una ocultaba por completo el texto de la otra — se corrigió escalonando su altura (periodo en y=−0,99, brecha en y=−0,55), con lo que ambas quedan legibles y sin cruzar ninguna curva. Las líneas ±1/e se mantienen grises y punteadas, con sus etiquetas "+1/e" y "−1/e" en el borde derecho (`clip_on=False`). En el panel de T1 no se dibuja la línea vertical del periodo (no aplica, el periodo aparente solo se mide en Ia/Ib); sí se dibuja la línea y etiqueta de "brecha G = 50", que cae en una zona sin curvas del panel. Verificado visualmente sobre el PNG regenerado (incluyendo recortes ampliados de las zonas de riesgo): no hay texto encima de curvas ni texto superpuesto entre sí.

**Efecto:** no se reentrena ningún modelo ni cambia ninguna tabla de V0–V17/V20–V22 fuera de `oe1_firmas_electricas.csv` y `oe1_regimen_F0.csv` (V18) y `oe1_acf_regimenes_F0.csv`/la figura `oe1_f11_acf_ejemplos` (V19). La única conclusión de capítulo 3 que cambia es la clasificación de F3/VDC (de "por debajo de la banda" a "solapa la banda"); las conclusiones sobre Ia/Ib (las 5 fallas eléctricas principales) no cambian.

**Verificación completa:** entorno virtual limpio de D-V3-051 (Python 3.14.4, Windows-11-10.0.26300); pipeline completo regenerado en 1190,1 s (35 pasos). Modelos: 11 con hash idéntico, 0 con hash distinto, 0 faltantes (de 11). Tablas CSV: 83 idénticas (tolerancia 1e-9), 0 con diferencia, 0 faltantes, 4 no comparables (históricas o manifiesto), 0 no legibles, 0 nuevas (de 87 ya versionadas). Figuras: 76 idénticas (PNG por píxeles, PDF por SHA-256), 0 con diferencia, 0 faltantes, 0 nuevas (de 76 ya versionadas). Conjunto de datos: `data/processed/dataset_v3.csv` idéntico (tolerancia 1e-9), 10892 filas.

**VERIFICACION SUPERADA: 0 discrepancias.** Reporte: outputs/v3/verificacion_entorno_limpio.txt.

**Commit final:** `c3673c53a7dffe743973a8b214efbc1264cab8c7` (2026-12-15), en `master`.

**Autorizado por:** Autor; ejecutado por Ingeniero de pipeline.

---

### D-V3-059 — Amplitud de las corrientes en el conjunto principal (OE2)

**Motivación:** el director pidió incorporar la desviación estándar móvil de las corrientes al conjunto principal del modelo si los resultados de desarrollo la justificaban. D-V3-057 mostró, solo en desarrollo, que S_RAW + std_Ia_46 + std_Ib_46 sube la macro-F1(T3) de 0,9729/0,9803/0,9778 (S_RAW, filas propias de W=42/46/60) a 0,9978/0,9997/0,9996, con FAR_T1=0 en W=46/92. El autor decidió incorporarla.

**Nota sobre el bloque final (importante para la validez de esta decisión):** el modelo S_RAW (protocolo original) **ya fue explorado** en decisiones anteriores (D-V3-022 y posteriores lo seleccionaron, congelaron y documentaron su desempeño de desarrollo repetidamente, aunque el bloque de prueba en sí nunca se abrió para elegir nada). Este paso (D-V3-059, primera parte) tampoco abre el bloque final: solo llega hasta `v4_final.py` (congelamiento). Cuando en un paso posterior se evalúe el modelo S_RAW_STD46 en el bloque de prueba, esa evaluación será una **reevaluación posterior a la selección** de un modelo cuya arquitectura de variables (incluir std_Ia_46/std_Ib_46) fue decidida DESPUÉS de haber visto resultados de desarrollo relacionados (D-V3-048/056/057) en el mismo dataset — no una prueba ciega confirmatoria independiente. Esta distinción debe conservarse en el capítulo de resultados: el desempeño en prueba de S_RAW_STD46, aunque válido como medición, no tiene el mismo estatus epistémico de "prueba no vista antes de cualquier decisión" que tuvo originalmente S_RAW.

**Diseño:** `config_v3.CONJUNTO_PRINCIPAL` (variable de entorno, por defecto `"S_RAW"`): con `"S_RAW_STD46"`, `OUT_V3` pasa de `outputs/v3/` a un árbol de salidas PARALELO `outputs/v3_std46/` (misma raíz `V3_OUTPUT_ROOT`); con `"S_RAW"` (por defecto), todo queda exactamente igual que antes — verificado (control a). `features_v3.columnas_modelo(d)` devuelve `d[PRED_COLS]` (S_RAW) o `PRED_COLS + std_Ia_46 + std_Ib_46` (S_RAW_STD46), esta última pegada por `(FDD,row_id)` desde una tabla calculada UNA sola vez sobre el dataset completo por `v22_std_movil.construir_std_lookup`/`std_movil_causal` (D-V3-057, reutilizada sin copiar: causal, ddof=1, W=46, por corrida, cortada en saltos de `row_id`/`discontinuidad`). `columnas_modelo_validas(d)` añade la máscara de filas sin NaN (las primeras 45 de cada sub-segmento quedan sin valor en modo S_RAW_STD46; con S_RAW la máscara es siempre verdadera). Se usa `columnas_modelo`/`columnas_modelo_validas` SOLO donde se construyen las entradas de los 4 clasificadores supervisados (LR/RF/HGB/SVM): `v4_comun.evaluar_configuracion` (usada por `v4_busqueda.py`, la búsqueda en rejilla completa de 58 configuraciones, y por la fila "elegido" de `v4_comparaciones.py` sección 5a, ponderación), el chequeo de `n_iter_` de HGB en `v4_busqueda.py`, la fila "elegido" de `v4_tareas.py` (T4/T5) y "elegido"/"competidor" (incl. las 10 semillas) de `v4_final.py`. Las filas de entrenamiento sin valor de std se excluyen (pesos de clase recalculados con las filas que quedan); se verifica con un `assert` que NINGUNA fila de validación (ni, por construcción, del bloque final, que nunca se carga en estos pasos) quede sin valor — no fue necesario detenerse, el assert nunca falló en las 3+3+2 evaluaciones realizadas (grid de 58 configs × 3 pliegues, T4/T5 × 3 pliegues, elegido/competidor + 10 semillas del pliegue 3). Los métodos de referencia B0–B4 (`v4_referencias.py`) y los detectores de una clase IF/OCSVM/PCA (`v4_detectores.py`) NO usan `columnas_modelo`: siguen con PRED_COLS/THERMAL_COLS, sin cambios (verificado con un test de código fuente, `tests/test_conjunto_principal.py`).

**Judgment call (v4_comparaciones.py, "solo la fila del conjunto principal"):** de las 4 secciones de ese script, solo la 5a (ponderación, `v4_ponderacion.csv`, que usa `factory_elegido` vía `evaluar_configuracion`) se conmuta con `columnas_modelo`. La sección 5b (`v4_conjuntos_variables.csv`/`v4_conjuntos_sin_filas_comunes.csv`) compara EXPLÍCITAMENTE conjuntos de variables nombrados (S_RAW, S_WIN_5/10/20, S_FASE, S_ELEC_TREL), con "S_RAW" como una fila histórica fija de esa tabla, no como el conjunto principal vigente — se deja intacta (sigue usando `train[PRED_COLS]` literal) para no confundir la comparación descriptiva con el conjunto operativo. Las secciones 5c (sensibilidad a G) y 5d (persistencia) también se dejan con PRED_COLS literal: son análisis de robustez adicionales sobre el modelo elegido, fuera del alcance mínimo pedido para este paso. Sus resultados SÍ cambian frente a D-V3-057 porque el modelo elegido/competidor en sí cambió (ver más abajo), pero sus variables de entrada no.

**Pasos ejecutados** (`CONJUNTO_PRINCIPAL=S_RAW_STD46`, `SOURCE_DATE_EPOCH=0`, sin abrir el bloque final, solo hasta `v4_final.py`): `v2_particiones.py` (reutilizando `v1_duplicados_previos.csv` ya existente, copiado de `outputs/v3/tables/` — es un insumo de solo lectura, no se regenera por este conjunto de pasos), `v3_variables.py`, `v4_referencias.py`, `v4_busqueda.py`, `v4_seleccion.py`, `v4_comparaciones.py`, `v4_tareas.py`, `v4_detectores.py`, `v4_final.py`.

**Control a (modo por defecto intacto):** con `v4_comun.evaluar_configuracion` y los demás scripts modificados, pero SIN la variable de entorno, se reconstruyeron `v4_busqueda_completa.csv`, `v4_ponderacion.csv`, `v4_seleccion.json`, `v4_conjuntos_variables.csv`, `v4_sensibilidad_gap.csv`, `v4_persistencia.csv`, `v4_tareas_desarrollo.csv`, `v4_umbrales.csv`, `v4_modelos_hashes.csv` y `v4_semillas.csv` bajo `outputs/v3/`: `git status --short outputs/v3/` queda limpio (0 cambios) tras cada regeneración, salvo dos diferencias de `fit_time_s` (tiempo de ajuste, ya documentado como no determinista en `run_all_v3.py --verificar`) revertidas con `git checkout`, nunca en `macro_f1_T3`/`FAR_T1`/`tamano_bytes`/hashes de modelo — **OK**.

**Control b (reproduce D-V3-057):** en `outputs/v3_std46/tables/v4_busqueda_completa.csv`, la fila de Random Forest `{'max_depth': None, 'min_samples_leaf': 1, 'max_features': 'sqrt'}` da macro_f1_T3=0,9997 (0,999740), igual a 4 decimales a S_RAW_STD_W con W=46 en filas "propias" de `v22_std_desarrollo.csv` (0,9997) — **OK**.

**Control c (referencias y detectores sin cambios):** entre `outputs/v3/tables/` y `outputs/v3_std46/tables/`: `v4_referencias_desarrollo.csv` y `v4_b2_umbral.csv` (B0/B1/B2/B4) idénticos; `v4_umbrales.csv` (IsolationForest/OneClassSVM/PCA_monitoring) idéntico; filas B0/B3_centroide/B4_LR_termica/B4_sin_pesos de `v4_tareas_desarrollo.csv` idénticas; hashes SHA-256 de `v4_modelos_hashes.csv` idénticos para B0, B1, B2, B3_centroide, B4_LR_termica, B4_sin_pesos, IsolationForest, OneClassSVM y PCA_monitoring (solo difieren, como se espera, `elegido_RF` y `competidor_HGB`, porque sus hiperparámetros elegidos cambiaron) — **OK**.

**Resultados (`outputs/v3_std46/tables/v4_busqueda_completa.csv`, 58 configuraciones):** las 3 mejores son un EMPATE a 4 decimales en RF: `{'max_depth': None,...}`, `{'max_depth': 10,...}` y `{'max_depth': 5,...}` (los tres con `min_samples_leaf=1, max_features='sqrt'`), macro_f1_T3=0,999740, macro_f1_T2=1,0, FAR_T1=0, recall=1,0, diferenciados por `complejidad` (número medio de hojas por árbol, ver párrafo "Desempate por complejidad" más abajo): 51,913333 / 48,533333 / 20,283333 respectivamente. Siguen `{'max_depth': None, 'min_samples_leaf': 1, 'max_features': 0.5}` (0,999578) y dos RF con `min_samples_leaf=5` (0,999485, empatadas con 4 configuraciones de HGB). **Configuración elegida** (regla D-V3-022: líder vs. segunda, diferencia 0 < desviación estándar entre pliegues del líder → empate → decide FAR, luego complejidad): RF `{'max_depth': 5, 'min_samples_leaf': 1, 'max_features': 'sqrt'}` (el de menor `complejidad` entre los 3 empatados, 20,283333 hojas en promedio por árbol), macro_f1_T3=0,9997, FAR_T1=0,0, recall_falla_T1=1,0.

**Mejor HistGradientBoosting (competidor principal):** `{'learning_rate': 0.05, 'max_leaf_nodes': 31, 'min_samples_leaf': 50, 'l2_regularization': 0, 'max_iter': 300}`, macro_f1_T3=0,9995 (0,999485).

**Desempate por complejidad:** con S_RAW_STD46, tres Random Forest empatan en macro-F1 y FAR; el desempate por tiempo de entrenamiento del protocolo no es reproducible, por lo que se sustituyó por el número medio de hojas por árbol, que conserva su intención (preferir el modelo más simple). Las tres configuraciones empatadas (macro_f1_T3=0,999740, FAR_T1=0, recall=1,0) tienen complejidad 51,913333 (`max_depth=None`), 48,533333 (`max_depth=10`) y 20,283333 (`max_depth=5`) hojas en promedio por árbol; gana `max_depth=5` por ser la más simple de las tres — el mismo resultado que daba el desempate por tiempo de ajuste (que ya no se usa). En S_RAW la selección no cambia porque el empate se resolvía por FAR: el líder (RF `{'max_depth': None,...}`, FAR_T1=0,017730) ya tiene menor FAR que la segunda (RF `{'max_depth': 10,...}`, FAR_T1=0,018322) dentro del margen (diferencia de macro_f1_T3=0,000379 < desviación estándar del líder=0,004346), así que el desempate por complejidad nunca se evalúa; se confirmó ejecutando `v4_busqueda.py`/`v4_seleccion.py` en modo por defecto: el modelo elegido y el competidor son idénticos a los de antes de este cambio (control a).

**Efecto en las conclusiones:** el modelo congelado en `outputs/v3/` (protocolo S_RAW original) NO cambia; este paso crea un modelo NUEVO, congelado por separado en `outputs/v3_std46/models/`, con FAR_T1=0 y macro_f1_T3=0,9997 en desarrollo (frente a 0,9811 de S_RAW) — una mejora sustancial, consistente con D-V3-057. Pendiente para un paso posterior: la evaluación de este modelo en el bloque de prueba (con la advertencia epistémica ya señalada arriba) y la decisión sobre cuál de los dos árboles (`v3` o `v3_std46`) se usa para el capítulo de resultados final.

**Verificación:** `pytest -q` → 118 passed, 4 skipped (incluye `tests/test_conjunto_principal.py`, 4 pruebas nuevas; `tests/test_seleccion_v3.py` actualizada: el desempate por `fit_time_s` se reemplazó por `complejidad`). No se ejecutó `run_all_v3.py --verificar` en este paso (no se pidió).

**Autorizado por:** Autor; ejecutado por Ingeniero de pipeline.

**Commit final:** `c1fdbff270502a2c9e063b7eba3a92dd68733462` (2026-12-15), en `master`.

---

### D-V3-060 — Reevaluación del modelo con amplitud en el bloque final (OE3)

**Contexto metodológico (reevaluación, no prueba confirmatoria):** el bloque final ya fue abierto y examinado con el modelo S_RAW en decisiones anteriores (D-V3-023 y posteriores congelaron y reportaron su desempeño de prueba repetidamente). Por eso, la evaluación del modelo S_RAW_STD46 (D-V3-059, OE2) en ese mismo bloque final que se documenta aquí es una **reevaluación POSTERIOR a la selección**, no una evaluación confirmatoria independiente: la arquitectura de variables (incluir std_Ia_46/std_Ib_46) se decidió después de ver resultados de desarrollo relacionados (D-V3-048/056/057) sobre el mismo dataset, y el bloque final ya había sido visto por S_RAW antes de que existiera S_RAW_STD46. Los modelos y umbrales de `outputs/v3_std46/` quedaron CONGELADOS en D-V3-059 y no se modificaron después de abrir el bloque final en este paso: aquí solo se generan predicciones/métricas/figuras de reevaluación con `.predict`/`.predict_proba` sobre los pipelines ya ajustados, sin reentrenar nada.

**Cambio 1 — entradas del modelo en los scripts del objetivo 3:** se sustituyó `PRED_COLS` por `features_v3.columnas_modelo`/`columnas_modelo_validas` (D-V3-059) para las entradas de "elegido"/"competidor" (únicamente) en `v5_predicciones.py`, `v5_incertidumbre.py`, `v5_deriva.py`, `v6_importancia.py`, `v9_perturbaciones.py` y `v21_sobreajuste.py` (adaptado para que el capítulo 4 incluya el sobreajuste del modelo nuevo). `v5_eventos.py`, `v8_umbral_deriva.py`, `v6_historia_termica.py`, `v11_figuras_tesis.py`, `v12_figuras_tesis_complementarias.py` y `close_f7_v3.py` no requirieron cambios: solo leen predicciones/tablas ya guardadas. Los métodos de referencia B0–B4 y los detectores IF/OCSVM/PCA siguen con sus variables, sin cambios, en todos los scripts.

Reglas específicas aplicadas:
- **(a) Bloque final causal:** la std móvil de una fila del bloque final (y de validación) se calcula con filas ANTERIORES de la misma corrida, incluidas brecha y validación — es la historia que estaría disponible en operación. Se verifica con un `assert` que ninguna fila de validación/prueba queda sin valor de std46; las primeras filas de **entrenamiento** de cada sub-segmento SÍ carecen de 46 filas previas por construcción y se excluyen (enmascaradas), igual criterio que D-V3-059 (`v5_deriva.py`, bloque "train", es el único de este paso que enmascara en vez de exigir completitud total).
- **(b) Perturbaciones (V9):** se perturban las señales Ia/Ib crudas y la std_Ia_46/std_Ib_46 se RECALCULA desde las señales perturbadas (`_std_recalculada`, usando el dataset completo como contexto causal, para que las primeras filas del bloque conserven la historia real no perturbada de filas anteriores de la misma corrida). Verificado con prueba sintética: un ruido gaussiano cambia std_Ia_46; un desplazamiento (offset) constante NO la cambia (misma ventana, mismo desvío) — `tests/test_v5_v12_std46.py`.
- **(c) Importancia por permutación (V6):** con `CONJUNTO_PRINCIPAL=S_RAW_STD46`, `GRUPOS` pasa de 3 grupos temáticos a 10 grupos individuales (uno por columna de `columnas_modelo`, incluidas std_Ia_46/std_Ib_46); en modo por defecto, `GRUPOS` sigue siendo exactamente los 3 grupos históricos (corrientes/bus/térmicas) — verificado por prueba de código fuente.
- **(d) Ablación (V6):** el conjunto completo (`CONJUNTO_COMPLETO_V6`) pasa a ser `S_RAW_STD46`; se agregaron las filas "sin amplitud" (`S_RAW`) y "solo eléctricas + amplitud" (`S_ELEC_AMPLITUD`: Ia, Ib, IDC, VDC, VD, std_Ia_46, std_Ib_46) vía el transformador nuevo `ConAmplitudStd46` en `features_v3.py`. El resto de conjuntos de la ablación (S_ELEC, S_CORR, S_BUS, S_TABS, S_T1-T3, S_TREL, S_ELEC_TREL, S_HIST, S_CTRL) queda igual que antes.
- **(e) Incertidumbre (V5):** sigue usando bloques por corrida para el bootstrap (sin cambios en ese método); solo las entradas del modelo del lazo de 10 semillas pasan por `columnas_modelo`.

**Control a (modo por defecto intacto):** se ejecutaron V5 a V21 completos bajo `CONJUNTO_PRINCIPAL=S_RAW` (sin la variable) y `git status --short outputs/v3 data` quedó limpio tras cada regeneración, salvo la fila autorreferente de `v10_manifiesto_resultados.csv` (ya documentada como no comparable en `tests/test_v13.py`) — **OK**. En el camino se detectó y corrigió un efecto colateral latente (ver "Hallazgo colateral" más abajo) que afectaba la comparación de figuras de V9 en la primera ejecución de este control; tras la corrección, las 7 figuras de V9 y las de V22 coincidieron exactamente con `HEAD` (0 bytes/píxeles distintos).

**Hallazgo colateral (corregido en la raíz, no solo en el síntoma):** `src/v22_std_movil.py` importaba `region_desarrollo` de `v15_oe1_analisis` a NIVEL DE MÓDULO; `v15_oe1_analisis.py` ejecuta `plt.rcParams.update(...)` (estilo de figura de OE1, fuentes de 9pt) también a nivel de módulo. Como `features_v3._lookup_std46()` importa `v22_std_movil` de forma diferida pero incondicional en cuanto se llama `columnas_modelo`/`columnas_modelo_validas` bajo `CONJUNTO_PRINCIPAL=S_RAW_STD46`, CUALQUIER script de este paso (V4/V5/V6/V9/V21) que dibuje una figura después de esa llamada heredaba silenciosamente el estilo de OE1 para el resto del proceso, sin que `CONJUNTO_PRINCIPAL` tuviera nada que ver con eso. Se detectó porque el control (a) (modo por defecto) mostró las 7 figuras de V9 modificadas en la primera ejecución aunque las tablas subyacentes eran bit a bit idénticas a `HEAD`; una comparación de dimensiones de píxel confirmó un cambio de `bbox_inches="tight"` consistente con fuentes más pequeñas. **Corrección de raíz:** se volvió diferido (dentro de `main()`, su único sitio de uso) el import de `region_desarrollo` en `v22_std_movil.py` — esto protege a TODOS los consumidores actuales y futuros de `v22_std_movil` (no solo V9), incluida la ruta `columnas_modelo` → `_lookup_std46` → `import v22_std_movil`.

**Ejecución (`CONJUNTO_PRINCIPAL=S_RAW_STD46`, `SOURCE_DATE_EPOCH=0`, bloque final ya abierto por D-V3-059/OE2):** `v5_predicciones.py` a `v12_figuras_tesis_complementarias.py` (incluidos `close_f7_v3.py` y `v10_cierre.py`) y `v21_sobreajuste.py`, todos con código de salida 0. Se corrigieron dos errores encontrados en la primera corrida: (1) `v5_deriva.py` exigía completitud de std46 también en el bloque "train" (que por construcción tiene filas iniciales sin las 46 previas); se corrigió para enmascarar solo "train" y seguir exigiendo completitud en "val_pliegue3"/"prueba". (2) `_std_recalculada` (V9) fallaba con `LossySetitemError`/`TypeError` al sustituir Ia/Ib (columnas enteras en el dataset original) por valores perturbados (float); se corrigió convirtiendo esas columnas a `float64` antes de la sustitución.

**`run_all_v3.py`:** con `CONJUNTO_PRINCIPAL=S_RAW_STD46`, tanto el modo normal como `--verificar` ejecutan la lista filtrada `PASOS_STD46` (V2–V12 y V21; nunca V1, V13/V15/V18-V20/V22) y comparan/escriben bajo `outputs/v3_std46/` en vez de `outputs/v3/`; `CONJUNTO_PRINCIPAL` se propaga al entorno de cada subproceso. Se corrigió `_preparar_prerequisitos_std46` para crear también `outputs/<árbol>/figures/` (antes solo creaba `tables/`): esa carpeta la crea normalmente `v1_auditoria_descriptiva.py` (V1), que `PASOS_STD46` nunca ejecuta, así que un destino nuevo (p. ej. el directorio temporal aislado de `--verificar`) fallaba con `FileNotFoundError` en el primer script que guarda una figura (`v2_acf_neff.py`). Al reconstruir `outputs/v3_std46/` para esta verificación también se encontró que sus tablas/figuras de ACF y tamaño efectivo (`v2_acf_resumen.csv`, `v2_tamano_efectivo.csv`, `v2_acf_curvas.{pdf,png}`) nunca se habían generado en D-V3-059 (son diagnósticos del dataset, independientes de `CONJUNTO_PRINCIPAL`); se generaron ahora con `v2_acf_neff.py` y se confirmó que su contenido es idéntico byte a byte al de `outputs/v3/`.

**Pruebas nuevas (`tests/test_v5_v12_std46.py`):** la std causal del bloque final usa solo filas anteriores de la misma corrida (y no de corridas distintas ni de filas futuras); V9 recalcula std_Ia_46/std_Ib_46 tras perturbar (ruido la cambia, un desplazamiento no); el modo por defecto deja `v6_ablacion.CONJUNTOS_V6` y `v6_importancia.GRUPOS` exactamente iguales a antes de este cambio. `pytest -q`: **121 passed, 4 skipped.**

**Cifras principales — bloque final ("prueba"), modelo elegido (RF, `max_depth=5, min_samples_leaf=1, max_features='sqrt'`), S_RAW_STD46 frente a S_RAW:**

| métrica | S_RAW_STD46 | S_RAW |
|---|---|---|
| macro-F1 (T1, binaria falla/normal vía FAR/recall) | FAR=0,0186, recall=1,0 (P1) | FAR=0,1176, recall=0,9985 (P1) |
| macro-F1 (T2, familias) | 0,9923 | 0,9505 |
| macro-F1 (T3, 9 clases) | 0,9946 | 0,9383 |
| FAR_T1 / recall_T1 con P2 (umbral fijo) | FAR=0,3702, recall=1,0 | FAR=0,4435, recall=1,0 |

La matriz de confusión de T3 (elegido, bloque final) bajo S_RAW_STD46 tiene las 8 clases de falla (F1–F8) con recall=1,0 exacto; la única confusión restante es F0 (Normal): 843/859 (0,9814) correctas, 3 hacia F1 y 13 hacia F2. Bajo S_RAW, además de F0 (758/859=0,8824), había confusión relevante en F1→F2 (28/139=0,2014) y F4→F5 (1/69).

**B4_sin_pesos (referencia sin cambios, para comparar):** idéntico en ambos árboles, como se espera (no usa `columnas_modelo`): validación macro_f1_T3=0,7528, FAR_T1=0,0390, recall_T1=0,9938; prueba macro_f1_T3=0,7300, FAR_T1=0,0687, recall_T1=0,9924.

**Ablación (bloque final, `outputs/v3_std46/tables/v6_ablacion.csv`):** S_RAW_STD46 (conjunto completo, 10 columnas) macro_f1_T3=0,9946; "sin amplitud" (S_RAW, 8 columnas) macro_f1_T3=0,8871; "solo eléctricas + amplitud" (S_ELEC_AMPLITUD, 7 columnas) macro_f1_T3=0,7989 — la amplitud de las corrientes aporta una mejora sustancial incluso sin las variables térmicas, pero el conjunto completo (con térmicas) sigue siendo el mejor.

**Importancia por permutación (10 variables, variante "simple", caída media de macro-F1 en validación, baseline=1,0):** T1 (0,1861) > T2 (0,0399) > std_Ib_46 (0,0363) > T3 (0,0076) > std_Ia_46 (0,0042) > Ib (0,0036) > Ia/VDC/IDC/VD (≈0,0000). La variante "bloques" (longitud 10) no mostró caída apreciable en ninguna de las 10 variables en este bloque.

**Perturbaciones (rango de macro-F1(T3) por escenario, modelo elegido, bloque final):** S_RAW_STD46: ganancia_corriente [0,9861–0,9945], offset_bus [0,9945–0,9948], offset_corriente [0,9840–0,9945], offset_termico_comun [0,6000–0,9984], offset_termico_diferencial [0,9841–0,9952], ruido_gaussiano [0,9059–0,9948], ruido_relativo_historico [0,9702–0,9948]. Para contraste, S_RAW en los mismos escenarios: [0,9305–0,9380], [0,9323–0,9409], [0,9090–0,9320], [0,3347–0,7414], [0,7319–0,8874], [0,6302–0,9096], [0,7877–0,9286] — S_RAW_STD46 es sustancialmente más robusto en todos los escenarios, en particular offset_termico_comun y ruido_gaussiano.

**Sobreajuste del modelo nuevo (V21, elegido: RF `max_depth=5, min_samples_leaf=1, max_features='sqrt'`):** macro_f1_T3 entrenamiento=0,999709, validación=0,999740, brecha promedio=−0,000031 (mín. −0,000266, máx. 0,000371) — sin indicio de sobreajuste (brecha esencialmente nula/negativa). Para contraste, el mismo RF bajo S_RAW: entrenamiento=0,985102, validación=0,974863, brecha=0,010239.

**Verificación (a), modo por defecto (`python run_all_v3.py --verificar`, entorno virtual nuevo desde `requirements-lock.txt`, Python 3.14.4, scikit-learn 1.9.0, pandas 3.0.3, numpy 2.4.4, scipy 1.18.0, Windows-11-10.0.26300):** pipeline completo regenerado en 1651,7 s (35 pasos); 11/11 modelos con hash idéntico; 83 tablas idénticas (tolerancia 1e-9), 4 no comparables (históricas o manifiesto), 0 con diferencia, 0 faltantes, 0 nuevas (de 87); 76 figuras idénticas (PNG por píxeles, PDF por SHA-256), 0 con diferencia, 0 faltantes, 0 nuevas; `data/processed/dataset_v3.csv` idéntico (10892 filas). **VERIFICACION SUPERADA: 0 discrepancias.** Reporte: `outputs/v3/verificacion_entorno_limpio.txt` (el reporte real de esta corrida solo difiere en texto no determinista — ruta del intérprete/directorio temporal y tiempos — del que se sube al repositorio, regenerado aparte con el intérprete principal tras confirmar 0 discrepancias).

**Verificación (b), modo nuevo (`CONJUNTO_PRINCIPAL=S_RAW_STD46 python run_all_v3.py --verificar --reporte outputs/v3_std46/verificacion_entorno_limpio.txt`, mismo entorno virtual):** pipeline completo regenerado en 1179,1 s (26 pasos); 11/11 modelos con hash idéntico; 55 tablas idénticas (tolerancia 1e-9), 1 no comparable (manifiesto), 0 con diferencia, 0 faltantes, 0 nuevas (de 56); 42 figuras idénticas, 0 con diferencia, 0 faltantes, 0 nuevas; `data/processed/dataset_v3.csv` idéntico. **VERIFICACION SUPERADA: 0 discrepancias.** Reporte: `outputs/v3_std46/verificacion_entorno_limpio.txt`.

**Entorno:** venv nuevo creado con `python -m venv` fuera del repositorio, instalado desde `requirements-lock.txt` (mismas versiones que D-V3-051/054: Python 3.14.4, scikit-learn 1.9.0, pandas 3.0.3, numpy 2.4.4, scipy 1.18.0, Windows-11-10.0.26300). La primera ejecución de la verificación (b) tardó 24251,1 s (≈6,7 h), al parecer por escaneo de antivirus sobre los paquetes recién instalados del venv (no reproducible como medida de tiempo, y la tabla de tiempos de entrenamiento ya está documentada como no determinista); la segunda ejecución, con el mismo venv, tardó 1179,1 s — el resultado de 0 discrepancias no depende de esta diferencia de tiempos.

**Etiqueta `entrega-v3` sin mover:** verificado, sigue en `43ad5154c33b836756c54c0971e1a82c4aeaca15`.

**Autorizado por:** Autor; ejecutado por Ingeniero de pipeline.

**Commit final:** `67915e69489c1522e8d36eaf0c90e1ce5a32cb01` (2026-12-16), en `master`.

---

### D-V3-061 — Figuras, análisis de desarrollo y determinismo de la predicción con S_RAW_STD46

**Problemas detectados al revisar D-V3-060:**

1. **Ablación (`outputs/v3_std46/figures/tesis/ablacion_v3.png`):** no mostraba las filas S_RAW_STD46 ni S_ELEC_AMPLITUD (D-V3-060), y seguía etiquetando "S_RAW: 8 señales (principal)" aunque el conjunto principal de ese árbol es S_RAW_STD46.
2. **Perturbaciones (`outputs/v3_std46/figures/tesis/perturbaciones_v3.png`):** el punto "sin perturbar" (nivel 0) tomaba macro-F1=0,8871/FAR=0,3981 de la fila "S_RAW" (sin amplitud) de `v6_ablacion.csv`, en vez de 0,9946/0,0186 (modelo elegido sin perturbar, bloque prueba, `v5_resumen_global.csv`). El error producía un falso pico en el escenario `offset_termico_comun`, nivel +5.
3. **Brecha y persistencia:** `v4_sensibilidad_gap.csv` y `v4_persistencia.csv` (sección 5c/5d de `v4_comparaciones.py`) seguían usando `PRED_COLS` (S_RAW) para "elegido"/"competidor" en vez de `columnas_modelo`/`columnas_modelo_validas` (D-V3-059/060): la fila "elegido" mezclaba la configuración nueva (RF `max_depth=5`, D-V3-059) con las variables viejas (8 columnas, sin std_Ia_46/std_Ib_46).

**Cambios (solo bajo `CONJUNTO_PRINCIPAL=S_RAW_STD46`; el modo por defecto queda exactamente igual que antes de D-V3-061):**

- **(a) `v11_figuras_tesis.py`:** la ablación toma `order`/`names`/título desde `config_v3.CONJUNTO_PRINCIPAL`, sin texto fijo. En modo nuevo: S_RAW_STD46 → "S_RAW + amplitud de Ia e Ib (principal)", S_RAW → "S_RAW (sin amplitud)", S_ELEC_AMPLITUD → "Eléctricas + amplitud"; título "Macro-F1 de T3 por conjunto de variables". En modo por defecto, `order`/`names`/título quedan byte a byte iguales a antes de D-V3-061 (se verificó que la ablación S_RAW del modo por defecto reproduce exactamente la cifra del modelo elegido — 0,9382586951059102/0,1175785797438882 en ambas fuentes — así que el cambio de fuente de datos del nivel 0 es seguro en ese modo también). Se añadió `_base_sin_perturbar(out_dir)`, que lee `v5_resumen_global.csv` (partición="prueba", modelo="elegido") en vez de la fila "S_RAW" de `v6_ablacion.csv`; usada en ambos modos. Figuras de v11/v12 revisadas, sin cambios de código necesarios (ya eran agnósticas al árbol vía `config_v3.OUT_V3`/`TAB`, y "elegido"=RF/"competidor"=HGB en ambos árboles): comparación de modelos, matriz de confusión (B4), ROC/puntos operativos, deriva, series temporales, correlaciones, particiones térmicas, sensibilidad a la brecha (esta última solo necesitaba el dato corregido de `v4_comparaciones.py`, sin cambio de código en v12).
- **(b) `v4_comparaciones.py`:** en modo S_RAW_STD46, las secciones 5c (sensibilidad a la brecha) y 5d (persistencia) usan `columnas_modelo`/`columnas_modelo_validas` para "elegido" y "competidor" (con `assert` de completitud de std46 en validación); la referencia B3_centroide sigue con `PRED_COLS`, sin cambios. Se confirmó que `v4_comparaciones.py` no congela ningún modelo: `v4_modelos_hashes.csv` quedó byte a byte idéntico antes/después de regenerar el árbol nuevo.
- **(c) Regeneración:** se regeneraron, en modo nuevo, `v4_comparaciones.py`, `v11_figuras_tesis.py`, `v12_figuras_tesis_complementarias.py` y `v10_cierre.py`. En modo por defecto se confirmó que `outputs/v3` no cambia salvo columnas no deterministas (`fit_time_s` en `v4_ponderacion.csv`, revertida) y el manifiesto autorreferente.
- **(d) Prueba nueva (`tests/test_v5_v12_std46.py`):** en S_RAW_STD46, el nivel 0 de la figura de perturbaciones usa las métricas del modelo elegido (`v11._base_sin_perturbar`), no la fila "S_RAW" de la ablación.

**Hallazgo de no determinismo (encontrado al verificar el paso anterior, no causado por los cambios de (a)-(d); `v8_umbral_deriva.py` no fue tocado por D-V3-061):** la primera verificación completa en modo S_RAW_STD46 (tras (a)-(d)) falló de forma intermitente con 3 discrepancias en `v8_politicas.csv` (FAR/precision del competidor, bloque prueba, diferencia ≈0,001773≈1/564) y `v8_puntos_operativos.{pdf,png}`. Investigación: dos regeneraciones adicionales del árbol completo en el mismo entorno virtual limpio coincidieron entre sí y con la referencia versionada (0 discrepancias en ambas) — descarta un desajuste estable de entorno/build. Localización: el umbral P2 del competidor (HistGradientBoostingClassifier) es `t≈1,2170677769929306e-05` (zona de puntajes de F0 casi nulos); una muestra F0 del bloque de prueba puntúa `1,2197447532114047e-05`, a solo **2,68e-8 del umbral** — margen compatible con el ruido de último bit de la suma paralela (OpenMP) que `HistGradientBoostingClassifier` hace internamente al predecir (no al entrenar: con semilla fija, el ajuste ya es determinista). El bloque de calibración que define `t` está protegido por construcción (vecino más cercano a ~1e-7 de `t`); el bloque de prueba no tiene esa protección, y esta muestra cae en la zona de riesgo.

**Primer intento de corrección, descartado:** fijar `OMP_NUM_THREADS=MKL_NUM_THREADS=OPENBLAS_NUM_THREADS=1` para TODO el pipeline (incluido entrenamiento) eliminaba el no determinismo en `v8_politicas.csv`/`v8_puntos_operativos` (0 discrepancias en 11/11 hashes salvo uno), pero cambiaba el hash SHA-256 de `competidor_HGB.joblib`. Diagnóstico exhaustivo (comparación de atributos del objeto `HistGradientBoostingClassifier` ajustado): los 2700 nodos de los 300 árboles y los umbrales de binning (`bin_thresholds_`) quedaron bit a bit idénticos; el único atributo que cambiaba era `_bin_mapper.n_threads` (6→1, el conteo de hilos usado al ajustar, metadato de proveniencia sin efecto en ninguna predicción) — confirmado con `comparar_tablas`/`comparar_figuras`/`comparar_hashes_modelos` dando 0 diferencias en todo lo demás. Aun así, por ser un hash de modelo congelado (D-V3-023 lo fija como ancla), se descartó esta vía: no se re-congeló nada.

**Corrección final — un solo hilo SOLO en los pasos de predicción:** en `run_all_v3.py`, el conjunto nuevo `_SCRIPTS_PREDICCION_UN_HILO` (`v5_predicciones.py`, `v5_metricas.py`, `v5_eventos.py`, `v5_incertidumbre.py`, `v5_deriva.py`, `v6_ablacion.py`, `v6_importancia.py`, `v6_historia_termica.py`, `v7_detectores.py`, `v8_umbral_deriva.py`, `v9_perturbaciones.py`, `close_f7_v3.py`, `v11_figuras_tesis.py`, `v12_figuras_tesis_complementarias.py`) recibe `OMP_NUM_THREADS=MKL_NUM_THREADS=OPENBLAS_NUM_THREADS=1`; los pasos de entrenamiento/congelamiento (V1–V4) se ejecutan con el entorno sin esas variables, exactamente igual que antes de D-V3-061, en ambos modos. `n_jobs=-1` de `RandomForestClassifier` (`src/v4_comun.py`) no se modificó: sus puntajes de predicción fueron idénticos en todas las pruebas de reproducibilidad de este hallazgo. **Prueba nueva (`tests/test_run_all_verificacion.py::test_un_solo_hilo_solo_en_pasos_de_prediccion`):** mockea `ejecutar_paso` para confirmar que los scripts de entrenamiento (V2–V4) no reciben esas tres variables y los de `_SCRIPTS_PREDICCION_UN_HILO` sí.

**`v4_sensibilidad_gap.csv` (outputs/v3_std46/, contenido completo):**

```
G,pliegue,modelo,macro_f1_T3,FAR_T1,n_train,n_val
25,1,elegido,0.9992437669857025,0.0,3577,1411
25,1,competidor,0.9800269571777961,0.007042253521126761,3577,1411
25,1,B3_centroide,0.5926921981413426,0.625,4027,1411
25,2,elegido,1.0,0.0,4988,1411
25,2,competidor,1.0,0.0,4988,1411
25,2,B3_centroide,0.5782737010286705,0.6338028169014085,5438,1411
25,3,elegido,1.0,0.0,6399,1411
25,3,competidor,1.0,0.0,6399,1411
25,3,B3_centroide,0.5551507831056663,0.6549295774647887,6849,1411
50,1,elegido,0.999219797171051,0.0,3241,1373
50,1,competidor,0.9984558710156719,0.0017730496453900709,3241,1373
50,1,B3_centroide,0.5860968087578424,0.6205673758865248,3691,1373
50,2,elegido,1.0,0.0,4614,1373
50,2,competidor,1.0,0.0,4614,1373
50,2,B3_centroide,0.5659339254116093,0.6631205673758865,5064,1373
50,3,elegido,1.0,0.0,5987,1373
50,3,competidor,1.0,0.0,5987,1373
50,3,B3_centroide,0.5645586548133595,0.6276595744680851,6437,1373
100,1,elegido,0.6251536360018327,0.0,2684,1298
100,1,competidor,0.6196802003868722,0.0035971223021582736,2684,1298
100,1,B3_centroide,0.5818387397950064,0.5773381294964028,3028,1298
100,2,elegido,0.8565187799814494,0.0,3893,1298
100,2,competidor,0.8573524586706287,0.0,3893,1298
100,2,B3_centroide,0.5672164937351423,0.6726618705035972,4314,1298
100,3,elegido,0.858974358974359,0.0,5163,1298
100,3,competidor,0.8573524586706287,0.0,5163,1298
100,3,B3_centroide,0.5501983254849466,0.6312949640287769,5612,1298
```

**`v4_persistencia.csv` (outputs/v3_std46/, contenido completo):**

```
k,FAR_promedio,recall_promedio,latencia_s
1,0.0,1.0,0.0
3,0.0,0.9802224969097652,0.201999798000202
5,0.0,0.9604449938195302,0.403999596000404
```

**Verificación (a), primera corrida en modo S_RAW_STD46 (`CONJUNTO_PRINCIPAL=S_RAW_STD46 python run_all_v3.py --verificar --reporte outputs/v3_std46/verificacion_entorno_limpio.txt`, mismo entorno virtual limpio de D-V3-051/060):** pipeline completo regenerado en 1107,3 s (26 pasos); 11/11 modelos con hash idéntico; 55 tablas idénticas (tolerancia 1e-9), 1 no comparable (manifiesto), 0 con diferencia, 0 faltantes, 0 nuevas (de 56); 42 figuras idénticas, 0 con diferencia, 0 faltantes, 0 nuevas; `data/processed/dataset_v3.csv` idéntico (10892 filas). **VERIFICACION SUPERADA: 0 discrepancias.**

**Verificación (b), segunda corrida en modo S_RAW_STD46 (misma orden, mismo entorno):** pipeline completo regenerado en similar duración (26 pasos); 11/11 modelos con hash idéntico; 55 tablas idénticas, 1 no comparable, 0 con diferencia, 0 faltantes, 0 nuevas; 42 figuras idénticas, 0 con diferencia, 0 faltantes, 0 nuevas; dataset idéntico. **VERIFICACION SUPERADA: 0 discrepancias.** Reporte final (el que queda versionado): `outputs/v3_std46/verificacion_entorno_limpio.txt`.

**Verificación (c), modo por defecto (`python run_all_v3.py --verificar`, mismo entorno virtual limpio):** pipeline completo regenerado en 1501,2 s (35 pasos); 11/11 modelos con hash idéntico; 83 tablas idénticas (tolerancia 1e-9), 4 no comparables (históricas o manifiesto), 0 con diferencia, 0 faltantes, 0 nuevas (de 87); 76 figuras idénticas, 0 con diferencia, 0 faltantes, 0 nuevas; dataset idéntico. **VERIFICACION SUPERADA: 0 discrepancias.** Reporte: `outputs/v3/verificacion_entorno_limpio.txt`.

**Etiqueta `entrega-v3` sin mover:** verificado, sigue en `43ad5154c33b836756c54c0971e1a82c4aeaca15`.

**Autorizado por:** Autor; ejecutado por Ingeniero de pipeline.

**Commit final:** `c1541f3895085214b573c4206e9c20b94c2bacf0` (2026-12-16), en `master`.

---
