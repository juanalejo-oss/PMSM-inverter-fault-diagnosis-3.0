# Instrucciones para el Claude de VS Code — Revisión del Prof. Gabriel (v3)

**Cómo usar este archivo**
1. Copia `PROTOCOLO_V3.md` en la raíz del repositorio antes de empezar.
2. Pega en el Claude de VS Code **un bloque a la vez**, en orden: V0, V1, V2, …, V10.
3. Cada bloque termina con un `RESUMEN_Vx.md`. **No pases al siguiente sin revisarlo.** Si algo sale distinto de lo esperado, detente y consúltalo.
4. Las reglas generales están repetidas al inicio de cada bloque a propósito: cada bloque debe poder pegarse solo.

---

## V0 — Rama, entorno y registro del protocolo

```
Tarea V0 de la revisión del Prof. Gabriel Mejía. No ejecutes ningún análisis en esta tarea.

1. Crea y cámbiate a la rama `rev-gm2`.
2. Mueve el archivo PROTOCOLO_V3.md de la raíz a `ops/protocolo_v3.md`. No cambies su contenido.
3. Calcula el hash SHA-256 de `ops/protocolo_v3.md`.
4. Guarda el entorno exacto: `pip freeze > requirements-lock.txt`. Crea `outputs/v3/ENTORNO.md` con la versión de Python, el sistema operativo y la fecha.
5. Agrega al final de `ops/decision_log.md` una sección nueva "Revisión GM-2 (diciembre 2026)" con la entrada D-V3-000: protocolo v3 congelado, fecha y hora, hash SHA-256, y la frase: "Ningún análisis de V2–V10 se ejecutó antes de este registro."
6. Agrega también una tabla "Historial de aperturas del bloque de prueba" con las aperturas conocidas de versiones anteriores, reconstruidas desde el decision_log, los commits y outputs/RESUMEN_CAMBIOS_GM.md: fecha, versión, qué se miró. Si no puedes fechar alguna, escribe "fecha no determinable".
7. Lee completo `ops/protocolo_v3.md`. Si encuentras algo que no se pueda implementar con el código o los datos actuales, NO lo cambies: escríbeme la lista de problemas.
8. Commit "V0: protocolo v3 congelado (revisión Prof. Gabriel)" y push de la rama.

Muéstrame el hash, la tabla de aperturas y la lista de problemas (si hay).
```

---

## V1 — Datos y procedencia (R4–R7, R9, D6–D10, FIG3–FIG5)

```
Tarea V1 de la revisión del Prof. Gabriel. Sigue `ops/protocolo_v3.md` (secciones 1, 4.1 y 11).

REGLAS: rama rev-gm2; salidas en outputs/v3/; no modificar raw_data/ ni outputs/ anteriores; NO entrenar ni evaluar modelos; no inventar valores (lo desconocido se escribe "no disponible"); cada decisión va al decision_log como D-V3-xxx.

PASO 1. Ingesta (src/ingest_raw.py)
- Lee los 9 archivos: raw_data/normal_operation/NORMAL_OP.csv y los 8 de raw_data/fault_scenarios/. Formato de línea: `HH:MM:SS.mmm -> v1 v2 v3 v4 v5 v6 v7 v8`. Columnas en orden: Ia, Ib, VDC, IDC, T1, T2, T3, VD. Verifica el orden comparando con raw_data/dataset_CSV.csv.
- Clase según metadata/fault_definitions.csv (columna source_file).
- Metadatos (nunca predictores): source_file, run_id (= nombre del archivo; una corrida por archivo; NO crear corridas artificiales), row_id (línea original), timestamp_raw, t_s (segundos desde la primera lectura de la corrida; contemplar paso por medianoche), dt_s, y banderas: dt_nulo, dt_negativo, discontinuidad (dt > 0,3 s).
- Líneas no interpretables → outputs/v3/tables/v1_filas_no_interpretables.csv (archivo, línea, contenido, motivo).
- Correspondencia por clase con dataset_CSV.csv (filas, orden, valores, primeras diferencias) → v1_correspondencia_por_clase.csv.
- Manifiesto de originales (SHA-256, tamaño, líneas) → v1_manifiesto_archivos.csv. Anota el DOI 10.5281/zenodo.14482932 e indica si puedes verificar la versión.
- Lista de predictores permitidos en src/config_v3.py.
- Dataset canónico: data/processed/dataset_v3.csv, SIN Temp_Diff_Max ni variables con estadísticas globales.

PASO 2. Calidad temporal (protocolo 4.1, R6)
- Por corrida: n, duración, mediana y percentiles 5/95 de dt, dt mínimo y máximo, número de dt nulos, negativos y discontinuidades, frecuencia efectiva = 1/mediana(dt) → v1_calidad_temporal.csv.
- Confirma o corrige lo que encontró el profesor en HB1_OVER_TEMP.csv: 854 registros, 817 timestamps distintos, 37 intervalos nulos, máximo 3,921 s.
- Revisa code/dataAcq.cpp (lecturas secuenciales, envío serial, delay(100)) y anota si el timestamp es del monitor serial o de un reloj del dispositivo, y qué no se puede confirmar.
- Política: no interpolar ni inventar timestamps; las filas se conservan con bandera.

PASO 3. Duplicados (R7, D8)
- Reporta una por una las 17 filas que eliminaba src/build_dataset.py: clase, archivo, row_id, timestamp, valores y fila con la que coincidían → v1_duplicados_previos.csv.
- Política nueva: duplicado de REGISTRO = mismo run_id + mismo timestamp_raw + mismos 8 valores. Las lecturas iguales en instantes distintos se conservan.
- Reporta las filas eliminadas por clase con la política nueva y compara con 10 892 (original) y 10 875 (política vieja).
- Reemplaza la aserción vieja por: "no hay row_id repetidos dentro de un run_id".

PASO 4. Diccionario de sensores (R9, D6)
- Corrige metadata/sensor_specs.csv: en code/dataAcq.cpp la octava señal es Driver_voltage (pin 7), no "tensión diferencial". Revisa los demás pines y nombres y anota discrepancias.
- Crea docs/diccionario_datos.md: por variable, nombre en el código, pin, sensor, ubicación, rango observado, resolución (ADC de 10 bits: 1024 niveles, códigos 0–1023), unidad (cuentas ADC), polaridad (NTC inverso), función de transferencia y calibración. Sin inventar V_ref ni calibraciones.
- Anota que code/data_conversion_script_v4.py calcula una potencia AC con hipótesis bifásica y que no se usa en este trabajo.

PASO 5. Auditoría descriptiva global (D9, D10, FIG3–FIG5)
Es auditoría de integridad, no selección de variables: márcalo así en nombres de archivo y en el decision_log.
- Por clase y variable: N, media, desviación estándar, mediana, IQR, MAD, percentiles 1/5/95/99, mín, máx, saturados (0 o 1023), repetidos consecutivos; atípicos marcados con > 3,5 MAD, sin eliminarlos → v1_descriptivos_por_clase.csv.
- Por variable: varianza intraclase frente a varianza entre clases → v1_variacion_intra_entre.csv. Sin p-valores.
- Figuras en PDF vectorial y PNG, en español, fuente ≥ 10 pt, en outputs/v3/figures/:
  - v1_series_temporales: 8 señales × 9 clases, eje x = t_s, escala y común por señal, sin interpolar.
  - v1_perfiles_termicos: T1–T3 contra t_s en las 9 corridas, con inicio y fin marcados.
  - v1_distribuciones_por_clase: boxplots o ECDF de las 8 variables por clase.
  - v1_cronologia_corridas: una barra por corrida con hora de inicio y fin, duración y número de muestras.

PASO 6. Pruebas (tests/test_ingesta_v3.py, pytest)
- Filas por clase = reporte de correspondencia; hashes de raw_data/ sin cambios; ningún metadato en la lista de predictores; dataset_v3.csv sin Temp_Diff_Max; sin row_id repetidos por run_id; t_s no decreciente por corrida salvo filas con bandera.
- Ejecuta pytest y guarda la salida en outputs/v3/tests_v1.txt.

PASO 7. Cierre
- outputs/v3/RESUMEN_V1.md en español: hashes, filas por clase (antes y después), calidad temporal, lo confirmado y lo no confirmado sobre timestamps y sensores, archivos generados, resultado de pruebas. Incluye las tablas principales en Markdown.
- Commit "V1: dataset con procedencia temporal (revisión Prof. Gabriel)" y push.

Muéstrame RESUMEN_V1.md.
```

---

## V2 — Particiones y dependencia temporal (R8, R15, D17–D19, D21)

```
Tarea V2 de la revisión del Prof. Gabriel. Sigue `ops/protocolo_v3.md` (secciones 3 y 7.1–7.2).

REGLAS: rama rev-gm2; salidas en outputs/v3/; NO abrir el bloque de prueba para nada que no sea contar filas; no elegir nada por desempeño de clasificación; decisiones al decision_log (D-V3-xxx).

PASO 1. Bloque de prueba
- Para cada corrida, el último 20 % de filas de dataset_v3.csv es el bloque de prueba. Reporta, por clase, cuántas de esas filas coinciden por row_id con el bloque de prueba de la versión anterior (reconstruye el split anterior con su código original) → v2_coincidencia_prueba_anterior.csv.

PASO 2. ACF en desarrollo (protocolo 7.1)
- Desarrollo provisional = filas anteriores al bloque de prueba (sin restar todavía la brecha).
- Para los 8 canales en cada clase: ρ(h), h = 1…200, estimador sesgado estándar. Usa t_s y las banderas de V1: reporta si hay discontinuidades dentro del tramo.
- Tabla v2_acf_resumen.csv: clase, canal, ρ(1), ρ(25), ρ(50), ρ(100), primer h con |ρ| < 1/e o "no alcanzado", pendiente lineal por corrida.
- Figura v2_acf_curvas (PDF y PNG): curvas ACF por canal, un panel por clase, con líneas en 1/e y en h = 25, 50 y 100.
- Compara con la función vieja estimate_autocorrelation_and_neff() y deja explícito que devolvía 50 aunque no se alcanzara la decorrelación (tope censurado).

PASO 3. Elegir G con la regla del protocolo 3.3
- Aplica la regla exactamente como está escrita. Reporta para cada candidato (25, 50, 100): si cumple la decorrelación, en qué canales y clases no, y el soporte del entrenamiento del pliegue 1 por clase → v2_eleccion_gap.csv.
- Registra el G elegido y por qué en el decision_log. Si se aplica el caso "no alcanzado", escríbelo tal cual.

PASO 4. Manifiesto de particiones (protocolo 3.2)
- Construye los 3 pliegues hacia adelante y el bloque de prueba con el G elegido.
- outputs/v3/manifiesto_particiones.csv con run_id, row_id, clase, partición (train / gap / val / test / dev_gap) y pliegue (1, 2, 3 o "final"). Guarda su SHA-256.
- Tabla v2_tamanos_particiones.csv por clase y pliegue, verificando que la suma cuadra con el total por clase.
- Aserciones (en tests/test_particiones_v3.py): ningún row_id en dos particiones del mismo pliegue; validación siempre posterior al entrenamiento en t_s; la brecha tiene exactamente G filas; el bloque de prueba es idéntico en todos los pliegues; las sumas cuadran.

PASO 5. Tamaño efectivo (protocolo 7.2)
- Por canal, clase y partición del pliegue 3 y del bloque de prueba: N bruto, N_ef con la fórmula del protocolo, N_ef AR(1) como comparación, y número de corridas (= 1) → v2_tamano_efectivo.csv.
- Elimina N_EFFECTIVE_MIN = 80 del código nuevo. Si se conserva en algún texto, se llama "soporte bruto orientativo".

PASO 6. Sensibilidad descriptiva a G (sin modelos todavía)
- Para G ∈ {25, 50, 100}: filas descartadas por clase y porcentaje del total, y si la configuración es viable según el protocolo → v2_sensibilidad_gap_soporte.csv. (La sensibilidad del desempeño a G se calcula en V4, solo en desarrollo.)

PASO 7. Cierre
- Ejecuta pytest (todas las pruebas) → outputs/v3/tests_v2.txt.
- outputs/v3/RESUMEN_V2.md con: G elegido y justificación, tabla ACF resumida, tamaños por clase y pliegue, N efectivo, coincidencia con la prueba anterior y hash del manifiesto.
- Commit "V2: particiones anidadas y dependencia temporal" y push.

Muéstrame RESUMEN_V2.md.
```

---

## V3 — Variables (R4, D12–D15)

```
Tarea V3 de la revisión del Prof. Gabriel. Sigue `ops/protocolo_v3.md` (sección 4).

REGLAS: rama rev-gm2; salidas en outputs/v3/; no abrir el bloque de prueba; todo transformador con parámetros se ajusta SOLO con el entrenamiento del pliegue correspondiente; decisiones al decision_log.

1. Crea src/features_v3.py con transformadores compatibles con scikit-learn (fit/transform) para todos los conjuntos de la tabla 4.2 del protocolo: S_RAW, S_ELEC, S_CORR, S_BUS, S_TABS, S_T1, S_T2, S_T3, S_TREL, S_ELEC_TREL, S_HIST, S_CTRL, S_WIN_L (L = 5, 10, 20) y S_FASE.
2. Temp_Diff_Max (solo en S_HIST): T_ref = máximo de las medianas de T1, T2 y T3 en F0 del entrenamiento; Temp_Diff_Max = T_ref − min(T1, T2, T3), en cuentas ADC. Verifica el signo: con NTC inverso, el sensor más caliente es el de MENOR cuenta. Escribe la ecuación en un comentario y en el decision_log.
3. Ventanas causales (protocolo 4.3): media, desviación estándar, rango y diferencia con la lectura anterior, solo con el pasado; calculadas dentro de cada segmento de partición; se descartan las primeras L−1 filas de cada segmento; ninguna ventana cruza una discontinuidad marcada en V1. Reporta por clase y pliegue cuántas filas se pierden.
4. S_FASE (protocolo 4.4): offsets = mediana de F0 en entrenamiento; Ic_est = −(Ia_c + Ib_c); iα = Ia_c; iβ = (Ia_c + 2·Ib_c)/√3. Declara los supuestos en un comentario y en el decision_log.
5. Serializa junto a cada transformador sus constantes, la lista y el orden de entradas y salidas y sus unidades.
6. Pruebas (tests/test_features_v3.py):
   - alterar artificialmente filas de validación o prueba NO cambia ningún parámetro ajustado;
   - alterar filas FUTURAS de una corrida NO cambia las variables de ventana de una fila anterior (causalidad);
   - las variables calculadas en entrenamiento e inferencia son idénticas para las mismas filas;
   - ningún metadato entra como predictor salvo t_s en S_CTRL, marcado como control negativo;
   - ninguna ventana cruza una discontinuidad ni un límite de partición.
7. Ejecuta pytest → outputs/v3/tests_v3.txt. Escribe outputs/v3/RESUMEN_V3.md (conjuntos, ecuaciones, filas perdidas por ventana) y haz commit "V3: variables con ajuste solo en entrenamiento" y push.

Muéstrame RESUMEN_V3.md.
```

---

## V4 — Referencias, modelos y selección (R11, R16, D21–D28)

```
Tarea V4 de la revisión del Prof. Gabriel. Sigue `ops/protocolo_v3.md` (secciones 2, 5 y 6). Es la tarea más larga.

REGLAS: rama rev-gm2; salidas en outputs/v3/; el bloque de prueba NO se usa en esta tarea para nada; toda elección usa el promedio de los 3 pliegues de desarrollo; semilla 42 salvo donde el protocolo diga otra cosa; decisiones al decision_log.

1. Referencias B0–B4 exactamente como en la tabla 5.1. B1 es la heurística histórica sin cambios (copia la lógica de fit_baseline_fisico / predict_baseline_fisico). B2: implementa la regla por ventanas L = 10 y ajusta sus percentiles con la regla de umbral empírico (FAR ≤ 5 %) en la calibración del pliegue 3. Documenta cada regla con su ecuación, dirección de desigualdad, precedencia y tratamiento de casos ambiguos en docs/referencias_v3.md. Llama "heurísticas" a B1 y B2.
2. Ponderación de clases: tabla de w_c por clase y pliegue, verificando Σ n_c·w_c = N_train → v4_pesos_clase.csv. Pásala SOLO como sample_weight.
3. Búsqueda en rejilla de la tabla 5.2 (LR, RF, HGB con early_stopping=False, SVM RBF), con S_RAW, para la tarea T3. Para cada configuración y pliegue guarda: macro-F1 (T3), macro-F1 (T2), FAR y recall de muestras de falla (T1) con política P1, tiempo de entrenamiento y tamaño del modelo → v4_busqueda_completa.csv. Para HGB, guarda n_iter_ y confirma que no hubo partición interna.
4. Aplica la regla de selección 5.3 EXACTAMENTE como está escrita. Registra en el decision_log la configuración elegida, la segunda y si se cumplió la restricción (FAR ≤ 10 % y recall ≥ 0,95). Si ninguna la cumple, declarar que la restricción no se cumplió.
5. Comparaciones en desarrollo, con la configuración elegida de cada familia de modelos:
   - con y sin ponderación de clases → v4_ponderacion.csv;
   - conjuntos de variables S_RAW, S_WIN_5/10/20, S_FASE, S_ELEC_TREL → v4_conjuntos_variables.csv (solo informativo: el principal sigue siendo S_RAW, protocolo 4.2);
   - sensibilidad a G ∈ {25, 50, 100}: rehaz los pliegues para cada G (solo en desarrollo) y reporta macro-F1 y FAR de los dos mejores modelos y de B3, con tamaños y pérdida de soporte → v4_sensibilidad_gap.csv;
   - persistencia k ∈ {1, 3, 5}: FAR, recall y latencia (k−1)/f_s; elige k según la regla: menor k con FAR ≤ 5 % en el promedio de pliegues; si ninguno, k = 5 y se declara → v4_persistencia.csv.
6. Tareas T1, T2, T4 y T5: entrena y evalúa en desarrollo el modelo seleccionado (misma configuración) y las referencias aplicables a cada tarea → v4_tareas_desarrollo.csv.
7. Detectores de una clase (protocolo 5.4) y umbral empírico (protocolo 6.2): ajuste con F0 del entrenamiento del pliegue 3; calibración con F0 de la validación del pliegue 3; guarda t a precisión completa, N0, m y número de empates → v4_umbrales.csv. Aserción: FAR en calibración ≤ 5 %.
8. Modelos finales: entrena con el entrenamiento del pliegue 3 el modelo seleccionado, su competidor principal, las referencias y los detectores. Guárdalos con joblib en outputs/v3/models/ con sus hashes. Variabilidad algorítmica: 10 semillas {0…9} para el seleccionado y el competidor, en desarrollo → v4_semillas.csv.
9. Pruebas (tests/test_modelos_v3.py): ningún row_id de prueba usado en ningún fit, calibración ni selección (verificar con el manifiesto); el umbral empírico cumple FAR ≤ 5 % en calibración, también con empates artificiales; sample_weight correcto y sin doble ponderación; parada temprana de HGB desactivada.
10. Ejecuta pytest → outputs/v3/tests_v4.txt. outputs/v3/RESUMEN_V4.md con: configuración elegida, la tabla de la búsqueda resumida (los 5 mejores de cada familia), el cumplimiento de la restricción, ponderación, conjuntos de variables, sensibilidad a G, persistencia y umbrales. Commit "V4: referencias, búsqueda acotada y selección en desarrollo" y push.

IMPORTANTE: después de este commit, los modelos quedan CONGELADOS. Registra en el decision_log "D-V3-xxx: modelos, umbrales y configuraciones congelados antes de abrir el bloque de prueba", con el hash de outputs/v3/models/ y del manifiesto.

Muéstrame RESUMEN_V4.md.
```

---

## V5 — Apertura única del bloque de prueba y métricas (R2, R13, D20, D29–D31, D41)

```
Tarea V5 de la revisión del Prof. Gabriel. Sigue `ops/protocolo_v3.md` (secciones 3.1, 6, 7.3 y 8).

REGLAS: rama rev-gm2; NADA de lo congelado en V4 se modifica; el bloque de prueba se abre UNA vez; ningún resultado de esta tarea puede usarse para cambiar modelos, umbrales, variables ni G.

1. Antes de abrir: registra en la tabla "Historial de aperturas del bloque de prueba" del decision_log la fecha y hora, el commit actual y los hashes del manifiesto y de los modelos. Motivo: "reevaluación exploratoria v3".
2. Predice sobre el bloque de prueba con todos los modelos, referencias y detectores congelados, con las políticas P1 y P2 (y la persistencia k elegida en V4 como variante). Guarda las predicciones y los scores por row_id, modelo y política en outputs/v3/predicciones/ (CSV), a precisión completa.
3. Desde esas predicciones calcula TODO lo de la sección 8, para validación del pliegue 3 y bloque de prueba, tareas T1–T5:
   - matrices de confusión absolutas y normalizadas por fila;
   - por clase: soporte, TP, FP, FN, TN, precisión, recall, especificidad, F1;
   - T1: TP, FP, FN, TN, precisión, recall, especificidad, FAR, FNR, F1;
   - macro-F1 y balanced accuracy;
   - denominador nulo → NaN con bandera.
   Guarda en outputs/v3/tables/v5_*.csv.
4. Verificación de consistencia: recalcula cada métrica desde la matriz de confusión y compárala con la tabla; verifica que las filas de cada matriz suman el soporte. Ejemplo que el profesor encontró: recall F0 = 758/839 = 0,903456 se reportó como 0,904. Asegúrate de que el redondeo se haga en un solo lugar.
5. Eventos (sección 8): rachas de falsas alarmas en F0 (número, longitud mediana y máxima, fracción de tiempo usando t_s) y rachas de fallas no detectadas, con y sin persistencia → v5_rachas.csv. Escribe "no evaluable" para la latencia de detección.
6. Descomposición de errores en detección, familia y localización, por clase → v5_descomposicion_errores.csv. Figura v5_errores_en_el_tiempo (PDF y PNG): para F0, F1 y F2, la clase predicha a lo largo de t_s junto con Ia, Ib y T1–T3.
7. Incertidumbre condicional intra-corrida (sección 7.3): bootstrap por bloques móviles en el bloque de prueba, con la longitud de bloque de la ACF del indicador de error por clase, B = 1000; omitir intervalos de clases con menos de 10 bloques → v5_bootstrap.csv. Variabilidad entre semillas en el bloque de prueba para el seleccionado y su competidor → v5_semillas.csv.
8. Deriva (sección 6.3): histogramas o ECDF de scores de F0 y de T1–T3, Ia, Ib por bloque; diferencias de medianas, de IQR y distancia de Wasserstein → v5_deriva.csv y figura v5_deriva. Curvas ROC y PR con AUC, Brier y diagrama de confiabilidad → figura v5_roc_pr.
9. Pruebas (tests/test_metricas_v3.py): métricas recalculadas desde matrices coinciden; las predicciones del bloque de prueba vienen de modelos con el hash congelado en V4; las tablas se generan desde los archivos de predicciones.
10. outputs/v3/RESUMEN_V5.md con todas las tablas principales (validación y prueba lado a lado) en Markdown, llamando a la prueba "reevaluación exploratoria del bloque final". Commit "V5: reevaluación exploratoria del bloque final" y push.

Muéstrame RESUMEN_V5.md.
```

---

## V6 — Ablación y confusión térmica (R3, R18, D11, D36, D37)

```
Tarea V6 de la revisión del Prof. Gabriel. Sigue `ops/protocolo_v3.md` (sección 9).

REGLAS: registra esta evaluación en el historial de aperturas del bloque de prueba (decision_log) antes de ejecutarla; rama rev-gm2; mismo modelo y configuración congelados en V4 (solo se reentrena cambiando el conjunto de variables, con los mismos hiperparámetros y semilla); mismas particiones; política P1; el bloque de prueba solo se reporta como exploratorio.

1. Ablación con los 12 conjuntos de la sección 9 (incluye S_CTRL como control negativo) en las tareas T1–T5. Para cada conjunto y tarea: métricas completas de la sección 8, incluidas F0 y FAR, en desarrollo (promedio de pliegues y pliegue 3) y en el bloque de prueba → v6_ablacion.csv. Matrices de confusión por configuración → v6_matrices/.
2. Tabla resumen por FAMILIA (Normal, OC, SC, Térmica) y por subproblema (T4 = F0–F5, T5 = F6–F8) → v6_ablacion_por_familia.csv. Responde explícitamente: ¿cuánto del desempeño en F1–F5 se conserva sin variables térmicas?
3. Importancia por permutación agrupada por familia (corrientes, bus, térmicas), 30 repeticiones, macro-F1, en la validación del pliegue 3; variante simple y variante por bloques → v6_importancia.csv (media y desviación estándar).
4. Historia térmica por corrida: valor inicial y final, pendiente y pausas de T1–T3 usando t_s → v6_historia_termica.csv; figura v6_historia_termica.
5. Control negativo: si S_CTRL (solo t_s) alcanza un desempeño alto, documéntalo como evidencia de confusión de sesión, no como resultado.
6. RESUMEN_V6.md con las tablas principales y una sección "Qué se puede y qué no se puede concluir", sin afirmar causalidad. Commit "V6: ablación ampliada y controles de confusión" y push.

Muéstrame RESUMEN_V6.md.
```

---

## V7 — Detectores de una clase (R14, D32, D33)

```
Tarea V7 de la revisión del Prof. Gabriel. Sigue `ops/protocolo_v3.md` (secciones 5.4 y 6.2).

0. Registra esta evaluación en el historial de aperturas del bloque de prueba (decision_log).
1. Con los detectores congelados en V4: reporta, en la validación del pliegue 3 y en el bloque de prueba, FAR, recall de muestras de falla por CLASE y por FAMILIA, y los umbrales numéricos, N0, m y empates → v7_detectores.csv.
2. Compara con la misma tarea T1 y los modelos supervisados, indicando explícitamente que los detectores no usan etiquetas de falla → v7_comparacion_T1.csv.
3. Reporta la versión anterior de PCA (dos límites con OR) solo como referencia histórica y muestra su FAR conjunta real en calibración.
4. Documenta en docs/detectores_v3.md: entradas, escalador, parámetros, orientación de score_samples / decision_function, ecuaciones de T² y Q, número de componentes y varianza explicada. Aclara que ν no impone la FAR de prueba.
5. RESUMEN_V7.md, commit "V7: detectores de una clase con calibración común" y push.

Muéstrame RESUMEN_V7.md.
```

---

## V8 — Umbral y deriva (R12, D34, D35, D40)

```
Tarea V8 de la revisión del Prof. Gabriel. Sigue `ops/protocolo_v3.md` (sección 6).

0. Registra esta evaluación en el historial de aperturas del bloque de prueba (decision_log).
1. Tabla de las dos políticas P1 y P2 para los modelos supervisados, en la validación del pliegue 3 y en el bloque de prueba: umbral t (precisión completa), operador (>), N0, m, empates, FAR, recall, precisión, FNR → v8_politicas.csv. Si P2 no mantiene FAR ≤ 5 % fuera de la calibración, dilo explícitamente: "el objetivo de FAR no se alcanzó fuera de calibración".
2. Distribución de s = 1 − P(F0) por clase y bloque (figura v8_scores) y punto operativo de P1 y P2 sobre las curvas ROC y FAR–recall (figura v8_puntos_operativos).
3. Pruebas unitarias del umbral con empates artificiales (tests/test_umbral_v3.py).
4. RESUMEN_V8.md, commit "V8: umbral empírico y deriva de scores" y push.

Muéstrame RESUMEN_V8.md.
```

---

## V9 — Sensibilidad a perturbaciones sintéticas (R17, D38, D39)

```
Tarea V9 de la revisión del Prof. Gabriel. Sigue `ops/protocolo_v3.md` (sección 10).

REGLAS: registra esta evaluación en el historial de aperturas del bloque de prueba (decision_log) antes de ejecutarla; modelos congelados, sin reentrenar; estadísticas de escala solo de entrenamiento; derivadas recalculadas después de perturbar; recorte a [0, 1023] con conteo de saturaciones; semillas fijas y registradas.

1. Ejecuta los 7 escenarios de la tabla 10 con sus niveles y realizaciones, sobre la validación del pliegue 3 y el bloque de prueba, para el modelo seleccionado entrenado con S_RAW, S_ELEC y S_ELEC_TREL.
2. Por escenario y nivel: mediana, percentiles 5 y 95 y peor caso de macro-F1 (T3), FAR y recall por familia; saturaciones → v9_perturbaciones.csv; métricas por realización → v9_realizaciones.csv.
3. Figuras: curvas con banda (p5–p95) de macro-F1 y FAR frente al nivel, una por escenario (v9_*.pdf y .png).
4. Especificación de los escenarios y sus supuestos en docs/perturbaciones_v3.md. Llama a todo "sensibilidad a perturbaciones sintéticas".
5. RESUMEN_V9.md, commit "V9: sensibilidad a perturbaciones sintéticas" y push.

Muéstrame RESUMEN_V9.md.
```

---

## V10 — Reproducibilidad y cierre (R2, R19, R20, R21, D46)

```
Tarea V10 de la revisión del Prof. Gabriel. Sigue `ops/protocolo_v3.md` (secciones 11 y 12).

1. Crea run_all_v3.py: ejecuta V1 a V9 en orden desde un entorno limpio y regenera TODAS las tablas, figuras y exportaciones LaTeX de outputs/v3/. Documenta el comando en el README.
2. Ejecución limpia: en un entorno virtual nuevo, instala requirements-lock.txt y corre run_all_v3.py. Compara las métricas regeneradas con las ya guardadas con tolerancia 1e-9; investiga cualquier diferencia sin forzar coincidencias → outputs/v3/reporte_reproducibilidad.md.
3. Manifiesto de resultados: hash de cada archivo de outputs/v3/ → outputs/v3/manifiesto_resultados.csv.
4. Reescribe src/close_f7.py para que lea los CSV/JSON vigentes de outputs/v3/ y genere f7_limitations.csv y f7_objective_evidence_map.csv sin ningún número ni nombre de modelo escrito a mano. Ninguna cifra de versiones anteriores (HGB como campeón, 0,902, F4 = 68, apertura única del test) puede aparecer.
5. Matriz final objetivo–actividad–script–artefacto–criterio–resultado–limitación con estado (aprobado / condicionado / fallido / no evaluable), según la sección 12 del protocolo → outputs/v3/tables/v10_matriz_objetivos.csv.
6. Exportación LaTeX: todas las tablas para la tesis en outputs/v3/latex/, generadas desde los CSV, con coma decimal, 3 decimales, booktabs, el mejor valor de cada métrica en negrita (con su criterio) y la partición indicada en cada título.
7. Reporte de consistencia automatizado (tests/test_consistencia_v3.py): cada número de outputs/v3/latex/ coincide con su CSV; cada matriz suma su soporte; el modelo de cada tabla tiene el hash congelado.
8. Actualiza README.md, Plan_Maestro_Ejecutar.md, ops/test_results.md, ops/traceability.csv y los informes de fase para que remitan a v3. Deja outputs/legacy_v1/ y las salidas v2 claramente marcadas como históricas. Reabre y cierra G2–G4 con los criterios del protocolo, sin cerrar ninguno con pruebas fallidas.
9. Ejecuta todo pytest → outputs/v3/tests_v10.txt.
10. RESUMEN_V10.md. Commit "V10: reproducibilidad y cierre v3", merge a master, tag `entrega-v3` y push con tags.

Muéstrame RESUMEN_V10.md y el SHA del tag entrega-v3.
```
