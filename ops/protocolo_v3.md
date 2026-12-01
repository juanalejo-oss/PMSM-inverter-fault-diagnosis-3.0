# Protocolo pre-registrado v3 — Revisión del Prof. Gabriel Mejía (diciembre de 2026)

**Estado:** CONGELADO. Este documento se guarda en `ops/protocolo_v3.md` y se registra (commit y hash SHA-256 en `ops/decision_log.md`) ANTES de ejecutar cualquier análisis de los bloques V2 a V10. Cualquier cambio posterior se registra como enmienda fechada (sección 13), con su motivo, y nunca puede motivarse por resultados del bloque de prueba.

**Respuesta a:** observaciones R1–R21 (repositorio) y D1–D52 (documento). La matriz de respuesta indica qué sección atiende cada observación.

---

## 1. Alcance y estimando (R1, R21, D1, D2, D44)

- **Datos:** dataset público de Bacha et al. (2025), DOI 10.5281/zenodo.14482932. Nueve corridas, una por condición F0–F8.
- **Unidad experimental:** la corrida. Las filas son mediciones repetidas dentro de una corrida, no observaciones independientes. Clase y sesión de ensayo están completamente confundidas; ningún procedimiento de partición puede separarlas.
- **Estimando:** desempeño de clasificación *offline* de estados ya conocidos, bajo validación temporal **intra-corrida**.
- **No evaluable con estos datos (se declara, no se simula):** generalización a corridas nuevas, a otros bancos u otros motores; detección temprana (no hay transiciones normal→falla etiquetadas); latencia de detección; protección rápida contra cortocircuitos; tasa industrial de alarmas.
- **Prohibido:** fabricar identificadores de corrida a partir de bloques de una misma adquisición; aumentar datos sintéticamente para simular corridas nuevas.

## 2. Tareas evaluadas (D1, D23, R3)

| Código | Tarea | Clases |
|---|---|---|
| T1 | Detección | F0 frente a falla (F1–F8) |
| T2 | Familia | Normal (F0), Circuito abierto (F1, F2), Cortocircuito (F3, F4, F5), Térmica (F6, F7, F8) |
| T3 | Localización | F0–F8 (tarea original) |
| T4 | Subproblema eléctrico | F0–F5 (modelo entrenado solo con F0–F5) |
| T5 | Subproblema térmico | F6–F8 (modelo entrenado solo con F6–F8) |

Cada método se evalúa solo en las tareas cuya salida puede producir. La comparación principal entre métodos se hace en T1 y T2; T3 se compara solo entre métodos capaces de emitir F0–F8.

## 3. Particiones (R2, R8, D16, D17, D19, D21)

### 3.1 Bloque de prueba histórico
- Para cada corrida, el **último 20 %** de sus filas (tras la ingesta v3) es el bloque de prueba. Es el mismo segmento final usado en versiones anteriores.
- Este bloque **ya fue examinado** en versiones anteriores. Por eso sus resultados se denominan **«reevaluación exploratoria del bloque final»**, nunca «prueba ciega» ni «confirmatoria».
- En v3 se abre **solo después de congelar** todos los modelos, umbrales y configuraciones (fin del bloque V4). Sobre él se ejecutan únicamente los análisis pre-registrados en este protocolo (bloques V5 a V9), y cada uno se registra en el historial de aperturas de `ops/decision_log.md` con fecha, hora, commit y hash del manifiesto de particiones. Ningún resultado sobre este bloque modifica lo congelado.
- No se cambia la semilla ni se reordenan filas para «recuperar» un bloque ciego.
- Se reporta la coincidencia por `row_id` con el bloque de prueba de la versión anterior.

### 3.2 Región de desarrollo y validación anidada hacia adelante
- **Desarrollo** = filas anteriores al bloque de prueba, menos una brecha de `G` filas inmediatamente antes de la prueba.
- Sea `D` el número de filas de desarrollo de una corrida y `V = floor(D/6)`. Se definen 3 pliegues hacia adelante (*forward-chaining*), por corrida:
  - pliegue k (k = 1, 2, 3): validación = filas `[D − (4−k)·V, D − (3−k)·V)`; entrenamiento = filas `[0, inicio_validación − G)`.
- Toda selección (hiperparámetros, conjunto de variables, k de persistencia, ponderación) usa el **promedio de los 3 pliegues**.
- **Calibración** (umbrales, detectores de una clase): entrenamiento del pliegue 3 → calibración en la validación del pliegue 3.
- **Modelos finales:** se entrenan con el entrenamiento del pliegue 3 (estructura equivalente al 60/20 original) y se evalúan una vez en el bloque de prueba.
- Las particiones se guardan en un **manifiesto único** (`outputs/v3/manifiesto_particiones.csv`: `run_id`, `row_id`, partición, pliegue, versión de protocolo) con hash. Todas las tablas se generan desde ese manifiesto.
- Aserciones obligatorias: ningún `row_id` en dos particiones del mismo pliegue; la suma de filas por clase cuadra (entrenamiento + brechas + validación + prueba = total).

### 3.3 Brecha `G` (R8, D17)
- Candidatos predefinidos: **G ∈ {25, 50, 100}** filas.
- **Regla:** para cada canal y clase se calcula la ACF en la región de desarrollo (sección 7.1). `G` = el menor candidato con |ρ(G)| < 1/e en **todos** los canales y clases, siempre que el entrenamiento del pliegue 1 conserve al menos 50 filas en cada clase.
- Si ningún candidato cumple la decorrelación: se usa **G = 50** y se declara explícitamente «decorrelación no alcanzada dentro del horizonte evaluado».
- Si un candidato no es viable por soporte (menos de 50 filas de entrenamiento en el pliegue 1 de alguna clase), se reporta como no viable con su pérdida de soporte.
- **Prohibido** elegir `G` por desempeño de clasificación. La sensibilidad de los resultados a G ∈ {25, 50, 100} se reporta de forma descriptiva solo en desarrollo.

## 4. Datos y variables (R4–R7, R9, D7–D15)

### 4.1 Dataset canónico
- Construido desde los 9 archivos originales con marcas de tiempo (bloque V1). Contiene solo las 8 señales, la etiqueta y metadatos (`source_file`, `run_id`, `row_id`, `timestamp_raw`, `t_s`, `dt_s`, banderas de calidad).
- No contiene variables calculadas con estadísticas globales. `Temp_Diff_Max` se elimina del dataset canónico.
- Duplicado de **registro** = misma corrida, mismo `timestamp_raw` y mismos 8 valores. Dos lecturas iguales en instantes distintos se conservan.
- Lista explícita de predictores permitidos en un único módulo de configuración.

### 4.2 Conjuntos de variables pre-registrados
Todas las transformaciones con parámetros se ajustan **solo con el entrenamiento** del pliegue correspondiente y se serializan junto al modelo.

| Código | Variables |
|---|---|
| S_RAW (principal) | Ia, Ib, VDC, IDC, T1, T2, T3, VD |
| S_ELEC | Ia, Ib, VDC, IDC, VD |
| S_CORR | Ia, Ib |
| S_BUS | VDC, IDC, VD |
| S_TABS | T1, T2, T3 |
| S_T1, S_T2, S_T3 | Cada sensor térmico solo |
| S_TREL | T1−T2, T1−T3, T2−T3, max(T)−min(T) (sin nivel absoluto) |
| S_ELEC_TREL | S_ELEC + S_TREL |
| S_HIST | S_RAW + Temp_Diff_Max (referencia de F0-entrenamiento), solo como referencia histórica |
| S_CTRL | t_s (tiempo transcurrido en la corrida): **control negativo**, nunca predictor final |
| S_WIN_L | S_RAW + estadísticos de ventana causal de longitud L (sección 4.3) |
| S_FASE | S_ELEC + Ic estimada y componentes de Clarke (sección 4.4) |

- El análisis principal usa **S_RAW**. Los demás conjuntos se reportan como comparaciones; no reemplazan al principal después de ver el bloque de prueba.

### 4.3 Ventanas causales (D13, D14)
- L ∈ {5, 10, 20} filas. Por canal: media, desviación estándar, rango (máx − mín) y diferencia con la lectura anterior, calculados solo con lecturas pasadas.
- Se calculan dentro de cada segmento de partición; las primeras L−1 filas de cada segmento se descartan (sin contexto de otra partición). Ninguna ventana cruza una discontinuidad marcada en V1.
- Latencia asociada: (L−1)/f_s, con f_s = frecuencia efectiva medida en V1.
- La elección de L, si se hace, es solo en desarrollo.
- Las medias móviles y tasas de cambio del dataset original se excluyen por **procedencia y alineación desconocidas**.

### 4.4 Corriente de la fase C (D15)
- Ic_est = −(Ia_c + Ib_c), con Ia_c, Ib_c = cuentas menos la mediana de F0 en entrenamiento (corrección de offset; ganancia igual por ser el mismo modelo de sensor).
- Clarke: iα = Ia_c; iβ = (Ia_c + 2·Ib_c)/√3.
- Supuestos declarados: sistema de tres hilos sin secuencia cero; lecturas secuenciales, no simultáneas. Ic_est **no** es una medición independiente.

## 5. Métodos (R11, R14, R16, D22–D27, D32, D33)

### 5.1 Referencias
| Código | Descripción | Tareas |
|---|---|---|
| B0 | Clase mayoritaria de entrenamiento (control estadístico) | T1–T5 |
| B1 | Heurística histórica (percentil 1 térmico + percentil 10 de abs(Ia−Ib), electrical_mode = F2), conservada sin cambios como referencia histórica | T1, T2, T3 |
| B2 | Referencia física por ventanas (L = 10): falla térmica si alguna de T1–T3 baja de su percentil inferior en F0-entrenamiento; falla eléctrica si la desviación estándar en ventana de Ia o Ib, o la media en ventana de IDC, sale del intervalo [p_bajo, p_alto] de F0-entrenamiento. Percentiles ajustados para una FAR común ≤ 5 % en la calibración del pliegue 3. Familia térmica por patrón de rama (T1 → F6; T1 y T2 → F7; T3 → F8) | T1, T2 |
| B3 | Centroide más cercano sobre S_RAW estandarizado | T1–T5 |
| B4 | Regresión logística solo térmica (S_TABS) | T1–T5 |

B1 y B2 son **heurísticas**: no se presentan como modelos físicos validados.

### 5.2 Modelos supervisados y búsqueda acotada
Búsqueda en rejilla completa, evaluada con el promedio de los 3 pliegues, con semilla 42.

| Modelo | Rejilla | Fijos |
|---|---|---|
| Regresión logística multinomial | C ∈ {0,01; 0,1; 1; 10} | solver lbfgs, max_iter 5000, estandarización |
| Random Forest | max_depth ∈ {None, 10, 5}; min_samples_leaf ∈ {1, 5, 20}; max_features ∈ {sqrt, 0,5} | n_estimators 300, bootstrap True |
| HistGradientBoosting | learning_rate ∈ {0,05; 0,1}; max_leaf_nodes ∈ {15, 31}; min_samples_leaf ∈ {20, 50}; l2_regularization ∈ {0, 1}; max_iter ∈ {100, 300} | **early_stopping = False** (evita una partición interna aleatoria) |
| SVM RBF (comparación acotada) | C ∈ {1, 10}; gamma ∈ {scale, 0,1} | estandarización, probability True |

- XGBoost se excluye: pertenece a la misma familia que HistGradientBoosting (boosting de árboles con histogramas), que ya se evalúa con búsqueda.
- Estandarización solo para LR, SVM y B3 (los árboles no la requieren); ajustada con entrenamiento; varianza cero → se reporta y se deja la columna sin escalar.
- **Ponderación de clases:** w_c = N_train / (K · n_c), pasada **solo** como `sample_weight` en `fit` (nunca además `class_weight`). Se verifica Σ n_c · w_c = N_train y se tabulan los pesos. Se compara con y sin ponderación en desarrollo.
- Se registran tiempo de entrenamiento y tamaño del modelo serializado.

### 5.3 Regla de selección (D28)
Fijada aquí, antes de cualquier resultado:
1. Métrica principal: macro-F1 de T3 (promedio de los 3 pliegues).
2. Restricción: FAR de T1 con política argmax ≤ 10 % y recall de muestras de falla ≥ 0,95, ambos en el promedio de los pliegues.
3. Entre las configuraciones que cumplen la restricción gana la de mayor macro-F1. Si la diferencia con la segunda es menor que la desviación estándar entre pliegues del líder, se consideran equivalentes y se prefiere la de menor FAR; si persiste el empate, la de menor tiempo de entrenamiento.
4. Si ninguna cumple la restricción, se elige la de mayor macro-F1 y se declara que la restricción no se cumplió.
5. El margen fijo de 0,01 de la versión anterior se reemplaza por esta regla; se conserva solo en la descripción histórica.

### 5.4 Detectores de una clase (detección de novedad con F0 conocida)
- Ajuste (escalador incluido) solo con F0 del entrenamiento del pliegue 3. Ninguna etiqueta F1–F8 se usa para fijar parámetros.
- Parámetros fijos: Isolation Forest (n_estimators 300, max_samples auto); One-Class SVM (RBF, gamma scale, ν = 0,05); PCA con componentes hasta 90 % de varianza explicada en entrenamiento.
- PCA: T² = Σ tᵢ²/λᵢ; Q = ‖z − P·t‖². Score conjunto = max(T²/T²_ref, Q/Q_ref), con T²_ref y Q_ref = percentil 95 en F0 de entrenamiento.
- Todos los detectores se calibran con la **misma regla de umbral empírico** (sección 6.2) sobre F0 de la validación del pliegue 3.
- La versión anterior de PCA (dos límites combinados con OR) se reporta solo como referencia histórica.

## 6. Políticas de decisión (R12, D34, D35, D40)

### 6.1 Políticas
- **P1 (principal):** argmax de las 9 clases.
- **P2:** score s = 1 − P(F0); falla si s > t; si es falla, la clase es la de mayor probabilidad entre F1–F8. s se trata como **score**, no como probabilidad calibrada.
- Ambas se reportan siempre; ninguna se elige después de ver el bloque de prueba.

### 6.2 Umbral empírico
- Con N0 = número de muestras F0 en calibración, el máximo de falsas alarmas permitido es m = floor(0,05 · N0).
- t = el menor valor tal que #{s_F0 > t} ≤ m (estadístico de orden, con desigualdad estricta y empates considerados).
- Aserción: FAR en calibración ≤ 5 %. Se guardan t a precisión completa, N0, m y el número de empates.
- Si con P1 la FAR en calibración ya es ≤ 5 %, se reporta así y P2 se presenta como punto operativo alternativo.
- Se usa el término «umbral empírico», no «calibración».

### 6.3 Deriva
- Distribuciones (histogramas y ECDF) de los scores de F0 y de los canales T1–T3, Ia e Ib por bloque (entrenamiento, validación, prueba).
- Medidas descriptivas: diferencia de medianas, de IQR y distancia de Wasserstein. Sin p-valores.
- Curvas ROC y precisión–recall con sus AUC, en validación y prueba; Brier score y diagrama de confiabilidad como descriptivos.

## 7. Dependencia temporal e incertidumbre (R8, R15, D17, D18)

### 7.1 ACF
- ρ(h) = Cov(x_t, x_{t+h}) / Var(x_t), estimador sesgado estándar, h = 1…200, para **los 8 canales** y las variables derivadas, en cada clase, en desarrollo.
- Se reporta ρ(1), ρ(25), ρ(50), ρ(100), el primer h con |ρ| < 1/e o **«no alcanzado»** si no ocurre hasta h = 200, y la tendencia (pendiente lineal) por corrida. El detrending es solo descriptivo.

### 7.2 Tamaño efectivo
- N_ef = N / [1 + 2·Σ_{h=1}^{H} (1 − h/N)·ρ(h)], con H = primer cruce por cero o 200. Se reporta también la aproximación AR(1), N·(1−ρ₁)/(1+ρ₁), solo como comparación.
- Se reportan por canal y partición: N bruto, N_ef y número de corridas (= 1 por clase).
- El umbral fijo de 80 se elimina. Se renombra como «soporte bruto orientativo» si se menciona.

### 7.3 Incertidumbre
- **Variabilidad algorítmica:** 10 semillas predefinidas {0, …, 9} para el modelo seleccionado y su competidor principal; media, mínimo y máximo.
- **Bootstrap por bloques móviles dentro de cada corrida**, sobre las predicciones del bloque de prueba: longitud de bloque = primer h con |ρ| < 1/e de la ACF del indicador de error (acierto/error) por clase, acotada a [10, 100]; B = 1000. Si una clase tiene menos de 10 bloques, no se reporta intervalo para ella.
- Se denomina **«incertidumbre condicional intra-corrida»**. No es incertidumbre entre experimentos ni intervalo de generalización.

## 8. Métricas (R13, D29–D31, D41)

- Matriz C con filas = clase real y columnas = clase predicha, en conteos absolutos y normalizada por fila.
- Por clase c: TP = C_cc; FN = Σ_{j≠c} C_cj; FP = Σ_{i≠c} C_ic; TN = N − TP − FN − FP.
- T1: TN = C_00; FP = Σ_{j>0} C_0j; FN = Σ_{i>0} C_i0; TP = Σ_{i>0, j>0} C_ij.
- Se reportan: soporte, TP, FP, FN, TN, precisión, recall, especificidad, FAR = 1 − especificidad, FNR = 1 − recall, F1, macro-F1 y balanced accuracy.
- Denominador nulo → valor NaN con bandera, nunca 0.
- Todo se calcula desde las predicciones guardadas por `row_id`, a precisión completa. El redondeo se hace en un solo lugar, al exportar a LaTeX (3 decimales).
- Terminología: «recall de muestras de falla» y «proporción de muestras normales clasificadas como falla».
- **Eventos:** rachas de falsas alarmas consecutivas en F0 (número, longitud mediana y máxima, fracción de tiempo); persistencia k ∈ {1, 3, 5} (alarma solo tras k predicciones de falla seguidas), con k elegido en desarrollo, y su compromiso entre FAR y latencia (k−1)/f_s. La latencia desde el inicio de la falla es **no evaluable**.
- **Descomposición de errores:** detección (falla → F0 y F0 → falla), familia (falla asignada a otra familia) y localización (clase equivocada dentro de la familia correcta).

## 9. Ablación y confusión térmica (R3, R18, D11, D36, D37)

- Conjuntos: S_RAW, S_ELEC, S_CORR, S_BUS, S_TABS, S_T1, S_T2, S_T3, S_TREL, S_ELEC_TREL, S_HIST y el control negativo S_CTRL.
- Mismo modelo (configuración seleccionada en 5.3), mismas particiones y misma política P1.
- Tareas: T1, T2, T3, T4 (F0–F5) y T5 (F6–F8). Métricas completas de la sección 8, incluida F0.
- Resultados primero en desarrollo; en el bloque de prueba, como reevaluación exploratoria.
- **Importancia por permutación agrupada por familia** (corrientes, bus, térmicas), métrica macro-F1, 30 repeticiones con semillas fijas, en la validación del pliegue 3; media y desviación estándar. Variante por bloques (bloques de longitud igual a la de 7.3). Las variables derivadas se recalculan tras permutar. No suman 1 y no se interpretan como causalidad.
- Diagnóstico de la historia térmica: inicio, fin, pendiente y pausas de T1–T3 por corrida, usando `t_s`.
- El AUC del índice de fila de la versión anterior se reinterpreta como **control de artefacto de concatenación**, no como dinámica física.

## 10. Sensibilidad a perturbaciones sintéticas (R17, D38, D39)

Modelo congelado; sin reentrenar; derivadas recalculadas tras perturbar; valores recortados a [0, 1023], con conteo de saturaciones.

| Escenario | Niveles | Realizaciones |
|---|---|---|
| Ruido gaussiano por canal, en cuentas ADC (1 cuenta = 1 nivel de cuantización) | σ ∈ {1, 2, 5, 10} cuentas | 30 |
| Ruido relativo histórico | σ = α·s_j,train, α ∈ {0,01; 0,05; 0,10} | 30 |
| Offset térmico común (T1, T2, T3 a la vez) | Δ ∈ {−20, −10, −5, +5, +10, +20} cuentas | 1 (determinista) |
| Offset térmico diferencial (un solo sensor) | Δ ∈ {−10, +10} cuentas en T1, T2 o T3 | 1 |
| Offset de corriente (Ia, Ib) | Δ ∈ {−10, −5, +5, +10} cuentas | 1 |
| Ganancia de corriente alrededor de 512 | ±2 %, ±5 % | 1 |
| Offset del bus (VDC, IDC, VD) | Δ ∈ {−5, −2, +2, +5} cuentas | 1 |

- Los niveles en cuentas son **supuestos explícitos** (no hay especificación metrológica del montaje). No se convierten a °C.
- Se reportan mediana, percentiles 5 y 95 y el peor caso de macro-F1 (T3), FAR y recall por familia, para S_RAW, S_ELEC y S_ELEC_TREL.
- Se denomina «sensibilidad a perturbaciones sintéticas», no «robustez industrial».

## 11. Reproducibilidad (R19, R20, D46)

- `requirements-lock.txt` con versiones exactas; Python, sistema operativo y semillas en `outputs/v3/ENTORNO.md`.
- Un solo comando (`python run_all_v3.py`) ejecuta ingesta, particiones, entrenamiento, evaluación, figuras y tablas LaTeX desde un entorno limpio.
- Se guardan: hashes de datos, manifiestos y modelos; predicciones y scores por `row_id`, modelo y política; métricas a precisión completa.
- Carpeta `tests/` con pruebas de: no solapamiento; ajuste solo con entrenamiento (alterar validación o prueba no cambia los parámetros ajustados); causalidad de ventanas (alterar datos futuros no cambia las variables); umbral empírico con empates; métricas recalculadas desde la matriz; coherencia entre tablas, figuras y predicciones.
- `src/close_f7.py` lee los resultados vigentes de CSV/JSON; nada de cifras ni campeón escritos a mano.
- Se reabren los gates G2–G4 con los criterios de este protocolo.
- Entrega final: tag de git `entrega-v3`; su SHA se cita en el anexo de la tesis.

## 12. Criterios de aceptación de los objetivos (R21, D47, D52)

| Objetivo | Se acepta si… | Si no… |
|---|---|---|
| OE1 | Procedencia, calidad temporal, diccionario de sensores y límites de observabilidad documentados | «Condicionado», con lo que falte |
| OE2 | Protocolo congelado, referencias adecuadas, búsqueda acotada y selección según 5.3 | «Condicionado» |
| OE3 | Evaluación descriptiva intra-corrida completa: métricas de la sección 8, ablación, incertidumbre condicional y sensibilidad | «Condicionado» |
| Generalización externa | — | **«No evaluable»** sin corridas nuevas |

## 13. Enmiendas

| Fecha | Sección | Cambio | Motivo | ¿Se había abierto el bloque de prueba? |
|---|---|---|---|---|
| 2026-12-01 | §4.1 (`timestamp_raw`, `row_id`, `t_s`, `dt_s`, banderas de calidad), §4.3 (latencia medida), §8 (f_s/persistencia), §9 (historia térmica con `t_s`) | Se renuncia a reescribir la ingesta para obtener tiempo real desde los 9 archivos originales por corrida (`raw_data/fault_scenarios/`, `raw_data/normal_operation/`, formato `HH:MM:SS.mmm` sin encabezado). `build_dataset.py` sigue leyendo `raw_data/dataset_CSV.csv` (sin timestamp), como antes de este protocolo. Donde estas secciones dependan de `timestamp_raw`/`t_s`/`dt_s` reales, se marcan explícitamente como **no evaluables con los datos actuales** en vez de resolverse; no se asume ni se inventa un valor de `f_s` o `dt_s`. | Decisión explícita del autor (2026-12-01), tras el hallazgo del Problema 1 en D-V3-000 (`ops/decision_log.md`): los datos con tiempo real existen pero no se integrarán por ahora. | No (bloque de prueba v3 aún no abierto; V1–V4 no ejecutados) |
| 2026-12-01 | §4.1, §4.3, §8, §9 (deja sin efecto la enmienda anterior de esta misma fecha) | Se deja sin efecto D-V3-001. Se verificó que los 9 archivos originales se leen sin errores con el formato `HH:MM:SS.mmm -> 8 valores` y que sus filas son idénticas en orden y valores a `raw_data/dataset_CSV.csv`. Reconstruir la ingesta no cambia ningún dato y agrega el tiempo real requerido por las observaciones R5 y R6. Las secciones 4.1, 4.3, 8 y 9 se implementan completas. | Verificación técnica (D-V3-002, `ops/decision_log.md`): el Problema 1 no era bloqueante, solo no se había probado el lector contra los archivos originales. | No (bloque de prueba v3 aún no abierto; V1–V4 no ejecutados) |
| 2026-12-01 | §5.3 (regla de selección) | No se cambia el texto de §5.3; se corrige su **implementación** (`src/v4_seleccion.py`), que aplicaba una cascada/banda de equivalencia sobre todas las configuraciones que cumplían la restricción, en vez de la comparación lider-contra-segunda que el texto describe literalmente ("si la diferencia **con la segunda** es menor que la desviación estándar..."). Con la implementación corregida, el modelo elegido cambia de HistGradientBoosting a RandomForest `{max_depth:None, min_samples_leaf:1, max_features:sqrt}` (macro-F1=0,9811 vs. segunda=0,9807, FAR 1,77% ya menor que la segunda). | Observación del autor (D-V3-022, `ops/decision_log.md`): la afirmación de D-V3-017 de haber aplicado la regla "exactamente como está escrita" no era correcta. | **No** (bloque de prueba v3 aún no abierto; V5 no se ha ejecutado) |
