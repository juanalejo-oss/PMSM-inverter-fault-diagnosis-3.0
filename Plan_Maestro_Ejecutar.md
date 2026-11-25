# Plan Maestro Simplificado
## Diagnóstico de fallas en sistemas inversor–PMSM mediante aprendizaje automático

**Versión:** 2.0  
**Proyecto:** Trabajo de grado de Juan Pablo Alejo Lima  
**Enfoque de ejecución:** agentes IA coordinados mediante evidencia, pruebas mínimas y gates de decisión.  
**Objetivo general operacional:** desarrollar, validar y documentar un algoritmo de aprendizaje automático para detectar y clasificar condiciones normales y fallas previamente definidas en un banco experimental inversor–PMSM, usando variables eléctricas y térmicas medidas.

---

# 1. Decisión científica, alcance y regla de simplicidad

## 1.1 Formulación defendible

Este trabajo se formula como:

> Una metodología reproducible de diagnóstico supervisado *offline* para clasificar condiciones normales y modos de falla previamente etiquetados en un banco experimental inversor–PMSM, bajo un protocolo de evaluación que controla fuga de información y compara aprendizaje automático con baselines físicos.

No se formula como:

- mantenimiento predictivo industrial desplegado;
- sistema universal para cualquier PMSM o variador;
- detección de fallas incipientes;
- estimación de vida útil remanente;
- demostración de confiabilidad operacional de una planta;
- validación en tiempo real, salvo prueba adicional explícita.

### Precisión terminológica y limitaciones estructurales del dataset

"Detección de fallas" en este trabajo significa **clasificación de condición operativa en régimen permanente** a partir de variables medidas. No implica detección del inicio de una falla ni estimación de tiempo hasta falla.

Las fallas de sobretemperatura (F6–F8) se registraron durante una única corrida por condición en la que la temperatura crece de forma monótona (~5 min). Un modelo puede aprender a distinguir F6–F8 por nivel absoluto de temperatura y no por la firma específica de la falla. Esta limitación se analiza explícitamente en F2 (diagnóstico de confound) y en F4 (análisis intra-split), y se declara en las conclusiones.

La pregunta del anteproyecto ("¿En qué medida se mejora la confiabilidad operativa…?") se reinterpreta operacionalmente como: *¿En qué medida las variables eléctricas y térmicas del dataset Bacha et al. (2025) permiten clasificar condiciones F0–F8 bajo un protocolo sin fuga de información?* La mejora de confiabilidad operativa queda como motivación, no como resultado medible de este trabajo.

## 1.2 Claims permitidos

1. El algoritmo clasifica F0–F8 en las condiciones representadas por el conjunto de datos.
2. Las variables eléctricas y térmicas disponibles contienen información útil para distinguir las clases observadas.
3. El modelo se evalúa contra baselines físicos y supervisados simples bajo un protocolo sin fuga conocida.
4. Los resultados se limitan a la validación interna disponible, salvo que se active el módulo de validación externa.

## 1.3 Claims prohibidos

- “Mantenimiento predictivo industrial validado”.
- “Generalización a todo sistema PMSM”.
- “Detección temprana garantizada”.
- “Mejora demostrada de confiabilidad de planta”.
- “Superioridad universal de ML”.
- “Precisión de 99 %” obtenida mediante división aleatoria de muestras correlacionadas.
- “Detección del inicio de sobretemperatura”: el dataset captura régimen permanente de falla, no la transición de condición normal a condición de falla.

## 1.4 Regla de creación mínima

Solo se crea un archivo, carpeta, tabla o gráfica cuando cumple al menos una condición:

1. permite demostrar un objetivo específico;
2. evita una amenaza de validez relevante;
3. habilita reproducibilidad;
4. soporta directamente una conclusión, figura o tabla final;
5. desbloquea uno de los cuatro gates.

Todo artefacto que no cumpla estas condiciones es opcional y no debe producirse por defecto.

---

# 2. Estructura mínima del repositorio

```text
PMSG_fault_ML/
├── README.md
├── plan_maestro.md
│
├── data/
│   ├── raw/                 # Archivos originales, solo lectura
│   └── processed/           # Dataset canónico y, si aplica, ventanas
│
├── src/
│   ├── build_dataset.py
│   ├── analyze_data.py
│   ├── train_models.py
│   ├── evaluate_models.py
│   └── make_figures.py
│
├── ops/
│   ├── traceability.csv
│   ├── decision_log.md
│   └── test_results.md
│
├── outputs/
│   ├── figures/
│   ├── tables/
│   └── models/
│
└── manuscript/
```

## 2.1 Archivos de control obligatorios

| Archivo | Función |
|---|---|
| `plan_maestro.md` | Alcance, fases, taxonomía, diccionario de datos, protocolo, gates, riesgos y criterios de aceptación. |
| `ops/traceability.csv` | Relación objetivo–evidencia–script–tabla/figura–estado. |
| `ops/decision_log.md` | Decisiones metodológicas, bloqueos y autorización de gates. |
| `ops/test_results.md` | Resultados de pruebas de integridad, antífuga, reproducibilidad y aceptación. |

No se crean por defecto archivos separados para taxonomía, data card, plan de pruebas, protocolo de adquisición, manifiesto de figuras, registro de experimentos ni reporte final. Esos contenidos se mantienen como secciones del `plan_maestro.md`, `traceability.csv` y `test_results.md`, y solo se separan si superan una complejidad que afecte su manejo.

## 2.2 Inmutabilidad y trazabilidad

- `data/raw/` no se modifica.
- Todo dato procesado se genera exclusivamente con `src/build_dataset.py`.
- Todo resultado publicado se genera desde scripts versionados.
- Las variables `Timestamp`, `source_file`, `run_id`, índice de fila, etiquetas y nombres de archivo nunca pueden pertenecer a la lista de predictores.
- Cualquier excepción debe quedar registrada y aprobada en `ops/decision_log.md`.

---

# 3. Agentes IA mínimos

| Rol | Responsabilidad | Producto verificable |
|---|---|---|
| Integrador | Controlar alcance, gates y coherencia entre fases. | Decisiones registradas y gate aprobado/bloqueado. |
| Auditor de datos y física | Auditar procedencia, etiquetas, sensores, unidades y fallas. | Dataset elegible y diccionario validado. |
| Ingeniero de pipeline | Construir datos, features, modelos y evaluación reproducible. | Scripts ejecutables y outputs regenerables. |
| Revisor metodológico | Revisar fugas, split, métricas y validez de conclusiones. | Pruebas antífuga y criterios de evaluación aprobados. |
| Redactor/auditor final | Convertir evidencia aprobada en tablas, figuras y texto. | Resultados y claims trazables. |

Un mismo agente IA puede asumir más de un rol, pero el Integrador debe revisar cada gate antes de avanzar.

---

# 4. Gates de decisión

| Gate | Decisión | Evidencia mínima |
|---|---|---|
| **G1 — Datos confiables** | Los datos pueden entrar al pipeline. | Procedencia, etiquetas, variables, exclusiones y fuga documentadas. |
| **G2 — Protocolo válido** | Puede comenzar el entrenamiento. | Dataset canónico, split temporal, métricas y antífuga aprobados. |
| **G3 — Modelo candidato** | Puede abrirse el test final. | Baseline y candidatos entrenados sin usar test final; modelo seleccionado por validación. |
| **G4 — Cierre científico** | El trabajo está listo para informe. | Evaluación completa, reproducibilidad, limitaciones y claims ajustados. |

**Gate opcional G5-VEX:** se activa solamente cuando existan corridas independientes para evaluar generalización experimental.

---

# 5. Fases obligatorias

## F1. Especificación y trazabilidad inicial

### Propósito

Fijar el objetivo defendible, el alcance, los criterios de éxito y la estructura mínima antes de analizar datos o entrenar modelos.

### Actividades esenciales

1. Definir clasificación binaria: F0 frente a F1–F8.
2. Definir clasificación multiclase: F0–F8.
3. Registrar claims permitidos, condicionados y prohibidos.
4. Crear la matriz `objetivo → evidencia → script → output`.
5. Definir criterios de éxito y limitaciones iniciales.
6. Declarar el módulo VEX como opcional.

### Artefactos nuevos indispensables

| Artefacto | Ubicación |
|---|---|
| Plan maestro inicial | `plan_maestro.md` |
| Matriz de trazabilidad inicial | `ops/traceability.csv` |
| Registro de decisiones inicial | `ops/decision_log.md` |

### Tabla y gráfica indispensables

| Tipo | Elemento |
|---|---|
| Tabla | Matriz objetivo–evidencia–criterio de aceptación. |
| Gráfica | Ninguna obligatoria. El diagrama del flujo solo se genera al cierre si se usará en tesis o artículo. |

### Criterio de aceptación de fase

El proyecto tiene alcance congelado, objetivos medibles y una declaración explícita de qué no se pretende demostrar.

---

## F2. Auditoría física y de datos

### Propósito

Determinar qué datos son utilizables, qué significan físicamente y qué variables o archivos deben excluirse.

### Actividades esenciales

1. Inventariar archivos raw, calibración y archivos derivados.
2. Asociar cada archivo a F0–F8, componente, tipo de falla y posible corrida.
3. Documentar sensores, variables, rangos, unidades o condición “cuentas ADC”.
4. Verificar coherencia entre HB1/HB2/HB3, S1–S6, OC, SC y sobretemperatura.
5. Detectar faltantes, infinitos, duplicados, columnas constantes y discontinuidades temporales.
6. Marcar explícitamente variables prohibidas por fuga, incluyendo timestamp absoluto y metadatos de archivo.
7. Definir el diccionario de datos y taxonomía dentro de `plan_maestro.md`.
8. **Diagnóstico de confound intra-corrida para F6–F8:** verificar si temperatura absoluta (T1, T2, T3) o el índice temporal predicen solas la clase de sobretemperatura (AUC de un clasificador univariado). Documentar el resultado; si la temperatura absoluta separa bien las clases, declararlo como limitación y usar `Temp_Diff_Max` como predictor primario diferencial para esas clases.
9. **Procedencia trazable:** adjuntar `source_file` y `run_id` derivados de los nombres de archivo raw como columnas no predictivas en el dataset canónico. Son obligatorios para T2.

### Artefactos nuevos indispensables

| Artefacto | Ubicación |
|---|---|
| Inventario y mapa de procedencia | Sección F2 de `plan_maestro.md`; filas en `traceability.csv` |
| Diccionario de datos y taxonomía F0–F8 | Sección F2 de `plan_maestro.md` |
| Resultado de pruebas QA | `ops/test_results.md` |

### Tablas y gráficas indispensables

| Tipo | Elemento |
|---|---|
| Tabla | Inventario archivo–clase–componente–estado. |
| Tabla | Diccionario predictor–sensor–unidad/rango–uso. |
| Tabla | Variables y metadatos excluidos por fuga. |
| Gráfica | Distribución de muestras por clase. |
| Tabla | Diagnóstico de confound F6–F8: AUC de temperatura absoluta sola y de índice temporal solo, por clase de sobretemperatura. |

### Opcionales, solo si resuelven una duda

- Heatmap de faltantes e infinitos.
- Histograma de intervalos de muestreo.
- Diagrama simplificado de topología inversor–PMSM.
- Curva de calibración de termistor.

### Gate G1 — Datos confiables

Se aprueba solo si:

- cada clase F0–F8 tiene definición física trazable;
- cada predictor tiene procedencia y significado conocido;
- los archivos derivados defectuosos están excluidos;
- `Timestamp`, `source_file`, `run_id` e índices no son predictores;
- incertidumbres no resueltas quedan declaradas como limitaciones.

---

## F3. Dataset canónico y análisis de pertinencia

### Propósito

Construir un dataset reproducible desde raw y demostrar que las variables seleccionadas son pertinentes para el problema.

### Actividades esenciales

1. Generar un dataset canónico con:
   - predictores;
   - etiqueta binaria;
   - etiqueta multiclase;
   - metadatos no predictivos de procedencia.
2. Eliminar infinitos, duplicados exactos y valores corruptos bajo reglas documentadas.
3. Mantener las variables en cuentas ADC si la calibración física no está verificada.
4. Calcular estadísticos descriptivos por clase.
5. Analizar correlaciones y series temporales representativas.
6. Definir selección secuencial de representaciones:
   - **Nivel 1:** variables medidas originales;
   - **Nivel 2:** ventanas estadísticas, solo si se necesita evidencia temporal o mejora justificada;
   - **Nivel 3:** subconjunto reducido, solo para interpretabilidad o implementación.
7. No crear características complejas ni ventanas antes de evaluar Nivel 1.
8. **Features de ventana pre-calculados:** las columnas `VDC_MovingAvg`, `IDC_MovingAvg`, `VDC_RateOfChange` e `IDC_RateOfChange` del archivo procesado pueden contener información futura si se calcularon sobre la serie completa antes de partir. `build_dataset.py` debe recalcularlas estrictamente *dentro* de cada partición o excluirlas del conjunto de predictores en Nivel 1. Documentar la decisión en `ops/decision_log.md`.
9. El dataset canónico debe incluir `source_file` y `run_id` como columnas no predictivas derivadas de los nombres de archivo raw. Estas columnas son obligatorias para T2 (procedencia).

### Artefactos nuevos indispensables

| Artefacto | Ubicación |
|---|---|
| Dataset canónico | `data/processed/dataset_canonical.csv` |
| Script de reconstrucción | `src/build_dataset.py` |
| Tabla de variables incluidas/excluidas | `outputs/tables/data_summary.csv` |
| Evidencia de calidad y selección | `ops/test_results.md` |

### Tablas y gráficas indispensables

| Tipo | Elemento |
|---|---|
| Tabla | Estadísticos por clase y variable. |
| Tabla | Variables incluidas, excluidas y justificación. |
| Gráfica | Series temporales representativas de F0 y de cada familia de falla. |
| Gráfica | Matriz de correlación de predictores. |

### Opcionales, solo si apoyan una decisión

- Boxplots o violines por clase.
- PCA/UMAP; nunca como evidencia de generalización.
- Ranking univariado de variables.
- Curvas de calibración.

### Criterio de aceptación de fase

Existe un dataset que puede regenerarse desde raw y una selección de variables defendible física y estadísticamente.

---

## F4. Protocolo de validación y antífuga

### Propósito

Definir cómo se entrenan y evalúan modelos sin fuga de información y sin ajustar sobre el test final.

### Actividades esenciales

1. Identificar la unidad experimental real: archivo, corrida o bloque temporal.
2. Definir split temporal bloqueado por clase/corrida:
   - train: segmento inicial;
   - validation: segmento intermedio;
   - test: segmento final;
   - sin ventanas solapadas entre grupos.
3. Declarar que el resultado corresponde a validación interna temporal, no generalización a corridas nuevas.
4. Definir las métricas antes de entrenar:
   - binaria: recall de falla, specificity, precision, F1 y tasa de falsas alarmas;
   - multiclase: macro-F1, balanced accuracy, recall y F1 por clase, matriz de confusión.
5. Establecer pipeline en que escalamiento, imputación, selección de variables y tuning se ajustan solo con train.
6. Definir prueba automática de fuga en `test_results.md`.
7. **Balanceo de clases obligatorio:** para las clases minoritarias de cortocircuito (F3≈407, F4≈341, F5≈412 muestras), aplicar pesos de clase inversamente proporcionales es **obligatorio**, no opcional. Documentar la estrategia en `ops/decision_log.md`.
8. **N efectivo por clase:** reportar el tamaño del test set por clase tras el split. Si alguna clase queda con menos de 80 muestras en test, declararlo como limitación de fiabilidad de la métrica por clase.
9. **Confirmar confound en el split F6–F8:** verificar que el test set de sobretemperatura no corresponde sistemáticamente a temperaturas más altas que el train set. Si existe sesgo térmico intra-corrida, aplicar features detrended (`Temp_Diff_Max`) o declarar que la evaluación de esas clases refleja un contexto de régimen permanente sin generalización a corridas nuevas.

### Artefactos nuevos indispensables

| Artefacto | Ubicación |
|---|---|
| Protocolo de split y métricas | Sección F4 de `plan_maestro.md` |
| Configuración de partición | Dentro de `src/train_models.py` o archivo de configuración embebido trazable |
| Resultados de antífuga | `ops/test_results.md` |

### Tablas y gráficas indispensables

| Tipo | Elemento |
|---|---|
| Tabla | Riesgos de fuga y control aplicado. |
| Tabla | Tamaño train/validation/test por clase, con N efectivo estimado. |
| Tabla | Diagnóstico de confound F6–F8 en el split: rango de temperatura en train vs. test por clase de sobretemperatura. |
| Gráfica | Diagrama temporal de split y pipeline antífuga. |

### Gate G2 — Protocolo válido

Se aprueba solo si:

- no hay solapamiento entre train, validation y test;
- el test final queda blindado;
- se prohíbe usar metadata como predictor;
- toda transformación se ajusta usando solo train;
- las métricas se fijan antes del entrenamiento.

---

## F5. Baselines y entrenamiento secuencial

### Propósito

Demostrar que el aprendizaje automático añade valor frente a reglas físicas simples y seleccionar un candidato sin usar el test final.

### Secuencia obligatoria

### Nivel A — Baseline físico

Implementar el baseline mínimo que resulte físicamente defendible:

- umbrales de temperatura por rama;
- desequilibrio de corrientes;
- umbral o regla compuesta de tensión/corriente.

No se debe crear un baseline para cada posibilidad teórica; se seleccionan una o dos reglas justificadas por las variables y la taxonomía de fallas. Para las clases F6–F8 se incluye **obligatoriamente un baseline de temperatura absoluta** (umbral en T1, T2 o T3) para cuantificar cuánto del desempeño se explica por nivel térmico en lugar de por la firma de la falla.

### Nivel B — Baseline supervisado simple

Entrenar:

1. Logistic Regression o árbol poco profundo, según la escala y estructura de variables.

### Nivel C — Modelos candidatos principales

Entrenar como máximo tres modelos adicionales:

1. Random Forest;
2. XGBoost **o** HistGradientBoosting, no ambos por defecto;
3. SVM, solo si es computacionalmente viable y aporta contraste relevante.

KNN, Isolation Forest, LightGBM, redes neuronales, SHAP y otros métodos se activan solo cuando exista una pregunta concreta que no pueda responderse con los modelos anteriores.

### Secuencia de características

1. Entrenar primero con variables originales.
2. Usar ventanas estadísticas únicamente si:
   - el nivel 1 es insuficiente; o
   - la decisión requiere integración temporal.
3. Usar un conjunto reducido solo para interpretar o simplificar el modelo seleccionado.

### Actividades esenciales

1. Entrenar usando train y seleccionar usando validation.
2. Aplicar pesos de clase cuando se justifique.
3. Registrar semilla, datos, lista de variables, hiperparámetros y métrica de selección.
4. Comparar modelos en validación, no en test.
5. Seleccionar un único candidato final y congelarlo siguiendo esta regla de decisión: (1) macro-F1 en validation como métrica primaria; (2) recall de falla como primer desempate; (3) tasa de falsas alarmas como segundo desempate; (4) complejidad computacional como último desempate. Una diferencia menor a 0.01 en macro-F1 no es suficiente para preferir el modelo más complejo. Registrar la decisión en `ops/decision_log.md`.

### Artefactos nuevos indispensables

| Artefacto | Ubicación |
|---|---|
| Script de entrenamiento | `src/train_models.py` |
| Modelos candidatos | `outputs/models/` |
| Configuración y resultados de validación | `outputs/tables/validation_comparison.csv` |
| Registro de decisiones de selección | `ops/decision_log.md` |

### Tablas y gráficas indispensables

| Tipo | Elemento |
|---|---|
| Tabla | Reglas físicas y variables utilizadas en baseline. |
| Tabla | Comparación baseline–modelo en validation. |
| Tabla | Hiperparámetros del candidato seleccionado. |
| Gráfica | Comparación de macro-F1, recall de falla y falsas alarmas en validation. |

### Opcionales, solo si influyen en selección

- Curvas de aprendizaje.
- Permutation importance.
- SHAP.
- Comparación de múltiples conjuntos de ventanas.

### Gate G3 — Modelo candidato

Se aprueba solo si:

- existe baseline reproducible;
- el modelo candidato se seleccionó sin abrir el test;
- se documenta si ML mejora, iguala o no supera las reglas físicas;
- los modelos no usan variables prohibidas;
- la configuración del candidato final puede reproducirse.

---

## F6. Evaluación diagnóstica y robustez

### Propósito

Evaluar una única vez el modelo congelado en test interno, comparar contra baseline y explicar límites y errores.

### Actividades esenciales

1. Ejecutar el test final interno temporal.
2. Evaluar clasificación binaria:
   - recall de falla;
   - specificity;
   - precision;
   - F1;
   - tasa de falsa alarma;
   - tasa de fallas no detectadas.
3. Evaluar clasificación multiclase:
   - macro-F1;
   - balanced accuracy;
   - F1 y recall por clase;
   - matriz de confusión normalizada.
4. Comparar modelo final con baseline bajo el mismo test.
5. Realizar una única prueba de robustez prioritaria:
   - ruido de medición; **o**
   - pérdida de un sensor; **o**
   - offset moderado.
6. Analizar los dos o tres pares de clases más confundidos.
7. **Análisis de confound para F6–F8:** reportar si el modelo usa principalmente temperatura absoluta o features detrended para clasificar las clases de sobretemperatura (importancia de T1/T2/T3 absolutas vs. `Temp_Diff_Max`). Si usa temperatura absoluta, el resultado se interpreta como "clasificación por nivel térmico de régimen permanente", no como "detección de falla por firma diferencial".
8. Medir tiempo de inferencia si se propone viabilidad futura en línea; si no, no es obligatorio.

### Artefactos nuevos indispensables

| Artefacto | Ubicación |
|---|---|
| Script de evaluación | `src/evaluate_models.py` |
| Tablas finales | `outputs/tables/` |
| Figuras finales | `outputs/figures/` |
| Resultados de pruebas | `ops/test_results.md` |

### Tablas y gráficas indispensables

| Tipo | Elemento |
|---|---|
| Tabla | Métricas binarias del baseline y modelo final. |
| Tabla | Métricas multiclase globales y por clase. |
| Tabla | Pares más confundidos y explicación física. |
| Tabla | Resultado de la prueba de robustez. |
| Gráfica | Matriz de confusión normalizada. |
| Gráfica | Comparación baseline–modelo en métricas clave. |
| Gráfica | F1 por clase. |
| Gráfica | Sensibilidad para una perturbación prioritaria. |

### Opcionales, solo si apoyan un claim

- ROC/PR binaria.
- Intervalos bootstrap.
- Ejemplos temporales de decisiones.
- Curvas de sensibilidad múltiples.

### Criterio de aceptación de fase

Los resultados son reproducibles, se reportan todas las clases, se reconocen las confusiones y la conclusión distingue validación interna de generalización externa.

---

## F7. Cierre, documentación e informe

### Propósito

Entregar una solución reproducible y un informe cuyos claims estén estrictamente respaldados.

### Actividades esenciales

1. Seleccionar el resultado final usando:
   - desempeño multiclase;
   - recall de fallas;
   - falsas alarmas;
   - robustez;
   - complejidad;
   - interpretabilidad.
2. Consolidar el modelo final y pipeline.
3. Documentar limitaciones:
   - número de corridas;
   - dependencia temporal;
   - rango operacional;
   - calibración disponible;
   - generalización no demostrada.
4. Preparar capítulo de resultados o informe.
5. Verificar que todas las tablas y figuras tengan fuente y script.
6. Cerrar la matriz de trazabilidad y emitir decisión final.

### Artefactos nuevos indispensables

| Artefacto | Ubicación |
|---|---|
| Modelo y pipeline final | `outputs/models/` |
| Informe final o capítulo | `manuscript/` |
| Resumen de reproducibilidad y limitaciones | Sección F7 de `plan_maestro.md` |
| Cierre de pruebas | `ops/test_results.md` |

### Tablas y gráficas indispensables

| Tipo | Elemento |
|---|---|
| Tabla | Limitaciones y efecto sobre las conclusiones. |
| Tabla | Mapa objetivo–evidencia–resultado final. |
| Gráfica | Arquitectura final del pipeline de diagnóstico. |

### Gate G4 — Cierre científico

Se aprueba cuando:

- los tres objetivos específicos tienen evidencia verificable;
- dataset, scripts, tablas y figuras se pueden regenerar;
- el texto no excede el alcance;
- se distinguen resultados internos y externos;
- las limitaciones están explícitas;
- el Integrador registra una decisión final.

---

# 6. Módulo opcional VEX — Validación externa

## Propósito

Evaluar desempeño en nuevas corridas o puntos operativos no vistos. Este módulo no condiciona el cierre de la tesis con alcance interno, pero sí es indispensable para cualquier claim de generalización experimental.

## Activación

Se activa exclusivamente cuando existan nuevos datos con `run_id` independientes de entrenamiento.

## Diseño mínimo recomendado

Para cada clase crítica que se quiera generalizar:

- tres corridas independientes;
- dos o más puntos operativos;
- reinicialización entre corridas;
- orden aleatorizado de pruebas;
- registro de setpoint, carga, bus DC y temperatura ambiente, cuando estén disponibles.

No se impone un objetivo de 81 o 135 corridas si el banco no puede producirlas; en su lugar, el plan exige que el número real de corridas se reporte y que las conclusiones se ajusten a esa cobertura.

## Artefactos

No se crea una carpeta `external_validation/` por anticipado. Los nuevos archivos entran en `data/raw/` con metadata suficiente y el pipeline los incorpora bajo una etiqueta de sesión/corrida.

| Artefacto | Ubicación |
|---|---|
| Registro de nuevas corridas | Sección VEX de `plan_maestro.md` y `traceability.csv` |
| Resultados leave-one-run-out o cross-condition | `outputs/tables/` y `outputs/figures/` |
| Decisión G5-VEX | `ops/decision_log.md` |

## Gate opcional G5-VEX

Generalización experimental evaluada cuando el test contiene corridas no vistas en entrenamiento y los resultados se reportan por corrida y condición.

---

# 7. Tablas y figuras mínimas para la tesis

## Tablas mínimas

1. Inventario y taxonomía de clases/fallas.
2. Diccionario de variables y exclusiones por fuga.
3. Estadísticos por clase y variables seleccionadas.
4. Protocolo de split, tamaño por clase y controles antífuga.
5. Reglas físicas del baseline.
6. Comparación de modelos en validation.
7. Métricas finales binarias y multiclase por clase.
8. Limitaciones y efecto sobre claims.

## Figuras mínimas

1. Distribución de clases.
2. Series temporales representativas.
3. Matriz de correlación.
4. Diagrama de split temporal y pipeline antífuga.
5. Matriz de confusión del modelo final.
6. Comparación baseline–modelo.
7. F1 por clase.
8. Una figura de robustez.
9. Arquitectura final del pipeline.

## Figuras condicionales

Solo se producen si son necesarias para justificar una decisión:

- PCA/UMAP;
- ROC/PR;
- SHAP;
- curvas de aprendizaje;
- curvas de calibración;
- ejemplos temporales de aciertos/errores;
- gráficos de validación externa.

---

# 8. Pruebas mínimas obligatorias

| ID | Prueba | Criterio de aceptación |
|---|---|---|
| T1 | Integridad de datos | No hay infinitos ni faltantes no tratados en predictores. |
| T2 | Procedencia | Cada fila del dataset canónico tiene columnas `source_file` y `run_id` derivadas de los archivos raw; estas columnas no aparecen entre predictores. |
| T3 | Antífuga | `Timestamp`, índice de fila, `source_file`, `run_id` y etiqueta (`FDD`) no aparecen en predictores. Las features `*_MovingAvg` y `*_RateOfChange` se recalcularon estrictamente dentro de cada partición del split, no sobre la serie completa. |
| T4 | Split | No hay solapamiento temporal entre train, validation y test. |
| T5 | Pipeline | Escalamiento, imputación, selección y tuning se ajustan solo con train. Los pesos de clase y el umbral de clasificación se fijan antes de abrir el test. Las features de ventana no se recalculan con datos del validation ni del test. |
| T6 | Reproducibilidad | Scripts regeneran dataset y tablas/figuras críticas. |
| T7 | Equidad de comparación | Baseline y modelo usan el mismo protocolo de evaluación. |
| T8 | Coherencia de claims | Cada claim principal tiene evidencia y limitación asociada. |

Estas ocho pruebas sustituyen los planes de prueba fragmentados. Sus resultados se registran directamente en `ops/test_results.md`.

---

# 9. Correspondencia objetivo–fase–evidencia

| Objetivo específico | Fases | Evidencia indispensable |
|---|---|---|
| OE1. Especificar variables, condiciones y criterios | F1–F3 | Inventario, taxonomía, diccionario, exclusiones y dataset canónico. |
| OE2. Implementar algoritmo basado en aprendizaje automático | F4–F5 | Protocolo antífuga, baseline, scripts y modelo candidato. |
| OE3. Evaluar desempeño binario y multiclase | F6–F7 | Métricas por clase, matriz de confusión, comparación baseline–ML, robustez y limitaciones. |

---

# 10. Cronograma compacto de 20 semanas

| Semanas | Fase | Resultado |
|---:|---|---|
| 1 | F1 | Alcance, trazabilidad y control activos. |
| 2–4 | F2 | Datos auditados, taxonomía y diccionario aprobados. |
| 5–7 | F3 | Dataset canónico y evidencia descriptiva. |
| 8–9 | F4 | Protocolo de split y antífuga aprobado. |
| 10–13 | F5 | Baseline, modelos y candidato final seleccionados. |
| 14–16 | F6 | Test final, robustez y análisis de errores. |
| 17–20 | F7 | Informe, reproducibilidad y cierre. |
| Opcional | VEX | Nuevas corridas y validación externa cuando estén disponibles. |

---

# 11. Decisión de cierre esperada

## Sin módulo VEX

> Aprobado con salvedades para un estudio de clasificación diagnóstica *offline* con validación interna temporal. Las conclusiones se limitan al banco, sensores, clases y condiciones observadas.

## Con módulo VEX aprobado

> Aprobado con evidencia adicional de transferencia a corridas independientes y/o puntos operativos no vistos, dentro del alcance experimental cubierto.

---

# 12. Resumen ejecutivo de mejora

Esta versión reduce el plan original de once fases a siete fases obligatorias y convierte la validación externa en un módulo activable. Reduce los gates obligatorios a cuatro, conserva solo cuatro archivos operativos de control, elimina carpetas anticipadas y concentra el trabajo en tres riesgos metodológicos esenciales:

1. evitar fuga de información;
2. reconstruir un dataset canónico trazable desde raw;
3. evitar métricas infladas mediante un protocolo temporal estricto y, cuando sea posible, corridas independientes.

La simplificación no disminuye el rigor: elimina burocracia, preserva reproducibilidad y dirige el esfuerzo hacia la validez de los resultados necesarios para cumplir el objetivo general.

---

# 13. Resultados de F2 — Inventario, Diccionario y Auditoría de Datos

*(Sección poblada al completar F2 — 2026-07-08)*

## 13.1 Mapa de procedencia: archivo raw → clase F0–F8

| Archivo raw | Clase | Switch | Componente | Tipo de falla | Muestras |
|---|---|---|---|---|---:|
| `normal_operation/NORMAL_OP.csv` | F0 | — | Todos normales | Operación normal | 4 295 |
| `fault_scenarios/HB2_HIGH_SIDE_OC.csv` | F1 | S3 (HB2-HS) | IGBT lado alto HB2 | Circuito abierto | 692 |
| `fault_scenarios/HB3_LOW_SIDE_OC.csv` | F2 | S6 (HB3-LS) | IGBT lado bajo HB3 | Circuito abierto | 1 122 |
| `fault_scenarios/HB1_LOW_SIDE_SC.csv` | F3 | S2 (HB1-LS) | IGBT lado bajo HB1 | Cortocircuito | 407 |
| `fault_scenarios/HB2_HIGH_SIDE_SC.csv` | F4 | S3 (HB2-HS) | IGBT lado alto HB2 | Cortocircuito | 341 |
| `fault_scenarios/HB3_HIGH_SIDE_SC.csv` | F5 | S5 (HB3-HS) | IGBT lado alto HB3 | Cortocircuito | 412 |
| `fault_scenarios/HB1_OVER_TEMP.csv` | F6 | — | Half-bridge 1 | Sobretemperatura | 854 |
| `fault_scenarios/HB1&2_OVER_TEMP.csv` | F7 | — | Half-bridge 1 y 2 | Sobretemperatura | 1 735 |
| `fault_scenarios/HB3_OVER_TEMP.csv` | F8 | — | Half-bridge 3 | Sobretemperatura | 1 034 |
| **Total** | | | | | **10 892** |

Topología: S1=HB1-HS, S2=HB1-LS, S3=HB2-HS, S4=HB2-LS, S5=HB3-HS, S6=HB3-LS. S4 no presenta falla en este dataset.

## 13.2 Diccionario de datos validado

| Variable | Sensor | Unidad en dataset | Rango observado | Varianza | Uso |
|---|---|---|---|---|---|
| Ia | ACS712 20A (fase A) | Cuentas ADC 0–1023 | 350–651 | 5 310 | Predictor |
| Ib | ACS712 20A (fase B) | Cuentas ADC 0–1023 | 355–647 | 6 399 | Predictor |
| VDC | ACS712 + R=100 Ω | Cuentas ADC 0–1023 | 494–518 | 1.5 | Predictor (baja varianza) |
| IDC | ACS712 20A (DC) | Cuentas ADC 0–1023 | 488–517 | 1.9 | Predictor (baja varianza) |
| T1 | NTC NTCLE413 — HB1 (inversa) | Cuentas ADC 0–1023 | 281–554 | 4 379 | Predictor |
| T2 | NTC NTCLE413 — HB2 (inversa) | Cuentas ADC 0–1023 | 357–542 | 1 108 | Predictor |
| T3 | NTC NTCLE413 — HB3 (inversa) | Cuentas ADC 0–1023 | 317–533 | 1 016 | Predictor |
| VD | ACS712 (diferencial) | Cuentas ADC 0–1023 | 494–523 | 1.4 | Predictor (baja varianza) |
| FDD | Etiqueta manual | Categórica F0–F8 | — | — | **Target — nunca predictor** |

Nota: T1, T2, T3 son inversamente proporcionales a la temperatura real (NTC + divisor de voltaje). La calibración a °C existe en `thermistor_calib_data/` pero no se aplica; se mantienen cuentas ADC.

## 13.3 Calidad de datos (sobre raw_data/dataset_CSV.csv)

- Nulos: 0 en todas las columnas
- Infinitos: 0
- Duplicados exactos: 17 (0.16%) — se eliminan en `build_dataset.py`
- Columnas constantes: ninguna
- Rango ADC: todos dentro de 0–1023

## 13.4 Limitación estructural F6–F8 — Confound de temperatura absoluta

AUC de temperatura sola para separar clases de sobretemperatura ≥ 0.998. El índice temporal también separa F6 y F8 con AUC = 1.000. Esta limitación se declara en las conclusiones del trabajo. Mitigación: feature `Temp_Diff_Max` a calcular en F3.

**Gate G1 — Datos confiables: APROBADO (2026-07-08)**

---

# 14. Resultados de F4 — Protocolo de Validación y Antífuga

*(Sección poblada al completar F4 — 2026-09-06)*

## 14.1 Unidad experimental y split temporal

Unidad experimental: corrida única por clase (D-F1-007). Split bloqueado por clase/corrida, cronológico y sin mezcla: **60% train (segmento inicial) / 20% validation (segmento intermedio) / 20% test (segmento final)** (D-F4-001, D-F4-002). Verificación automática de disjunción y orden cronológico: PASS para las 9 clases (T4).

| Clase | n_train | n_validation | n_test | N efectivo test ≥ 80 |
|---|---:|---:|---:|---|
| F0 | 2573 | 857 | 859 | Sí |
| F1 | 415 | 138 | 139 | Sí |
| F2 | 672 | 224 | 225 | Sí |
| F3 | 244 | 81 | 82 | Sí |
| F4 | 200 | 66 | 68 | **No** |
| F5 | 246 | 82 | 82 | Sí |
| F6 | 512 | 170 | 172 | Sí |
| F7 | 1040 | 346 | 348 | Sí |
| F8 | 620 | 206 | 208 | Sí |

**Limitación declarada (D-F4-007):** la clase F4 queda con 68 muestras en test (< 80); sus métricas por clase en F6 deben interpretarse con intervalos de confianza más amplios.

## 14.2 Métricas fijadas antes de entrenar (D-F4-003)

- **Binaria (F0 vs. F1–F8):** recall de falla, specificity, precision, F1, tasa de falsas alarmas.
- **Multiclase (F0–F8):** macro-F1 (primaria), balanced accuracy, F1 y recall por clase, matriz de confusión normalizada.

Implementadas en `src/train_models.py::binary_metrics` y `multiclass_metrics`, a reutilizar sin redefinir en F5/F6.

## 14.3 Pesos de clase (obligatorios, calculados solo con train — D-F4-004)

| Clase | Peso |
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

## 14.4 Recalculo antifuga de `Temp_Diff_Max` (D-F4-005)

`Temp_Diff_Max` se recalculó usando únicamente la mediana de F0 en train (T1=514.0, T2=503.0, T3=474.0 ADC), aplicada como constante fija a validation y test. Reemplaza el cálculo descriptivo de F3 (mediana global de F0), que no era válido para modelado. Resultado guardado en `data/processed/dataset_split.csv`.

## 14.5 Confound térmico F6–F8 en el split (D-F4-006)

Se confirma sesgo térmico intra-corrida en el sensor primario de cada clase de sobretemperatura (F6/T1, F7/T2, F8/T3: temperatura media en test mayor que en train). Dado que el sesgo es estructural (corrida única con calentamiento monótono) y `Temp_Diff_Max` no elimina la tendencia temporal dentro de una misma clase, **se declara que la evaluación de F6, F7 y F8 refleja un contexto de régimen permanente de temperatura creciente dentro de una corrida, sin evidencia de generalización a corridas nuevas.**

## 14.6 Pipeline antífuga (T5)

`src/train_models.py::build_preprocessing_pipeline()` define el escalamiento a ajustar (`.fit`) únicamente con train; F5 debe extenderlo con selección de variables y tuning dentro del mismo `Pipeline` para preservar la regla antifuga.

**Gate G2 — Protocolo válido: APROBADO (2026-09-06)**

## 14.7 Revisión metodológica del tutor — Unidad experimental y dependencia temporal (2026-09-07)

**Observación del tutor:** el split 60/20/20 es válido para evitar mezcla aleatoria, pero cada clase F0–F8 proviene de una única corrida; train/validation/test son segmentos de la MISMA realización experimental, no corridas independientes.

**Terminología obligatoria desde esta revisión:** este trabajo realiza **validación temporal intra-corrida** / **validación interna temporal** / **evaluación sobre segmentos temporales no solapados de la misma corrida**. Se evitan las expresiones "validación independiente" o "generalización experimental" salvo activación del módulo VEX (corridas realmente independientes).

**Declaración formal de limitación (incorporada verbatim, D-F4-REV-006):**

> Debido a que cada condición F0–F8 está representada esencialmente por una única corrida experimental, la partición train/validation/test se realiza sobre segmentos temporales no solapados de la misma corrida. En consecuencia, las métricas obtenidas cuantifican desempeño intra-corrida y no constituyen evidencia de generalización a nuevas realizaciones experimentales.

**Tabla de unidad experimental** (`outputs/tables/f4_experimental_unit.csv`): las 9 clases tienen `n_corridas_independientes = 1`.

**Dependencia temporal cuantificada** (`outputs/tables/f4_temporal_dependence.csv`): autocorrelación lag-1 entre 0.93–0.99 en clases de falla (0.42 en F0); N efectivo (AR(1)) entre 2 y 24 observaciones independientes en train por clase de falla, frente a cientos de filas brutas. **El número de muestras reportado sobreestima sustancialmente el número de observaciones estadísticamente independientes.**

**Sensibilidad al punto de corte** (`outputs/tables/f4_split_sensitivity.csv`, mismo modelo congelado, sin reabrir test): macro-F1 = 0.961 (50/25/25), 0.984 (60/20/20), 0.988 (70/15/15). Rango = 0.027 → conclusiones estables ante el punto de corte.

**Prohibición formal:** queda prohibido cualquier `train_test_split` aleatorio, k-fold aleatorio o stratified k-fold aleatorio en este proyecto (D-F4-REV-004); solo se permite validación bloqueada temporalmente.

**F4 cerrada bajo alcance de validación temporal intra-corrida (D-F4-REV-007).**

---

# 15. Resultados de F5 — Baselines y Entrenamiento Secuencial

*(Sección poblada al completar F5 — 2026-09-06)*

## 15.1 Baseline físico (Nivel A, dos reglas)

1. **Regla térmica (obligatoria F6–F8):** percentil 1 de T1/T2/T3 en F0 (train). El patrón de ramas activadas reproduce la taxonomía física: T1 → F6, T1+T2 → F7, T3 → F8.
2. **Regla de desequilibrio de corriente (familia OC/SC):** percentil 10 de `|Ia-Ib|` en F0 (train); asigna la clase más frecuente de la familia eléctrica como mejor estimación puntual (limitación declarada: 2 sensores de corriente no bastan para resolver el subtipo exacto).

## 15.2 Comparación baseline–modelo en validation

| Modelo | Tipo | Macro-F1 | Balanced Acc. | Recall falla | False alarm rate |
|---|---|---:|---:|---:|---:|
| baseline_fisico | baseline físico | 0.2223 | 0.3098 | 0.9992 | 0.1727 |
| baseline_LR | baseline supervisado | 0.8990 | 0.9397 | 0.9970 | 0.2019 |
| RandomForest | candidato | 0.9803 | 0.9843 | 0.9977 | 0.0222 |
| HistGradientBoosting | candidato | 0.9842 | 0.9854 | 0.9977 | 0.0175 |

**Candidato final seleccionado y congelado: HistGradientBoosting**, por la regla de decisión (macro-F1 → recall de falla → tasa de falsas alarmas → complejidad computacional): empató en macro-F1 y recall con RandomForest, y ganó el desempate por menor tasa de falsas alarmas (D-F5-004).

**Conclusión sobre el valor de ML:** el baseline físico tiene alto recall (0.999) pero pobre resolución multiclase (macro-F1=0.222) y falsas alarmas elevadas (17.3%). ML mejora sustancialmente ambas dimensiones (macro-F1=0.984, falsas alarmas=1.75%).

## 15.3 Importancia de variables — confound F6–F8 (D-F2-006)

Importancia T1+T2+T3 (absolutas) = 0.8046 vs. Temp_Diff_Max = 0.0108 (permutation importance en validation). **Declaración obligatoria:** la clasificación de F6, F7 y F8 refleja el nivel térmico absoluto de régimen permanente alcanzado durante la corrida, no una firma dinámica diferencial de la falla. Baseline de temperatura absoluta restringido a F6–F8: macro-F1=0.591; HistGradientBoosting en el mismo subconjunto: macro-F1=1.000.

## 15.4 Reproducibilidad

Semilla fija `RANDOM_STATE=42`; hiperparámetros documentados en `outputs/tables/f5_candidate_hyperparams.csv`; modelo serializado en `outputs/models/HistGradientBoosting.joblib`. No se realizó búsqueda de hiperparámetros (grid/random search); se compararon configuraciones fijas por tipo de modelo.

**Gate G3 — Modelo candidato: APROBADO (2026-09-06)**

## 15.5 Rama B — Detección one-class (revisión del tutor, 2026-09-07)

**Pregunta distinta a la Rama A:** un detector ajustado ÚNICAMENTE con F0-train (sin ver ninguna etiqueta de falla), ¿distingue Normal de Falla? Isolation Forest, One-Class SVM y PCA (Hotelling T²/SPE-Q), todos ajustados exclusivamente con `F0 ∩ train`; scaler y PCA propios de esta rama, ajustados también solo con F0-train. Hiperparámetros y umbrales seleccionados únicamente con validation.

| Modelo | Tipo | Recall falla | Specificity | F1 | FAR | FNR | ROC-AUC | PR-AUC |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Isolation Forest | one-class | 0.9855 | 0.8051 | 0.9329 | 0.1949 | 0.0145 | 0.9693 | 0.9789 |
| One-Class SVM | one-class | 0.9931 | 0.9312 | 0.9746 | 0.0688 | 0.0069 | 0.9871 | 0.9910 |
| PCA_monitoring | one-class | 0.9901 | 0.7981 | 0.9332 | 0.2019 | 0.0099 | 0.9672 | 0.9774 |

**Mejor detector one-class: One-Class SVM.** Todos los one-class quedan por debajo de los clasificadores supervisados (HistGradientBoosting F1=0.9932), como es esperable sin usar etiquetas de falla. Recall de anomalía por clase: ≥0.99 en F3–F8; menor en F1 (OC, 0.96–0.97) y F2 (OC, 0.94–0.98) — los circuitos abiertos son más difíciles de detectar como anomalía que los cortocircuitos y sobretemperaturas.

**Conclusión:** un modelo que nunca vio ninguna etiqueta de falla, aprendiendo solo la distribución de operación normal, ya distingue normal de falla con F1>0.93 (hasta 0.97 con One-Class SVM) — evidencia adicional, complementaria a la Rama A, de que las variables disponibles contienen información discriminante entre condiciones (claim permitido 2).

Script: `src/train_models.py` (sección F5 Rama B) → `outputs/tables/f5_unsupervised_hyperparams.csv`, `f5_pca_limits.csv`, `f5_unsupervised_recall_by_fault.csv`, `f5_unsupervised_validation_comparison.csv` · `outputs/figures/f5_supervised_vs_unsupervised_binary.png` · `outputs/models/{IsolationForest,OneClassSVM,PCA_monitoring}.joblib`

**No se agregan más modelos a F5 tras esta ampliación.**

---

# 16. Resultados de F6 — Evaluación Diagnóstica y Robustez

*(Sección poblada al completar F6 — 2026-09-07. Test abierto exactamente una vez, D-F6-001.)*

## 16.1 Declaración de alcance (obligatoria)

> Debido a que cada condición F0–F8 está representada esencialmente por una única corrida experimental, la partición train/validation/test se realiza sobre segmentos temporales no solapados de la misma corrida. En consecuencia, las métricas obtenidas cuantifican desempeño intra-corrida y no constituyen evidencia de generalización a nuevas realizaciones experimentales.

## 16.2 Métricas finales de test (modelo congelado: HistGradientBoosting)

| Métrica | Validation (F5) | Test (F6) |
|---|---:|---:|
| Macro-F1 | 0.9842 | **0.9020** |
| Balanced accuracy | 0.9854 | **0.9292** |
| Recall de falla | 0.9977 | **0.9985** |
| Tasa de falsas alarmas | 0.0175 | **0.1548** |

El desempeño en test es menor que en validation, consistente con la validación temporal intra-corrida: el segmento de test es el tramo final de la corrida, más alejado de train que validation.

## 16.3 Métricas por clase (test)

| Clase | N test | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| F0 | 859 | 0.997 | 0.845 | 0.915 |
| F1 | 139 | 0.695 | 0.885 | 0.779 |
| F2 | 225 | 0.713 | 0.991 | 0.829 |
| F3 | 82 | 0.932 | 0.671 | 0.780 |
| **F4** | **68** | 0.717 | 0.971 | 0.825 |
| F5 | 82 | 1.000 | 1.000 | 1.000 |
| F6 | 172 | 1.000 | 1.000 | 1.000 |
| F7 | 348 | 1.000 | 1.000 | 1.000 |
| F8 | 208 | 0.981 | 1.000 | 0.991 |

**F4 (N test=68 < 80): sus métricas se reportan con intervalo de confianza (Wilson) y ninguna conclusión depende exclusivamente de su desempeño (D-F4-007, D-F6-003).**

## 16.4 Ablación térmica — cuantificación del confound F6–F8

| Configuración | N features | Macro-F1 | Recall F6 | Recall F7 | Recall F8 |
|---|---:|---:|---:|---:|---:|
| Full | 9 | 0.9020 | 1.000 | 1.000 | 1.000 |
| Solo temperaturas | 4 | 0.8217 | 1.000 | 1.000 | 1.000 |
| Sin temperaturas | 5 | 0.4621 | 0.198 | 0.276 | 0.231 |

**Confirmado cuantitativamente:** F6–F8 se clasifican por nivel térmico absoluto, no por firma dinámica diferencial (D-F6-004).

## 16.5 Robustez a ruido de medición (una sola pasada, sin reentrenar)

| Ruido | Macro-F1 | Recall falla | FAR |
|---:|---:|---:|---:|
| 0% | 0.902 | 0.999 | 0.155 |
| 1% | 0.854 | 0.993 | 0.284 |
| 5% | 0.646 | 0.870 | 0.368 |
| 10% | 0.512 | 0.842 | 0.463 |

## 16.6 Confusiones principales

| Real → Predicha | Casos | % de la clase | Explicación |
|---|---:|---:|---|
| F0 → F2 | 75 | 8.7% | F2 (OC, fase C) no se mide directamente; firma sutil vía KCL |
| F0 → F1 | 53 | 6.2% | F1 (OC, fase B) tiene firma estrecha en Ia–Ib |
| F3 → F4 | 26 | 31.7% | Ambas SC; solo 2 sensores de corriente no resuelven la rama exacta |

**Limitación de instrumentación reconocida:** con solo 2 de 3 fases medidas, la resolución para distinguir OC/SC por rama exacta es limitada.

## 16.7 Cierre de F6

Test abierto exactamente una vez; ningún resultado se usó para modificar el modelo. Todas las clases reportadas individualmente. Ablación y robustez cuantificadas. Confusiones explicadas físicamente. Conclusión distingue explícitamente validación temporal intra-corrida de generalización externa (no evaluada).

---
**No se agregan más modelos a F5 tras esta ampliación.**

---

# 17. Resultados de F7 — Cierre, Documentación e Informe

*(Sección poblada al completar F7 — 2026-10-16)*

## 17.1 Resultado final seleccionado y pipeline consolidado

Se ratifica como resultado final el modelo congelado en F6 (D-F6-001): **HistGradientBoosting**, evaluado una única vez en test (D-F6-002). F7 no reabre F5 ni F6 para reentrenar o reseleccionar candidato (D-F7-001). El pipeline final consolidado:

```
raw_data/ (solo lectura)
  -> build_dataset.py (F3)          -> data/processed/dataset_canonical.csv
  -> train_models.py (F4+F5)        -> split 60/20/20 + antifuga; baseline físico/LR;
                                        candidatos RandomForest/HGB; one-class (Rama B)
  -> Modelo congelado: HistGradientBoosting (D-F6-001)
  -> evaluate_models.py (F6)        -> test, apertura única (D-F6-002)
  -> make_figures.py (F6)           -> figuras finales desde outputs/tables/
  -> close_f7.py (F7)               -> cierre: limitaciones, mapa objetivo-evidencia, Gate G4
```

Diagrama: `outputs/figures/f7_pipeline_architecture.png`.

## 17.2 Tabla de limitaciones y efecto sobre las conclusiones

Consolidación de las diez limitaciones declaradas en F1–F6 (`outputs/tables/f7_limitations.csv`, D-F7-002):

| ID | Limitación (resumen) | Efecto sobre las conclusiones |
|---|---|---|
| L1 | Unidad experimental única (1 corrida por clase) | Validación temporal intra-corrida, no generalización a nuevas corridas |
| L2 | Autocorrelación alta; N efectivo AR(1) entre 2 y 24 | El N bruto sobreestima la precisión estadística; IC por clase con cautela |
| L3 | Confound térmico F6–F8 (modelo depende de temperatura absoluta) | F6–F8 se interpretan como clasificación por nivel térmico, no firma dinámica |
| L4 | Calibración ADC→°C no verificada | Sin claims cuantitativos en grados Celsius |
| L5 | Solo 2 de 3 fases de corriente medidas | Resolución limitada para distinguir rama exacta en fallas OC/SC |
| L6 | F4 con N efectivo de test bajo (68<80) | Métrica de F4 con IC95% Wilson; ninguna conclusión depende solo de ella |
| L7 | Degradación ante ruido de medición (macro-F1 0.902→0.512 a 10%) | Sin claim de robustez ante sensores ruidosos sin reentrenamiento |
| L8 | Sin corridas independientes; VEX no activado | Sin claim de generalización a otros bancos o sistemas PMSM |
| L9 | Dataset captura régimen permanente, no transición | Sin claim de detección temprana ni de inicio de falla |
| L10 | Sin búsqueda de hiperparámetros | Desempeño reportado es de configuraciones fijas, no el óptimo alcanzable |

## 17.3 Mapa objetivo–evidencia–resultado final

(`outputs/tables/f7_objective_evidence_map.csv`, D-F7-003)

| Objetivo | Fases | Resultado final |
|---|---|---|
| OE1 — Especificar variables, condiciones y criterios | F1–F3 | Dataset canónico reproducible (10 875 filas), 8 predictores Nivel 1 + `Temp_Diff_Max`, taxonomía F0–F8 trazable |
| OE2 — Implementar algoritmo de ML | F4–F5 | HistGradientBoosting congelado; ML mejora macro-F1 de 0.222 (baseline físico) a 0.984 (validation) |
| OE3 — Evaluar desempeño binario y multiclase | F6–F7 | macro-F1 test = 0.902, recall de falla = 0.9985; ablación, robustez y confusiones cuantificadas; limitaciones explícitas |

## 17.4 Reproducibilidad (T1–T8)

Las ocho pruebas obligatorias quedan en **PASS** (D-F7-004; corrección de T6 de "PARCIAL" a "PASS" en `ops/test_results.md`, dado que la verificación de F3–F6 ya estaba completa). Secuencia de reproducción completa:

```
python src/build_dataset.py
python src/analyze_data.py
python src/train_models.py
python src/evaluate_models.py
python src/make_figures.py
python src/close_f7.py
```

## 17.5 Decisión de cierre

**Gate G4 — Cierre científico: APROBADO (2026-10-16, D-F7-005).**

> Aprobado con salvedades para un estudio de clasificación diagnóstica *offline* con validación interna temporal (validación temporal intra-corrida). Las conclusiones se limitan al banco, sensores, clases y condiciones observadas en el dataset Bacha et al. (2025). No se afirma generalización a otros sistemas PMSM, mantenimiento predictivo industrial validado, ni detección temprana de fallas. La clasificación de F6–F8 refleja nivel térmico absoluto de régimen permanente, no una firma dinámica diferencial de la falla.

**F1–F7 quedan formalmente cerradas. Gates G1–G4 aprobados. Módulo G5-VEX permanece opcional y no activado.**

El capítulo de resultados en inglés (estilo IEEE/Elsevier) para la tesis/artículo queda como tarea posterior; no condiciona la aprobación de G4 (D-F7-006).

---

# 18. Resultados de REV-GM — Revisión del director (2026-11)

*(Sección poblada 2026-11-25, rama `correcciones-gabriel`. No reabre los Gates G1–G4 aprobados en la sección 17.5: corrige el protocolo bajo el cual ya fueron aprobados, por 5 observaciones metodológicas del director. Detalle decisión por decisión: `ops/decision_log.md` sección "REV-GM"; resumen antes/después: `outputs/RESUMEN_CAMBIOS_GM.md`; resultados previos íntegros: `outputs/legacy_v1/`.)*

## 18.1 Qué se corrigió

1. **GAP=50 antifuga entre particiones** (D-REVGM-001): `temporal_split()` descarta 50 muestras por clase entre train-validation y entre validation-test (autocorrelación lag-1 >0,92 en clases de falla, sección 14.7).
2. **Umbrales one-class sin etiquetas de falla** (D-REVGM-002): Isolation Forest/One-Class SVM calibran su umbral con el percentil 95 de F0-validation (FAR objetivo 5%); PCA con percentil 95 de F0-train; `nu` de OC-SVM fijo = 0,05. Ninguno usa ya F1–F8 para fijar hiperparámetros.
3. **Sensibilidad al corte sin tocar el test** (D-REVGM-003): el corte alternativo (50/50, 70/30, 80/20) se mueve solo dentro del bloque train+validation oficial.
4. **Umbral de decisión explícito** (D-REVGM-004): para cada supervisado, `t` = menor umbral con FAR≤5% en validation; guardado en `outputs/models/{modelo}_decision_config.json`.
5. **Evaluación completa en test y robustez corregida** (D-REVGM-005): los 7 modelos se evalúan en una sola tabla (`final_test_comparison.csv`); el ruido de la prueba de robustez usa la desviación de train (no del propio test) y recalcula `Temp_Diff_Max`; se retiran los intervalos de Wilson (asumían independencia que no existe) y se agrega N efectivo de train; la ablación térmica incluye recall de F1–F5.

## 18.2 Consecuencia sobre el modelo congelado

**El candidato cambia de HistGradientBoosting a RandomForest**, por la MISMA regla de selección de D-F5-004 (macro-F1 → recall de falla → FAR → tiempo de ajuste), aplicada al split corregido — no por preferencia manual. Persistido en `outputs/models/champion.json`.

## 18.3 Resultado final (test) — antes vs. después

| Métrica (test) | Antes (HistGradientBoosting, protocolo original) | Después (RandomForest, protocolo corregido) |
|---|---:|---:|
| Macro-F1 | 0,9020 | **0,9319** |
| Balanced accuracy | 0,9292 | 0,9437 |
| Recall de falla | 0,9985 | 0,9983 |
| Tasa de falsas alarmas | 0,1548 | **0,0965** |

El resultado final de test **mejora** (mayor macro-F1, menor FAR); el número que baja es validation (0,9842→0,9762), porque ya no se beneficia de la fuga de muestras casi idénticas entre particiones que motivó el CAMBIO 1.

**Hallazgo adicional declarado como limitación:** el umbral ajustado de D-REVGM-004 (FAR≤5% en validation) no generaliza a test para RandomForest/HistGradientBoosting (FAR sube a ~46–47% en test, peor que el umbral por defecto); sí funciona para baseline_LR en ambas particiones. Ver `outputs/tables/final_test_comparison.csv`.

## 18.4 Estado de gates y claims

Gates G1–G4 **no se reabren**; siguen aprobados (sección 17.5), bajo el protocolo ya corregido. Los claims de la sección 1.2/AGENTS.md permanecen dentro de alcance: la mejora de test y el cambio de candidato no alteran ninguna de las limitaciones estructurales ya declaradas (unidad experimental única, confound térmico F6–F8, N bajo en F3/F4/F5 — ahora tres clases en vez de una, ver `outputs/tables/split_sizes.csv`). Detalle de pruebas: `ops/test_results.md`, sección "REV-GM".

## 18.5 Pendiente

Actualizar el capítulo Resultados de `manuscript/documento_tesis.md` con las cifras de §18.3 (hoy todavía refleja el protocolo anterior a esta revisión).
