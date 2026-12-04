# RESUMEN V17 - Estimador sesgado de la ACF y T4/T5 en la ablación (D-V3-045/046)

## Que cambio y por que

**D-V3-045 (`src/v2_acf_neff.py`, `src/v2_particiones.py`, `src/v13_oe1_tablas.py`,
`src/v15_oe1_analisis.py`, `src/v5_incertidumbre.py`):**

El estimador de la ACF dividia la suma cruzada entre `(n - h)` y la "varianza"
(`dot(x,x)/n`) entre `n` -- normalizacion DISTINTA en numerador y denominador,
equivalente a multiplicar el `rho` correcto por `n/(n-h) > 1`. Eso podia dar
`|rho| > 1`, imposible para una correlacion. Corregido a la forma sesgada
ESTANDAR, con ambas sumas normalizadas por el mismo `n`:
`rho(h) = dot(x[:-h], x[h:]) / (n * var0)` (equivalente a dividir entre
`dot(x, x)` directamente; por Cauchy-Schwarz, `|rho| <= 1` siempre). Se
corrigio en las 5 funciones nombradas explicitamente y, por busqueda
exhaustiva de "var0"/"(n - h)" en `src/`, se confirmo que ninguna otra
funcion con impacto en un resultado reportado tenia el mismo patron (ver
`ops/decision_log.md` D-V3-045 para la unica excepcion documentada,
`train_models.py::estimate_autocorrelation_and_neff`, usada solo como
comparacion cualitativa impresa en consola, nunca guardada en un CSV).

**D-V3-046 (`src/v6_ablacion.py`):**

La vista filtrada T4 (F0-F5)/T5 (F6-F8) de la ablacion usaba `matriz_confusion`
(descarta en silencio predicciones fuera del subconjunto de clases), el mismo
bug corregido en D-V3-044 para `v5_metricas.py` pero dejado fuera de alcance
en esa tarea. Corregido a `matriz_confusion_con_otra`/
`macro_f1_balanced_acc_con_otra` (ya definidas en `v5_metricas.py`, sin
cambios); se agregaron las columnas `n_filas_fuera_del_subconjunto_T4`/`_T5`.
Busqueda confirmo que `v4_tareas.py` (reentrena un modelo YA restringido al
subconjunto, no puede predecir fuera de el) y `v9_perturbaciones.py` (solo usa
`matriz_confusion` para T3, nunca T4/T5) no tienen el mismo bug.

## Efecto verificado

**Decorrelacion y maximo |rho| (D-V3-045):**

| Cifra | Antes | Despues |
|---|---:|---:|
| Combinaciones canal-clase sin decorrelar en G=50 (de 72) | 25 | **25 (sin cambio)** |
| Combinaciones canal-clase sin decorrelar en G=100 (de 72) | 20 | 15 |
| Maximo \|rho\| (formula vieja, recorrido completo de `acf_curva`) | hasta 9,61\* | -- |
| Maximo \|rho\| (formula vieja, recorrido real de `n_efectivo_protocolo`, se detiene en el primer rho<=0) | hasta 1,21\* | -- |
| Maximo \|rho\| (formula nueva, en todos los contextos verificados) | -- | **<= 1,00** (garantizado por Cauchy-Schwarz) |
| N_ef de F0/Ia, bloque final (prueba) | 58,90 | **59,19** |
| N_ef de F3/Ia, bloque final (prueba) | 6,42 | 6,73 |
| N_ef de F4/Ia, bloque final (prueba) | 5,38 | 5,71 |
| N_ef de F5/Ia, bloque final (prueba) | 5,99 | 6,31 |
| Longitudes de bloque del bootstrap (`v5_bootstrap.csv`) e IC95 | sin cambios | sin cambios |

\* Recomputado para este reporte con la formula vieja (nunca se guardaba el
maximo global en ningun artefacto); confirma que el bug producia valores
imposibles para una correlacion, consistente con la cifra 1,117 citada por
el director (de un contexto puntual no identificado exactamente, pero del
mismo orden de magnitud que lo recomputado aqui).

**T4/T5 en la ablacion, bloque "prueba" (D-V3-046):**

| Conjunto | macro-F1(T4) antes | macro-F1(T4) despues | macro-F1(T5) antes | macro-F1(T5) despues |
|---|---:|---:|---:|---:|
| S_RAW | 0,9093 | 0,9082 | 1,0000 | 1,0000 |
| S_ELEC | 0,7137 | 0,6306 | 0,4092 | 0,3021 |
| S_CORR | 0,7338 | 0,6247 | 0,4485 | 0,3323 |
| S_BUS | 0,1346 | 0,1201 | 0,3185 | 0,1457 |
| S_TABS | 0,8540 | 0,8531 | 1,0000 | 1,0000 |
| S_T1 | 0,3172 | 0,1904 | 1,0000 | 0,6885 |
| S_T2 | 0,7364 | 0,7243 | 0,5844 | 0,4453 |
| S_T3 | 0,6793 | 0,6246 | 0,9546 | 0,9269 |
| S_TREL | 0,8644 | 0,8642 | 1,0000 | 1,0000 |
| S_ELEC_TREL | 0,8973 | 0,8971 | 1,0000 | 1,0000 |
| S_HIST | 0,9197 | 0,9186 | 1,0000 | 1,0000 |
| S_CTRL | 0,1613 | 0,1613 | 0,0000 | 0,0000 |

**Lectura honesta:** el efecto es mayor en los conjuntos sin variables
electricas completas (S_ELEC, S_CORR, S_T1-S_T3), donde el modelo reentrenado
predice con mas frecuencia una familia fuera del subconjunto cuando la clase
real es de la otra familia -- esas predicciones ya no se descartan, cuentan
como error, bajando el macro-F1(T4)/(T5) reportado. No cambia la conclusion
cualitativa de la ablacion (S_RAW sigue siendo el mejor conjunto, S_CTRL el
control negativo con desempeno mas bajo), pero las cifras exactas de la
vista filtrada son ahora correctas.

**Consecuencia textual corregida (no pedida explicitamente, necesaria para
no dejar una cifra desactualizada):** la limitacion dinamica `L7-v3`
(`src/close_f7_v3.py`) cita la retencion de macro-F1(T4) de S_ELEC frente a
S_RAW en prueba -- bajo de 78,5% a **69,4%** tras D-V3-046. Se reejecuto
`close_f7_v3.py` (lee el numero de archivo, sin texto escrito a mano que
corregir) y `v10_cierre.py`.

## Alcance verificado

`outputs/v3/manifiesto_particiones.csv`: hash SHA-256 **identico**
(`5c1ae4bd...dfbda60`). Los 11 modelos congelados (`elegido_RF`,
`competidor_HGB`, B0-B4 incluyendo `B4_sin_pesos`, `IsolationForest`,
`OneClassSVM`, `PCA_monitoring`): hash **identico**. `outputs/v3/predicciones/`
y `outputs/v3/models/`: `git status --short` no reporta ningun cambio en
ninguno de los dos directorios.

**Scripts regenerados, en orden:** `v2_particiones.py` -> `v2_acf_neff.py` ->
`v13_oe1_tablas.py` -> `v15_oe1_analisis.py` -> `v5_incertidumbre.py` (sin
cambios en sus salidas) -> `v6_ablacion.py` -> `v11_figuras_tesis.py` ->
`close_f7_v3.py` -> `v10_cierre.py`.

**NO regenerado** (se verifico que sus entradas no cambian):
`v12_figuras_tesis_complementarias.py` -- no lee ninguna tabla afectada por
D-V3-045/046.

**NO se ejecuto `run_all_v3.py --verificar`** (instruccion explicita de esta
tarea); se corrio cada script afectado de forma individual.

## Pruebas

`tests/test_v17_acf_sesgada.py` (nuevo, 16 pruebas, 4 omitidas por no tener
`statsmodels` instalado -- se usa la formula directa en su lugar, como se
pidio): `|rho(h)| <= 1` para todo h en series aleatorias y reales; coincide
con la formula directa `dot(x[:-h],x[h:])/dot(x,x)`; coincide con
`statsmodels.tsa.stattools.acf(adjusted=False)` si esta instalado; N_ef sigue
acotado por N (invariante de D-V3-039). **95/95 en total** (83 anteriores +
12 nuevas que corren; 4 omitidas por falta de `statsmodels`).

## Tabla de auditoria

`outputs/v3/tables/v17_auditoria_antes_despues.csv` (1007 filas: tabla, fila,
columna, antes, despues), cubre `v2_acf_resumen.csv`, `v2_eleccion_gap.csv`,
`v2_tamano_efectivo.csv`, `v6_ablacion.csv`, `v6_ablacion_por_familia.csv`,
`oe1/oe1_t5_dependencia.csv`, `v10_limitations.csv`.

## Discrepancias encontradas frente a lo esperado

La cifra de "25 combinaciones sin decorrelar en G=50" citada como "antes" por
el director coincide EXACTAMENTE con el valor ya presente antes de esta
correccion y **no cambia** despues de corregir el sesgo -- la inflacion del
estimador viejo es insuficiente, a esa escala de `n` (miles de filas de
desarrollo por clase) y `h=50`, para mover algun `rho(50)` a traves del
umbral `1/e`. El cambio real esta en N_ef (bloques pequenos, `h` grande
frente a `n`) y en G=100 (unico candidato cuyo conteo de combinaciones sin
decorrelar cambio, de 20 a 15; no afecta la eleccion de G porque G=100 ya era
inviable por soporte). No se encontro ningun artefacto del repositorio que
ya contuviera el numero "1,117" citado por el director como referencia
puntual; se recomputo el maximo \|rho\| de la formula vieja para este reporte
(ver tabla de "Efecto verificado" arriba) y se confirma que el bug producia
valores \|rho\| > 1 del mismo orden de magnitud.

Hallazgo no solicitado pero reportado: `close_f7_v3.py::L7-v3` citaba una
cifra de retencion de macro-F1(T4) que se volvio desactualizada tras corregir
D-V3-046 (`v6_ablacion.csv`); se reejecuto para mantenerla correcta (ver
arriba), igual que el patron ya establecido en D-V3-043 para `L11-v3`.
