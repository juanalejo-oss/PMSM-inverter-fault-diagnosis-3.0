# Registro de Decisiones Metodológicas
## PMSM Inverter Fault Diagnosis — Bacha et al. (2025)

**Proyecto:** Trabajo de grado Juan Pablo Alejo Lima — Universidad del Valle  
**Fecha de inicio:** 2026-06-26  
**Responsable:** Juan Pablo Alejo Lima

---

## Estado de Gates

| Gate | Descripción | Estado | Fecha |
|------|-------------|--------|-------|
| G1 — Datos confiables | Los datos pueden entrar al pipeline | PENDIENTE | — |
| G2 — Protocolo válido | Puede comenzar el entrenamiento | PENDIENTE | — |
| G3 — Modelo candidato | Puede abrirse el test final | PENDIENTE | — |
| G4 — Cierre científico | El trabajo está listo para informe | PENDIENTE | — |
| G5-VEX — Validación externa | Opcional: generalización experimental | NO ACTIVADO | — |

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

### D-F1-006 — Criterios de éxito mínimos (pre-definidos antes de entrenar)

**Fecha:** 2026-06-26  
**Decisión:** El trabajo se considera exitoso si cumple todos los siguientes criterios en el test final (a definirse exactamente en F4):
- Clasificación binaria: recall de falla ≥ 0.85 y tasa de falsas alarmas ≤ 0.15
- Clasificación multiclase: macro-F1 ≥ 0.75
- El modelo candidato supera al menos un baseline físico en macro-F1 en validación
- Resultados reproducibles: scripts regeneran el dataset y las métricas
- No se usa ninguna variable prohibida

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
| — | — | — | — |

---

*Última actualización: 2026-06-26 — F1 completada, G1 pendiente de F2.*
