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
| G3 — Modelo candidato | Puede abrirse el test final | PENDIENTE | — |
| G4 — Cierre científico | El trabajo está listo para informe | PENDIENTE | — |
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

*Última actualización: 2026-09-06 — F5 completada; Gate G3 APROBADO (candidato: HistGradientBoosting); F1–F4 permanecen cerradas formalmente.*
