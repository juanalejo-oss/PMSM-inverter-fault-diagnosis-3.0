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

# 1. Introducción

La creciente demanda de eficiencia energética, flexibilidad operativa y automatización ha impulsado la adopción de sistemas de accionamiento eléctricos en una amplia variedad de procesos industriales. Dentro de estos sistemas, la combinación de variadores de frecuencia y motores síncronos de imanes permanentes (PMSM) se ha consolidado como una solución tecnológica de alto desempeño debido a su capacidad para ofrecer eficiencia y una respuesta dinámica adecuada para aplicaciones industriales modernas.

Sin embargo, la operación continua de estos sistemas los expone a diferentes mecanismos de degradación y falla que pueden afectar tanto al convertidor electrónico de potencia como a la máquina eléctrica. Fallas en los dispositivos de conmutación, desbalances eléctricos, sobrecalentamientos, degradación de componentes y anomalías en los devanados del motor pueden comprometer la disponibilidad del proceso productivo, incrementar los costos de mantenimiento y reducir la confiabilidad de la operación. En consecuencia, la detección oportuna de estas condiciones es un problema técnico relevante tanto para la industria como para la investigación en automatización.

Tradicionalmente, las actividades de mantenimiento han estado basadas en enfoques correctivos o preventivos programados, los cuales no siempre permiten identificar oportunamente el desarrollo de una falla. Aunque los sistemas de accionamiento generan continuamente información relacionada con variables eléctricas, térmicas y operativas, gran parte de estos datos no son utilizados de forma sistemática para apoyar procesos de diagnóstico. Los avances recientes en adquisición de datos, monitoreo de condición e inteligencia artificial han favorecido el desarrollo de estrategias de análisis basadas en datos; en particular, las técnicas de aprendizaje automático supervisado han demostrado capacidad para identificar patrones asociados a estados normales y condiciones de falla, permitiendo construir modelos de diagnóstico capaces de clasificar automáticamente diferentes modos de operación a partir de información proveniente de sensores.

Este trabajo desarrolla y evalúa, de forma reproducible y bajo un protocolo explícito de control de fuga de información, un algoritmo de aprendizaje automático supervisado para la clasificación de nueve condiciones operativas (F0, estado normal, y F1–F8, ocho modos de falla) en un sistema variador–PMSM, a partir del conjunto de datos experimental publicado por Bacha et al. (2025) [2]. El desarrollo se organizó en siete fases consecutivas —especificación y trazabilidad (F1), auditoría física y de datos (F2), construcción de un dataset canónico reproducible (F3), definición de un protocolo de validación sin fuga de información (F4), comparación contra baselines físicos y selección de un modelo candidato (F5), evaluación diagnóstica única sobre un conjunto de prueba independiente (F6) y cierre documental (F7)— cada una con criterios de aceptación verificables antes de avanzar a la siguiente.

Como resultado de ese proceso, el modelo seleccionado (`HistGradientBoosting`, un método de ensamble basado en árboles de decisión con boosting por histogramas) alcanzó un macro-F1 de 0,984 en el conjunto de validación —frente a 0,222 de un baseline de umbrales físicos fijos— y, al evaluarse una única vez sobre el conjunto de prueba nunca antes observado, obtuvo un macro-F1 de 0,902 y un recall de falla de 0,9985. El trabajo documenta igualmente, con el mismo nivel de rigor, los límites de esa evidencia: la dependencia del dataset de corridas experimentales únicas por clase, la confusión entre dos tipos de cortocircuito atribuible a la instrumentación disponible, la dependencia del modelo en la temperatura absoluta para las clases térmicas, y la degradación de desempeño ante ruido de medición. Estas limitaciones, y no solo el desempeño cuantitativo, forman parte integral de la contribución del trabajo.

El presente documento integra la Introducción, el Planteamiento del problema, los Antecedentes y marco teórico, la Justificación y los Objetivos del trabajo de grado, ajustados para reflejar fielmente el alcance demostrado por la evidencia reunida durante la ejecución del proyecto.

# 2. Planteamiento del problema

## 2.1. Contextualización

En la actualidad, los variadores de frecuencia son ampliamente utilizados en la industria para el control de motores eléctricos y procesos automatizados. Debido a que estos equipos intervienen directamente en líneas de producción, una falla puede generar paradas no programadas, pérdidas económicas y retrasos operativos [1].

En muchos entornos industriales, el mantenimiento aplicado a los variadores de frecuencia continúa siendo principalmente correctivo, es decir, se actúa únicamente cuando el equipo ya presenta una falla. Esta situación genera alta presión sobre el personal técnico, ya que la prioridad inmediata es restablecer rápidamente la operación de la máquina. Además, en numerosas ocasiones los equipos no cuentan con documentación técnica, respaldos de programación o históricos de fallas, obligando a realizar configuraciones desde cero o ajustes mediante prueba y error para poner nuevamente el sistema en funcionamiento.

A pesar de que los variadores generan continuamente información relacionada con corrientes, tensiones y temperaturas, estos datos generalmente no son aprovechados de forma sistemática. Por esta razón, existe un creciente interés en implementar estrategias de diagnóstico basadas en el análisis de datos y técnicas de *machine learning*.

## 2.2. Delimitación

La presente investigación se delimita al análisis y aplicación de técnicas de aprendizaje automático para la detección y diagnóstico de fallas en sistemas de accionamiento basados en motores síncronos de imanes permanentes (PMSM) alimentados mediante variadores de frecuencia, utilizando el conjunto de datos publicado por Bacha et al. (2025) [2]: 10 892 muestras originales, nueve condiciones operativas (F0–F8) y ocho variables eléctricas y térmicas (`Ia`, `Ib`, `VDC`, `IDC`, `T1`, `T2`, `T3`, `VD`).

El alcance efectivamente ejecutado comprende: (i) la auditoría física y de procedencia de los datos y la construcción de un dataset canónico reproducible de 10 875 registros; (ii) la definición de un protocolo de validación temporal bloqueado por clase (60 % entrenamiento, 20 % validación, 20 % prueba, sin solapamiento) con control explícito de fuga de información; (iii) la implementación y comparación, únicamente sobre el conjunto de validación, de un baseline físico de umbrales, un baseline supervisado simple y hasta tres modelos de ensamble (Random Forest e HistGradientBoosting; Support Vector Machine quedó fuera del Nivel C por no aportar contraste adicional relevante frente a los dos anteriores, según D-F5-002); (iv) la selección y congelamiento de un único modelo candidato sin haber observado el conjunto de prueba; y (v) la evaluación única de ese modelo sobre el conjunto de prueba, con análisis de robustez ante ruido de medición y de los pares de clases más confundidos.

Consistente con la propuesta original, la investigación no contempla el desarrollo de un sistema de mantenimiento predictivo implementado en planta industrial, la estimación de vida útil remanente (RUL), la construcción de gemelos digitales ni la integración en tiempo real con equipos físicos. Los resultados obtenidos corresponden a **validación interna temporal dentro de las corridas experimentales disponibles** —cada una de las nueve condiciones proviene de una única corrida— y no constituyen evidencia de generalización a corridas nuevas, a otros bancos experimentales ni a otros sistemas PMSM. Esta precisión, ausente en la propuesta original, resultó de la auditoría de datos realizada en F2 y del protocolo de partición definido en F4, y se mantiene como condición explícita de lectura de todos los resultados del trabajo.

## 2.3. Formulación del problema

Los variadores de frecuencia utilizados en la industria están expuestos a fallas eléctricas y térmicas que pueden generar paradas no programadas, pérdidas económicas y disminución en la confiabilidad de los procesos. Actualmente, en muchos entornos industriales el mantenimiento aplicado a estos equipos continúa siendo principalmente correctivo, actuando únicamente cuando la máquina ya se encuentra detenida.

Además, en numerosas ocasiones los equipos no cuentan con documentación técnica, históricos de fallas o respaldos de programación, obligando al personal técnico a realizar diagnósticos y configuraciones mediante prueba y error para restablecer rápidamente la operación.

Aunque los variadores generan continuamente variables eléctricas y térmicas relacionadas con su funcionamiento, estos datos generalmente no son utilizados para anticipar posibles fallas. Por esta razón, surge la necesidad de explorar modelos basados en *machine learning* que permitan analizar el comportamiento operacional del sistema e identificar condiciones anormales a partir de esas variables.

En este contexto, se utilizó el dataset experimental presentado en el artículo *"Comprehensive Dataset for Fault Detection and Diagnosis in Inverter-Driven Permanent Magnet Synchronous Motor Systems"* [2] para entrenar y evaluar modelos de *machine learning* orientados a la detección y clasificación de fallas en sistemas variador–PMSM.

Por lo anterior, se mantiene la siguiente pregunta de investigación formulada en la propuesta aprobada:

> ¿En qué medida se mejora la confiabilidad operativa en sistemas de accionamiento compuestos por variadores de frecuencia y motores síncronos de imanes permanentes mediante el desarrollo de un algoritmo de aprendizaje automático para la detección de fallas?

**Nota metodológica:** esta pregunta articula la motivación industrial del problema. La evidencia reunida en el Capítulo de Resultados (`manuscript/informe_F6_F7.md`) responde directamente a la capacidad de clasificación del algoritmo desarrollado bajo validación interna temporal (macro-F1 = 0,902 en prueba; recall de falla = 0,9985), pero no incluye una medición de confiabilidad operativa de planta (indicadores como MTBF/MTTR, disponibilidad o reducción de paradas no programadas), por no haberse contado con un sistema en operación industrial dentro del alcance del proyecto. Esta precisión se deja explícita para la discusión con el director de tesis.

# 3. Antecedentes y marco teórico

## 3.1. Marco teórico

### 3.1.1. Sistemas de accionamiento eléctricos

Los sistemas de accionamiento eléctricos son conjuntos electromecánicos diseñados para convertir energía eléctrica en energía mecánica de forma controlada, permitiendo regular variables como velocidad, torque y posición de acuerdo con los requerimientos del proceso industrial. Generalmente, un sistema de accionamiento está conformado por una fuente de alimentación, un convertidor electrónico de potencia, un sistema de control y una máquina eléctrica. Estos sistemas constituyen uno de los elementos fundamentales en procesos de automatización industrial debido a su eficiencia energética, flexibilidad operativa y capacidad de integración con plataformas digitales de supervisión y control.

En el contexto de la Industria 4.0, los accionamientos eléctricos han evolucionado hacia arquitecturas inteligentes capaces de integrar sensores, sistemas de adquisición de datos y algoritmos de diagnóstico para implementar estrategias de mantenimiento predictivo y monitoreo de condición. Según Krishnan, los accionamientos modernos permiten optimizar el desempeño energético y mejorar la confiabilidad operacional mediante técnicas avanzadas de control y supervisión [3].

La cadena típica de un accionamiento variador–motor comprende una etapa rectificadora que convierte la alimentación de corriente alterna en un bus de corriente continua (DC-link), un banco de condensadores que estabiliza ese bus, un inversor trifásico construido con semiconductores de potencia (IGBT o MOSFET) que sintetiza las tres fases de alimentación del motor mediante conmutación de alta frecuencia (modulación por ancho de pulso, PWM), y la máquina eléctrica. Esta estructura general es la que permite, en principio, trazar cada condición de falla de un accionamiento a un mecanismo físico identificable dentro de la cadena, en vez de tratarla como una categoría abstracta.

La sensorización creciente de estos equipos, favorecida por la caída de costos de la electrónica de adquisición de datos y por la adopción de protocolos de comunicación industrial abiertos, es la condición habilitante señalada en la literatura de Industria 4.0 para que las estrategias de diagnóstico basadas en datos sean técnicamente viables sin requerir instrumentación adicional dedicada exclusivamente al diagnóstico [6].

### 3.1.2. Variadores de frecuencia: topología, conmutación y modos de falla del inversor

El inversor trifásico de un variador de frecuencia está compuesto típicamente por seis interruptores de potencia (S1–S6), agrupados en tres medios puentes (*half-bridges*, HB1, HB2, HB3), uno por cada fase del motor. Cada medio puente conecta alternadamente la fase correspondiente al polo positivo o negativo del bus DC mediante la conmutación complementaria de su interruptor de "lado alto" y su interruptor de "lado bajo", bajo una secuencia de disparo generada por el controlador PWM.

Las fallas eléctricas del inversor se clasifican convencionalmente en dos familias con firmas eléctricas distintas:

- **Circuito abierto (*Open-Circuit*, OC):** ocurre cuando un interruptor deja de conducir (por ejemplo, por fallo de la señal de disparo o degradación del dispositivo). El efecto típico es la distorsión asimétrica de la corriente de fase afectada —semiciclos recortados o ausentes— mientras las fases no afectadas conservan una forma más cercana a la normal. La severidad y la fase visiblemente afectada dependen de qué interruptor específico (lado alto o bajo de cada medio puente) sufre el circuito abierto.
- **Cortocircuito (*Short-Circuit*, SC):** ocurre cuando un interruptor permanece conduciendo de forma no controlada, o cuando se produce un cortocircuito entre los dos interruptores de un mismo medio puente. El efecto típico es un incremento abrupto y sostenido de corriente en la rama afectada, con riesgo de daño térmico acelerado si no se despeja rápidamente.

Una limitación práctica relevante para cualquier esquema de diagnóstico automático es que, cuando la instrumentación disponible mide solo dos de las tres corrientes de fase, la firma eléctrica de un cortocircuito en la rama no medida directamente debe inferirse indirectamente (por ejemplo, mediante la ley de corrientes de Kirchhoff aplicada a las fases medidas), lo que reduce la resolución con la que un clasificador puede distinguir entre cortocircuitos ocurridos en ramas distintas.

Adicionalmente, la conmutación real de un inversor nunca es instantánea: entre el apagado de un interruptor y el encendido de su complementario en el mismo medio puente se inserta deliberadamente un intervalo de seguridad, el **tiempo muerto** (*dead-time*), que evita que ambos interruptores conduzcan simultáneamente y produzcan un cortocircuito de brazo (*shoot-through*) durante la propia conmutación normal. Este intervalo introduce una distorsión conocida y de pequeña magnitud en la tensión de salida sintetizada, distinta —en magnitud y en su dependencia del sentido de la corriente— de la distorsión producida por una falla real de circuito abierto o cortocircuito, lo cual es relevante para no confundir ambos fenómenos al interpretar señales eléctricas de un accionamiento.

### 3.1.3. Motores síncronos de imanes permanentes (PMSM)

Los motores síncronos de imanes permanentes (*Permanent Magnet Synchronous Motors*, PMSM) son máquinas eléctricas que utilizan imanes permanentes instalados en el rotor para generar el flujo magnético requerido para su funcionamiento. Estos motores presentan ventajas significativas frente a otras tecnologías de accionamiento, incluyendo alta eficiencia energética, elevada densidad de potencia, excelente respuesta dinámica y menores requerimientos de mantenimiento respecto a máquinas con devanado de campo o escobillas.

Debido a estas características, los PMSM son ampliamente utilizados en vehículos eléctricos, sistemas de automatización industrial, robótica, servomecanismos y aplicaciones de alta precisión. El control de los PMSM suele realizarse mediante estrategias vectoriales como el Control Orientado al Campo (*Field Oriented Control*, FOC), que permite desacoplar el control del flujo magnético y del torque electromagnético para obtener un comportamiento dinámico similar al de motores de corriente continua [3], [24].

Las fallas propias del motor —a diferencia de las del inversor descritas en la sección 3.1.2— incluyen degradación de aislamiento en los devanados del estator, desmagnetización parcial de los imanes del rotor por sobrecalentamiento o envejecimiento, y excentricidad mecánica del entrehierro [12]. Esta distinción entre fallas del convertidor de potencia y fallas propias de la máquina eléctrica es relevante porque ambas familias dejan firmas eléctricas y térmicas distintas, y porque buena parte de la literatura de diagnóstico inteligente se especializa en una u otra.

### 3.1.4. Monitoreo de condición y mantenimiento basado en datos

El monitoreo de condición (*Condition Monitoring*) es la práctica de adquirir y analizar variables de un sistema durante su operación para inferir su estado de salud, como insumo de estrategias de mantenimiento basado en condición o de gestión de salud y pronóstico (*Prognostics and Health Management*, PHM). A diferencia del mantenimiento correctivo (actuar tras la falla) o del preventivo programado (actuar por calendario, independientemente del estado real del equipo), el monitoreo de condición busca fundamentar la intervención en evidencia medida del propio equipo [4].

La validación de un accionamiento bajo este enfoque requiere indicadores cuantitativos que reflejen calidad de control y confiabilidad operativa: precisión de torque, estabilidad de velocidad, tiempos de establecimiento y sobreimpulso ante cambios de referencia y perturbaciones de carga, eficiencia energética (relación entre potencia eléctrica de entrada y potencia mecánica estimada en el eje), perfiles térmicos y esfuerzo de conmutación. La comparación entre una configuración de referencia y un sistema modernizado o intervenido permite establecer mejoras verificables y márgenes de seguridad, lo cual sustenta decisiones de explotación y define umbrales de mantenimiento con evidencia cuantitativa [4].

### 3.1.5. Aprendizaje automático supervisado: fundamentos

El aprendizaje automático supervisado consiste en ajustar una función (el modelo) que mapea un conjunto de variables de entrada (predictores) a una salida (etiqueta), a partir de un conjunto de ejemplos donde esa etiqueta ya es conocida (el conjunto de entrenamiento). En un problema de clasificación, el modelo aprende, durante el entrenamiento, los patrones en los predictores que se asocian de forma consistente con cada clase.

Dos conceptos son centrales para interpretar correctamente cualquier resultado de aprendizaje supervisado:

- **Generalización:** la capacidad del modelo de desempeñarse correctamente sobre datos que no vio durante el entrenamiento. Es la propiedad que realmente interesa en la práctica, y es distinta de la capacidad de memorizar el conjunto de entrenamiento.
- **Sobreajuste (*overfitting*):** la situación en la que el modelo aprende particularidades del conjunto de entrenamiento que no se repiten en datos nuevos (incluido el ruido propio de la medición), lo que produce un desempeño artificialmente alto en entrenamiento y bajo en datos nuevos.

La única forma válida de estimar la capacidad de generalización de un modelo es evaluarlo sobre datos que no participaron, de ninguna forma, en su ajuste ni en la selección de su configuración. En aplicaciones de diagnóstico industrial, los algoritmos supervisados utilizan típicamente variables provenientes de sensores —corrientes, voltajes, vibraciones, temperaturas— para construir modelos capaces de detectar anomalías y clasificar diferentes tipos de fallas. Entre los algoritmos supervisados más utilizados en la literatura de diagnóstico de fallas se encuentran Random Forest, *Support Vector Machine* (SVM), *Gradient Boosting* (incluyendo XGBoost e HistGradientBoosting), *K-Nearest Neighbors* (KNN) y redes neuronales artificiales [5].

Un concepto que organiza la elección entre familias de algoritmos es el **equilibrio entre sesgo y varianza** (*bias–variance trade-off*). Un modelo demasiado simple respecto a la complejidad real del problema (por ejemplo, una regla de umbrales fijos o una regresión lineal sobre un fenómeno no lineal) tiene alto sesgo: comete errores sistemáticos tanto en entrenamiento como en datos nuevos, porque su forma funcional es insuficiente para capturar el patrón real. Un modelo demasiado flexible respecto al volumen y la calidad de los datos disponibles (por ejemplo, un árbol de decisión sin restricción de profundidad) tiene alta varianza: se ajusta también al ruido particular del conjunto de entrenamiento, y su desempeño cae marcadamente al evaluarse sobre datos nuevos. Los métodos de ensamble descritos en la sección 3.1.6 son, en términos de este marco, estrategias distintas para controlar ese equilibrio.

### 3.1.6. Métodos de ensamble basados en árboles: Random Forest y Gradient Boosting

Los métodos de ensamble combinan múltiples modelos simples (típicamente árboles de decisión) para obtener un predictor con mejor desempeño y mayor estabilidad que cualquiera de sus componentes individuales. Dos familias son especialmente relevantes para el diagnóstico de fallas basado en variables eléctricas y térmicas:

**Random Forest.** Propuesto por Breiman [14], construye un conjunto de árboles de decisión independientes, cada uno entrenado sobre una muestra aleatoria con reemplazo del conjunto de entrenamiento (*bagging*) y considerando, en cada división, solo un subconjunto aleatorio de las variables disponibles. La predicción final se obtiene por voto mayoritario (clasificación) entre todos los árboles. Esta aleatorización reduce la varianza del modelo y lo hace relativamente robusto al sobreajuste incluso con un número grande de árboles.

**Gradient Boosting.** A diferencia del *bagging*, el *boosting* construye los árboles de forma secuencial: cada árbol nuevo se entrena para corregir los errores residuales del ensamble construido hasta ese punto, ponderando progresivamente las observaciones peor predichas. El marco de *gradient boosting* formalizado por Friedman [15] generaliza esta idea como un descenso de gradiente funcional sobre una función de pérdida diferenciable. Las implementaciones modernas de alto desempeño computacional —como XGBoost [16] y los métodos de *gradient boosting* basados en histogramas popularizados por LightGBM [17], de los que la implementación *HistGradientBoosting* de la biblioteca scikit-learn [18] es un ejemplo— aceleran el entrenamiento discretizando los valores continuos de cada variable en un número fijo de intervalos (histogramas) antes de evaluar los posibles puntos de división de cada árbol, lo que reduce drásticamente el costo computacional frente a una búsqueda exhaustiva sobre todos los valores posibles, a cambio de una pérdida de precisión marginal en la ubicación exacta del punto de corte. Dos hiperparámetros resultan especialmente relevantes para controlar el equilibrio sesgo–varianza de estos métodos: la **tasa de aprendizaje** (*learning rate*), que escala la contribución de cada árbol nuevo al ensamble, y la complejidad máxima permitida por árbol (profundidad o número de hojas).

Un rasgo compartido por ambos métodos es que, en principio, son capaces de ajustarse arbitrariamente bien al conjunto de entrenamiento si no se controla su complejidad (profundidad de los árboles, número de estimadores, tasa de aprendizaje); por esa razón, la literatura recomienda ajustar los hiperparámetros exclusivamente con datos de validación, nunca con los datos usados para entrenar ni con los reservados para la evaluación final.

### 3.1.7. Validación de modelos, partición temporal y fuga de información (*data leakage*)

La estimación honesta de la capacidad de generalización de un modelo supervisado exige que el conjunto usado para medir su desempeño final nunca haya influido, directa o indirectamente, en ninguna decisión tomada durante su construcción —ni en el ajuste de sus parámetros, ni en la selección de variables, ni en el ajuste de hiperparámetros, ni en la elección del modelo entre varios candidatos—. Cuando esa condición se viola, se produce lo que la literatura denomina **fuga de información** (*data leakage*): el desempeño medido queda inflado de forma artificial y no es representativo de lo que el modelo lograría frente a datos genuinamente nuevos [19], [29].

En problemas de clasificación con observaciones estadísticamente independientes entre sí, el procedimiento estándar para estimar el desempeño de generalización es la **validación cruzada en k particiones** (*k-fold cross-validation*): el conjunto de datos se divide en k subconjuntos de tamaño aproximadamente igual, y el modelo se entrena k veces, usando en cada ronda k−1 subconjuntos para entrenar y el restante para evaluar, promediando finalmente el desempeño sobre las k rondas. Este procedimiento asume implícitamente que el orden de las observaciones es irrelevante y que cualquier subconjunto es representativo e independiente de los demás —un supuesto razonable, por ejemplo, cuando cada fila corresponde a un paciente, una pieza manufacturada o un cliente distinto.

La forma más común de fuga de información en datos con estructura temporal o de corrida experimental es precisamente aplicar ese mismo esquema de partición aleatoria a observaciones correlacionadas entre sí: si dos muestras consecutivas de una misma corrida son casi idénticas (porque la variable física que miden cambia lentamente respecto a la frecuencia de muestreo), y una termina en el conjunto de entrenamiento mientras la otra termina en el conjunto de prueba, el modelo no está siendo evaluado sobre un caso nuevo, sino sobre una variante casi idéntica de algo que ya vio. Este riesgo es señalado específicamente para series temporales y datos con dependencia secuencial en la literatura de validación cruzada para series de tiempo [20], [30]. En presencia de alta autocorrelación temporal entre observaciones consecutivas, cualquier partición aleatoria a nivel de observación individual resulta inválida, y la alternativa recomendada es una **partición temporal bloqueada** (segmento inicial para entrenamiento, segmento intermedio para validación, segmento final para prueba, sin solapamiento entre segmentos), que impide que el modelo observe, durante el entrenamiento o el ajuste de hiperparámetros, ninguna muestra temporalmente adyacente a las que luego se usan para medir su desempeño final.

### 3.1.8. Desbalance de clases y ponderación de muestras

En problemas de clasificación multiclase derivados de datos experimentales, es frecuente que las clases no estén representadas en proporciones similares: algunas condiciones son más fáciles o más baratas de inducir en un banco de pruebas que otras, o simplemente requieren corridas más cortas.

Cuando un modelo se entrena sin corrección sobre un conjunto desbalanceado, tiende a optimizar su desempeño agregado favoreciendo las clases mayoritarias, a costa de un peor reconocimiento de las clases minoritarias —que, en un problema de diagnóstico de fallas, suelen ser precisamente las condiciones de mayor interés operativo—. La literatura sobre aprendizaje con datos desbalanceados [21], [31] documenta distintas estrategias de mitigación, entre ellas el remuestreo (sobremuestreo de la clase minoritaria o submuestreo de la mayoritaria mediante técnicas como SMOTE, que genera observaciones sintéticas por interpolación entre vecinos) y la **ponderación de clases** (*class weighting*), que consiste en asignar un peso mayor, durante el cálculo de la función de pérdida de entrenamiento, a los errores cometidos sobre las clases con menos observaciones, sin alterar artificialmente la composición del conjunto de datos. Una forma habitual de calcular estos pesos es de manera inversamente proporcional a la frecuencia de cada clase:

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

Los modelos de ensamble basados en árboles (sección 3.1.6) no son, por construcción, tan directamente interpretables como una regla de umbrales fijos: la predicción final resulta de combinar numerosos árboles, cada uno dividiendo el espacio de variables en regiones múltiples. Sin embargo, es posible estimar, sin necesidad de abrir la estructura interna de cada árbol, cuánto depende el desempeño global del modelo de cada variable de entrada, mediante **importancia por permutación** (*permutation importance*): para cada variable, se mide el desempeño del modelo ya entrenado sobre un conjunto de evaluación, luego se baraja (permuta) aleatoriamente los valores de esa variable entre las observaciones —rompiendo deliberadamente su relación con la etiqueta real, pero conservando su distribución marginal— y se vuelve a medir el desempeño. La caída de desempeño observada es la importancia atribuida a esa variable: si el modelo depende fuertemente de ella, destruir su relación con la etiqueta degrada notablemente las predicciones; si el modelo apenas la usa, la permutación tiene poco efecto [32]. Una técnica complementaria es el **análisis de ablación**, que mide el cambio de desempeño al remover por completo una variable (o un grupo de variables) antes de reentrenar, en vez de permutarla sobre un modelo ya entrenado.

De manera relacionada, la **evaluación de robustez** o análisis de sensibilidad —perturbar deliberadamente las variables de entrada (por ejemplo, con ruido de medición simulado) y medir la degradación de desempeño resultante— es otra herramienta para caracterizar los límites de un modelo ya entrenado, sin necesidad de reentrenarlo, y para documentar bajo qué condiciones de calidad de la señal su desempeño nominal deja de sostenerse.

### 3.1.11. Reproducibilidad computacional en investigación aplicada

Un resultado de aprendizaje automático solo tiene valor científico si puede verificarse de forma independiente: dado el mismo conjunto de datos y el mismo código, otra persona (o el mismo investigador, en otro momento) debe poder obtener exactamente las mismas cifras. La literatura sobre buenas prácticas de investigación computacional formaliza esta exigencia en reglas como fijar y documentar las semillas de aleatorización usadas en cualquier procedimiento estocástico, versionar el código que genera cada resultado (y no solo el resultado final), y evitar pasos manuales no documentados entre los datos crudos y las cifras reportadas [22], [33].

## 3.2. Antecedentes

En los últimos años, la transformación digital impulsada por la Industria 4.0 ha promovido la integración de tecnologías como Internet de las Cosas (IoT), inteligencia artificial, *Big Data* y sistemas ciberfísicos dentro de los procesos industriales, favoreciendo el desarrollo de estrategias avanzadas de automatización y mantenimiento predictivo orientadas a mejorar la disponibilidad, confiabilidad y eficiencia de los sistemas industriales.

Diversas investigaciones han abordado la aplicación de inteligencia artificial y *machine learning* en entornos industriales con el propósito de automatizar procesos de supervisión, monitoreo y diagnóstico de fallas. Rueda et al. [6], en *"Tendencias en tecnologías convergentes en la Industria 4.0: una revisión de literatura"*, analizaron la integración de tecnologías emergentes en sistemas industriales inteligentes, destacando la importancia de la automatización avanzada y el análisis de datos para optimizar procesos productivos y estrategias de mantenimiento, y concluyendo que la inteligencia artificial y el análisis predictivo representan uno de los pilares fundamentales de la Industria 4.0. Este trabajo se sitúa dentro de esa tendencia general, pero la acota a un problema de clasificación específico —y evaluado bajo un protocolo explícito contra fuga de información— en vez de tratarla como una afirmación genérica sobre el valor de la inteligencia artificial industrial.

En la línea de monitoreo de condición mediante variables físicas, la Universidad Tecnológica Centroamericana [7] implementó un sistema de monitoreo basado en vibraciones para estrategias PHM (*Prognostics and Health Management*), evidenciando que el monitoreo continuo mejora la detección temprana de anomalías en sistemas industriales; sin embargo, ese estudio se enfoca en variables mecánicas (vibración) y no integra técnicas de clasificación supervisada multiclase como las usadas en este trabajo. De forma similar, Sierra Riaño y Otálora León [4] describen un sistema de monitoreo de vibraciones por modelos de mantenimiento predictivo 4.0 (PHM) con sistemas inerciales, enfoque que aporta el marco de evaluación cuantitativa retomado en la sección 3.1.4, pero tampoco aplica algoritmos de clasificación automática a variables eléctricas de un accionamiento.

En la aplicación de algoritmos inteligentes a mantenimiento de maquinaria, Mafla-Yépez et al. [8] desarrollaron modelos de aprendizaje supervisado para clasificar estados operativos y detectar condiciones anormales en motores de maquinaria agrícola, mostrando que el *machine learning* permite mejorar la precisión de detección y optimizar estrategias de mantenimiento; el estudio, sin embargo, no aborda motores síncronos de imanes permanentes ni sistemas accionados por variadores de frecuencia, que es el sistema específico de este trabajo.

En diagnóstico de fallas en motores eléctricos mediante procesamiento de señales, Osorio-Cucalón y Ramírez-Perdomo [9], en *"Diagnóstico de un motor de imanes permanentes por medio del MEF"*, analizaron fallas de apertura de fase en motores síncronos de imanes permanentes mediante el Método de Elementos Finitos, FFT y análisis transitorio, logrando identificar alteraciones en corrientes y armónicos asociados a condiciones anormales del motor; este antecedente aporta la caracterización física de la firma de corriente ante circuito abierto retomada en la sección 3.1.2, pero no incorpora algoritmos de inteligencia artificial ni modelos predictivos automáticos de clasificación, que es precisamente el aporte metodológico de este trabajo. En un dominio distinto (rodamientos), Mejía-Hernández et al. [10], en trabajo desarrollado en la Universidad Tecnológica de Pereira, usaron entropía multiescala y clasificadores supervisados (SVM, KNN, árboles de decisión) para diagnóstico de fallas en rodamientos, mostrando mejoras significativas mediante reducción de dimensionalidad y extracción de características relevantes; la investigación se enfocó en rodamientos, no en motores PMSM accionados por variadores de frecuencia, pero su uso de clasificadores supervisados comparables (SVM, KNN, árboles) ofrece un punto de referencia metodológico para los métodos de ensamble descritos en la sección 3.1.6.

En el dominio de *deep learning* aplicado a control de calidad industrial, Pico, Marroquín y Lozano [11] analizaron arquitecturas de *deep learning* para identificación automática de defectos superficiales en manufactura, evidenciando que las redes neuronales profundas permiten automatizar procesos de identificación de defectos con altos niveles de precisión; aunque orientado a visión artificial y no a señales eléctricas de accionamientos, constituye un antecedente relevante sobre el uso de inteligencia artificial en entornos industriales automatizados y sobre los límites de interpretabilidad que motivan el análisis de importancia de variables de la sección 3.1.10.

En el contexto internacional específico de diagnóstico inteligente de fallas en motores PMSM, Pietrzak y Wolkiewicz [12] desarrollaron un sistema de diagnóstico basado en señales de corriente de estator y algoritmos de *machine learning* para identificar fallas en devanados del estator de motores PMSM, utilizando extracción de características y aprendizaje supervisado, con altos niveles de precisión en la clasificación de fallas eléctricas; este antecedente es el más cercano, en cuanto a variables de entrada (corrientes de estator), al enfoque de este trabajo, aunque se concentra en fallas del devanado del motor (fuera del alcance del dataset usado aquí, sección 3.1.3) y no reporta un protocolo explícito de partición temporal contra fuga de información. Vahedi y Azar [13] implementaron técnicas de *machine learning* explicable con Random Forest para clasificación multiclase de fallas en motores PMSM accionados por inversores, obteniendo precisiones cercanas al 99 % y demostrando el potencial de los modelos inteligentes para diagnóstico automático de fallas, pero identificando explícitamente como desafíos abiertos la validación industrial, la interpretabilidad y la detección temprana de anomalías —desafíos que este trabajo retoma directamente en sus limitaciones documentadas (sección 3.1.10): aquí no se afirma detección temprana (el dataset captura régimen permanente de cada condición, no la transición normal→falla) ni validación industrial, y la interpretabilidad se trató explícitamente mediante el análisis de importancia de variables y el experimento de ablación térmica.

Complementando los antecedentes anteriores con literatura más reciente (2023–2025), cuatro trabajos refuerzan directamente el panorama metodológico de este proyecto. En diagnóstico de fallas de circuito abierto en PMSM accionado por inversor —el mismo tipo de falla que las clases F1–F2 de este trabajo—, Chu et al. [23] desarrollaron un sistema de diagnóstico basado en redes neuronales independientes por fase (CNN y CNN-LSTM), reportando una exactitud cercana al 99,8 % e identificando el interruptor específico responsable de la falla, mientras que Li et al. [27] propusieron una extracción de características basada en el ordenamiento normalizado del vector espacial de corriente combinada con un clasificador 1D-CNN, validado en simulación y experimentalmente; ninguno de los dos reporta un protocolo explícito de partición temporal contra fuga de información ni un análisis de variables de confusión térmicas, que es precisamente uno de los aportes metodológicos de este trabajo. En diagnóstico de rodamientos, Sun et al. [25] y Soomro et al. [26] ofrecen revisiones sistemáticas recientes que confirman la tendencia hacia la fusión multimodal de sensores y hacia clasificadores de ensamble, respectivamente, reforzando —desde un dominio distinto al PMSM— el punto de referencia metodológico ya aportado por Mejía-Hernández et al. [10].

Junto a los antecedentes de aplicación anteriores, un segundo grupo de trabajos recientes aporta antecedentes metodológicos sobre las técnicas de validación e interpretación empleadas en este trabajo. Sobre el control de PMSM en general, Mohammed et al. [24] revisaron esquemas de control (control orientado al campo frente a control directo de par) comparándolos en robustez, respuesta dinámica y dificultad de implementación. Sobre ensambles de árboles aplicados a diagnóstico de motores eléctricos, Hsu et al. [28] compararon Random Forest y XGBoost en un sistema de diagnóstico de fallas múltiples para motores de inducción a partir de variables eléctricas de estator y de vibración, y reportaron que XGBoost alcanzó la mayor exactitud entre los modelos evaluados —evidencia de que ambas familias de métodos siguen siendo competitivas para este tipo de problema, aunque el estudio no se aplica a PMSM ni reporta un protocolo explícito contra fuga de información—. Sobre fuga de información, Apicella et al. [29] propusieron una categorización ampliada de sus riesgos en aprendizaje automático y aprendizaje por transferencia, señalando que el riesgo crece cuando se usan herramientas automatizadas sin comprender a fondo el método subyacente. Sobre validación temporal, Hespeler et al. [30] cuantificaron el sesgo optimista introducido por esquemas de validación cruzada que no respetan el orden temporal de observaciones dependientes. Sobre desbalance de clases, Chen et al. [31] ampliaron el panorama de revisión a clasificación, regresión y aprendizaje profundo con cola larga. Sobre explicabilidad, Brusa et al. [32] mostraron, para diagnóstico de fallas de maquinaria industrial, el valor de las técnicas de atribución de importancia de variables para distinguir qué variables sostienen realmente una clasificación, en vez de aceptar sin más una métrica agregada alta como evidencia suficiente de buen diagnóstico. Finalmente, sobre reproducibilidad, Semmelrock et al. [33] identificaron como barreras principales de la investigación basada en aprendizaje automático la falta de código y datos publicados y la sensibilidad de los resultados a las condiciones exactas de entrenamiento, confirmando la vigencia de estas exigencias más de una década después de formulaciones iniciales como la de Sandve et al. [22]. Ninguno de estos siete trabajos aborda el sistema variador–PMSM específico de este estudio; su aporte es metodológico, no de aplicación directa.

Finalmente, Bacha et al. [2] publicaron el dataset multicondición utilizado como fuente única de evidencia empírica de este trabajo, orientado al diagnóstico de fallas en sistemas PMSM accionados por variadores de frecuencia, incluyendo variables eléctricas y térmicas (corrientes, voltajes, temperaturas) bajo nueve condiciones operativas (F0–F8). Esta publicación representa la base experimental sobre la cual se construyó todo el desarrollo metodológico descrito en este documento.

A partir de las investigaciones analizadas, se evidencia que existen avances importantes en monitoreo de condición, diagnóstico inteligente de fallas y aprendizaje automático aplicado a sistemas electromecánicos, con una tendencia clara hacia el uso de métodos de ensamble basados en árboles (Random Forest, *Gradient Boosting*) y de aprendizaje profundo para problemas de clasificación multiclase. Sin embargo, persisten limitaciones relacionadas con la validación bajo protocolos explícitos contra fuga de información en datos de corrida experimental, la interpretabilidad de los modelos frente a variables de confusión, y la aplicación específica a sistemas PMSM accionados por variadores de frecuencia evaluados bajo las nueve condiciones del dataset de Bacha et al. [2]. En el contexto nacional, además, se observa una cantidad limitada de investigaciones publicadas que apliquen aprendizaje automático a variables eléctricas de accionamientos PMSM: de los trece antecedentes directos revisados en esta sección, solo cuatro corresponden a investigación producida en Colombia [4], [7], [9], [10], y ninguno de ellos aborda específicamente el sistema variador–PMSM objeto de este trabajo.

### Síntesis comparativa de los antecedentes

| Antecedente | Sistema estudiado | Técnica | Variables | Aporta a este trabajo | No cubre (brecha que este trabajo atiende parcialmente) |
|---|---|---|---|---|---|
| Rueda et al. [6] | Industria 4.0, general | Revisión de literatura | — | Marco de contexto tecnológico | Sin caso de estudio ni evaluación cuantitativa |
| UTC [7] | Monitoreo PHM genérico | Vibraciones | Mecánicas | Enfoque de monitoreo de condición | Sin variables eléctricas ni clasificación multiclase |
| Sierra y Otálora [4] | PHM 4.0, sistemas inerciales | Vibraciones | Mecánicas | Métricas de validación cuantitativa | Sin algoritmos de clasificación supervisada |
| Mafla-Yépez et al. [8] | Maquinaria agrícola | Aprendizaje supervisado | Operativas | Evidencia de mejora con ML | Sin PMSM ni variador de frecuencia |
| Osorio-Cucalón y Ramírez-Perdomo [9] | PMSM, falla de fase | MEF, FFT | Corriente | Firma física de OC en PMSM | Sin algoritmos de IA ni clasificación automática |
| Mejía-Hernández et al. [10] | Rodamientos | SVM, KNN, árboles + entropía multiescala | Vibración/señal | Referencia de clasificadores comparables | Dominio distinto (rodamientos, no PMSM) |
| Pico et al. [11] | Manufactura, visión | *Deep learning* | Imágenes | Antecedente de IA industrial e interpretabilidad | Dominio distinto (visión, no señales eléctricas) |
| Pietrzak y Wolkiewicz [12] | PMSM, devanado de estator | ML supervisado | Corriente de estator | Antecedente más cercano en variables de entrada | Sin protocolo explícito antifuga; fallas de devanado, no de inversor |
| Vahedi y Azar [13] | PMSM accionado por inversor | Random Forest explicable | Multivariable | Antecedente directo (PMSM + inversor + ML) | Sin protocolo temporal antifuga explícito; no discute confound térmico ni robustez a ruido |
| Chu et al. [23] | PMSM, inversor trifásico (2024) | CNN / CNN-LSTM por fase | Corriente | Firma de corriente ante OC, alta exactitud | Sin protocolo antifuga explícito; sin análisis de confound |
| Li et al. [27] | PMSM, inversor, OC (2025) | 1D-CNN + vector espacial de corriente | Corriente | Caracterización física reciente de OC | Sin protocolo antifuga explícito; sin confound térmico |
| Sun et al. [25] | Rodamientos, monitoreo multimodal (2025) | Revisión (vibración, corriente, acústica, etc.) | Mecánicas/multisensor | Tendencias de monitoreo de condición | Sin variables eléctricas de inversor ni clasificación multiclase F0–F8 |
| Soomro et al. [26] | Rodamientos (2024) | Revisión sistemática (SVM, KNN, árboles, ensamble) | Vibración/señal | Referencia de clasificadores comparables, actualizada | Dominio distinto (rodamientos, no PMSM) |
| Hsu et al. [28] | Motor de inducción (2024) | Random Forest, XGBoost | Eléctricas de estator + vibración | Evidencia reciente de ensambles de árboles en diagnóstico de motores | Motor de inducción, no PMSM; sin protocolo antifuga explícito |
| Bacha et al. [2] | PMSM accionado por inversor, F0–F8 | — (fuente de datos) | Eléctricas y térmicas | Fuente única de evidencia empírica de este trabajo | No propone ni evalúa un algoritmo de clasificación |

## 3.3. Síntesis: brecha atendida por este trabajo

De la revisión anterior se desprenden tres observaciones convergentes. Primero, existe evidencia consistente y reciente (2023–2025) de que el aprendizaje automático —tanto supervisado clásico como ensambles de árboles y arquitecturas profundas— mejora la capacidad de clasificación de condiciones de falla frente a enfoques convencionales, tanto en dominios relacionados (rodamientos [25], [26], maquinaria agrícola [8], devanados de motor [12]) como en el dominio específico de PMSM accionados por inversor [13], [23], [27]. Segundo, los antecedentes más cercanos a este trabajo en variables y sistema de estudio [12], [13], [23], [27], [28] no documentan explícitamente un protocolo de partición temporal contra fuga de información, ni reportan un análisis de variables de confusión (*confound*) o de robustez ante degradación de la medición — ambos elementos que, en este trabajo, resultaron determinantes para interpretar correctamente el desempeño obtenido (secciones 3.1.7 y 3.1.10), y para los cuales la literatura reciente sobre fuga de información [29], validación temporal [30] y explicabilidad [32] aporta el fundamento metodológico adoptado aquí. Tercero, ningún antecedente revisado combina, para este sistema específico, una taxonomía de fallas trazable a los interruptores físicos del inversor (sección 3.1.2) con una cuantificación explícita de cuánta de la capacidad de clasificación proviene de temperatura absoluta frente a firma dinámica de la falla.

En consecuencia, la contribución de este trabajo no es la introducción de un algoritmo nuevo —se utilizan métodos de ensamble ya establecidos en la literatura (Random Forest, *Gradient Boosting*; sección 3.1.6)—, sino la aplicación de esos métodos al sistema variador–PMSM del dataset de Bacha et al. [2] bajo un protocolo de evaluación explícitamente diseñado para evitar fuga de información y para distinguir, con evidencia cuantitativa, qué parte del desempeño observado es atribuible a la firma física de la falla y qué parte es atribuible a limitaciones del dataset y de la instrumentación disponible (número de corridas, resolución de sensores de corriente, dependencia térmica). Esta distinción —ausente en los antecedentes revisados— es la que permite formular, en el Capítulo de Resultados, claims acotados estrictamente a la evidencia reunida (sección 2.3 y `AGENTS.md`).

# 4. Justificación

Los sistemas de accionamiento compuestos por variadores de frecuencia e inversores de potencia en combinación con motores síncronos de imanes permanentes (PMSM) se han consolidado como una de las soluciones tecnológicas más empleadas en procesos industriales modernos, gracias a su alta eficiencia energética, precisión en el control de velocidad y par, y capacidad de adaptación a distintos perfiles de carga. Su presencia abarca sectores como la manufactura, la industria textil, los sistemas de posicionamiento, la automatización de procesos y la producción en línea continua, entre otros.

No obstante, la operación de estos sistemas no está exenta de fallas: condiciones como circuitos abiertos o cortocircuitos en los interruptores del inversor y sobrecalentamiento de los módulos de potencia pueden presentarse durante la vida útil del equipo, generando paradas no programadas, pérdida de productividad e incremento de los costos de mantenimiento correctivo. Esta realidad evidencia la necesidad de desarrollar métodos que permitan reconocer esas condiciones con fundamento cuantitativo, a partir de la información que el propio equipo ya genera.

Frente a esta necesidad, las variables eléctricas y térmicas generadas continuamente por los sistemas variador–PMSM —corrientes de fase, tensión y corriente del bus de continua, y temperaturas de los puntos instrumentados— contienen información relevante sobre el estado del sistema. Este trabajo verificó esa premisa de forma directa y cuantitativa, no solo como supuesto de partida: el análisis exploratorio de F3 (series temporales y matriz de correlación por clase) y, de forma concluyente, la comparación en validación entre un baseline de umbrales físicos fijos (macro-F1 = 0,222) y el modelo de aprendizaje automático seleccionado (macro-F1 = 0,984) confirmaron que esas ocho variables contienen patrones diferenciables entre las nueve condiciones estudiadas, muy por encima de lo que una regla simple de umbrales puede capturar.

Las técnicas de aprendizaje automático ofrecen una alternativa metodológica para explotar ese contenido informativo porque permiten procesar variables multivariadas de forma simultánea e identificar relaciones no lineales entre ellas, con mayor capacidad de adaptación que los enfoques basados exclusivamente en umbrales fijos. En este contexto, el presente trabajo no se limitó a la aplicación instrumental de un algoritmo: construyó una metodología estructurada y verificable para el problema de clasificación de condición —desde la auditoría de procedencia y calidad de los datos (F2), pasando por la selección de variables y la construcción de un dataset reproducible (F3), el diseño de un protocolo de validación sin fuga de información (F4), la comparación disciplinada contra baselines antes de usar modelos complejos (F5), hasta la evaluación única y honesta sobre un conjunto de prueba independiente, con análisis de robustez y de límites de interpretación (F6)— y documentó, con el mismo nivel de evidencia que el desempeño cuantitativo, las condiciones bajo las cuales ese desempeño es válido y aquellas bajo las cuales no debe extrapolarse (F7).

El proyecto se justifica, además, por su utilidad práctica y su alcance académico. Desde la perspectiva metodológica, aporta un caso documentado de principio a fin —desde los datos crudos hasta las figuras y tablas finales, todas regenerables mediante scripts versionados— de cómo evitar las formas más comunes de fuga de información (partición aleatoria de datos correlacionados temporalmente, uso de variables de procedencia como predictores, ajuste de transformaciones con el conjunto completo) en un problema de diagnóstico con datos de corrida experimental, un riesgo metodológico que, según la revisión de antecedentes (sección 3.2), no siempre se documenta explícitamente en la literatura más cercana al mismo sistema de estudio. Desde la perspectiva investigativa, integra de manera coherente el análisis de un dataset multisensor publicado, validado y disponible públicamente [2], el desarrollo de un algoritmo de clasificación, y la evaluación cuantitativa honesta de su desempeño y de sus límites, generando un resultado medible, documentado y replicable por la comunidad académica.

En consecuencia, la propuesta se justifica tanto por su valor formativo e investigativo en las áreas de automatización y diagnóstico de fallas, como por constituir evidencia reproducible sobre el potencial —y las condiciones de validez— del aprendizaje automático aplicado a sistemas de accionamiento variador–PMSM, como insumo para discusiones futuras, con el director de tesis y con la literatura relacionada, sobre su eventual extensión hacia escenarios de mantenimiento basado en condición.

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

# Referencias

[1] W. Deng, Q. Zhong, Y. Liu, F. Xi, and J. Chen, "Common-mode voltage suppression strategy for matrix converter–permanent magnet synchronous motor systems," *Electric Machines & Control*, vol. 25, no. 11, pp. 122–129, 2021.

[2] A. Bacha et al., "Comprehensive dataset for fault detection and diagnosis in inverter-driven permanent magnet synchronous motor systems," *Data in Brief*, vol. 58, p. 111295, 2025.

[3] R. Krishnan, *Permanent Magnet Synchronous and Brushless DC Motor Drives*. CRC Press, 2017.

[4] J. D. Sierra Riaño and M. Otalora León, "Sistema de monitoreo de vibraciones por medio de modelos de mantenimiento predictivo 4.0 PHM y sistemas inerciales con el propósito de diagnosticar el estado y salud de activos," 2023.

[5] S. Hanifi, B. Alkali, G. Lindsay, M. Waters, and D. McGlinchey, "Advancements in predictive maintenance modelling for industrial electrical motors: Integrating machine learning and sensor technologies," *Measurement: Sensors*, vol. 38, p. 101473, 2025.

[6] J. J. Rueda et al., "Tendencias en tecnologías convergentes en la industria 4.0: una revisión de literatura," *Revista ION*, vol. 36, no. 2, pp. 45–60, 2023.

[7] Universidad Tecnológica Centroamericana, "Sistema de monitoreo de vibraciones para motores eléctricos orientado al mantenimiento predictivo," 2021.

[8] C. N. Mafla-Yépez, C. F. Morales-Bayetero, E. P. Hernández-Rueda, and I. B. Benavides-Cevallos, "Vehicle maintenance management based on machine learning in agricultural tractor engines," *DYNA*, vol. 90, no. 225, pp. 22–28, 2023.

[9] J. G. Osorio-Cucalón and S. L. Ramírez-Perdomo, "Diagnóstico de un motor de imanes permanentes por medio del MEF," *Ingeniería y Desarrollo*, vol. 34, no. 1, pp. 165–183, 2016.

[10] J. C. Mejía-Hernández, J. D. Echeverry-Correa, and H. F. Quintero-Riaza, "Use of multiscale permutation entropy feature selection and supervised classifiers for bearing failures diagnosis," *Scientia et Technica*, vol. 26, no. 4, pp. 443–448, 2021.

[11] L. E. A. Pico, O. J. A. Marroquín, and P. A. D. Lozano, "Aplicación de deep learning para la identificación de defectos superficiales utilizados en control de calidad de manufactura y producción industrial," *Ingeniería*, vol. 28, no. 1, p. e18934, 2023.

[12] P. Pietrzak and M. Wolkiewicz, "Machine learning-based stator current data-driven PMSM stator winding fault diagnosis," *Sensors*, vol. 22, no. 24, p. 9668, 2022.

[13] A. Vahedi and P. Azar, "Explainable machine learning for multiclass fault diagnosis in inverter-driven permanent magnet synchronous motors," in *2025 5th International Conference on Electrical Machines and Drives (ICEMD)*, Tehran, Iran, IEEE, 2025.

[14] L. Breiman, "Random forests," *Machine Learning*, vol. 45, no. 1, pp. 5–32, 2001.

[15] J. H. Friedman, "Greedy function approximation: a gradient boosting machine," *The Annals of Statistics*, vol. 29, no. 5, pp. 1189–1232, 2001.

[16] T. Chen and C. Guestrin, "XGBoost: A scalable tree boosting system," in *Proc. 22nd ACM SIGKDD Int. Conf. Knowledge Discovery and Data Mining*, pp. 785–794, 2016.

[17] G. Ke et al., "LightGBM: A highly efficient gradient boosting decision tree," in *Advances in Neural Information Processing Systems 30 (NeurIPS 2017)*, 2017.

[18] F. Pedregosa et al., "Scikit-learn: Machine learning in Python," *Journal of Machine Learning Research*, vol. 12, pp. 2825–2830, 2011.

[19] S. Kaufman, S. Rosset, and C. Perlich, "Leakage in data mining: Formulation, detection, and avoidance," *ACM Transactions on Knowledge Discovery from Data*, vol. 6, no. 4, pp. 1–21, 2012.

[20] C. Bergmeir and J. M. Benítez, "On the use of cross-validation for time series predictor evaluation," *Information Sciences*, vol. 191, pp. 192–213, 2012.

[21] H. He and E. A. Garcia, "Learning from imbalanced data," *IEEE Transactions on Knowledge and Data Engineering*, vol. 21, no. 9, pp. 1263–1284, 2009.

[22] G. K. Sandve, A. Nekrutenko, J. Taylor, and E. Hovig, "Ten simple rules for reproducible computational research," *PLoS Computational Biology*, vol. 9, no. 10, p. e1003285, 2013.

[23] K. S. K. Chu, K. W. Chew, Y. C. Chang, and S. Morris, "An open-circuit fault diagnosis system based on neural networks in the inverter of three-phase permanent magnet synchronous motor (PMSM)," *World Electric Vehicle Journal*, vol. 15, no. 2, p. 71, 2024. DOI: 10.3390/wevj15020071.

[24] H. A. Mohammed, R. A. Abdel Rahman, D. M. Abass, and A. M. Hasan, "Review of permanent magnet synchronous motors: design, control schemes and applications," *E3S Web of Conferences*, vol. 542, p. 01011, 2024. DOI: 10.1051/e3sconf/202454201011.

[25] B. Sun, Z. Sheng, P. Song, H. Sun, F. Wang, X. Sun, and J. Liu, "State-of-the-art detection and diagnosis methods for rolling bearing defects: A comprehensive review," *Applied Sciences*, vol. 15, no. 2, p. 1001, 2025. DOI: 10.3390/app15021001.

[26] A. A. Soomro, M. B. Muhammad, A. A. Mokhtar, M. H. Md Saad, N. Lashari, M. Hussain, U. Sarwar, and A. S. Palli, "Insights into modern machine learning approaches for bearing fault classification: A systematic literature review," *Results in Engineering*, vol. 23, p. 102700, 2024. DOI: 10.1016/j.rineng.2024.102700.

[27] W. Li, H. Li, X. Chen, A. Griffo, and X. Sun, "Data-driven open-circuit fault diagnosis for PMSM drives: Feature extraction via normalized current space vector sorting," *IEEE Transactions on Industry Applications*, 2025. DOI: 10.1109/TIA.2025.3644988.

[28] S.-H. Hsu, C.-H. Lee, W.-F. Wu, and J.-A. Jiang, "Machine learning-based online multi-fault diagnosis for IMs using optimization techniques with stator electrical and vibration data," *IEEE Transactions on Energy Conversion*, vol. 39, no. 4, pp. 2412–2424, 2024. DOI: 10.1109/TEC.2024.3405897.

[29] A. Apicella, F. Isgrò, and R. Prevete, "Don't push the button! Exploring data leakage risks in machine learning and transfer learning," arXiv:2401.13796, 2024.

[30] S. C. Hespeler, P. Moriano, M. Li, and S. C. Hollifield, "Temporal cross-validation impacts multivariate time series subsequence anomaly detection evaluation," arXiv:2506.12183, 2025.

[31] W. Chen, K. Yang, Z. Yu, Y. Shi, and C. L. P. Chen, "A survey on imbalanced learning: latest research, applications and future directions," *Artificial Intelligence Review*, vol. 57, p. 137, 2024. DOI: 10.1007/s10462-024-10759-6.

[32] E. Brusa, L. Cibrario, C. Delprete, and L. G. Di Maggio, "Explainable AI for machine fault diagnosis: Understanding features' contribution in machine learning models for industrial condition monitoring," *Applied Sciences*, vol. 13, no. 4, p. 2038, 2023. DOI: 10.3390/app13042038.

[33] H. Semmelrock, T. Ross-Hellauer, S. Kopeinik, D. Theiler, A. Haberl, S. Thalmann, and D. Kowald, "Reproducibility in machine learning-based research: Overview, barriers and drivers," arXiv:2406.14325, 2024 (aceptado en *AI Magazine*).

> **Nota de verificación pendiente (regla "no inventar referencias" de `AGENTS.md`):** las referencias [14]–[22] son adiciones de D-F7-007, citadas de memoria por ser trabajos ampliamente reconocidos en la literatura de aprendizaje automático; sus datos bibliográficos (volumen, número, páginas exactas) **deben verificarse contra la fuente original** (DOI o buscador bibliográfico institucional) antes de incluirlas en la versión final de grado. Las referencias [23]–[33] son adiciones de D-F7-008/010, localizadas y contrastadas mediante búsqueda web en esta sesión (título, autores, venue, año y DOI/arXiv ID confirmados contra al menos una fuente: DOAJ, MDPI, Springer, IEEE o arXiv), lo que las hace más confiables que [14]–[22] pero **tampoco han sido verificadas por un humano del equipo** contra el PDF original. [30] y [33] son además *preprints* de arXiv: [33] está aceptado en *AI Magazine* pero no publicado en versión final; [30] no tiene venue de publicación confirmado al momento de esta revisión. Todas las referencias [14]–[33] permanecen `PENDING_EVIDENCE` en `ops/traceability.csv` hasta verificación formal antes de la versión de grado.
