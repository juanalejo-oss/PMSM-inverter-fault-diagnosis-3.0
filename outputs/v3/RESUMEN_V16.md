# RESUMEN V16 - Auditoria del director: B2, equivalencia B3/B4, metricas T4/T5 (D-V3-042/043/044)

## Que cambio y por que

**B2 (D-V3-042, `src/v4_referencias.py`/`v4_final.py`):**

1. **Fuga de calibracion.** En desarrollo, el umbral de cada pliegue se
   calibraba con la MISMA validacion con la que luego se evaluaba B2.
   Corregido: se calibra con F0 del ENTRENAMIENTO del mismo pliegue. En el
   modelo congelado se mantiene la calibracion con F0 de val-pliegue3
   (como los detectores, D-V3-023) -- ahi no hay fuga porque calibracion
   y evaluacion usan particiones distintas.
2. **La rama termica bypaseaba el umbral.** Antes, cualquier fila con el
   patron termico (T1/T2/T3 bajo su percentil 1 de F0-train) se declaraba
   F6/F7/F8 sin pasar por `score > umbral` -- por eso la FAR real de B2 en
   desarrollo (6,85-8,11% segun el pliegue) superaba el 5% declarado.
   Corregido: una fila es falla SOLO si `score > umbral`; la familia se
   asigna despues, por el patron de rama, solo entre las filas declaradas
   falla.
3. **Cobertura incompleta.** Las filas sin ventana `CausalWindow` L=10
   completa (~5,9% de cada particion) quedaban `no_disponible`. Corregido:
   para esas filas el exceso electrico se fija en 0 (no existe) y el
   puntaje usa solo el exceso termico; se agrega la columna
   `sin_ventana_electrica` en las predicciones guardadas. B2 ya nunca
   devuelve `no_disponible`.

**B4/B3 (D-V3-043, `src/v4_referencias.py`/`v4_tareas.py`/`v4_final.py`):**
B4 (LR solo termica) se entrenaba SIN pesos de clase, mientras RF/HGB (el
elegido/competidor) si usan `sample_weight=w_c=N/(K*n_c)`. Se corrige:
B4 se entrena ahora CON esos mismos pesos (`B4_LR_termica`); se conserva
`B4_sin_pesos` (misma arquitectura, sin pesos) como artefacto adicional
para mostrar el efecto. B3 (`NearestCentroid`) sigue sin pesos porque su
`.fit()` de scikit-learn no acepta `sample_weight` (documentado, no es
una omision).

**Metricas T4/T5 y F1 (D-V3-044, `src/v5_metricas.py`/`v4_comun.py`):**

1. En la vista filtrada T4 (F0-F5) / T5 (F6-F8) del modelo congelado, una
   prediccion fuera del subconjunto (p. ej. F6 cuando la clase real esta
   en F0-F5) se descartaba en silencio (ni acierto ni error, en ningun
   denominador). Se agrega `matriz_confusion_con_otra` (columna "otra" =
   FN de la clase real) y se recalcula macro-F1(T4)/macro-F1(T5) sobre
   ella; se agregan columnas `n_filas_fuera_del_subconjunto_T4`/`_T5`.
2. `metricas_t1` (`v4_comun.py`) daba F1=NaN cuando TP=0 aunque precision
   y recall estuvieran bien definidos (`precision and recall` trataba
   `precision=0.0` como "falso"). Corregido: F1=NaN solo si precision o
   recall son genuinamente indefinidos; si TP=0 con denominador definido,
   F1=0,0.

## Efecto verificado (cifras reales, bloque final = "prueba")

| Modelo | Metrica | Antes | Despues |
|---|---|---:|---:|
| B2 | FAR (T1), prueba | 12,94% | **7,33%** |
| B2 | recall (T1), prueba | 99,76% | 93,12% |
| B2 | FAR (T1), val-pliegue3 | 7,75% | 4,43% |
| B2 | macro-F1 (T3), prueba | 0,2209 | 0,2280 |
| B4 (con pesos) | FAR (T1), prueba | 6,87%\* | **49,48%** |
| B4 (con pesos) | recall (T1), prueba | 99,24%\* | 99,77% |
| B4 (con pesos) | macro-F1 (T3), prueba | 0,7300\* | 0,7422 |
| B4 (con pesos) | macro-F1 (T2), prueba | 0,9564\* | 0,7172 |
| B4_sin_pesos (= B4 anterior) | FAR/recall/macro-F1, prueba | — | 6,87% / 99,24% / 0,7300 |
| elegido | macro-F1(T4) vista filtrada, prueba | 0,90926 | 0,90819 |
| competidor | macro-F1(T4) vista filtrada, prueba | 0,87101 | 0,86975 |

\* Antes de D-V3-043, "B4" era sin pesos; esos valores son los que ahora
reporta `B4_sin_pesos`.

**Lectura honesta:** ponderar B4 por clase (para que la comparacion con
RF/HGB sea equivalente) mejora su macro-F1 y su recall, pero **empeora
mucho su FAR fuera de calibracion** (6,87%->49,48% en prueba) -- no se
fuerza una lectura favorable. B2, corregido de sus 2 bugs, sigue teniendo
menor FAR que el modelo elegido en prueba (7,33% vs. 11,76%), ahora sobre
una base metodologicamente correcta.

**Consecuencia textual corregida (no pedida explicitamente, necesaria
para no dejar una afirmacion falsa):** la limitacion dinamica `L11-v3`
(`src/close_f7_v3.py`) citaba a B4 como el baseline con "FAR menor" que
el elegido -- con B4 ahora ponderado (FAR=49,48%, MAYOR que el elegido),
esa frase se habria vuelto falsa. Se cambio para citar a B2 (FAR=7,33%,
sigue siendo menor) y se agrego una frase dinamica adicional sobre el
efecto de ponderar B4. Se corrigio el texto equivalente escrito a mano en
`outputs/v3/gates_v3.md` (G3 y G4) con los mismos numeros.

## Alcance verificado

`outputs/v3/models/elegido_RF.joblib`, `competidor_HGB.joblib`,
`B0.joblib`, `B1.joblib`, `B3_centroide.joblib`, los 3 detectores de una
clase y `manifiesto_particiones.csv` **no cambiaron** (hashes identicos).
`B2.joblib` tampoco cambio de hash (coincidencia explicable: las filas
antes excluidas de la calibracion por falta de ventana tienen un exceso
termico muy por debajo del percentil 95, asi que no alteran el umbral
calculado). Solo cambiaron los artefactos de B2/B4 y las tablas
derivadas.

**Scripts regenerados, en orden:** `v4_referencias.py` -> `v4_tareas.py`
-> `v4_final.py` -> `v5_predicciones.py` -> `v5_metricas.py` ->
`v7_detectores.py` -> `close_f7_v3.py` -> `v12_figuras_tesis_complementarias.py`
(3 de sus 7 figuras leen predicciones/comparacion de B4) -> `v10_cierre.py`.

**NO regenerados** (se verifico que sus entradas no cambian):
`v4_comparaciones.py`, `v4_detectores.py`, `v5_eventos.py`,
`v5_incertidumbre.py`, `v5_deriva.py`, `v6_ablacion.py`,
`v8_umbral_deriva.py`, `v9_perturbaciones.py`, `v11_figuras_tesis.py` --
todos dependen solo de `elegido`/`competidor` (sin cambios) o de
variables/B3/detectores ajenos a B2/B4; `git status` confirma que ninguno
de sus archivos de salida cambio.

**NO se ejecuto `run_all_v3.py --verificar`** (no se pidio); se corrio
cada script afectado de forma individual.

## Pruebas

`tests/test_v16_auditoria.py` (nuevo, 9 pruebas): F1=0 con TP=0 y
denominador definido / F1=NaN con denominador indefinido; "otra" cuenta
como FN en la vista T4/T5 (y penaliza el macro-F1 frente al descarte
silencioso); B2 calibra con F0 de `calib_df` (no con otra particion); B2
no declara falla si `score <= umbral` (ni con el patron termico); filas
sin ventana completa ya no quedan `no_disponible`; el puntaje de esas
filas es solo el exceso termico; B4 con pesos da coeficientes distintos
que sin pesos (dataset sintetico desbalanceado). **83/83 en total** (74
anteriores + 9 nuevas).

## Tabla de auditoria

`outputs/v3/tables/v16_auditoria_antes_despues.csv` (386 filas: tabla,
fila, columna, antes, despues), cubre `v4_referencias_desarrollo.csv`,
`v4_b2_umbral.csv`, `v4_tareas_desarrollo.csv`, `v4_modelos_hashes.csv`,
`v5_metricas_t1.csv`, `v5_metricas_por_clase.csv`, `v5_resumen_global.csv`,
`v7_comparacion_T1.csv`, `v10_limitations.csv`.

## Discrepancias encontradas frente a lo esperado

Ninguna respecto a lo pedido. Hallazgo no solicitado pero reportado: el
texto dinamico de `L11-v3` se habria vuelto una afirmacion falsa
("B4 tiene FAR menor") si no se corregia `close_f7_v3.py` tras ponderar
B4 (ver arriba) -- corregido en esta misma tarea, junto con el texto
equivalente de `gates_v3.md`.
