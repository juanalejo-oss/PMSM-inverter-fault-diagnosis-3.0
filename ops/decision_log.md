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
| G2 — Protocolo válido | Puede comenzar el entrenamiento | PENDIENTE | — |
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

*Última actualización: 2026-09-06 — F3 completada (dataset canónico construido y verificado); F1 y F2 permanecen cerradas formalmente; G1 APROBADO.*
