# Conjuntos de variables v3 — ecuaciones y supuestos (protocolo v3 §4)

**Código:** `src/features_v3.py` (transformadores) · `src/v3_variables.py` (aplicación sobre las particiones de V2).
**Todo transformador con parámetros se ajusta (`.fit`) SOLO con el entrenamiento del pliegue correspondiente**; el bloque de prueba solo recibe `.transform()` con los parámetros ya ajustados en el pliegue 3 (igual que el resto del proyecto, D-F5-004/REV-GM).

## 1. Conjuntos sin parámetros (selección o diferencias fila a fila)

`S_RAW`, `S_ELEC`, `S_CORR`, `S_BUS`, `S_TABS`, `S_T1`, `S_T2`, `S_T3`: selección directa de columnas ya existentes, sin ajuste.

`S_TREL` = T1−T2, T1−T3, T2−T3, max(T)−min(T): diferencias fila a fila, sin nivel absoluto, sin ajuste. `S_ELEC_TREL` = `S_ELEC` + `S_TREL`.

## 2. `S_HIST` (solo referencia histórica) — `Temp_Diff_Max`

**Ecuación:** `T_ref = max(mediana(T1|F0,train), mediana(T2|F0,train), mediana(T3|F0,train))`; `Temp_Diff_Max = T_ref − min(T1, T2, T3)`, en cuentas ADC.

**Verificación de signo:** el sensor NTC es **inverso** (`docs/diccionario_datos.md`): a mayor temperatura real, **menor** cuenta ADC. Por tanto `min(T1,T2,T3)` selecciona siempre el sensor más caliente de esa fila, y `T_ref − min(...)` **crece** cuanto más caliente está ese sensor respecto a la referencia fría de F0-train. Verificado numéricamente en `src/v3_variables.py` sobre F8 (pliegue 3, validation): T3 medio=362,3 (bajo ⇒ caliente), `Temp_Diff_Max` medio=150,7 (alto) — signo consistente.

**Constantes por pliegue** (`outputs/v3/tables/v3_temp_diff_max_constantes.csv`): `T_ref` va de 513 a 514 cuentas según el pliegue (medianas de F0-train muy estables entre pliegues).

## 3. `S_CTRL` — control negativo

Solo `t_s`. **Nunca debe usarse como predictor de un modelo final** (protocolo §4.2); si en V6 alcanza un desempeño alto, es evidencia de **confusión de sesión** (la clase coincide con el momento del día en que se ensayó), no una señal diagnóstica válida.

## 4. `S_WIN_L` (L=5, 10, 20) — ventanas causales

**Ecuación:** por canal, sobre una ventana causal de L lecturas terminando en la fila actual (solo pasado): media, desviación estándar, rango (máx−mín) y diferencia con la lectura anterior. Se calculan dentro de cada segmento de partición, y dentro de cada sub-segmento delimitado por una discontinuidad marcada en V1 (`discontinuidad`, dt>0,3s); las primeras L−1 filas de cada (sub-)segmento quedan sin ventana completa y se descartan. Sin parámetros ajustados con train (no usan ninguna referencia externa).

**Filas perdidas por L** (`outputs/v3/tables/v3_ventanas_filas_perdidas.csv`, suma sobre las 9 clases, los 3 pliegues de desarrollo y el bloque de prueba): L=5 → 264 filas; L=10 → 594 filas; L=20 → 1254 filas. El dataset tiene una sola discontinuidad real (F6, `row_id`=148, dt=3,921s), que agrega L−1 filas perdidas adicionales en ese sub-segmento, además de las L−1 del inicio de cada partición.

**⚠️ Lectura correcta de sus salidas (hallazgo D-V3-008, V2 — a solicitud del autor, sin cambiar ninguna fórmula):** la ACF de Ia e Ib muestra un patrón **periódico** con periodo ~46 muestras, compatible con **aliasing** de la frecuencia eléctrica real del motor (el muestreo efectivo es ~9,9 Hz, muy por debajo de cualquier frecuencia eléctrica real de un motor en operación). En consecuencia, los 4 estadísticos de `S_WIN_L` (L≤20, muy por debajo del periodo observado) son una **envolvente lenta muestreada** de Ia/Ib, **no un valor eficaz (RMS)** ni una reconstrucción de la forma de onda real: con una ventana más corta que el periodo real (aliasado), **no puede resolverse un ciclo completo** de esa periodicidad. Esto no invalida su uso como *feature* descriptivo para clasificación (igual puede contener información discriminante), pero **no debe interpretarse como una medición de corriente eficaz real**.

## 5. `S_FASE` — corriente de fase C estimada y componentes de Clarke

**Ecuación:** `offset_Ia`, `offset_Ib` = mediana de F0 en el entrenamiento (del pliegue correspondiente); `Ia_c = Ia − offset_Ia`; `Ib_c = Ib − offset_Ib`; `Ic_est = −(Ia_c + Ib_c)`; `i_α = Ia_c`; `i_β = (Ia_c + 2·Ib_c) / √3`.

**Constantes por pliegue** (`outputs/v3/tables/v3_fase_constantes.csv`): `offset_Ia` ≈531-532, `offset_Ib` ≈389-393 cuentas, según el pliegue.

**Supuestos declarados (protocolo §4.4, no verificables con este dataset):**
- Sistema trifásico de tres hilos **sin componente de secuencia cero** (por eso `Ic_est = −(Ia+Ib)` es válido algebraicamente).
- Las 8 lecturas de una misma fila son **secuenciales**, no simultáneas: un único ADC multiplexado en 8 pines (`code/dataAcq.cpp`), no 8 canales de adquisición en paralelo.

**⚠️ Advertencia adicional (hallazgo D-V3-008, V2 — a solicitud del autor, sin cambiar ninguna fórmula):** dado que Ia e Ib muestran ACF periódica compatible con aliasing (periodo ~46 muestras, muestreo ~9,9 Hz), `Ic_est`, `i_α` e `i_β` se calculan sobre muestras **secuenciales Y submuestreadas** de señales cuya frecuencia real está muy por encima de la frecuencia de muestreo. **No representan la corriente instantánea real de la fase C ni una forma de onda trifásica fiel** — son una reconstrucción algebraica a partir de lecturas ya aliasadas de Ia e Ib, útil como *feature* adicional, no como medición física de la fase C.

## 6. Serialización

Cada transformador serializa sus constantes, columnas de entrada/salida (orden) y unidades en `outputs/v3/features/constantes_transformadores.json` (16 conjuntos: los 14 de la tabla 4.2, con `S_WIN_L` desagregado en `S_WIN_5`/`S_WIN_10`/`S_WIN_20`).
