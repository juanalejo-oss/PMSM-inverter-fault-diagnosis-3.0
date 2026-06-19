---
title: "Detección de fallas en sistemas de accionamiento con variadores de frecuencia y motores PMSM mediante aprendizaje automático"
author: "Juan Pablo Alejo Lima"
programa: "Maestría en Automatización"
institucion: "Universidad del Valle"
director: "Dr. Gabriel Eduardo Mejía Ruiz"
fecha: "2025"
---

# Detección de fallas en sistemas de accionamiento con variadores de frecuencia y motores PMSM mediante aprendizaje automático

**Trabajo de grado**

**Juan Pablo Alejo Lima**  
Escuela de Ingeniería Eléctrica y Electrónica  
Facultad de Ingeniería  
Santiago de Cali  
2025

---

## Propuesta de trabajo de grado

**Juan Pablo Alejo Lima**  

Documento presentado al Programa de Maestría en Automatización como propuesta de trabajo de grado.

**Director:** Dr. Gabriel Eduardo Mejía Ruiz  

Escuela de Ingeniería Eléctrica y Electrónica  
Facultad de Ingeniería  
Santiago de Cali  
2025

---

# Ficha resumen

| Campo | Información |
|---|---|
| **Título** | Detección de fallas en sistemas de accionamiento con variadores de frecuencia y motores PMSM mediante aprendizaje automático |
| **Área temática o línea de investigación** | Automatización industrial |
| **Modalidad de trabajo de grado** | ☒ En la industria/empresa |
| **Duración del trabajo de grado** | 6 meses |
| **Entidades participantes** | Universidad del Valle |
| **Costo global** | $11.587.912 |
| **Áreas académicas EIEE** | ☒ Sistemas de control y accionamientos; ☒ Sistemas de potencia |
| **Grupo de investigación** | ☒ Control Industrial (GICI) |

### Estudiante

| Campo | Información |
|---|---|
| **Nombre** | Juan Pablo Alejo Lima |
| **Código** | 2502361-7732 |
| **Correo electrónico** | juan.alejo@correounivalle.edu.co |
| **Teléfono** | 3104239531 |

### Director

| Campo | Información |
|---|---|
| **Nombre** | Gabriel Eduardo Mejía Ruiz |
| **Institución** | Universidad del Valle — Control Industrial (GICI) |
| **Correo electrónico** | gabriel.mejia.ruiz@correounivalle.edu.co |

---

# 1. Introducción

La creciente demanda de eficiencia energética, flexibilidad operativa y automatización ha impulsado la adopción de sistemas de accionamiento eléctricos en una amplia variedad de procesos industriales. Dentro de estos sistemas, la combinación de variadores de frecuencia y motores síncronos de imanes permanentes (PMSM) se ha consolidado como una solución tecnológica de alto desempeño debido a su capacidad para ofrecer eficiencia y una respuesta dinámica adecuada para aplicaciones industriales modernas.

Sin embargo, la operación continua de estos sistemas los expone a diferentes mecanismos de degradación y falla que pueden afectar tanto al convertidor electrónico de potencia como a la máquina eléctrica. Fallas en los dispositivos de conmutación, desbalances eléctricos, sobrecalentamientos, degradación de componentes y anomalías en los devanados del motor pueden comprometer la disponibilidad del proceso productivo, incrementar los costos de mantenimiento y reducir la confiabilidad de la operación. En consecuencia, la detección temprana de estas condiciones se ha convertido en una necesidad estratégica para la industria.

Tradicionalmente, las actividades de mantenimiento han estado basadas en enfoques correctivos o preventivos programados, los cuales no siempre permiten identificar oportunamente el desarrollo de una falla. Aunque los sistemas de accionamiento generan continuamente información relacionada con variables eléctricas, térmicas y operativas, gran parte de estos datos no son utilizados de forma sistemática para apoyar procesos de diagnóstico y toma de decisiones. Esta situación limita el aprovechamiento del potencial informativo disponible en los equipos industriales.

Los avances recientes en adquisición de datos, monitoreo de condición e inteligencia artificial han favorecido el desarrollo de estrategias de mantenimiento predictivo basadas en el análisis de datos. En particular, las técnicas de aprendizaje automático supervisado han demostrado una alta capacidad para identificar patrones asociados a estados normales y condiciones de falla, permitiendo construir modelos de diagnóstico capaces de clasificar automáticamente diferentes modos de operación a partir de información proveniente de sensores y sistemas de monitoreo.

A pesar de los avances reportados en la literatura, aún existe la necesidad de fortalecer metodologías orientadas a la detección y clasificación de fallas en sistemas integrados variador–PMSM mediante conjuntos de datos experimentales que representen múltiples condiciones operativas. En este contexto, el presente trabajo propone el desarrollo de un modelo de mantenimiento predictivo basado en técnicas de aprendizaje automático supervisado para la detección y clasificación de fallas en sistemas de accionamiento eléctricos, utilizando un dataset experimental que contiene variables eléctricas y térmicas asociadas a diferentes estados de funcionamiento.

El desarrollo de esta investigación busca aportar una metodología que permita aprovechar la información generada por los sistemas de accionamiento para mejorar los procesos de diagnóstico, contribuir a la implementación de estrategias de mantenimiento predictivo y fortalecer la confiabilidad operativa en aplicaciones industriales.

# 2. Planteamiento del problema

## 2.1. Contextualización

En la actualidad, los variadores de frecuencia son ampliamente utilizados en la industria para el control de motores eléctricos y procesos automatizados. Debido a que estos equipos intervienen directamente en líneas de producción, una falla puede generar paradas no programadas, pérdidas económicas y retrasos operativos [1].

En muchos entornos industriales, el mantenimiento aplicado a los variadores de frecuencia continúa siendo principalmente correctivo, es decir, se actúa únicamente cuando el equipo ya presenta una falla. Esta situación genera alta presión sobre el personal técnico, ya que la prioridad inmediata es restablecer rápidamente la operación de la máquina. Además, en numerosas ocasiones los equipos no cuentan con documentación técnica, respaldos de programación o históricos de fallas, obligando a realizar configuraciones desde cero o ajustes mediante prueba y error para poner nuevamente el sistema en funcionamiento.

A pesar de que los variadores generan continuamente información relacionada con corrientes, tensiones y temperaturas, estos datos generalmente no son aprovechados para prevenir fallas antes de que ocurran. Por esta razón, actualmente existe un creciente interés en implementar estrategias de mantenimiento predictivo basadas en el análisis de datos y técnicas de *machine learning*.

## 2.2. Delimitación

La presente investigación se delimita al análisis y aplicación de técnicas de aprendizaje automático para la detección y diagnóstico de fallas en sistemas de accionamiento basados en motores síncronos de imanes permanentes (PMSM) alimentados mediante variadores de frecuencia. Para ello, se utilizará el conjunto de datos publicado por [2], el cual contiene variables eléctricas y condiciones operativas asociadas a diferentes modos de falla del sistema.

El alcance del trabajo comprende el preprocesamiento de los datos, la selección de variables relevantes, el entrenamiento y evaluación de al menos un modelo de aprendizaje automático supervisado para la identificación de condiciones normales y anómalas de operación. La evaluación se realizará mediante métricas de desempeño obtenidas a partir del conjunto de datos disponible.

La investigación no contempla el desarrollo de un sistema de mantenimiento predictivo implementado en planta industrial, la estimación de vida útil remanente (RUL), la construcción de gemelos digitales ni la integración en tiempo real con equipos físicos. Asimismo, los resultados estarán limitados a las condiciones operativas representadas en el conjunto de datos utilizado para el estudio.

## 2.3. Formulación del problema

Los variadores de frecuencia utilizados en la industria están expuestos a fallas eléctricas y térmicas que pueden generar paradas no programadas, pérdidas económicas y disminución en la confiabilidad de los procesos. Actualmente, en muchos entornos industriales el mantenimiento aplicado a estos equipos continúa siendo principalmente correctivo, actuando únicamente cuando la máquina ya se encuentra detenida.

Además, en numerosas ocasiones los equipos no cuentan con documentación técnica, históricos de fallas o respaldos de programación, obligando al personal técnico a realizar diagnósticos y configuraciones mediante prueba y error para restablecer rápidamente la operación.

Aunque los variadores generan continuamente variables eléctricas y térmicas relacionadas con su funcionamiento, estos datos generalmente no son utilizados para anticipar posibles fallas. Por esta razón, surge la necesidad de implementar modelos de mantenimiento predictivo basados en *machine learning* que permitan analizar el comportamiento operacional del sistema e identificar condiciones anormales antes de una falla crítica.

En este contexto, se utilizará el dataset experimental presentado en el artículo *“Comprehensive Dataset for Fault Detection and Diagnosis in Inverter-Driven Permanent Magnet Synchronous Motor Systems”* para alimentar y entrenar modelos de *machine learning* orientados a la detección y clasificación de fallas en variadores de frecuencia.

Por lo anterior, surge la siguiente pregunta de investigación:

> ¿En qué medida se mejora la confiabilidad operativa en sistemas de accionamiento compuestos por variadores de frecuencia y motores síncronos de imanes permanentes mediante el desarrollo de un algoritmo de aprendizaje automático para la detección de fallas?

# 3. Antecedentes y marco teórico

## 3.1. Marco teórico

### 3.1.1. Sistemas de accionamiento eléctricos

Los sistemas de accionamiento eléctricos son conjuntos electromecánicos diseñados para convertir energía eléctrica en energía mecánica de forma controlada, permitiendo regular variables como velocidad, torque y posición de acuerdo con los requerimientos del proceso industrial. Generalmente, un sistema de accionamiento está conformado por una fuente de alimentación, un convertidor electrónico de potencia, un sistema de control y una máquina eléctrica. Estos sistemas constituyen uno de los elementos fundamentales en procesos de automatización industrial debido a su eficiencia energética, flexibilidad operativa y capacidad de integración con plataformas digitales de supervisión y control.

En el contexto de la Industria 4.0, los accionamientos eléctricos han evolucionado hacia arquitecturas inteligentes capaces de integrar sensores, sistemas de adquisición de datos y algoritmos de diagnóstico para implementar estrategias de mantenimiento predictivo y monitoreo de condición. Según Ramu Krishnan, los accionamientos modernos permiten optimizar el desempeño energético y mejorar la confiabilidad operacional mediante técnicas avanzadas de control y supervisión [3].

### 3.1.2. Motores síncronos de imanes permanentes (PMSM)

Los motores síncronos de imanes permanentes (*Permanent Magnet Synchronous Motors*, PMSM) son máquinas eléctricas que utilizan imanes permanentes instalados en el rotor para generar el flujo magnético requerido para su funcionamiento. Estos motores presentan ventajas significativas frente a otras tecnologías de accionamiento, incluyendo alta eficiencia energética, elevada densidad de potencia, excelente respuesta dinámica y menores requerimientos de mantenimiento.

Debido a estas características, los PMSM son ampliamente utilizados en vehículos eléctricos, sistemas de automatización industrial, robótica, servomecanismos y aplicaciones de alta precisión. El control de los PMSM suele realizarse mediante estrategias vectoriales como el Control Orientado al Campo (*Field Oriented Control*, FOC), permitiendo desacoplar el control del flujo magnético y del torque electromagnético para obtener un comportamiento dinámico similar al de motores de corriente continua [3].

### 3.1.3. Evaluación del desempeño y métricas de eficiencia en accionamientos

La validación de un accionamiento requiere indicadores cuantitativos que reflejen calidad de control y confiabilidad operativa. La línea base considera precisión de torque, estabilidad de velocidad, tiempos de establecimiento y sobreimpulso bajo cambios de referencia y perturbaciones de carga. Además, se cuantifica eficiencia energética mediante potencia eléctrica de entrada y potencia mecánica estimada en el eje, junto con perfiles térmicos y esfuerzo de conmutación.

En consecuencia, la operación del embobinado se evalúa con métricas de tensión de banda, uniformidad de bobina y ocurrencia de defectos relacionados con tracción. Así, la comparación entre configuración obsoleta y sistema modernizado establece mejoras verificables y determina márgenes de seguridad. Por lo tanto, los resultados soportan decisiones de explotación, definen umbrales de mantenimiento y proveen evidencias de desempeño que respaldan la adopción de la plataforma actualizada en escenarios industriales con variabilidad operacional [4].

### 3.1.4. Aprendizaje automático supervisado aplicado al diagnóstico de fallas industriales

El aprendizaje automático supervisado se ha convertido en una de las herramientas más utilizadas para el diagnóstico inteligente de fallas dentro del contexto de la Industria 4.0. Su principio de funcionamiento consiste en entrenar modelos matemáticos mediante conjuntos de datos etiquetados, permitiendo identificar patrones asociados a condiciones normales y estados de falla en sistemas industriales.

En aplicaciones de mantenimiento predictivo, los algoritmos supervisados utilizan variables provenientes de sensores, tales como corrientes, voltajes, vibraciones y temperaturas, para construir modelos capaces de detectar anomalías y clasificar diferentes tipos de fallas. Diversas investigaciones han demostrado que estos métodos permiten mejorar significativamente la precisión de los sistemas de monitoreo de condición y reducir tiempos de inactividad no programados.

Entre los algoritmos supervisados más utilizados se encuentran Random Forest, Support Vector Machine (SVM), XGBoost, K-Nearest Neighbors (KNN) y redes neuronales artificiales. Estos modelos han sido ampliamente implementados debido a su capacidad para manejar grandes volúmenes de datos industriales y aprender relaciones complejas entre variables operativas y condiciones de falla [5].

## 3.2. Antecedentes

En los últimos años, la transformación digital impulsada por la Industria 4.0 ha promovido la integración de tecnologías como Internet de las Cosas (IoT), inteligencia artificial (IA), *Big Data* y sistemas ciberfísicos dentro de los procesos industriales. Estas tecnologías han permitido el desarrollo de estrategias avanzadas de automatización y mantenimiento predictivo orientadas a mejorar la disponibilidad, confiabilidad y eficiencia de los sistemas industriales.

Diversas investigaciones han abordado la aplicación de inteligencia artificial y *machine learning* en entornos industriales con el propósito de automatizar procesos de supervisión, monitoreo y diagnóstico de fallas. En este contexto, [6], en el trabajo *“Tendencias en tecnologías convergentes en la Industria 4.0: una revisión de literatura”*, analizaron la integración de tecnologías emergentes en sistemas industriales inteligentes, destacando la importancia de la automatización avanzada y el análisis de datos para optimizar procesos productivos y estrategias de mantenimiento. Los autores concluyen que el uso de inteligencia artificial y análisis predictivo representa uno de los pilares fundamentales de la Industria 4.0.

De igual manera, investigaciones enfocadas en mantenimiento predictivo han demostrado que el análisis de variables operativas permite identificar comportamientos anormales antes de la ocurrencia de fallas críticas. En el trabajo [7], se implementó un sistema de monitoreo basado en vibraciones para estrategias PHM (*Prognostics and Health Management*), evidenciando que el monitoreo continuo mejora la detección temprana de anomalías en sistemas industriales. Sin embargo, el estudio se enfoca principalmente en variables mecánicas y no integra técnicas avanzadas de clasificación mediante *machine learning*.

En relación con la aplicación de algoritmos inteligentes en mantenimiento industrial, el estudio [8] desarrolló modelos de aprendizaje supervisado para clasificar estados operativos y detectar condiciones anormales en motores de maquinaria agrícola. Los resultados obtenidos mostraron que los algoritmos de *machine learning* permiten mejorar la precisión en la detección de fallas y optimizar las estrategias de mantenimiento. No obstante, el trabajo no aborda motores síncronos de imanes permanentes ni sistemas accionados por variadores de frecuencia.

En el área específica de diagnóstico de fallas en motores eléctricos, diferentes investigaciones han utilizado técnicas de procesamiento de señales para analizar el comportamiento de variables eléctricas y dinámicas. [9], en la investigación *“Diagnóstico de un motor de imanes permanentes por medio del MEF”*, analizaron fallas de apertura de fase en motores síncronos de imanes permanentes mediante el Método de Elementos Finitos (MEF), FFT y análisis transitorio. Los autores lograron identificar alteraciones en las corrientes y armónicos asociados a condiciones anormales del motor. Sin embargo, el estudio no incorpora algoritmos de inteligencia artificial ni modelos predictivos automáticos para clasificación de fallas.

De manera similar, investigaciones recientes han implementado técnicas de *machine learning* y selección de características para mejorar el desempeño de sistemas de diagnóstico inteligente. En el trabajo [10], desarrollado en la Universidad Tecnológica de Pereira, se utilizaron técnicas de entropía multiescala y clasificadores supervisados como SVM, KNN y árboles de decisión para diagnóstico de fallas en rodamientos. Los resultados mostraron mejoras significativas en precisión mediante reducción de dimensionalidad y extracción de características relevantes. No obstante, la investigación se enfocó en rodamientos y no en motores PMSM accionados por variadores de frecuencia.

Por otra parte, el avance de la inteligencia artificial en aplicaciones industriales ha permitido implementar modelos de *deep learning* para clasificación automática y sistemas inteligentes de diagnóstico. En el artículo [11], analizaron diferentes arquitecturas de *deep learning* aplicadas al control de calidad industrial, evidenciando que las redes neuronales profundas permiten automatizar procesos de identificación de defectos con altos niveles de precisión. Aunque la investigación se orienta a visión artificial, constituye un antecedente importante sobre el uso de inteligencia artificial en entornos industriales automatizados.

En el contexto internacional, las investigaciones relacionadas con diagnóstico inteligente de fallas en motores PMSM han incrementado significativamente. El artículo [12] desarrolló un sistema de diagnóstico basado en señales de corriente y algoritmos de *machine learning* para identificar fallas en devanados del estator de motores PMSM. Los autores utilizaron extracción de características y aprendizaje supervisado, alcanzando altos niveles de precisión en clasificación de fallas eléctricas.

Asimismo, el trabajo [13] implementó técnicas de *machine learning* explicable utilizando Random Forest para clasificación multiclase de fallas en motores PMSM accionados por inversores. La investigación obtuvo precisiones cercanas al 99 %, demostrando el potencial de los modelos inteligentes para diagnóstico automático de fallas. Sin embargo, los autores identifican desafíos relacionados con validación industrial, interpretabilidad y detección temprana de anomalías.

Finalmente, el artículo presentó un dataset multicondición orientado al diagnóstico de fallas en sistemas PMSM accionados por variadores de frecuencia [2]. El dataset incluye variables eléctricas y térmicas como corrientes, voltajes y temperaturas, así como diferentes condiciones operativas y tipos de falla. Esta investigación representa una base importante para el desarrollo de modelos de *machine learning* aplicados a mantenimiento predictivo y clasificación inteligente de fallas.

A partir de las investigaciones analizadas, se evidencia que existen importantes avances en mantenimiento predictivo, monitoreo de condición y diagnóstico inteligente de fallas mediante técnicas de *machine learning*. Sin embargo, aún persisten limitaciones relacionadas con clasificación multiclase, interpretabilidad de modelos, validación industrial y aplicación específica en sistemas PMSM accionados por variadores de frecuencia. En el contexto nacional, además, se observa una limitada cantidad de investigaciones enfocadas en mantenimiento predictivo inteligente aplicado a motores PMSM mediante análisis de variables eléctricas y algoritmos de aprendizaje automático.

Por lo anterior, surge la necesidad de desarrollar modelos inteligentes capaces de detectar y clasificar tempranamente fallas en sistemas PMSM alimentados por variadores de frecuencia, integrando técnicas de *machine learning* y análisis de señales eléctricas dentro del contexto de la Industria 4.0 y el mantenimiento predictivo industrial.

# 4. Justificación

Los sistemas de accionamiento compuestos por variadores de frecuencia e inversores de potencia en combinación con motores síncronos de imanes permanentes (PMSM) se han consolidado como una de las soluciones tecnológicas más empleadas en procesos industriales modernos, gracias a su alta eficiencia energética, precisión en el control de velocidad y par, y capacidad de adaptación a distintos perfiles de carga. Su presencia abarca sectores como la manufactura, la industria textil, los sistemas de posicionamiento, la automatización de procesos y la producción en línea continua, entre otros.

No obstante, la operación de estos sistemas no está exenta de fallas: condiciones como circuitos abiertos o cortocircuitos en los interruptores del inversor, sobrecalentamiento de los módulos de potencia y degradación de componentes pasivos pueden presentarse durante la vida útil del equipo, generando paradas no programadas, pérdida de productividad, incremento de los costos de mantenimiento correctivo y deterioro de la confiabilidad operativa de los procesos que dependen de estos accionamientos. Esta realidad evidencia la necesidad de desarrollar métodos que permitan detectar fallas de manera oportuna, con fundamento cuantitativo y con capacidad de integrarse a esquemas modernos de gestión del mantenimiento.

Frente a esta necesidad, las variables eléctricas, térmicas y operativas generadas continuamente por los sistemas variador–PMSM —tales como las corrientes de fase, la tensión del bus de corriente continua, las temperaturas de los módulos semiconductores, la frecuencia de salida y el par estimado— contienen información relevante sobre el estado de salud del sistema, información que se manifiesta en patrones diferenciables entre condiciones de operación normal y condiciones de falla.

Las técnicas de aprendizaje automático ofrecen una alternativa metodológica prometedora para explotar este contenido informativo, ya que permiten procesar datos multivariables de forma simultánea, identificar relaciones no lineales entre variables y construir modelos de clasificación con mayor capacidad de adaptación y generalización que los enfoques convencionales basados exclusivamente en umbrales fijos. En este contexto, el presente trabajo no se limita a la aplicación instrumental de una técnica computacional, sino que busca construir una metodología estructurada para el monitoreo de condición en sistemas de accionamiento: desde la selección y análisis de las variables más discriminantes, pasando por la implementación del algoritmo de detección, hasta la evaluación de su desempeño mediante métricas cuantitativas que permitan valorar su utilidad real para la identificación de fallas.

El proyecto se justifica, además, por su utilidad práctica y su alcance académico. Desde la perspectiva operativa, la detección temprana y automatizada de fallas en sistemas variador–PMSM puede apoyar estrategias de mantenimiento basado en condición, reducir los tiempos de parada no programada y aportar criterios técnicos objetivos para la toma de decisiones por parte de los equipos de mantenimiento e ingeniería. Desde la perspectiva investigativa, integra de manera coherente tres componentes fundamentales: el análisis de un dataset multisensor publicado, validado y disponible públicamente en Zenodo [2], el desarrollo de un algoritmo de aprendizaje automático para clasificación de fallas, y la evaluación cuantitativa de su desempeño bajo condiciones normales y de falla, generando un resultado medible, documentado y replicable por la comunidad académica.

En consecuencia, la propuesta se justifica tanto por su impacto potencial en la confiabilidad operativa de sistemas de accionamiento industrial, como por su valor formativo e investigativo en las áreas de automatización, diagnóstico de fallas y mantenimiento inteligente.

# 5. Objetivos

## Objetivo general

Desarrollar un algoritmo basado en técnicas de aprendizaje automático para la detección de fallas en sistemas de accionamiento compuestos por variadores de frecuencia y motores síncronos de imanes permanentes.

## Objetivos específicos

1. Especificar las variables, condiciones operativas y criterios requeridos para la detección de fallas en sistemas de accionamiento con variadores de frecuencia y motores síncronos de imanes permanentes.
2. Implementar un algoritmo basado en aprendizaje automático para la detección de fallas a partir de las variables seleccionadas del sistema de accionamiento.
3. Evaluar el desempeño diagnóstico de los modelos implementados mediante métricas cuantitativas de clasificación binaria y multiclase, considerando la detección de condiciones normales y modos de falla en términos de *precision*, *recall*, *specificity*, F1-score, matriz de confusión, falsas alarmas y fallas no detectadas.

# 6. Metodología

## Etapa 1. Establecer las condiciones de análisis y procesamiento del dataset

### A1.1. Caracterización del dataset de fallas en sistemas variador–PMSM

Analizar la estructura del dataset publicado por Bacha et al. (2025), identificando las variables eléctricas y térmicas disponibles, las nueve condiciones operativas (F0–F8), la frecuencia de muestreo y las características derivadas asociadas al sistema inversor–motor PMSM.

### A1.2. Clasificación de variables y condiciones operativas

Organizar las variables del dataset en categorías de medición eléctrica, térmica y características calculadas, estableciendo su relación con las condiciones normales y los diferentes modos de falla presentes en el sistema de accionamiento.

### A1.3. Análisis y acondicionamiento de datos

Realizar procesos de limpieza, normalización y verificación de consistencia de los datos, identificando valores atípicos, posibles desbalances entre clases y criterios de partición para entrenamiento y validación de los modelos de aprendizaje automático.

### A1.4. Definición de criterios de evaluación del modelo

Establecer las métricas de desempeño que serán utilizadas para validar los algoritmos de clasificación, incluyendo *accuracy*, *precision*, *recall*, F1-score y matriz de confusión, considerando criterios de confiabilidad aplicables al mantenimiento predictivo industrial.

## Etapa 2. Implementar el modelo de aprendizaje automático para detección de fallas

### A2.1. Selección del modelo de aprendizaje automático

Analizar y seleccionar los algoritmos de aprendizaje automático supervisado más adecuados para la detección y clasificación de fallas en sistemas de accionamiento con variadores de frecuencia y motores PMSM. La selección se realizará considerando las características del conjunto de datos, la capacidad de generalización, la interpretabilidad de los resultados y el desempeño reportado en la literatura para problemas de diagnóstico de fallas. Los modelos candidatos incluirán Random Forest, XGBoost y Máquinas de Vectores de Soporte (SVM), los cuales serán evaluados preliminarmente para determinar su viabilidad en el contexto del proyecto.

### A2.2. Configuración e implementación de los algoritmos de clasificación

Desarrollar modelos de aprendizaje automático supervisado utilizando técnicas como Random Forest, XGBoost y SVM, definiendo hiperparámetros, criterios de entrenamiento y configuraciones de validación.

### A2.3. Entrenamiento y validación de los modelos

Desarrollar el proceso de entrenamiento de los algoritmos mediante la partición del dataset en conjuntos de entrenamiento y prueba, analizando la capacidad del modelo para identificar correctamente las diferentes condiciones operativas y modos de falla del sistema variador–PMSM.

### A2.4. Ajuste y optimización de desempeño

Optimizar los modelos implementados mediante ajuste de hiperparámetros y comparación de resultados, buscando mejorar la precisión de clasificación y reducir errores de identificación entre fallas similares.

## Etapa 3. Evaluar el desempeño del algoritmo para diagnóstico de fallas

### A3.1. Métricas de evaluación para modelos de diagnóstico de fallas

El desempeño será evaluado mediante métricas de clasificación supervisada. Entre estas se consideran la exactitud (*accuracy*), que mide la proporción de predicciones correctas; la precisión (*precision*), que indica la proporción de fallas identificadas correctamente; la sensibilidad o *recall*, que evalúa la capacidad del modelo para detectar fallas reales; la especificidad, que mide la capacidad para reconocer condiciones normales de operación; y el F1-score, que combina precisión y sensibilidad en una sola medida.

Adicionalmente, se empleará la matriz de confusión para analizar el comportamiento de las clasificaciones realizadas y la tasa de falsas alarmas para cuantificar los casos en que una condición normal es identificada erróneamente como una falla. Estas métricas permitirán comparar objetivamente el desempeño de los modelos implementados y determinar su capacidad para apoyar el diagnóstico de fallas en sistemas accionados por variadores de frecuencia.

### A3.2. Ejecución de pruebas y obtención de resultados

Evaluar los modelos desarrollados utilizando las métricas definidas, registrando resultados de precisión, sensibilidad, especificidad y matrices de confusión para cada condición operativa.

### A3.3. Análisis comparativo y validación del algoritmo

Comparar el desempeño de los diferentes algoritmos implementados, identificando el modelo con mejor equilibrio entre precisión, confiabilidad y complejidad computacional para aplicaciones de mantenimiento predictivo.

### A3.4. Documentación técnica y conclusiones del modelo desarrollado

Elaborar el informe técnico con los resultados obtenidos, análisis de desempeño y recomendaciones para futuras implementaciones en sistemas industriales de monitoreo y mantenimiento predictivo basados en aprendizaje automático.

# 7. Cronograma

El cronograma del proyecto se ha estructurado para desarrollarse en un período total de seis (6) meses, distribuidos en tres etapas principales que integran las actividades de análisis, implementación y evaluación del algoritmo de aprendizaje automático para la detección de fallas en sistemas variador–PMSM. Cada etapa contempla una planificación secuencial de actividades técnicas orientadas al cumplimiento de los objetivos específicos planteados y al desarrollo ordenado del proyecto de investigación para así validar el algoritmo mediante métricas de evaluación.

> **Nota de conversión:** el PDF original contiene un diagrama de Gantt semanal entre agosto y marzo. Como el texto extraído no codifica las marcas gráficas de actividad, se conserva la secuencia de etapas y actividades.

| Etapa | Actividad |
|---|---|
| 1 | A1.1. Caracterización del dataset |
| 1 | A1.2. Clasificación de variables y condiciones operativas |
| 1 | A1.3. Análisis y acondicionamiento de datos |
| 1 | A1.4. Definición de criterios de evaluación |
| 2 | A2.1. Selección del modelo de aprendizaje automático |
| 2 | A2.2. Configuración e implementación de algoritmos |
| 2 | A2.3. Entrenamiento y validación de modelos |
| 2 | A2.4. Ajuste y optimización de desempeño |
| 3 | A3.1. Métricas de evaluación |
| 3 | A3.2. Ejecución de pruebas y obtención de resultados |
| 3 | A3.3. Análisis comparativo y validación |
| 3 | A3.4. Documentación técnica y conclusiones |

# 8. Presupuesto

El presupuesto del proyecto contempla los recursos humanos, materiales, informáticos y logísticos necesarios para el desarrollo de las actividades propuestas. En la categoría de recursos humanos se incluyen los honorarios correspondientes al estudiante de maestría, encargado de la ejecución técnica del proyecto, y al director de tesis, responsable de la orientación académica y supervisión metodológica.

| Ítem | Descripción | Valor unitario (COP) | Valor total (COP) | Costo estudiante (COP) | Costo Universidad (COP) |
|---|---|---:|---:|---:|---:|
| Recursos humanos | Estudiante de Maestría | 480.000 | 4.800.000 | 4.800.000 | — |
| Recursos humanos | Director de tesis | 76.333 | 5.037.912 | — | 5.037.912 |
| Recursos materiales | Equipo de cómputo | Especie | Especie | Especie | — |
| Recursos materiales | Licencia Office 365 | Especie | Especie | Especie | — |
| Recursos de información | Bases de datos / Biblioteca | 650.000 | 1.300.000 | — | 1.300.000 |
| **Total** |  |  | **11.587.912** | **5.250.000** | **6.337.912** |

# Referencias

[1] W. Deng, Q. Zhong, Y. Liu, F. Xi, and J. Chen, “Common-mode voltage suppression strategy for matrix converter–permanent magnet synchronous motor systems,” *Electric Machines & Control*, vol. 25, no. 11, pp. 122–129, 2021.

[2] A. Bacha et al., “Comprehensive dataset for fault detection and diagnosis in inverter-driven permanent magnet synchronous motor systems,” *Data in Brief*, vol. 58, p. 111295, 2025.

[3] R. Krishnan, *Permanent Magnet Synchronous and Brushless DC Motor Drives*. CRC Press, 2017.

[4] J. D. Sierra Riaño and M. Otalora León, “Sistema de monitoreo de vibraciones por medio de modelos de mantenimiento predictivo 4.0 PHM y sistemas inerciales con el propósito de diagnosticar el estado y salud de activos,” 2023.

[5] S. Hanifi, B. Alkali, G. Lindsay, M. Waters, and D. McGlinchey, “Advancements in predictive maintenance modelling for industrial electrical motors: Integrating machine learning and sensor technologies,” *Measurement: Sensors*, vol. 38, p. 101473, 2025.

[6] J. J. Rueda et al., “Tendencias en tecnologías convergentes en la industria 4.0: una revisión de literatura,” *Revista ION*, vol. 36, no. 2, pp. 45–60, 2023.

[7] Universidad Tecnológica Centroamericana, “Sistema de monitoreo de vibraciones para motores eléctricos orientado al mantenimiento predictivo,” 2021. Accedido: 2026-05-28.

[8] C. N. Mafla-Yépez, C. F. Morales-Bayetero, E. P. Hernández-Rueda, and I. B. Benavides-Cevallos, “Vehicle maintenance management based on machine learning in agricultural tractor engines,” *DYNA*, vol. 90, no. 225, pp. 22–28, 2023.

[9] J. G. Osorio-Cucalón and S. L. Ramírez-Perdomo, “Diagnóstico de un motor de imanes permanentes por medio del MEF,” *Ingeniería y Desarrollo*, vol. 34, no. 1, pp. 165–183, 2016.

[10] J. C. Mejía-Hernández, J. D. Echeverry-Correa, and H. F. Quintero-Riaza, “Use of multiscale permutation entropy feature selection and supervised classifiers for bearing failures diagnosis,” *Scientia et Technica*, vol. 26, no. 4, pp. 443–448, 2021.

[11] L. E. A. Pico, O. J. A. Marroquín, and P. A. D. Lozano, “Aplicación de deep learning para la identificación de defectos superficiales utilizados en control de calidad de manufactura y producción industrial,” *Ingeniería*, vol. 28, no. 1, p. e18934, 2023.

[12] P. Pietrzak and M. Wolkiewicz, “Machine learning-based stator current data-driven PMSM stator winding fault diagnosis,” *Sensors*, vol. 22, no. 24, p. 9668, 2022.

[13] A. Vahedi and P. Azar, “Explainable machine learning for multiclass fault diagnosis in inverter-driven permanent magnet synchronous motors,” in *2025 5th International Conference on Electrical Machines and Drives (ICEMD)*, Tehran, Iran, IEEE, 2025.
