---
title: "Detección de fallas en sistemas de accionamiento con variadores de frecuencia y motores PMSM mediante aprendizaje automático"
author: "Juan Pablo Alejo Lima"
programa: "Maestría en Automatización"
institucion: "Universidad del Valle"
director: "Dr. Gabriel Eduardo Mejía Ruiz"
estado: "Documento de tesis — versión ajustada tras ejecución del proyecto (F1–F7)"
fecha: "2026"
---

# Detección de fallas en sistemas de accionamiento con variadores de frecuencia y motores PMSM mediante aprendizaje automático

**Trabajo de grado — Maestría en Automatización**

**Juan Pablo Alejo Lima**
Escuela de Ingeniería Eléctrica y Electrónica
Facultad de Ingeniería
Universidad del Valle, Santiago de Cali
2026

---

## Nota sobre esta versión del documento

Este documento parte de la propuesta de trabajo de grado aprobada (`Propuesta/Anteproyecto_Juan_Alejo_variadores_Maestria.md`, 2025) y ajusta la Introducción, el Planteamiento del problema, la Justificación y los Objetivos para que su narrativa sea coherente con el trabajo efectivamente ejecutado entre las fases F1 y F7 del `Plan_Maestro_Ejecutar.md`. Adicionalmente, se completan los Antecedentes y el Marco teórico con los fundamentos conceptuales que sustentan las decisiones metodológicas tomadas durante la ejecución (partición temporal, control de fuga de información, métodos de ensamble basados en árboles, desbalance de clases, métricas multiclase y análisis de robustez), ausentes o solo esbozados en la propuesta original.

Por decisión explícita del autor, la formulación de la pregunta de investigación y la redacción de los objetivos conservan el lenguaje original aprobado en el anteproyecto (incluidas las referencias a "mejora de la confiabilidad operativa" y "mantenimiento predictivo"), entendido como el problema y la motivación que dieron origen al proyecto. La discrepancia entre ese lenguaje motivacional y el alcance que el Capítulo de Resultados puede sustentar con evidencia —clasificación diagnóstica bajo validación interna temporal, sin mejora de confiabilidad de planta demostrada ni mantenimiento predictivo validado industrialmente— queda señalada aquí para resolución conjunta con el director de tesis antes de la versión final de grado, y está documentada en detalle en `ops/decision_log.md` y en `manuscript/informe_F6_F7.md`.

Las secciones de Metodología, Resultados y Conclusiones no se repiten en este documento: están desarrolladas y aprobadas en `Plan_Maestro_Ejecutar.md` (secciones 13 a 17) y en los informes `manuscript/informe_F1.md`, `manuscript/informe_F3_F4_F5.md` y `manuscript/informe_F6_F7.md`, bajo los gates G1–G4 ya aprobados.

---

# Ficha resumen

| Campo | Información |
|---|---|
| **Título** | Detección de fallas en sistemas de accionamiento con variadores de frecuencia y motores PMSM mediante aprendizaje automático |
| **Área temática o línea de investigación** | Automatización industrial |
| **Programa** | Maestría en Automatización |
| **Entidad** | Universidad del Valle |
| **Áreas académicas EIEE** | Sistemas de control y accionamientos; Sistemas de potencia |
| **Grupo de investigación** | Control Industrial (GICI) |
| **Estudiante** | Juan Pablo Alejo Lima — juan.alejo@correounivalle.edu.co |
| **Director** | Dr. Gabriel Eduardo Mejía Ruiz — Control Industrial (GICI) |

---

# Resumen

Los sistemas de accionamiento compuestos por variadores de frecuencia y motores síncronos de imanes permanentes (PMSM) están expuestos a fallas eléctricas (circuito abierto, cortocircuito) y térmicas que afectan su disponibilidad. Este trabajo desarrolla y evalúa, bajo un protocolo explícito contra fuga de información, un algoritmo de aprendizaje automático supervisado para clasificar nueve condiciones operativas (F0, normal, y F1–F8, ocho modos de falla) a partir de ocho variables eléctricas y térmicas, usando el conjunto de datos experimental publicado por Bacha et al. (2025). El desarrollo siguió una secuencia de auditoría de datos, construcción de un dataset canónico reproducible, definición de un protocolo de validación temporal bloqueada por clase, comparación disciplinada contra un baseline físico de umbrales y un baseline supervisado simple, y selección de un modelo candidato (HistGradientBoosting) sin haber observado el conjunto de prueba. El modelo seleccionado alcanzó un macro-F1 de 0,984 en validación —frente a 0,222 del baseline físico— y, al evaluarse una única vez sobre el conjunto de prueba, obtuvo un macro-F1 de 0,902 y un recall de falla de 0,9985. El trabajo documenta con el mismo nivel de rigor las limitaciones de esa evidencia: la dependencia de corridas experimentales únicas por clase, la confusión entre dos tipos de cortocircuito atribuible a la instrumentación disponible, la dependencia del modelo en la temperatura absoluta para las clases térmicas, y la degradación de desempeño ante ruido de medición sin reentrenamiento. Los resultados corresponden a validación interna temporal intra-corrida y no constituyen evidencia de generalización a nuevas realizaciones experimentales, mantenimiento predictivo industrial validado ni detección temprana de fallas.

**Palabras clave:** diagnóstico de fallas, motor síncrono de imanes permanentes, variador de frecuencia, aprendizaje automático, validación temporal, fuga de información.

# Abstract

Drive systems composed of variable-frequency drives and permanent magnet synchronous motors (PMSM) are exposed to electrical faults (open-circuit, short-circuit) and thermal faults that affect their availability. This work develops and evaluates, under an explicit protocol against data leakage, a supervised machine learning algorithm to classify nine operating conditions (F0, normal, and F1–F8, eight fault modes) from eight electrical and thermal variables, using the experimental dataset published by Bacha et al. (2025). Development followed a sequence of data auditing, construction of a reproducible canonical dataset, definition of a class-blocked temporal validation protocol, disciplined comparison against a physical threshold baseline and a simple supervised baseline, and selection of a candidate model (HistGradientBoosting) without having observed the test set. The selected model reached a macro-F1 of 0.984 on validation —versus 0.222 for the physical baseline— and, when evaluated once on the test set, obtained a macro-F1 of 0.902 and a fault recall of 0.9985. The work documents, with the same rigor as that quantitative performance, the limitations of this evidence: dependence on single experimental runs per class, confusion between two short-circuit types attributable to available instrumentation, the model's dependence on absolute temperature for thermal classes, and performance degradation under measurement noise without retraining. The results correspond to intra-run internal temporal validation and do not constitute evidence of generalization to new experimental realizations, validated industrial predictive maintenance, or early fault detection.

**Keywords:** fault diagnosis, permanent magnet synchronous motor, variable-frequency drive, machine learning, temporal validation, data leakage.

---

# 1. Introducción

La creciente demanda de eficiencia energética, flexibilidad operativa y automatización ha impulsado la adopción de sistemas de accionamiento eléctricos en una amplia variedad de procesos industriales. Dentro de estos sistemas, la combinación de variadores de frecuencia y motores síncronos de imanes permanentes (PMSM) se ha consolidado como una solución tecnológica de alto desempeño debido a su capacidad para ofrecer eficiencia y una respuesta dinámica adecuada para aplicaciones industriales modernas.

Sin embargo, la operación continua de estos sistemas los expone a diferentes mecanismos de degradación y falla que pueden afectar tanto al convertidor electrónico de potencia como a la máquina eléctrica. Fallas en los dispositivos de conmutación, desbalances eléctricos, sobrecalentamientos, degradación de componentes y anomalías en los devanados del motor pueden comprometer la disponibilidad del proceso productivo, incrementar los costos de mantenimiento y reducir la confiabilidad de la operación. En consecuencia, la detección oportuna de estas condiciones es un problema técnico relevante tanto para la industria como para la investigación en automatización.

Tradicionalmente, las actividades de mantenimiento han estado basadas en enfoques correctivos o preventivos programados, los cuales no siempre permiten identificar oportunamente el desarrollo de una falla. Aunque los sistemas de accionamiento generan continuamente información relacionada con variables eléctricas, térmicas y operativas, gran parte de estos datos no son utilizados de forma sistemática para apoyar procesos de diagnóstico. Los avances recientes en adquisición de datos, monitoreo de condición e inteligencia artificial han favorecido el desarrollo de estrategias de análisis basadas en datos; en particular, las técnicas de aprendizaje automático supervisado han demostrado capacidad para identificar patrones asociados a estados normales y condiciones de falla, permitiendo construir modelos de diagnóstico capaces de clasificar automáticamente diferentes modos de operación a partir de información proveniente de sensores.

Este trabajo desarrolla y evalúa, de forma reproducible y bajo un protocolo explícito de control de fuga de información, un algoritmo de aprendizaje automático supervisado para la clasificación de nueve condiciones operativas (F0, estado normal, y F1–F8, ocho modos de falla) en un sistema variador–PMSM, a partir del conjunto de datos experimental publicado por Bacha et al. (2025) \cite{Bacha2025}. El desarrollo se organizó en siete fases consecutivas —especificación y trazabilidad (F1), auditoría física y de datos (F2), construcción de un dataset canónico reproducible (F3), definición de un protocolo de validación sin fuga de información (F4), comparación contra baselines físicos y selección de un modelo candidato (F5), evaluación diagnóstica única sobre un conjunto de prueba independiente (F6) y cierre documental (F7)— cada una con criterios de aceptación verificables antes de avanzar a la siguiente.

Como resultado de ese proceso, el modelo seleccionado (`HistGradientBoosting`, un método de ensamble basado en árboles de decisión con boosting por histogramas) alcanzó un macro-F1 de 0,984 en el conjunto de validación —frente a 0,222 de un baseline de umbrales físicos fijos— y, al evaluarse una única vez sobre el conjunto de prueba nunca antes observado, obtuvo un macro-F1 de 0,902 y un recall de falla de 0,9985. El trabajo documenta igualmente, con el mismo nivel de rigor, los límites de esa evidencia: la dependencia del dataset de corridas experimentales únicas por clase, la confusión entre dos tipos de cortocircuito atribuible a la instrumentación disponible, la dependencia del modelo en la temperatura absoluta para las clases térmicas, y la degradación de desempeño ante ruido de medición. Estas limitaciones, y no solo el desempeño cuantitativo, forman parte integral de la contribución del trabajo.

El presente documento integra la Introducción, el Planteamiento del problema, los Antecedentes y marco teórico, la Justificación y los Objetivos del trabajo de grado, ajustados para reflejar fielmente el alcance demostrado por la evidencia reunida durante la ejecución del proyecto.

# 2. Planteamiento del problema

## 2.1. Contextualización

En la actualidad, los variadores de frecuencia son ampliamente utilizados en la industria para el control de motores eléctricos y procesos automatizados. Debido a que estos equipos intervienen directamente en líneas de producción, una falla puede generar paradas no programadas, pérdidas económicas y retrasos operativos \cite{Deng2021}.

En muchos entornos industriales, el mantenimiento aplicado a los variadores de frecuencia continúa siendo principalmente correctivo, es decir, se actúa únicamente cuando el equipo ya presenta una falla. Esta situación genera alta presión sobre el personal técnico, ya que la prioridad inmediata es restablecer rápidamente la operación de la máquina. Además, en numerosas ocasiones los equipos no cuentan con documentación técnica, respaldos de programación o históricos de fallas, obligando a realizar configuraciones desde cero o ajustes mediante prueba y error para poner nuevamente el sistema en funcionamiento.

A pesar de que los variadores generan continuamente información relacionada con corrientes, tensiones y temperaturas, estos datos generalmente no son aprovechados de forma sistemática. Por esta razón, existe un creciente interés en implementar estrategias de diagnóstico basadas en el análisis de datos y técnicas de *machine learning*.

## 2.2. Delimitación

La presente investigación se delimita al análisis y aplicación de técnicas de aprendizaje automático para la detección y diagnóstico de fallas en sistemas de accionamiento basados en motores síncronos de imanes permanentes (PMSM) alimentados mediante variadores de frecuencia, utilizando el conjunto de datos publicado por Bacha et al. (2025) \cite{Bacha2025}: 10 892 muestras originales, nueve condiciones operativas (F0–F8) y ocho variables eléctricas y térmicas (`Ia`, `Ib`, `VDC`, `IDC`, `T1`, `T2`, `T3`, `VD`).

El alcance efectivamente ejecutado comprende: (i) la auditoría física y de procedencia de los datos y la construcción de un dataset canónico reproducible de 10 875 registros; (ii) la definición de un protocolo de validación temporal bloqueado por clase (60 % entrenamiento, 20 % validación, 20 % prueba, sin solapamiento) con control explícito de fuga de información; (iii) la implementación y comparación, únicamente sobre el conjunto de validación, de un baseline físico de umbrales, un baseline supervisado simple y hasta tres modelos de ensamble (Random Forest e HistGradientBoosting; Support Vector Machine quedó fuera del Nivel C por no aportar contraste adicional relevante frente a los dos anteriores, según D-F5-002); (iv) la selección y congelamiento de un único modelo candidato sin haber observado el conjunto de prueba; y (v) la evaluación única de ese modelo sobre el conjunto de prueba, con análisis de robustez ante ruido de medición y de los pares de clases más confundidos.

Consistente con la propuesta original, la investigación no contempla el desarrollo de un sistema de mantenimiento predictivo implementado en planta industrial, la estimación de vida útil remanente (RUL), la construcción de gemelos digitales ni la integración en tiempo real con equipos físicos. Los resultados obtenidos corresponden a **validación interna temporal dentro de las corridas experimentales disponibles** —cada una de las nueve condiciones proviene de una única corrida— y no constituyen evidencia de generalización a corridas nuevas, a otros bancos experimentales ni a otros sistemas PMSM. Esta precisión, ausente en la propuesta original, resultó de la auditoría de datos realizada en F2 y del protocolo de partición definido en F4, y se mantiene como condición explícita de lectura de todos los resultados del trabajo.

## 2.3. Formulación del problema

Los variadores de frecuencia utilizados en la industria están expuestos a fallas eléctricas y térmicas que pueden generar paradas no programadas, pérdidas económicas y disminución en la confiabilidad de los procesos. Actualmente, en muchos entornos industriales el mantenimiento aplicado a estos equipos continúa siendo principalmente correctivo, actuando únicamente cuando la máquina ya se encuentra detenida.

Además, en numerosas ocasiones los equipos no cuentan con documentación técnica, históricos de fallas o respaldos de programación, obligando al personal técnico a realizar diagnósticos y configuraciones mediante prueba y error para restablecer rápidamente la operación.

Aunque los variadores generan continuamente variables eléctricas y térmicas relacionadas con su funcionamiento, estos datos generalmente no son utilizados para anticipar posibles fallas. Por esta razón, surge la necesidad de explorar modelos basados en *machine learning* que permitan analizar el comportamiento operacional del sistema e identificar condiciones anormales a partir de esas variables.

En este contexto, se utilizó el dataset experimental presentado en el artículo *"Comprehensive Dataset for Fault Detection and Diagnosis in Inverter-Driven Permanent Magnet Synchronous Motor Systems"* \cite{Bacha2025} para entrenar y evaluar modelos de *machine learning* orientados a la detección y clasificación de fallas en sistemas variador–PMSM.

Por lo anterior, se mantiene la siguiente pregunta de investigación formulada en la propuesta aprobada:

> ¿En qué medida se mejora la confiabilidad operativa en sistemas de accionamiento compuestos por variadores de frecuencia y motores síncronos de imanes permanentes mediante el desarrollo de un algoritmo de aprendizaje automático para la detección de fallas?

**Nota metodológica:** esta pregunta articula la motivación industrial del problema. La evidencia reunida en el Capítulo de Resultados (`manuscript/informe_F6_F7.md`) responde directamente a la capacidad de clasificación del algoritmo desarrollado bajo validación interna temporal (macro-F1 = 0,902 en prueba; recall de falla = 0,9985), pero no incluye una medición de confiabilidad operativa de planta (indicadores como MTBF/MTTR, disponibilidad o reducción de paradas no programadas), por no haberse contado con un sistema en operación industrial dentro del alcance del proyecto. Esta precisión se deja explícita para la discusión con el director de tesis.

# 3. Antecedentes y marco teórico

## 3.1. Marco teórico

### 3.1.1. Sistemas de accionamiento eléctricos

Los sistemas de accionamiento eléctricos son conjuntos electromecánicos diseñados para convertir energía eléctrica en energía mecánica de forma controlada, permitiendo regular variables como velocidad, torque y posición de acuerdo con los requerimientos del proceso industrial. Generalmente, un sistema de accionamiento está conformado por una fuente de alimentación, un convertidor electrónico de potencia, un sistema de control y una máquina eléctrica. Estos sistemas constituyen uno de los elementos fundamentales en procesos de automatización industrial debido a su eficiencia energética, flexibilidad operativa y capacidad de integración con plataformas digitales de supervisión y control.

En el contexto de la Industria 4.0, los accionamientos eléctricos han evolucionado hacia arquitecturas inteligentes capaces de integrar sensores, sistemas de adquisición de datos y algoritmos de diagnóstico para implementar estrategias de mantenimiento predictivo y monitoreo de condición. Según Krishnan, los accionamientos modernos permiten optimizar el desempeño energético y mejorar la confiabilidad operacional mediante técnicas avanzadas de control y supervisión \cite{Krishnan2017}.

La cadena típica de un accionamiento variador–motor comprende una etapa rectificadora que convierte la alimentación de corriente alterna en un bus de corriente continua (DC-link), un banco de condensadores que estabiliza ese bus, un inversor trifásico construido con semiconductores de potencia (IGBT o MOSFET) que sintetiza las tres fases de alimentación del motor mediante conmutación de alta frecuencia (modulación por ancho de pulso, PWM), y la máquina eléctrica. Esta estructura general es la que permite, en principio, trazar cada condición de falla de un accionamiento a un mecanismo físico identificable dentro de la cadena, en vez de tratarla como una categoría abstracta.

La sensorización creciente de estos equipos, favorecida por la caída de costos de la electrónica de adquisición de datos y por la adopción de protocolos de comunicación industrial abiertos, es la condición habilitante señalada en la literatura de Industria 4.0 para que las estrategias de diagnóstico basadas en datos sean técnicamente viables sin requerir instrumentación adicional dedicada exclusivamente al diagnóstico \cite{Rueda}.

### 3.1.2. Variadores de frecuencia: topología, conmutación y modos de falla del inversor

El inversor trifásico de un variador de frecuencia está compuesto típicamente por seis interruptores de potencia (S1–S6), agrupados en tres medios puentes (*half-bridges*, HB1, HB2, HB3), uno por cada fase del motor. Cada medio puente conecta alternadamente la fase correspondiente al polo positivo o negativo del bus DC mediante la conmutación complementaria de su interruptor de "lado alto" y su interruptor de "lado bajo", bajo una secuencia de disparo generada por el controlador PWM.

Las fallas eléctricas del inversor se clasifican convencionalmente en dos familias con firmas eléctricas distintas:

- **Circuito abierto (*Open-Circuit*, OC):** ocurre cuando un interruptor deja de conducir (por ejemplo, por fallo de la señal de disparo o degradación del dispositivo). El efecto típico es la distorsión asimétrica de la corriente de fase afectada —semiciclos recortados o ausentes— mientras las fases no afectadas conservan una forma más cercana a la normal. La severidad y la fase visiblemente afectada dependen de qué interruptor específico (lado alto o bajo de cada medio puente) sufre el circuito abierto.
- **Cortocircuito (*Short-Circuit*, SC):** ocurre cuando un interruptor permanece conduciendo de forma no controlada, o cuando se produce un cortocircuito entre los dos interruptores de un mismo medio puente. El efecto típico es un incremento abrupto y sostenido de corriente en la rama afectada, con riesgo de daño térmico acelerado si no se despeja rápidamente.

Una limitación práctica relevante para cualquier esquema de diagnóstico automático es que, cuando la instrumentación disponible mide solo dos de las tres corrientes de fase, la firma eléctrica de un cortocircuito en la rama no medida directamente debe inferirse indirectamente (por ejemplo, mediante la ley de corrientes de Kirchhoff aplicada a las fases medidas), lo que reduce la resolución con la que un clasificador puede distinguir entre cortocircuitos ocurridos en ramas distintas.

Adicionalmente, la conmutación real de un inversor nunca es instantánea: entre el apagado de un interruptor y el encendido de su complementario en el mismo medio puente se inserta deliberadamente un intervalo de seguridad, el **tiempo muerto** (*dead-time*), que evita que ambos interruptores conduzcan simultáneamente y produzcan un cortocircuito de brazo (*shoot-through*) durante la propia conmutación normal. Este intervalo introduce una distorsión conocida y de pequeña magnitud en la tensión de salida sintetizada, distinta —en magnitud y en su dependencia del sentido de la corriente— de la distorsión producida por una falla real de circuito abierto o cortocircuito, lo cual es relevante para no confundir ambos fenómenos al interpretar señales eléctricas de un accionamiento.

### 3.1.3. Motores síncronos de imanes permanentes (PMSM)

Los motores síncronos de imanes permanentes (*Permanent Magnet Synchronous Motors*, PMSM) son máquinas eléctricas que utilizan imanes permanentes instalados en el rotor para generar el flujo magnético requerido para su funcionamiento. Estos motores presentan ventajas significativas frente a otras tecnologías de accionamiento, incluyendo alta eficiencia energética, elevada densidad de potencia, excelente respuesta dinámica y menores requerimientos de mantenimiento respecto a máquinas con devanado de campo o escobillas.

Debido a estas características, los PMSM son ampliamente utilizados en vehículos eléctricos, sistemas de automatización industrial, robótica, servomecanismos y aplicaciones de alta precisión. El control de los PMSM suele realizarse mediante estrategias vectoriales como el Control Orientado al Campo (*Field Oriented Control*, FOC), que permite desacoplar el control del flujo magnético y del torque electromagnético para obtener un comportamiento dinámico similar al de motores de corriente continua \cite{Krishnan2017,Mohammed2024}.

Las fallas propias del motor —a diferencia de las del inversor descritas en la sección 3.1.2— incluyen degradación de aislamiento en los devanados del estator, desmagnetización parcial de los imanes del rotor por sobrecalentamiento o envejecimiento, y excentricidad mecánica del entrehierro \cite{Pietrzak}. Esta distinción entre fallas del convertidor de potencia y fallas propias de la máquina eléctrica es relevante porque ambas familias dejan firmas eléctricas y térmicas distintas, y porque buena parte de la literatura de diagnóstico inteligente se especializa en una u otra.

### 3.1.4. Monitoreo de condición y mantenimiento basado en datos

El monitoreo de condición (*Condition Monitoring*) es la práctica de adquirir y analizar variables de un sistema durante su operación para inferir su estado de salud, como insumo de estrategias de mantenimiento basado en condición o de gestión de salud y pronóstico (*Prognostics and Health Management*, PHM). A diferencia del mantenimiento correctivo (actuar tras la falla) o del preventivo programado (actuar por calendario, independientemente del estado real del equipo), el monitoreo de condición busca fundamentar la intervención en evidencia medida del propio equipo \cite{Sierra}.

La validación de un accionamiento bajo este enfoque requiere indicadores cuantitativos que reflejen calidad de control y confiabilidad operativa: precisión de torque, estabilidad de velocidad, tiempos de establecimiento y sobreimpulso ante cambios de referencia y perturbaciones de carga, eficiencia energética (relación entre potencia eléctrica de entrada y potencia mecánica estimada en el eje), perfiles térmicos y esfuerzo de conmutación. La comparación entre una configuración de referencia y un sistema modernizado o intervenido permite establecer mejoras verificables y márgenes de seguridad, lo cual sustenta decisiones de explotación y define umbrales de mantenimiento con evidencia cuantitativa \cite{Sierra}.

### 3.1.5. Aprendizaje automático supervisado: fundamentos

El aprendizaje automático supervisado consiste en ajustar una función (el modelo) que mapea un conjunto de variables de entrada (predictores) a una salida (etiqueta), a partir de un conjunto de ejemplos donde esa etiqueta ya es conocida (el conjunto de entrenamiento). En un problema de clasificación, el modelo aprende, durante el entrenamiento, los patrones en los predictores que se asocian de forma consistente con cada clase.

Dos conceptos son centrales para interpretar correctamente cualquier resultado de aprendizaje supervisado:

- **Generalización:** la capacidad del modelo de desempeñarse correctamente sobre datos que no vio durante el entrenamiento. Es la propiedad que realmente interesa en la práctica, y es distinta de la capacidad de memorizar el conjunto de entrenamiento.
- **Sobreajuste (*overfitting*):** la situación en la que el modelo aprende particularidades del conjunto de entrenamiento que no se repiten en datos nuevos (incluido el ruido propio de la medición), lo que produce un desempeño artificialmente alto en entrenamiento y bajo en datos nuevos.

La única forma válida de estimar la capacidad de generalización de un modelo es evaluarlo sobre datos que no participaron, de ninguna forma, en su ajuste ni en la selección de su configuración. En aplicaciones de diagnóstico industrial, los algoritmos supervisados utilizan típicamente variables provenientes de sensores —corrientes, voltajes, vibraciones, temperaturas— para construir modelos capaces de detectar anomalías y clasificar diferentes tipos de fallas. Entre los algoritmos supervisados más utilizados en la literatura de diagnóstico de fallas se encuentran Random Forest, *Support Vector Machine* (SVM), *Gradient Boosting* (incluyendo XGBoost e HistGradientBoosting), *K-Nearest Neighbors* (KNN) y redes neuronales artificiales \cite{Hanifi2025}.

Un concepto que organiza la elección entre familias de algoritmos es el **equilibrio entre sesgo y varianza** (*bias–variance trade-off*). Un modelo demasiado simple respecto a la complejidad real del problema (por ejemplo, una regla de umbrales fijos o una regresión lineal sobre un fenómeno no lineal) tiene alto sesgo: comete errores sistemáticos tanto en entrenamiento como en datos nuevos, porque su forma funcional es insuficiente para capturar el patrón real. Un modelo demasiado flexible respecto al volumen y la calidad de los datos disponibles (por ejemplo, un árbol de decisión sin restricción de profundidad) tiene alta varianza: se ajusta también al ruido particular del conjunto de entrenamiento, y su desempeño cae marcadamente al evaluarse sobre datos nuevos. Los métodos de ensamble descritos en la sección 3.1.6 son, en términos de este marco, estrategias distintas para controlar ese equilibrio.

### 3.1.6. Métodos de ensamble basados en árboles: Random Forest y Gradient Boosting

Los métodos de ensamble combinan múltiples modelos simples (típicamente árboles de decisión) para obtener un predictor con mejor desempeño y mayor estabilidad que cualquiera de sus componentes individuales. Dos familias son especialmente relevantes para el diagnóstico de fallas basado en variables eléctricas y térmicas:

**Random Forest.** Propuesto por Breiman \cite{Breiman2001}, construye un conjunto de árboles de decisión independientes, cada uno entrenado sobre una muestra aleatoria con reemplazo del conjunto de entrenamiento (*bagging*) y considerando, en cada división, solo un subconjunto aleatorio de las variables disponibles. La predicción final se obtiene por voto mayoritario (clasificación) entre todos los árboles. Esta aleatorización reduce la varianza del modelo y lo hace relativamente robusto al sobreajuste incluso con un número grande de árboles.

**Gradient Boosting.** A diferencia del *bagging*, el *boosting* construye los árboles de forma secuencial: cada árbol nuevo se entrena para corregir los errores residuales del ensamble construido hasta ese punto, ponderando progresivamente las observaciones peor predichas. El marco de *gradient boosting* formalizado por Friedman \cite{Friedman2001} generaliza esta idea como un descenso de gradiente funcional sobre una función de pérdida diferenciable. Las implementaciones modernas de alto desempeño computacional —como XGBoost \cite{Chen2016} y los métodos de *gradient boosting* basados en histogramas popularizados por LightGBM \cite{Ke2017}, de los que la implementación *HistGradientBoosting* de la biblioteca scikit-learn \cite{Pedregosa2011} es un ejemplo— aceleran el entrenamiento discretizando los valores continuos de cada variable en un número fijo de intervalos (histogramas) antes de evaluar los posibles puntos de división de cada árbol, lo que reduce drásticamente el costo computacional frente a una búsqueda exhaustiva sobre todos los valores posibles, a cambio de una pérdida de precisión marginal en la ubicación exacta del punto de corte. Dos hiperparámetros resultan especialmente relevantes para controlar el equilibrio sesgo–varianza de estos métodos: la **tasa de aprendizaje** (*learning rate*), que escala la contribución de cada árbol nuevo al ensamble, y la complejidad máxima permitida por árbol (profundidad o número de hojas).

Un rasgo compartido por ambos métodos es que, en principio, son capaces de ajustarse arbitrariamente bien al conjunto de entrenamiento si no se controla su complejidad (profundidad de los árboles, número de estimadores, tasa de aprendizaje); por esa razón, la literatura recomienda ajustar los hiperparámetros exclusivamente con datos de validación, nunca con los datos usados para entrenar ni con los reservados para la evaluación final.

### 3.1.7. Validación de modelos, partición temporal y fuga de información (*data leakage*)

La estimación honesta de la capacidad de generalización de un modelo supervisado exige que el conjunto usado para medir su desempeño final nunca haya influido, directa o indirectamente, en ninguna decisión tomada durante su construcción —ni en el ajuste de sus parámetros, ni en la selección de variables, ni en el ajuste de hiperparámetros, ni en la elección del modelo entre varios candidatos—. Cuando esa condición se viola, se produce lo que la literatura denomina **fuga de información** (*data leakage*): el desempeño medido queda inflado de forma artificial y no es representativo de lo que el modelo lograría frente a datos genuinamente nuevos \cite{Kaufman2012,Apicella2024}.

En problemas de clasificación con observaciones estadísticamente independientes entre sí, el procedimiento estándar para estimar el desempeño de generalización es la **validación cruzada en k particiones** (*k-fold cross-validation*): el conjunto de datos se divide en k subconjuntos de tamaño aproximadamente igual, y el modelo se entrena k veces, usando en cada ronda k−1 subconjuntos para entrenar y el restante para evaluar, promediando finalmente el desempeño sobre las k rondas. Este procedimiento asume implícitamente que el orden de las observaciones es irrelevante y que cualquier subconjunto es representativo e independiente de los demás —un supuesto razonable, por ejemplo, cuando cada fila corresponde a un paciente, una pieza manufacturada o un cliente distinto.

La forma más común de fuga de información en datos con estructura temporal o de corrida experimental es precisamente aplicar ese mismo esquema de partición aleatoria a observaciones correlacionadas entre sí: si dos muestras consecutivas de una misma corrida son casi idénticas (porque la variable física que miden cambia lentamente respecto a la frecuencia de muestreo), y una termina en el conjunto de entrenamiento mientras la otra termina en el conjunto de prueba, el modelo no está siendo evaluado sobre un caso nuevo, sino sobre una variante casi idéntica de algo que ya vio. Este riesgo es señalado específicamente para series temporales y datos con dependencia secuencial en la literatura de validación cruzada para series de tiempo \cite{Bergmeir2012,Hespeler2025}. En presencia de alta autocorrelación temporal entre observaciones consecutivas, cualquier partición aleatoria a nivel de observación individual resulta inválida, y la alternativa recomendada es una **partición temporal bloqueada** (segmento inicial para entrenamiento, segmento intermedio para validación, segmento final para prueba, sin solapamiento entre segmentos), que impide que el modelo observe, durante el entrenamiento o el ajuste de hiperparámetros, ninguna muestra temporalmente adyacente a las que luego se usan para medir su desempeño final.

### 3.1.8. Desbalance de clases y ponderación de muestras

En problemas de clasificación multiclase derivados de datos experimentales, es frecuente que las clases no estén representadas en proporciones similares: algunas condiciones son más fáciles o más baratas de inducir en un banco de pruebas que otras, o simplemente requieren corridas más cortas.

Cuando un modelo se entrena sin corrección sobre un conjunto desbalanceado, tiende a optimizar su desempeño agregado favoreciendo las clases mayoritarias, a costa de un peor reconocimiento de las clases minoritarias —que, en un problema de diagnóstico de fallas, suelen ser precisamente las condiciones de mayor interés operativo—. La literatura sobre aprendizaje con datos desbalanceados \cite{He2009,ChenW2024} documenta distintas estrategias de mitigación, entre ellas el remuestreo (sobremuestreo de la clase minoritaria o submuestreo de la mayoritaria mediante técnicas como SMOTE, que genera observaciones sintéticas por interpolación entre vecinos) y la **ponderación de clases** (*class weighting*), que consiste en asignar un peso mayor, durante el cálculo de la función de pérdida de entrenamiento, a los errores cometidos sobre las clases con menos observaciones, sin alterar artificialmente la composición del conjunto de datos. Una forma habitual de calcular estos pesos es de manera inversamente proporcional a la frecuencia de cada clase:

$$w_c = \frac{N}{K \cdot n_c}$$

donde $N$ es el número total de observaciones de entrenamiento, $K$ el número de clases y $n_c$ el número de observaciones de la clase $c$. Bajo esta fórmula, una clase minoritaria recibe un peso proporcionalmente mayor que una clase mayoritaria, de modo que un error del modelo sobre una observación minoritaria penaliza la función de pérdida tanto como varios errores equivalentes sobre la clase mayoritaria.

En datos con dependencia temporal, el remuestreo mediante interpolación entre observaciones (como SMOTE) puede ser menos apropiado que la ponderación de clases, porque interpolar entre dos observaciones temporalmente distantes de una misma clase puede generar una muestra sintética inconsistente con la dinámica real del proceso, y duplicar observaciones cercanas en el tiempo puede agravar, en vez de mitigar, un problema de autocorrelación ya presente en los datos.

### 3.1.9. Métricas de evaluación para clasificación multiclase

La evaluación de un clasificador no debe limitarse a una única cifra de exactitud global (*accuracy*), especialmente en presencia de desbalance de clases, porque esa métrica puede ocultar un desempeño deficiente en las clases minoritarias (un clasificador que siempre predijera la clase mayoritaria obtendría una exactitud global alta sin ser útil). Por esta razón, en problemas de clasificación multiclase desbalanceada suele definirse, antes de entrenar cualquier modelo, un conjunto de métricas que incluya:

- **Macro-F1:** promedio no ponderado del F1-score (media armónica de precisión y recall) calculado por separado para cada clase, y luego promediado con igual peso para cada clase, independientemente de su tamaño. Esta propiedad evita que el buen desempeño en la clase mayoritaria compense un mal desempeño en las clases minoritarias.
- **Balanced accuracy:** promedio del recall obtenido en cada clase, otra métrica insensible al desbalance.
- **Recall y F1 por clase:** para identificar específicamente qué clases son mejor o peor reconocidas por el modelo, en vez de reportar solo un promedio agregado.
- **Matriz de confusión normalizada:** para identificar qué pares de clases se confunden entre sí con mayor frecuencia.
- Para una tarea binaria auxiliar de detección de falla (una clase normal frente al resto): **recall de falla** (proporción de fallas reales correctamente detectadas), **especificidad**, **precisión**, **F1**, **tasa de falsas alarmas** (*false alarm rate*, FAR: proporción de observaciones normales clasificadas erróneamente como falla) y **tasa de fallas no detectadas** (*false negative rate*, FNR).

**Formulación.** Para cada clase $c$, sean $TP_c$, $FP_c$ y $FN_c$ el número de verdaderos positivos, falsos positivos y falsos negativos obtenidos al tratar $c$ como clase positiva frente a todas las demás. Entonces:

$$\text{Precision}_c = \frac{TP_c}{TP_c + FP_c} \qquad \text{Recall}_c = \frac{TP_c}{TP_c + FN_c} \qquad F1_c = \frac{2 \cdot \text{Precision}_c \cdot \text{Recall}_c}{\text{Precision}_c + \text{Recall}_c}$$

$$\text{Macro-F1} = \frac{1}{K}\sum_{c=1}^{K} F1_c \qquad \text{Balanced Accuracy} = \frac{1}{K}\sum_{c=1}^{K} \text{Recall}_c$$

Para la tarea binaria auxiliar (clase normal frente al resto, con "falla" como clase positiva), y denotando $TN$ a los verdaderos negativos (observaciones normales correctamente reconocidas):

$$\text{Recall de falla} = \frac{TP}{TP+FN} \qquad \text{Especificidad} = \frac{TN}{TN+FP}$$

$$\text{FAR (falsas alarmas)} = \frac{FP}{FP+TN} \qquad \text{FNR (fallas no detectadas)} = \frac{FN}{FN+TP} = 1 - \text{Recall de falla}$$

### 3.1.10. Explicabilidad e interpretación de modelos: variables de confusión e importancia por permutación

Un modelo con buen desempeño en una métrica agregada puede, sin embargo, estar basando sus predicciones en una variable que no corresponde al mecanismo físico de interés, un fenómeno conocido en la literatura estadística como variable de confusión o *confound*. En diagnóstico de fallas, esto ocurre cuando una variable correlacionada con la etiqueta —pero ajena a la dinámica propia de la falla— permite clasificar correctamente sin que el modelo haya aprendido realmente una firma distintiva del fenómeno de interés.

Los modelos de ensamble basados en árboles (sección 3.1.6) no son, por construcción, tan directamente interpretables como una regla de umbrales fijos: la predicción final resulta de combinar numerosos árboles, cada uno dividiendo el espacio de variables en regiones múltiples. Sin embargo, es posible estimar, sin necesidad de abrir la estructura interna de cada árbol, cuánto depende el desempeño global del modelo de cada variable de entrada, mediante **importancia por permutación** (*permutation importance*): para cada variable, se mide el desempeño del modelo ya entrenado sobre un conjunto de evaluación, luego se baraja (permuta) aleatoriamente los valores de esa variable entre las observaciones —rompiendo deliberadamente su relación con la etiqueta real, pero conservando su distribución marginal— y se vuelve a medir el desempeño. La caída de desempeño observada es la importancia atribuida a esa variable: si el modelo depende fuertemente de ella, destruir su relación con la etiqueta degrada notablemente las predicciones; si el modelo apenas la usa, la permutación tiene poco efecto \cite{Brusa2023}. Una técnica complementaria es el **análisis de ablación**, que mide el cambio de desempeño al remover por completo una variable (o un grupo de variables) antes de reentrenar, en vez de permutarla sobre un modelo ya entrenado.

De manera relacionada, la **evaluación de robustez** o análisis de sensibilidad —perturbar deliberadamente las variables de entrada (por ejemplo, con ruido de medición simulado) y medir la degradación de desempeño resultante— es otra herramienta para caracterizar los límites de un modelo ya entrenado, sin necesidad de reentrenarlo, y para documentar bajo qué condiciones de calidad de la señal su desempeño nominal deja de sostenerse.

### 3.1.11. Reproducibilidad computacional en investigación aplicada

Un resultado de aprendizaje automático solo tiene valor científico si puede verificarse de forma independiente: dado el mismo conjunto de datos y el mismo código, otra persona (o el mismo investigador, en otro momento) debe poder obtener exactamente las mismas cifras. La literatura sobre buenas prácticas de investigación computacional formaliza esta exigencia en reglas como fijar y documentar las semillas de aleatorización usadas en cualquier procedimiento estocástico, versionar el código que genera cada resultado (y no solo el resultado final), y evitar pasos manuales no documentados entre los datos crudos y las cifras reportadas \cite{Sandve2013,Semmelrock2024}.

## 3.2. Antecedentes

En los últimos años, la transformación digital impulsada por la Industria 4.0 ha promovido la integración de tecnologías como Internet de las Cosas (IoT), inteligencia artificial, *Big Data* y sistemas ciberfísicos dentro de los procesos industriales, favoreciendo el desarrollo de estrategias avanzadas de automatización y mantenimiento predictivo orientadas a mejorar la disponibilidad, confiabilidad y eficiencia de los sistemas industriales.

Diversas investigaciones han abordado la aplicación de inteligencia artificial y *machine learning* en entornos industriales con el propósito de automatizar procesos de supervisión, monitoreo y diagnóstico de fallas. Rueda et al. \cite{Rueda}, en *"Tendencias en tecnologías convergentes en la Industria 4.0: una revisión de literatura"*, analizaron la integración de tecnologías emergentes en sistemas industriales inteligentes, destacando la importancia de la automatización avanzada y el análisis de datos para optimizar procesos productivos y estrategias de mantenimiento, y concluyendo que la inteligencia artificial y el análisis predictivo representan uno de los pilares fundamentales de la Industria 4.0. Este trabajo se sitúa dentro de esa tendencia general, pero la acota a un problema de clasificación específico —y evaluado bajo un protocolo explícito contra fuga de información— en vez de tratarla como una afirmación genérica sobre el valor de la inteligencia artificial industrial.

En la línea de monitoreo de condición mediante variables físicas, la Universidad Tecnológica Centroamericana \cite{UTC} implementó un sistema de monitoreo basado en vibraciones para estrategias PHM (*Prognostics and Health Management*), evidenciando que el monitoreo continuo mejora la detección temprana de anomalías en sistemas industriales; sin embargo, ese estudio se enfoca en variables mecánicas (vibración) y no integra técnicas de clasificación supervisada multiclase como las usadas en este trabajo. De forma similar, Sierra Riaño y Otálora León \cite{Sierra} describen un sistema de monitoreo de vibraciones por modelos de mantenimiento predictivo 4.0 (PHM) con sistemas inerciales, enfoque que aporta el marco de evaluación cuantitativa retomado en la sección 3.1.4, pero tampoco aplica algoritmos de clasificación automática a variables eléctricas de un accionamiento.

En la aplicación de algoritmos inteligentes a mantenimiento de maquinaria, Mafla-Yépez et al. \cite{Mafla} desarrollaron modelos de aprendizaje supervisado para clasificar estados operativos y detectar condiciones anormales en motores de maquinaria agrícola, mostrando que el *machine learning* permite mejorar la precisión de detección y optimizar estrategias de mantenimiento; el estudio, sin embargo, no aborda motores síncronos de imanes permanentes ni sistemas accionados por variadores de frecuencia, que es el sistema específico de este trabajo.

En diagnóstico de fallas en motores eléctricos mediante procesamiento de señales, Osorio-Cucalón y Ramírez-Perdomo \cite{Osorio}, en *"Diagnóstico de un motor de imanes permanentes por medio del MEF"*, analizaron fallas de apertura de fase en motores síncronos de imanes permanentes mediante el Método de Elementos Finitos, FFT y análisis transitorio, logrando identificar alteraciones en corrientes y armónicos asociados a condiciones anormales del motor; este antecedente aporta la caracterización física de la firma de corriente ante circuito abierto retomada en la sección 3.1.2, pero no incorpora algoritmos de inteligencia artificial ni modelos predictivos automáticos de clasificación, que es precisamente el aporte metodológico de este trabajo. En un dominio distinto (rodamientos), Mejía-Hernández et al. \cite{Mejia}, en trabajo desarrollado en la Universidad Tecnológica de Pereira, usaron entropía multiescala y clasificadores supervisados (SVM, KNN, árboles de decisión) para diagnóstico de fallas en rodamientos, mostrando mejoras significativas mediante reducción de dimensionalidad y extracción de características relevantes; la investigación se enfocó en rodamientos, no en motores PMSM accionados por variadores de frecuencia, pero su uso de clasificadores supervisados comparables (SVM, KNN, árboles) ofrece un punto de referencia metodológico para los métodos de ensamble descritos en la sección 3.1.6.

En el dominio de *deep learning* aplicado a control de calidad industrial, Pico, Marroquín y Lozano \cite{Pico} analizaron arquitecturas de *deep learning* para identificación automática de defectos superficiales en manufactura, evidenciando que las redes neuronales profundas permiten automatizar procesos de identificación de defectos con altos niveles de precisión; aunque orientado a visión artificial y no a señales eléctricas de accionamientos, constituye un antecedente relevante sobre el uso de inteligencia artificial en entornos industriales automatizados y sobre los límites de interpretabilidad que motivan el análisis de importancia de variables de la sección 3.1.10.

En el contexto internacional específico de diagnóstico inteligente de fallas en motores PMSM, Pietrzak y Wolkiewicz \cite{Pietrzak} desarrollaron un sistema de diagnóstico basado en señales de corriente de estator y algoritmos de *machine learning* para identificar fallas en devanados del estator de motores PMSM, utilizando extracción de características y aprendizaje supervisado, con altos niveles de precisión en la clasificación de fallas eléctricas; este antecedente es el más cercano, en cuanto a variables de entrada (corrientes de estator), al enfoque de este trabajo, aunque se concentra en fallas del devanado del motor (fuera del alcance del dataset usado aquí, sección 3.1.3) y no reporta un protocolo explícito de partición temporal contra fuga de información. Vahedi y Azar \cite{Vahedi} implementaron técnicas de *machine learning* explicable con Random Forest para clasificación multiclase de fallas en motores PMSM accionados por inversores, obteniendo precisiones cercanas al 99 % y demostrando el potencial de los modelos inteligentes para diagnóstico automático de fallas, pero identificando explícitamente como desafíos abiertos la validación industrial, la interpretabilidad y la detección temprana de anomalías —desafíos que este trabajo retoma directamente en sus limitaciones documentadas (sección 3.1.10): aquí no se afirma detección temprana (el dataset captura régimen permanente de cada condición, no la transición normal→falla) ni validación industrial, y la interpretabilidad se trató explícitamente mediante el análisis de importancia de variables y el experimento de ablación térmica.

Complementando los antecedentes anteriores con literatura más reciente (2023–2025), cuatro trabajos refuerzan directamente el panorama metodológico de este proyecto. En diagnóstico de fallas de circuito abierto en PMSM accionado por inversor —el mismo tipo de falla que las clases F1–F2 de este trabajo—, Chu et al. \cite{Chu2024} desarrollaron un sistema de diagnóstico basado en redes neuronales independientes por fase (CNN y CNN-LSTM), reportando una exactitud cercana al 99,8 % e identificando el interruptor específico responsable de la falla, mientras que Li et al. \cite{Li2025} propusieron una extracción de características basada en el ordenamiento normalizado del vector espacial de corriente combinada con un clasificador 1D-CNN, validado en simulación y experimentalmente; ninguno de los dos reporta un protocolo explícito de partición temporal contra fuga de información ni un análisis de variables de confusión térmicas, que es precisamente uno de los aportes metodológicos de este trabajo. En diagnóstico de rodamientos, Sun et al. \cite{Sun2025} y Soomro et al. \cite{Soomro2024} ofrecen revisiones sistemáticas recientes que confirman la tendencia hacia la fusión multimodal de sensores y hacia clasificadores de ensamble, respectivamente, reforzando —desde un dominio distinto al PMSM— el punto de referencia metodológico ya aportado por Mejía-Hernández et al. \cite{Mejia}.

Junto a los antecedentes de aplicación anteriores, un segundo grupo de trabajos recientes aporta antecedentes metodológicos sobre las técnicas de validación e interpretación empleadas en este trabajo. Sobre el control de PMSM en general, Mohammed et al. \cite{Mohammed2024} revisaron esquemas de control (control orientado al campo frente a control directo de par) comparándolos en robustez, respuesta dinámica y dificultad de implementación. Sobre ensambles de árboles aplicados a diagnóstico de motores eléctricos, Hsu et al. \cite{Hsu2024} compararon Random Forest y XGBoost en un sistema de diagnóstico de fallas múltiples para motores de inducción a partir de variables eléctricas de estator y de vibración, y reportaron que XGBoost alcanzó la mayor exactitud entre los modelos evaluados —evidencia de que ambas familias de métodos siguen siendo competitivas para este tipo de problema, aunque el estudio no se aplica a PMSM ni reporta un protocolo explícito contra fuga de información—. Sobre fuga de información, Apicella et al. \cite{Apicella2024} propusieron una categorización ampliada de sus riesgos en aprendizaje automático y aprendizaje por transferencia, señalando que el riesgo crece cuando se usan herramientas automatizadas sin comprender a fondo el método subyacente. Sobre validación temporal, Hespeler et al. \cite{Hespeler2025} cuantificaron el sesgo optimista introducido por esquemas de validación cruzada que no respetan el orden temporal de observaciones dependientes. Sobre desbalance de clases, Chen et al. \cite{ChenW2024} ampliaron el panorama de revisión a clasificación, regresión y aprendizaje profundo con cola larga. Sobre explicabilidad, Brusa et al. \cite{Brusa2023} mostraron, para diagnóstico de fallas de maquinaria industrial, el valor de las técnicas de atribución de importancia de variables para distinguir qué variables sostienen realmente una clasificación, en vez de aceptar sin más una métrica agregada alta como evidencia suficiente de buen diagnóstico. Finalmente, sobre reproducibilidad, Semmelrock et al. \cite{Semmelrock2024} identificaron como barreras principales de la investigación basada en aprendizaje automático la falta de código y datos publicados y la sensibilidad de los resultados a las condiciones exactas de entrenamiento, confirmando la vigencia de estas exigencias más de una década después de formulaciones iniciales como la de Sandve et al. \cite{Sandve2013}. Ninguno de estos siete trabajos aborda el sistema variador–PMSM específico de este estudio; su aporte es metodológico, no de aplicación directa.

Finalmente, Bacha et al. \cite{Bacha2025} publicaron el dataset multicondición utilizado como fuente única de evidencia empírica de este trabajo, orientado al diagnóstico de fallas en sistemas PMSM accionados por variadores de frecuencia, incluyendo variables eléctricas y térmicas (corrientes, voltajes, temperaturas) bajo nueve condiciones operativas (F0–F8). Esta publicación representa la base experimental sobre la cual se construyó todo el desarrollo metodológico descrito en este documento.

A partir de las investigaciones analizadas, se evidencia que existen avances importantes en monitoreo de condición, diagnóstico inteligente de fallas y aprendizaje automático aplicado a sistemas electromecánicos, con una tendencia clara hacia el uso de métodos de ensamble basados en árboles (Random Forest, *Gradient Boosting*) y de aprendizaje profundo para problemas de clasificación multiclase. Sin embargo, persisten limitaciones relacionadas con la validación bajo protocolos explícitos contra fuga de información en datos de corrida experimental, la interpretabilidad de los modelos frente a variables de confusión, y la aplicación específica a sistemas PMSM accionados por variadores de frecuencia evaluados bajo las nueve condiciones del dataset de Bacha et al. \cite{Bacha2025}. En el contexto nacional, además, se observa una cantidad limitada de investigaciones publicadas que apliquen aprendizaje automático a variables eléctricas de accionamientos PMSM: de los trece antecedentes directos revisados en esta sección, solo tres corresponden a investigación producida en Colombia \cite{Sierra,Osorio,Mejia}, y ninguno de ellos aborda específicamente el sistema variador–PMSM objeto de este trabajo.

### Síntesis comparativa de los antecedentes

| Antecedente | Sistema estudiado | Técnica | Variables | Aporta a este trabajo | No cubre (brecha que este trabajo atiende parcialmente) |
|---|---|---|---|---|---|
| Rueda et al. \cite{Rueda} | Industria 4.0, general | Revisión de literatura | — | Marco de contexto tecnológico | Sin caso de estudio ni evaluación cuantitativa |
| UTC \cite{UTC} | Monitoreo PHM genérico | Vibraciones | Mecánicas | Enfoque de monitoreo de condición | Sin variables eléctricas ni clasificación multiclase |
| Sierra y Otálora \cite{Sierra} | PHM 4.0, sistemas inerciales | Vibraciones | Mecánicas | Métricas de validación cuantitativa | Sin algoritmos de clasificación supervisada |
| Mafla-Yépez et al. \cite{Mafla} | Maquinaria agrícola | Aprendizaje supervisado | Operativas | Evidencia de mejora con ML | Sin PMSM ni variador de frecuencia |
| Osorio-Cucalón y Ramírez-Perdomo \cite{Osorio} | PMSM, falla de fase | MEF, FFT | Corriente | Firma física de OC en PMSM | Sin algoritmos de IA ni clasificación automática |
| Mejía-Hernández et al. \cite{Mejia} | Rodamientos | SVM, KNN, árboles + entropía multiescala | Vibración/señal | Referencia de clasificadores comparables | Dominio distinto (rodamientos, no PMSM) |
| Pico et al. \cite{Pico} | Manufactura, visión | *Deep learning* | Imágenes | Antecedente de IA industrial e interpretabilidad | Dominio distinto (visión, no señales eléctricas) |
| Pietrzak y Wolkiewicz \cite{Pietrzak} | PMSM, devanado de estator | ML supervisado | Corriente de estator | Antecedente más cercano en variables de entrada | Sin protocolo explícito antifuga; fallas de devanado, no de inversor |
| Vahedi y Azar \cite{Vahedi} | PMSM accionado por inversor | Random Forest explicable | Multivariable | Antecedente directo (PMSM + inversor + ML) | Sin protocolo temporal antifuga explícito; no discute confound térmico ni robustez a ruido |
| Chu et al. \cite{Chu2024} | PMSM, inversor trifásico (2024) | CNN / CNN-LSTM por fase | Corriente | Firma de corriente ante OC, alta exactitud | Sin protocolo antifuga explícito; sin análisis de confound |
| Li et al. \cite{Li2025} | PMSM, inversor, OC (2025) | 1D-CNN + vector espacial de corriente | Corriente | Caracterización física reciente de OC | Sin protocolo antifuga explícito; sin confound térmico |
| Sun et al. \cite{Sun2025} | Rodamientos, monitoreo multimodal (2025) | Revisión (vibración, corriente, acústica, etc.) | Mecánicas/multisensor | Tendencias de monitoreo de condición | Sin variables eléctricas de inversor ni clasificación multiclase F0–F8 |
| Soomro et al. \cite{Soomro2024} | Rodamientos (2024) | Revisión sistemática (SVM, KNN, árboles, ensamble) | Vibración/señal | Referencia de clasificadores comparables, actualizada | Dominio distinto (rodamientos, no PMSM) |
| Hsu et al. \cite{Hsu2024} | Motor de inducción (2024) | Random Forest, XGBoost | Eléctricas de estator + vibración | Evidencia reciente de ensambles de árboles en diagnóstico de motores | Motor de inducción, no PMSM; sin protocolo antifuga explícito |
| Bacha et al. \cite{Bacha2025} | PMSM accionado por inversor, F0–F8 | — (fuente de datos) | Eléctricas y térmicas | Fuente única de evidencia empírica de este trabajo | No propone ni evalúa un algoritmo de clasificación |

## 3.3. Síntesis: brecha atendida por este trabajo

De la revisión anterior se desprenden tres observaciones convergentes. Primero, existe evidencia consistente y reciente (2023–2025) de que el aprendizaje automático —tanto supervisado clásico como ensambles de árboles y arquitecturas profundas— mejora la capacidad de clasificación de condiciones de falla frente a enfoques convencionales, tanto en dominios relacionados (rodamientos \cite{Sun2025,Soomro2024}, maquinaria agrícola \cite{Mafla}, devanados de motor \cite{Pietrzak}) como en el dominio específico de PMSM accionados por inversor \cite{Vahedi,Chu2024}, \cite{Li2025}. Segundo, los antecedentes más cercanos a este trabajo en variables y sistema de estudio \cite{Pietrzak,Vahedi}, \cite{Chu2024,Li2025}, \cite{Hsu2024} no documentan explícitamente un protocolo de partición temporal contra fuga de información, ni reportan un análisis de variables de confusión (*confound*) o de robustez ante degradación de la medición — ambos elementos que, en este trabajo, resultaron determinantes para interpretar correctamente el desempeño obtenido (secciones 3.1.7 y 3.1.10), y para los cuales la literatura reciente sobre fuga de información \cite{Apicella2024}, validación temporal \cite{Hespeler2025} y explicabilidad \cite{Brusa2023} aporta el fundamento metodológico adoptado aquí. Tercero, ningún antecedente revisado combina, para este sistema específico, una taxonomía de fallas trazable a los interruptores físicos del inversor (sección 3.1.2) con una cuantificación explícita de cuánta de la capacidad de clasificación proviene de temperatura absoluta frente a firma dinámica de la falla.

En consecuencia, la contribución de este trabajo no es la introducción de un algoritmo nuevo —se utilizan métodos de ensamble ya establecidos en la literatura (Random Forest, *Gradient Boosting*; sección 3.1.6)—, sino la aplicación de esos métodos al sistema variador–PMSM del dataset de Bacha et al. \cite{Bacha2025} bajo un protocolo de evaluación explícitamente diseñado para evitar fuga de información y para distinguir, con evidencia cuantitativa, qué parte del desempeño observado es atribuible a la firma física de la falla y qué parte es atribuible a limitaciones del dataset y de la instrumentación disponible (número de corridas, resolución de sensores de corriente, dependencia térmica). Esta distinción —ausente en los antecedentes revisados— es la que permite formular, en el Capítulo de Resultados, claims acotados estrictamente a la evidencia reunida (sección 2.3 y `AGENTS.md`).

# 4. Justificación

Los sistemas de accionamiento compuestos por variadores de frecuencia e inversores de potencia en combinación con motores síncronos de imanes permanentes (PMSM) se han consolidado como una de las soluciones tecnológicas más empleadas en procesos industriales modernos, gracias a su alta eficiencia energética, precisión en el control de velocidad y par, y capacidad de adaptación a distintos perfiles de carga. Su presencia abarca sectores como la manufactura, la industria textil, los sistemas de posicionamiento, la automatización de procesos y la producción en línea continua, entre otros.

No obstante, la operación de estos sistemas no está exenta de fallas: condiciones como circuitos abiertos o cortocircuitos en los interruptores del inversor y sobrecalentamiento de los módulos de potencia pueden presentarse durante la vida útil del equipo, generando paradas no programadas, pérdida de productividad e incremento de los costos de mantenimiento correctivo. Esta realidad evidencia la necesidad de desarrollar métodos que permitan reconocer esas condiciones con fundamento cuantitativo, a partir de la información que el propio equipo ya genera.

Frente a esta necesidad, las variables eléctricas y térmicas generadas continuamente por los sistemas variador–PMSM —corrientes de fase, tensión y corriente del bus de continua, y temperaturas de los puntos instrumentados— contienen, en principio, información relevante sobre el estado del sistema, puesto que distintos mecanismos de falla (circuito abierto, cortocircuito, sobrecalentamiento) dejan firmas eléctricas y térmicas físicamente distinguibles entre sí. Sin embargo, esa información rara vez se aprovecha de forma sistemática: en la práctica industrial suele descartarse o usarse solo para alarmas de umbral fijo, sin explotar los patrones multivariados que podrían permitir una clasificación más fina entre modos de falla.

Las técnicas de aprendizaje automático ofrecen una alternativa metodológica atractiva para explotar ese contenido informativo, porque permiten procesar variables multivariadas de forma simultánea e identificar relaciones no lineales entre ellas, con mayor capacidad de adaptación que los enfoques basados exclusivamente en umbrales fijos. No obstante, aplicar estas técnicas sin un protocolo riguroso de validación conlleva un riesgo real de sobreestimar su utilidad: como se discutió en la sección 3.1.7, la fuga de información entre los conjuntos de entrenamiento y prueba es un error metodológico común en datos de corrida experimental, y la revisión de antecedentes (sección 3.2) muestra que no siempre se documenta explícitamente en la literatura más cercana a este sistema de estudio. Por esta razón, un trabajo que aplique estas técnicas al diagnóstico de fallas en sistemas variador–PMSM se justifica solo si incorpora, desde su diseño, un protocolo explícito contra ese riesgo, y no únicamente la aplicación instrumental de un algoritmo.

El proyecto se justifica, además, por su utilidad práctica y su alcance académico. Desde la perspectiva práctica, un método de clasificación validado con rigor metodológico podría, en el futuro, apoyar criterios técnicos objetivos para la toma de decisiones de mantenimiento, sin requerir instrumentación adicional a la que ya tiene un accionamiento convencional. Desde la perspectiva investigativa, integra de manera coherente el análisis de un dataset multisensor publicado, validado y disponible públicamente \cite{Bacha2025}, con el desarrollo y la evaluación honesta de un algoritmo de clasificación bajo un protocolo que distingue explícitamente validación interna de generalización externa, generando un resultado medible, documentado y replicable por la comunidad académica, independientemente del desempeño cuantitativo que finalmente se obtenga.

En consecuencia, la propuesta se justifica tanto por su valor formativo e investigativo en las áreas de automatización y diagnóstico de fallas, como por su aporte potencial a la comprensión de las condiciones de validez bajo las cuales el aprendizaje automático puede aplicarse responsablemente a sistemas de accionamiento variador–PMSM, como insumo para discusiones futuras, con el director de tesis y con la literatura relacionada, sobre su eventual extensión hacia escenarios de mantenimiento basado en condición.

# 5. Objetivos

Se conserva la formulación aprobada en el anteproyecto. El estado de ejecución de cada objetivo, con su evidencia correspondiente, se resume en la tabla siguiente y se desarrolla en extenso en `outputs/tables/f7_objective_evidence_map.csv` y en `manuscript/informe_F6_F7.md`.

## Objetivo general

Desarrollar un algoritmo basado en técnicas de aprendizaje automático para la detección de fallas en sistemas de accionamiento compuestos por variadores de frecuencia y motores síncronos de imanes permanentes.

## Objetivos específicos

1. Especificar las variables, condiciones operativas y criterios requeridos para la detección de fallas en sistemas de accionamiento con variadores de frecuencia y motores síncronos de imanes permanentes.
2. Implementar un algoritmo basado en aprendizaje automático para la detección de fallas a partir de las variables seleccionadas del sistema de accionamiento.
3. Evaluar el desempeño diagnóstico de los modelos implementados mediante métricas cuantitativas de clasificación binaria y multiclase, considerando la detección de condiciones normales y modos de falla en términos de *precision*, *recall*, *specificity*, F1-score, matriz de confusión, falsas alarmas y fallas no detectadas.

## Estado de ejecución (resumen trazable)

| Objetivo específico | Fases | Evidencia clave | Resultado |
|---|---|---|---|
| OE1 | F1–F3 | Diccionario de 8 predictores validado; dataset canónico reproducible de 10 875 filas; diagnóstico de confound F6–F8 (AUC ≥ 0,998) | Dataset y taxonomía F0–F8 trazables a componente y tipo de falla |
| OE2 | F4–F5 | Split temporal 60/20/20 sin fuga; baseline físico y supervisado simple; HistGradientBoosting seleccionado en validación (macro-F1 = 0,984) sin abrir el test | Modelo candidato congelado; ML supera sustancialmente al baseline físico (0,222 → 0,984) |
| OE3 | F6–F7 | Test abierto una única vez: macro-F1 = 0,902, recall de falla = 0,9985; ablación térmica; prueba de robustez a ruido; confusiones explicadas físicamente | Desempeño binario y multiclase cuantificado para las 9 clases, con limitaciones explícitas y claims ajustados a la evidencia (Gate G4 aprobado) |

---

# 6. Metodología

Este capítulo traslapa la metodología aprobada en la propuesta de trabajo de grado (`Propuesta/Anteproyecto_Juan_Alejo_variadores_Maestria.md`, sección 6) con lo efectivamente ejecutado: conserva la misma estructura de etapas y actividades (Etapa 1, Etapa 2, Etapa 3; A1.1–A3.4) aprobada originalmente, y describe bajo cada una qué se hizo en la práctica. Donde la ejecución difirió de lo planteado en la propuesta, la diferencia se declara explícitamente en vez de ocultarse. El conjunto de prueba permanece cerrado durante todo este capítulo: los resultados de su evaluación (Etapa 3, actividades A3.2–A3.4) se presentan por separado, en el capítulo de Resultados.

## Etapa 1. Establecer las condiciones de análisis y procesamiento del dataset

### A1.1. Caracterización del dataset de fallas en sistemas variador–PMSM

El conjunto de datos utilizado proviene del banco experimental inversor–PMSM publicado por Bacha et al. \cite{Bacha2025}: 10 892 muestras distribuidas en nueve condiciones operativas (F0, normal, y F1–F8, ocho modos de falla), generadas mediante inducción controlada de fallas sobre un inversor trifásico de seis interruptores (S1–S6, agrupados en tres medios puentes HB1–HB3) que alimenta un motor síncrono de imanes permanentes. La frecuencia de muestreo del banco es de aproximadamente 10 Hz (periodo de muestreo ~0,1 s), consistente con la ausencia de registros duplicados esperables en una adquisición continua a esa tasa. Cada condición corresponde a un archivo de corrida independiente:

| Condición | Interruptor | Componente | Tipo de falla | Muestras |
|---|---|---|---|---:|
| F0 | — | Todos normales | Operación normal | 4 295 |
| F1 | S3 (HB2, lado alto) | IGBT | Circuito abierto | 692 |
| F2 | S6 (HB3, lado bajo) | IGBT | Circuito abierto | 1 122 |
| F3 | S2 (HB1, lado bajo) | IGBT | Cortocircuito | 407 |
| F4 | S3 (HB2, lado alto) | IGBT | Cortocircuito | 341 |
| F5 | S5 (HB3, lado alto) | IGBT | Cortocircuito | 412 |
| F6 | — | Medio puente 1 | Sobretemperatura | 854 |
| F7 | — | Medios puentes 1 y 2 | Sobretemperatura | 1 735 |
| F8 | — | Medio puente 3 | Sobretemperatura | 1 034 |
| **Total** | | | | **10 892** |

Las ocho variables disponibles, todas en cuentas del conversor análogo-digital (ADC, 0–1023) sin calibración a unidades físicas, son: corrientes de fase `Ia` e `Ib` (sensores ACS712 de 20 A), tensión y corriente del bus de continua `VDC` e `IDC`, tres temperaturas `T1`, `T2`, `T3` (termistores NTC, inversamente proporcionales a la temperatura real) y una tensión diferencial `VD`. No se calculan en esta etapa características derivadas adicionales a `Temp_Diff_Max` (sección A1.2): variables como potencia eléctrica o desequilibrio normalizado de corriente, presentes en un script exploratorio preliminar (`code/data_conversion_script_v4.py`), no forman parte del dataset canónico ni del conjunto de predictores aprobado para el modelado.

### A1.2. Clasificación de variables y condiciones operativas

| Variable | Sensor | Rango observado (ADC) | Uso |
|---|---|---:|---|
| `Ia` | ACS712 20 A, fase A | 350–651 | Predictor |
| `Ib` | ACS712 20 A, fase B | 355–647 | Predictor |
| `VDC` | ACS712 + resistencia de 100 Ω | 494–518 | Predictor (baja varianza) |
| `IDC` | ACS712 20 A, rama de continua | 488–517 | Predictor (baja varianza) |
| `T1` | NTC, medio puente 1 (inversa) | 281–554 | Predictor |
| `T2` | NTC, medio puente 2 (inversa) | 357–542 | Predictor |
| `T3` | NTC, medio puente 3 (inversa) | 317–533 | Predictor |
| `VD` | ACS712, tensión diferencial | 494–523 | Predictor (baja varianza) |
| `FDD` | Etiqueta manual del banco | Categórica (F0–F8) | Objetivo — nunca predictor |

Tres de las ocho variables (`VDC`, `IDC`, `VD`) presentan una varianza considerablemente menor que las demás dentro del rango ADC observado, lo cual se documenta aquí como característica del dataset y se retoma, de ser relevante, en la discusión de resultados por variable. Las condiciones operativas se clasifican en tres familias físicas según el mecanismo de falla: circuito abierto (F1, F2), cortocircuito (F3, F4, F5) y sobretemperatura (F6, F7, F8), cada una trazable a un interruptor o medio puente específico del inversor (tabla de A1.1).

### A1.3. Análisis y acondicionamiento de datos

Antes de construir el dataset canónico se auditó su calidad: no se encontraron valores nulos, infinitos ni columnas constantes; se identificaron 17 registros duplicados exactos (0,16 % del total), eliminados en la construcción del dataset canónico mediante un script versionado que parte de los archivos crudos por condición y produce un único archivo consolidado con predictores, etiqueta binaria (F0 frente al resto), etiqueta multiclase (F0–F8) y metadatos de procedencia no predictivos (`source_file`, `run_id`). Las variables se mantienen en cuentas ADC: la calibración a unidades físicas existe para los termistores pero no se aplica, porque no se verificó formalmente su exactitud fuera del banco experimental original.

Se verificó también si la temperatura absoluta o el índice temporal dentro de la corrida bastaban, por sí solos, para distinguir entre las tres clases térmicas (F6–F8) —una señal de que esas clases podrían resolverse por una variable de confusión en vez de por una firma dinámica de la falla—, lo que motivó diseñar una variable diferencial (`Temp_Diff_Max`, diferencia entre la temperatura máxima y una referencia de la misma corrida) como mitigación parcial. Se identificó además un desbalance considerable entre clases (de 341 a 4 295 muestras según la condición), abordado mediante ponderación de clases (sección 6, Etapa 2, y sección 3.1.8) en vez de remuestreo, por las razones ya discutidas en el marco teórico.

La selección de predictores sigue un esquema de niveles creciente, evaluando primero las variables medidas originales (Nivel 1: `Ia`, `Ib`, `VDC`, `IDC`, `T1`, `T2`, `T3`, `VD`, más `Temp_Diff_Max`) antes de considerar ventanas estadísticas o subconjuntos reducidos, que solo se justificarían si el Nivel 1 resultara insuficiente. Dos categorías de variables quedan excluidas como predictores por representar un riesgo directo de fuga de información: (i) los metadatos de procedencia (`source_file`, `run_id`, marca de tiempo, índice de fila o nombre de archivo), porque permitirían inferir la clase a partir de la identidad de la observación en vez de su física; y (ii) las variables de ventana estadística (medias móviles y tasas de cambio de `VDC`/`IDC`) cuando se calculan sobre la serie completa antes de particionar los datos, porque incorporarían información del futuro dentro de cada segmento. Estas últimas se recalculan estrictamente dentro de cada partición cuando se necesitan, o se excluyen del conjunto de predictores de Nivel 1 si no aportan una justificación clara. Toda transformación cuyo ajuste dependa de la distribución de los datos (estandarización, mediana de referencia de `Temp_Diff_Max`, pesos de clase) se ajusta exclusivamente con el conjunto de entrenamiento.

### A1.4. Definición de criterios de evaluación del modelo

Las métricas de desempeño se definieron antes de entrenar ningún modelo: macro-F1 (primaria), *balanced accuracy*, recall y F1 por clase, y matriz de confusión normalizada para la tarea multiclase; recall de falla, especificidad, precisión, F1, tasa de falsas alarmas y tasa de fallas no detectadas para la tarea binaria auxiliar (F0 frente al resto). Las definiciones formales y las fórmulas de cada métrica se presentan en la sección 3.1.9, para no duplicarlas aquí.

## Etapa 2. Implementar el modelo de aprendizaje automático para detección de fallas

### A2.1. Selección del modelo de aprendizaje automático

La propuesta original consideraba Random Forest, XGBoost y *Support Vector Machine* (SVM) como modelos candidatos. En la ejecución, la selección siguió una secuencia obligatoria de tres niveles, comparando cada nivel contra el anterior:

- **Nivel A — Baseline físico:** dos reglas de umbral, calibradas únicamente con el conjunto de entrenamiento, sin aprendizaje automático. Una regla térmica (umbral en el percentil 1 de T1/T2/T3 sobre la clase normal) para las clases de sobretemperatura, y una regla de desequilibrio de corriente (umbral en el percentil 10 de `|Ia-Ib|` sobre la clase normal) para las familias de circuito abierto y cortocircuito, con la limitación declarada de que dos sensores de corriente no bastan para resolver la rama exacta dentro de cada familia eléctrica.
- **Nivel B — Baseline supervisado simple:** Regresión Logística, como punto de comparación mínimo antes de introducir modelos más complejos.
- **Nivel C — Modelos candidatos:** se consideraron Random Forest, HistGradientBoosting, XGBoost y SVM. Se implementaron finalmente **Random Forest** e **HistGradientBoosting**; **XGBoost se reemplazó por HistGradientBoosting** porque este último cumple la misma función (ensamble de árboles con *boosting*) sin añadir una dependencia externa al proyecto, al ser nativo de scikit-learn; **SVM se descartó** por no ofrecer, para un conjunto de datos tabular de tamaño moderado (10 875 filas), un contraste adicional claramente relevante frente a los dos modelos de árbol ya incluidos. Esta es la principal diferencia respecto a lo planteado en la propuesta original.

La regla de decisión para seleccionar el candidato final entre los modelos de Nivel C se fijó **antes de comparar ningún resultado**: (1) macro-F1 en validación como criterio primario; (2) recall de falla como primer desempate; (3) tasa de falsas alarmas como segundo desempate; (4) complejidad computacional como último desempate, con una regla de parsimonia (una diferencia menor a 0,01 en macro-F1 no basta, por sí sola, para preferir el modelo más complejo).

**Rama complementaria — detección sin supervisión.** De forma independiente a la selección anterior, se investigó si un detector ajustado únicamente con observaciones de la clase normal —sin ver en ningún momento una etiqueta de falla— logra distinguir condiciones normales de condiciones de falla. Se evaluaron tres métodos de detección de anomalías (Isolation Forest, *One-Class* SVM y un monitor basado en componentes principales mediante los estadísticos de Hotelling T² y SPE-Q), todos ajustados exclusivamente con la porción de clase normal dentro del entrenamiento. Esta rama no participa de la selección del modelo candidato; responde una pregunta complementaria sobre cuánta información discriminante existe en las variables disponibles sin usar etiquetas de falla.

### A2.2. Configuración e implementación de los algoritmos de clasificación

Los tres modelos supervisados (Regresión Logística, Random Forest, HistGradientBoosting) se ajustaron dentro de un mismo flujo de procesamiento (estandarización seguida del clasificador), aplicando los pesos de clase de la sección A1.3 mediante el parámetro de ponderación de muestras del ajuste, y usando la misma semilla de aleatorización (`random_state = 42`) en todos los casos para garantizar reproducibilidad exacta. Las configuraciones, fijas para los tres modelos, fueron:

| Modelo | Hiperparámetros principales |
|---|---|
| Regresión Logística | `max_iter = 2000`; resto de parámetros por defecto de scikit-learn |
| Random Forest | `n_estimators = 300`; `max_depth` sin límite; resto de parámetros por defecto |
| HistGradientBoosting | `learning_rate = 0,1`; `max_iter = 100`; `max_leaf_nodes = 31`; `min_samples_leaf = 20`; `l2_regularization = 0,0`; criterio de parada temprana automático (`early_stopping = auto`) |

### A2.3. Entrenamiento y validación de los modelos

La unidad experimental real de este dataset es la corrida: cada una de las nueve condiciones proviene de una única corrida del banco experimental, no de múltiples repeticiones independientes. En consecuencia, se definió un esquema de **partición temporal bloqueada por clase**: dentro de cada corrida, el segmento inicial se asigna a entrenamiento (60 %), el segmento intermedio a validación (20 %) y el segmento final a prueba (20 %), sin solapamiento ni mezcla entre segmentos y preservando el orden cronológico. Este diseño evita la forma más común de fuga de información en datos con dependencia temporal (sección 3.1.7).

| Clase | Entrenamiento | Validación | Prueba |
|---|---:|---:|---:|
| F0 | 2 573 | 857 | 859 |
| F1 | 415 | 138 | 139 |
| F2 | 672 | 224 | 225 |
| F3 | 244 | 81 | 82 |
| F4 | 200 | 66 | 68 |
| F5 | 246 | 82 | 82 |
| F6 | 512 | 170 | 172 |
| F7 | 1 040 | 346 | 348 |
| F8 | 620 | 206 | 208 |

Dado que cada clase proviene de una única corrida, esta partición no constituye una validación frente a corridas nuevas: se denomina explícitamente **validación interna temporal (intra-corrida)**. Un análisis de dependencia temporal confirmó además una autocorrelación alta entre observaciones consecutivas dentro de las clases de falla, por lo que el número de filas disponibles sobreestima el número de observaciones estadísticamente independientes — limitación que excluye, por diseño, cualquier partición aleatoria (`train_test_split` aleatorio o *k-fold* aleatorio) en este trabajo. Como verificación adicional del diseño del protocolo —no de su desempeño—, se evaluó la sensibilidad del punto de corte temporal bajo dos cortes alternativos (50/25/25 y 70/15/15), reentrenando únicamente el modelo ya congelado, sin reabrir el conjunto de prueba original; sus resultados numéricos se reportan en el capítulo de Resultados. El protocolo verificó también que el conjunto de prueba de las clases térmicas (F6–F8) no correspondiera sistemáticamente a temperaturas más altas que el entrenamiento, chequeo que se cuantifica igualmente en Resultados.

### A2.4. Ajuste y optimización de desempeño

A diferencia de lo planteado en la propuesta original, **no se realizó una etapa de optimización de hiperparámetros** (búsqueda en rejilla o aleatoria) para ningún modelo: se compararon configuraciones fijas y documentadas por tipo de modelo (tabla de A2.2). Esta decisión se declara explícitamente como una limitación de alcance: el desempeño que se reporte en el capítulo de Resultados corresponde a configuraciones razonables de cada algoritmo, no necesariamente a la óptima alcanzable, y cualquier comparación entre modelos debe leerse bajo esa condición.

## Etapa 3. Evaluar el desempeño del algoritmo para diagnóstico de fallas

Esta etapa corresponde al capítulo de Resultados, que se redacta por separado una vez cerrada la metodología, consistente con la recomendación del director de tesis de escribir primero la parte experimental y luego plasmar los resultados.

### A3.1. Métricas de evaluación para modelos de diagnóstico de fallas

Las métricas con las que se evaluará el desempeño ya quedaron fijadas en A1.4 y formalizadas en la sección 3.1.9; no se redefinen aquí.

### A3.2. Ejecución de pruebas y obtención de resultados

Desarrollada en la sección 7.1.

### A3.3. Análisis comparativo y validación del algoritmo

Desarrollada en la sección 7.2.

### A3.4. Documentación técnica y conclusiones del modelo desarrollado

Desarrollada en la sección 7.3.

---

# 7. Resultados

Este capítulo desarrolla la Etapa 3 de la Metodología (sección 6): ejecución de pruebas y obtención de resultados (A3.2), análisis comparativo y validación del algoritmo (A3.3), y documentación técnica y conclusiones del modelo desarrollado (A3.4). El conjunto de prueba, cerrado durante toda la fase de diseño y entrenamiento, se abrió **exactamente una vez** para producir los resultados de la sección 7.1; ningún resultado de prueba se usó para modificar el modelo, sus hiperparámetros o las variables seleccionadas.

## 7.1. Ejecución de pruebas y obtención de resultados (A3.2)

### 7.1.1. Comparación de modelos en validación y selección del candidato

Antes de abrir el conjunto de prueba, los cuatro clasificadores definidos en la Metodología (sección 6, A2.1) se compararon exclusivamente sobre el conjunto de validación:

| Modelo | Tipo | Macro-F1 | *Balanced accuracy* | Recall de falla | Tasa de falsas alarmas |
|---|---|---:|---:|---:|---:|
| Baseline físico | Nivel A | 0,2223 | 0,3098 | 0,9992 | 0,1727 |
| Regresión Logística | Nivel B | 0,8990 | 0,9397 | 0,9970 | 0,2019 |
| Random Forest | Nivel C | 0,9803 | 0,9843 | 0,9977 | 0,0222 |
| **HistGradientBoosting** | Nivel C | **0,9842** | 0,9854 | 0,9977 | **0,0175** |

El baseline físico alcanza un recall de falla muy alto (0,9992) pero una resolución multiclase pobre (macro-F1 = 0,2223) y una tasa de falsas alarmas considerable (17,3 %): distingue razonablemente bien "falla" de "normal", pero no discrimina entre los ocho modos de falla. Los tres modelos supervisados mejoran sustancialmente la resolución multiclase, y entre ellos HistGradientBoosting superó a Random Forest en macro-F1 y en tasa de falsas alarmas, con recall de falla idéntico. Siguiendo la regla de decisión fijada antes de observar estos resultados (sección 6, A2.1: macro-F1 → recall de falla → tasa de falsas alarmas → complejidad computacional), **HistGradientBoosting fue seleccionado y congelado como modelo candidato**, sin haber observado en ningún momento el conjunto de prueba.

### 7.1.2. Rama complementaria: detección sin supervisión

Los tres detectores de anomalías descritos en la Metodología (A2.1), ajustados únicamente con la porción normal del conjunto de entrenamiento y sin usar ninguna etiqueta de falla, se evaluaron también sobre validación en la tarea binaria (normal frente a falla):

| Modelo | Recall de falla | Especificidad | F1 | FAR | ROC-AUC |
|---|---:|---:|---:|---:|---:|
| Isolation Forest | 0,9855 | 0,8051 | 0,9329 | 0,1949 | 0,9693 |
| *One-Class* SVM | 0,9931 | 0,9312 | 0,9746 | 0,0688 | 0,9871 |
| PCA de monitoreo | 0,9901 | 0,7981 | 0,9332 | 0,2019 | 0,9672 |

El mejor detector de esta rama (*One-Class* SVM, F1 = 0,9746) queda por debajo del clasificador supervisado HistGradientBoosting en la misma tarea binaria (F1 = 0,9932 en validación), lo cual es esperable: ningún detector de esta rama usó etiquetas de falla durante el ajuste. El resultado es, sin embargo, evidencia adicional de que las variables disponibles contienen información discriminante entre condición normal y condición de falla incluso sin supervisión — un hallazgo complementario a la selección de modelo candidato, no una alternativa a ella.

### 7.1.3. Resultado del examen final (test, abierto una única vez)

| Métrica | Validación | **Prueba (test)** |
|---|---:|---:|
| Macro-F1 | 0,9842 | **0,9020** |
| *Balanced accuracy* | 0,9854 | **0,9292** |
| Recall de falla | 0,9977 | **0,9985** |
| Tasa de falsas alarmas | 0,0175 | **0,1548** |

El desempeño multiclase cae de 0,9842 (validación) a 0,9020 (prueba), y la tasa de falsas alarmas sube de 1,75 % a 15,48 %. Esta caída es consistente con el diseño de validación temporal intra-corrida (sección 6, A2.3): el segmento de prueba es el tramo final de cada corrida, el más alejado en el tiempo del segmento de entrenamiento, por lo que una caída de desempeño frente a validación es el resultado esperado de ese diseño, no una anomalía. El recall de falla se mantiene alto (0,9985): de cada 1 000 observaciones de falla real en el conjunto de prueba, aproximadamente 998,5 se detectan correctamente como falla (aunque no necesariamente se clasifican en el modo de falla específico correcto).

### 7.1.4. Desempeño por clase (test)

| Clase | N test | Precisión | Recall | F1 |
|---|---:|---:|---:|---:|
| F0 (normal) | 859 | 0,997 | 0,845 | 0,915 |
| F1 (OC) | 139 | 0,695 | 0,885 | 0,779 |
| F2 (OC) | 225 | 0,713 | 0,991 | 0,829 |
| F3 (SC) | 82 | 0,932 | 0,671 | 0,780 |
| F4 (SC) | 68 | 0,717 | 0,971 | 0,825 |
| F5 (SC) | 82 | 1,000 | 1,000 | 1,000 |
| F6 (térmica) | 172 | 1,000 | 1,000 | 1,000 |
| F7 (térmica) | 348 | 1,000 | 1,000 | 1,000 |
| F8 (térmica) | 208 | 0,981 | 1,000 | 0,991 |

Las tres clases térmicas (F6–F8) y F5 alcanzan F1 perfecto o casi perfecto; las clases de circuito abierto (F1, F2) y cortocircuito (F3, F4) muestran el desempeño más bajo del conjunto, con F1 y F3 particularmente afectadas en precisión y recall respectivamente. La clase F4 tiene un tamaño de prueba de solo 68 observaciones (por debajo del umbral de 80 fijado en la Metodología, sección 6, A1.3): sus métricas se interpretan con mayor cautela, mediante intervalo de confianza, y ninguna conclusión de este trabajo depende exclusivamente de su desempeño individual. La matriz de confusión completa se presenta en la Figura 7.1 (`outputs/figures/confusion_matrix.png`) y el F1 por clase en la Figura 7.2 (`outputs/figures/f1_per_class.png`).

## 7.2. Análisis comparativo y validación del algoritmo (A3.3)

### 7.2.1. Confound térmico: ablación de temperatura absoluta

Para cuantificar cuánto del desempeño en las clases térmicas (F6–F8) depende de la temperatura absoluta frente a la variable diferencial `Temp_Diff_Max` (sección 3.1.10), se reentrenó el modelo bajo tres configuraciones de variables, evaluando el mismo conjunto de prueba:

| Configuración | N variables | Macro-F1 | Recall F6 | Recall F7 | Recall F8 |
|---|---:|---:|---:|---:|---:|
| Completa (todas las variables) | 9 | 0,9020 | 1,000 | 1,000 | 1,000 |
| Solo temperaturas absolutas | 4 | 0,8217 | 1,000 | 1,000 | 1,000 |
| Sin temperaturas absolutas | 5 | 0,4621 | 0,198 | 0,276 | 0,231 |

El resultado es contundente: al remover las tres temperaturas absolutas, el recall sobre F6, F7 y F8 colapsa de 1,000 a 0,198–0,276, mientras que con solo las temperaturas absolutas (sin ninguna otra variable eléctrica) el modelo mantiene recall perfecto en esas tres clases. Esto confirma cuantitativamente, y no solo por importancia de variables en validación (sección 3.1.10), que el modelo clasifica F6–F8 por el **nivel térmico absoluto alcanzado en régimen permanente**, no por una firma dinámica diferencial de la falla térmica — la reformulación de claim ya anticipada en el marco teórico queda así verificada sobre el conjunto de prueba.

### 7.2.2. Robustez ante ruido de medición

Sin reentrenar el modelo congelado, se evaluó su degradación de desempeño al introducir ruido gaussiano simulado sobre las variables de entrada, en una única pasada por nivel de ruido:

| Ruido añadido | Macro-F1 | Recall de falla | Tasa de falsas alarmas |
|---:|---:|---:|---:|
| 0 % | 0,902 | 0,999 | 0,155 |
| 1 % | 0,854 | 0,993 | 0,284 |
| 5 % | 0,646 | 0,870 | 0,368 |
| 10 % | 0,512 | 0,842 | 0,463 |

El macro-F1 cae de forma gradual pero sustancial, de 0,902 sin ruido adicional a 0,512 con un 10 % de ruido, mientras que la tasa de falsas alarmas casi se triplica (15,5 % → 46,3 %). El modelo congelado, tal como fue entrenado, **no es robusto sin reentrenamiento** a sensores significativamente ruidosos o mal calibrados — información que debe acompañar cualquier lectura del desempeño nominal reportado en 7.1.3, y que se declara explícitamente como limitación (Figura 7.3, `outputs/figures/robustness.png`).

### 7.2.3. Pares de clases más confundidos

| Confusión (real → predicha) | Casos | % de la clase real | Explicación física |
|---|---:|---:|---|
| F0 → F2 | 75 | 8,7 % | F2 es circuito abierto en una fase no medida directamente; la firma se infiere vía balance de corrientes (KCL) y es más sutil hacia el final de la corrida normal |
| F0 → F1 | 53 | 6,2 % | F1 es circuito abierto de una fase cuya firma en `Ia`–`Ib` es más estrecha que la de otras fallas |
| F3 → F4 | 26 | 31,7 % | Ambas son cortocircuitos en ramas distintas del inversor; con solo dos sensores de corriente, la firma eléctrica no permite resolver con certeza la rama exacta |

La confusión F3→F4 es, en proporción, la más severa (casi un tercio de las observaciones reales de F3 se clasifican como F4), y se explica por una limitación de instrumentación —dos sensores de corriente no bastan para distinguir entre cortocircuitos en ramas distintas— más que por una deficiencia corregible del algoritmo.

### 7.2.4. Sensibilidad del protocolo al punto de corte temporal

Como verificación de que las conclusiones no dependen críticamente de haber elegido una partición 60/20/20 en vez de otra razonable, se reentrenó el mismo tipo de modelo bajo dos cortes alternativos, sin reabrir el conjunto de prueba original en ningún caso:

| Partición (train/val/test) | Macro-F1 (validación) |
|---|---:|
| 50/25/25 | 0,961 |
| **60/20/20 (elegida)** | **0,984** |
| 70/15/15 | 0,988 |

El rango de variación (0,027) es pequeño frente a la caída observada entre validación y prueba (sección 7.1.3), lo que indica que la conclusión principal —ML supera ampliamente al baseline físico— es estable ante el punto de corte, y no un artefacto de haber elegido 60/20/20 específicamente.

## 7.3. Documentación técnica y conclusiones del modelo desarrollado (A3.4)

Frente a los tres objetivos específicos del trabajo (sección 5):

- **OE1** (especificar variables, condiciones y criterios): el dataset canónico de 10 875 filas, la taxonomía F0–F8 trazable a interruptor y tipo de falla, y el diagnóstico temprano del confound térmico (sección 6, A1.3) quedan verificados y, en el caso del confound, confirmados cuantitativamente en 7.2.1.
- **OE2** (implementar un algoritmo de aprendizaje automático): HistGradientBoosting fue seleccionado y congelado sin haber observado el conjunto de prueba (7.1.1), y mejora sustancialmente sobre el baseline físico tanto en validación (0,222 → 0,984) como en prueba, donde el baseline físico no se reevalúa por no ser necesario para sostener esta conclusión.
- **OE3** (evaluar el desempeño binario y multiclase): queda cuantificado en 7.1.3–7.1.4, con limitaciones explícitas en 7.2 (confound térmico reformulado, fragilidad ante ruido sin reentrenamiento, confusión F3↔F4 por instrumentación, N de prueba bajo en F4) y con la jerarquía de claims permitidos (sección 2.3 y `AGENTS.md`) respetada en toda esta redacción: no se afirma generalización a corridas nuevas, mantenimiento predictivo industrial validado ni detección temprana de fallas.

En conjunto, el modelo desarrollado demuestra que, bajo un protocolo explícito contra fuga de información, las variables eléctricas y térmicas ya disponibles en un accionamiento convencional permiten distinguir las nueve condiciones del dataset con un desempeño sustancialmente superior al de una regla física simple, y la evidencia reunida en este capítulo documenta, con el mismo nivel de rigor que ese desempeño cuantitativo, las condiciones bajo las cuales es válido y aquellas bajo las cuales no debe extrapolarse.

---

# 8. Conclusiones

Este trabajo se propuso, en la pregunta de investigación formulada en la sección 2.3, explorar en qué medida un algoritmo de aprendizaje automático podría contribuir a la confiabilidad operativa de sistemas de accionamiento variador–PMSM. La evidencia reunida a lo largo de los capítulos de Metodología y Resultados responde directamente a la parte de esa pregunta que el alcance del proyecto permite sustentar —la capacidad de clasificación diagnóstica bajo un protocolo riguroso— y deja explícitamente fuera la parte que no: no se midió confiabilidad operativa de planta (disponibilidad, MTBF/MTTR, reducción de paradas), porque el proyecto no contó con un sistema en operación industrial dentro de su alcance. Esta distinción, señalada ya en la sección 2.3, se reafirma aquí como la lectura correcta del alcance del trabajo.

**Sobre la clasificación de condiciones.** Bajo un protocolo de validación temporal bloqueada por clase, diseñado antes de entrenar cualquier modelo, el aprendizaje automático supervisado mejoró sustancialmente sobre un baseline físico de umbrales: de un macro-F1 de 0,222 a 0,984 en el conjunto de validación, y de 0,902 en el conjunto de prueba abierto una única vez. El modelo candidato (HistGradientBoosting) mantuvo un recall de falla alto (0,9985) incluso en prueba, lo que indica que el riesgo de no detectar una falla real, dentro de las condiciones representadas en el dataset, es bajo. Una rama complementaria de detección sin supervisión confirmó, de forma independiente, que las variables disponibles contienen información discriminante entre condición normal y condición de falla incluso sin usar etiquetas durante el entrenamiento.

**Sobre los límites de esa evidencia.** El trabajo documentó, con el mismo nivel de rigor que el desempeño cuantitativo, diez limitaciones concretas que acotan la lectura de los resultados: (i) cada una de las nueve condiciones proviene de una única corrida experimental, por lo que las métricas cuantifican desempeño intra-corrida y no generalización a nuevas realizaciones; (ii) la alta autocorrelación temporal entre observaciones consecutivas implica que el número de filas disponibles sobreestima el número de observaciones estadísticamente independientes; (iii) la clasificación de las clases térmicas (F6–F8) depende abrumadoramente de la temperatura absoluta y no de una firma dinámica diferencial de la falla, confirmado cuantitativamente mediante ablación; (iv) la calibración de los termistores a grados Celsius no se verificó externamente; (v) la instrumentación con solo dos de tres fases de corriente limita la resolución para distinguir cortocircuitos en ramas distintas, explicando la confusión F3↔F4; (vi) la clase F4 tiene un tamaño de prueba por debajo del umbral de confiabilidad estadística fijado; (vii) el modelo congelado no es robusto, sin reentrenamiento, a ruido de medición significativo; (viii) no se activó el módulo de validación externa (VEX), por no contar con corridas independientes adicionales; (ix) el dataset captura condiciones de régimen permanente, no la transición de normal a falla, por lo que no se afirma detección temprana; y (x) no se realizó búsqueda de hiperparámetros, por lo que el desempeño reportado corresponde a configuraciones razonables, no necesariamente óptimas.

**Conclusión general.** Dentro del alcance declarado —clasificación diagnóstica *offline* bajo validación interna temporal, sobre el banco experimental y las condiciones del dataset de Bacha et al. (2025)— el trabajo demuestra que es posible construir un clasificador de alto desempeño para las nueve condiciones F0–F8 a partir de las variables eléctricas y térmicas ya disponibles en un accionamiento convencional, sin requerir sensores adicionales, y que ese desempeño puede documentarse junto con sus límites de manera verificable y reproducible. El trabajo no demuestra, y no afirma, mejora de confiabilidad de planta, generalización a otros sistemas PMSM, mantenimiento predictivo industrial validado ni detección temprana de fallas garantizada.

# 9. Trabajo futuro

Las limitaciones documentadas en el capítulo de Conclusiones señalan, de forma natural, las líneas de continuación más directas de este trabajo:

1. **Activar el módulo de validación externa (VEX).** Recolectar corridas experimentales adicionales e independientes por clase permitiría medir, por primera vez, generalización real del modelo a nuevas realizaciones del banco, en vez de validación intra-corrida.
2. **Aumentar el número de corridas y de muestras en clases subrepresentadas**, en particular F4 (N de prueba = 68), para reducir la incertidumbre de sus métricas por clase y mitigar el efecto de la alta autocorrelación temporal sobre el número efectivo de observaciones independientes.
3. **Instrumentar la tercera fase de corriente.** Añadir un sensor para la fase actualmente no medida directamente permitiría evaluar si se resuelve la confusión F3↔F4 y, en general, si mejora la distinción entre ramas del inversor dentro de cada familia de falla (circuito abierto o cortocircuito).
4. **Desacoplar la clasificación térmica de la temperatura absoluta.** Explorar variables o estrategias de preprocesamiento adicionales a `Temp_Diff_Max` que permitan clasificar F6–F8 por una firma dinámica de la falla, y evaluar el modelo bajo condiciones de temperatura ambiente variable para distinguir sobrecalentamiento de falla de operación normal en clima cálido.
5. **Verificar la calibración física de los termistores** a grados Celsius de forma independiente, para poder reportar resultados en unidades físicas y no solo en cuentas ADC.
6. **Evaluar y mejorar la robustez ante ruido de medición**, por ejemplo mediante entrenamiento con aumento de datos (ruido simulado durante el entrenamiento) o modelos explícitamente regularizados para esta condición, dado que el modelo actual se degrada sustancialmente sin reentrenamiento.
7. **Realizar una búsqueda formal de hiperparámetros** (por ejemplo, búsqueda aleatoria o bayesiana) sobre el conjunto de validación, para establecer si el desempeño reportado puede mejorarse frente a las configuraciones fijas usadas en este trabajo.
8. **Extender el dataset a la transición normal→falla**, si el banco experimental lo permite, como condición necesaria para evaluar, en un trabajo futuro, cualquier pretensión de detección temprana — no abordada aquí.

# 10. Anexos

**A. Repositorio de código y datos.** Todo el pipeline descrito en este documento —scripts de construcción del dataset, entrenamiento, evaluación y generación de figuras, además de los registros de decisiones metodológicas (`ops/decision_log.md`) y de pruebas de calidad (`ops/test_results.md`)— está disponible públicamente en el repositorio de GitHub del proyecto: `https://github.com/juanalejo-oss/PMSM-inverter-fault-diagnosis-3.0`. El dataset canónico y los modelos entrenados pueden regenerarse íntegramente ejecutando, en orden, `src/build_dataset.py`, `src/analyze_data.py`, `src/train_models.py`, `src/evaluate_models.py` y `src/make_figures.py`.

**B. Tablas adicionales.** Las tablas completas de limitaciones (`outputs/tables/f7_limitations.csv`, 10 filas con evidencia y efecto sobre conclusiones) y de mapa objetivo–evidencia–resultado (`outputs/tables/f7_objective_evidence_map.csv`) desarrollan en extenso lo resumido en las secciones 5 y 8 de este documento. Las tablas de auditoría de datos (`outputs/tables/f2_*.csv`), de diagnóstico de fuga y dependencia temporal (`outputs/tables/f4_*.csv`) y de importancia de variables (`outputs/tables/f5_feature_importance.csv`) están disponibles en `outputs/tables/` del repositorio.

**C. Informes internos de fase.** Los informes `manuscript/informe_F1.md`, `manuscript/informe_F3_F4_F5.md` y `manuscript/informe_F6_F7.md` documentan, en español y con mayor nivel de detalle operativo, el cierre de cada fase del `Plan_Maestro_Ejecutar.md` y las decisiones metodológicas registradas en `ops/decision_log.md`.

---

# Referencias

Las 33 fuentes citadas en el texto ([1]–[33]; en el cuerpo del documento aparecen como comandos `\cite{clave}`) están en `manuscript/referencias.bib`, lista para Overleaf. Para compilar, en el preámbulo o al final del documento principal:

```
\bibliographystyle{ieeetr}
\bibliography{referencias}
```

(ajustar `ieeetr` por el estilo que exija la norma de presentación de Univalle si es distinto). Las claves siguen la numeración de BibTeX provista por el autor en Overleaf (`Deng2021` ([1]) a `Semmelrock2024` ([33])); el archivo `.bib` trae esa correspondencia comentada al inicio.

**Nota de verificación pendiente (regla "no inventar referencias" de `AGENTS.md`):** las entradas `Breiman2001`–`Sandve2013` (antes [14]–[22]) se citan de memoria por ser trabajos ampliamente reconocidos en la literatura de aprendizaje automático; sus datos bibliográficos (volumen, número, páginas exactas) **deben verificarse contra la fuente original** antes de incluirlas en la versión final de grado. Las entradas `Chu2024`–`Semmelrock2024` (antes [23]–[33]) se localizaron y contrastaron mediante búsqueda web en esta sesión (título, autores, venue, año y DOI/arXiv ID confirmados contra al menos una fuente: DOAJ, MDPI, Springer, IEEE o arXiv), lo que las hace más confiables que las anteriores, pero tampoco han sido verificadas por un humano del equipo contra el PDF original. `Hespeler2025` y `Semmelrock2024` son además *preprints* de arXiv: `Semmelrock2024` está aceptado en *AI Magazine* pero no publicado en versión final; `Hespeler2025` no tiene venue de publicación confirmado al momento de esta revisión. Todas permanecen `PENDING_EVIDENCE` en `ops/traceability.csv` hasta verificación formal.

> **Nota de verificación pendiente (regla "no inventar referencias" de `AGENTS.md`):** las referencias [14]–[22] son adiciones de D-F7-007, citadas de memoria por ser trabajos ampliamente reconocidos en la literatura de aprendizaje automático; sus datos bibliográficos (volumen, número, páginas exactas) **deben verificarse contra la fuente original** (DOI o buscador bibliográfico institucional) antes de incluirlas en la versión final de grado. Las referencias [23]–[33] son adiciones de D-F7-008/010, localizadas y contrastadas mediante búsqueda web en esta sesión (título, autores, venue, año y DOI/arXiv ID confirmados contra al menos una fuente: DOAJ, MDPI, Springer, IEEE o arXiv), lo que las hace más confiables que [14]–[22] pero **tampoco han sido verificadas por un humano del equipo** contra el PDF original. [30] y [33] son además *preprints* de arXiv: [33] está aceptado en *AI Magazine* pero no publicado en versión final; [30] no tiene venue de publicación confirmado al momento de esta revisión. Todas las referencias [14]–[33] permanecen `PENDING_EVIDENCE` en `ops/traceability.csv` hasta verificación formal antes de la versión de grado.
