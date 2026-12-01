# RESUMEN V3 — Variables (revisión Prof. Gabriel Mejía, protocolo v3)

**Rama:** `rev-gm2` · **Fecha:** 2026-12-01 · **Sigue:** `ops/protocolo_v3.md` §4.

No se abrió el bloque de prueba para nada distinto de aplicar transformadores ya ajustados con train. No se entrenó ni evaluó ningún modelo de clasificación. No se modificó `raw_data/` ni ningún output de versiones anteriores.

## 1. Los 14 conjuntos de la tabla 4.2 (16 transformadores: `S_WIN_L` en L=5,10,20)

| Conjunto | Tipo | Parámetros ajustados con train | Columnas de salida |
|---|---|---|---|
| S_RAW | Selección | Ninguno | Ia, Ib, VDC, IDC, T1, T2, T3, VD |
| S_ELEC | Selección | Ninguno | Ia, Ib, VDC, IDC, VD |
| S_CORR | Selección | Ninguno | Ia, Ib |
| S_BUS | Selección | Ninguno | VDC, IDC, VD |
| S_TABS | Selección | Ninguno | T1, T2, T3 |
| S_T1 / S_T2 / S_T3 | Selección | Ninguno | T1 / T2 / T3 |
| S_TREL | Diferencia fila a fila | Ninguno | T1−T2, T1−T3, T2−T3, rango_T |
| S_ELEC_TREL | S_ELEC + S_TREL | Ninguno | 9 columnas |
| **S_HIST** | Con ajuste | **T_ref** (máx. de medianas T1-T3 en F0-train) | S_RAW + Temp_Diff_Max |
| S_CTRL | Selección (control negativo) | Ninguno | t_s |
| S_WIN_5 / S_WIN_10 / S_WIN_20 | Ventana causal | Ninguno (sin referencia externa) | S_RAW × 4 estadísticos = 32 columnas |
| **S_FASE** | Con ajuste | **offset_Ia, offset_Ib** (mediana F0-train) | Ia, Ib, VDC, IDC, VD, Ic_est, i_α, i_β |

**Código:** `src/features_v3.py` (transformadores, `fit`/`transform` compatibles con scikit-learn) · `src/v3_variables.py` (aplicación sobre las particiones de V2).

## 2. Ecuaciones

**`Temp_Diff_Max` (S_HIST):** `T_ref = max(mediana(T1|F0,train), mediana(T2|F0,train), mediana(T3|F0,train))`; `Temp_Diff_Max = T_ref − min(T1,T2,T3)`. Verificación de signo (NTC inverso): confirmada numéricamente sobre F8 (T3 medio=362,3 bajo=caliente → `Temp_Diff_Max` medio=150,7 alto). `T_ref` por pliegue: 514 / 514 / 513 (`v3_temp_diff_max_constantes.csv`).

**`S_FASE`:** `Ia_c=Ia−offset_Ia`; `Ib_c=Ib−offset_Ib`; `Ic_est=−(Ia_c+Ib_c)`; `i_α=Ia_c`; `i_β=(Ia_c+2·Ib_c)/√3`. `offset_Ia`≈531-532, `offset_Ib`≈389-393 según el pliegue (`v3_fase_constantes.csv`).

**`S_WIN_L`:** media, desviación estándar, rango y diferencia-con-anterior, ventana causal de L lecturas, dentro de cada (sub-)segmento de partición (respeta discontinuidades de V1).

## 3. Hallazgo de V2 aplicado a la documentación (sin cambiar ninguna fórmula)

Por instrucción explícita del autor, dado el hallazgo D-V3-008 (Ia/Ib con ACF periódica, periodo ~46 muestras, compatible con *aliasing* de la frecuencia eléctrica real, muestreo efectivo ~9,9 Hz):

- **`S_WIN_L`** se documenta (código y `docs/variables_v3.md`) como una **envolvente lenta muestreada**, **no un valor eficaz (RMS)** ni una forma de onda real — con L≤20 no se puede resolver un ciclo completo de esa periodicidad.
- **`S_FASE`**: `Ic_est`, `i_α`, `i_β` se calculan sobre muestras **secuenciales y submuestreadas**; **no representan la corriente instantánea real de la fase C** ni una forma de onda trifásica fiel.

Ninguna ecuación ni parámetro del protocolo cambió por este hallazgo; solo se corrigió cómo deben leerse estas salidas. Detalle: `ops/decision_log.md` D-V3-012, D-V3-013; `docs/variables_v3.md`.

## 4. Filas perdidas por ventana causal

| L | train (×3 pliegues) | val (×3 pliegues) | test | **Total** |
|---:|---:|---:|---:|---:|
| 5 | 40+40+40 | 36+36+36 | 36 | **264** |
| 10 | 90+90+90 | 81+81+81 | 81 | **594** |
| 20 | 190+190+190 | 171+171+171 | 171 | **1254** |

Patrón: 9 clases × (L−1) por partición (=train o val o test), más 1×(L−1) adicional en cada **train** por la única discontinuidad real del dataset (F6, `row_id`=148, dt=3,921s), que está siempre dentro del train de los 3 pliegues. Detalle completo (por clase, pliegue y partición): `outputs/v3/tables/v3_ventanas_filas_perdidas.csv`.

## 5. Serialización

`outputs/v3/features/constantes_transformadores.json`: columnas de entrada/salida (orden), unidades y constantes (por pliegue, para `S_HIST`/`S_FASE`) de los 16 conjuntos.

## 6. Resultado de las pruebas

```
28 passed in 7.77s
```

(10 de V3 + 18 de V0-V2): alterar validation/prueba no cambia parámetros ajustados; alterar filas futuras de una corrida no cambia la ventana de una fila anterior (causalidad); transform es idéntico en "entrenamiento" e "inferencia" (misma fórmula, mismas constantes); ningún metadato es predictor salvo `t_s` en `S_CTRL` (control negativo); la ventana no cruza la discontinuidad conocida de F6 ni un límite de partición; `transform()` exige `run_id` y lanza error si falta; una entrada que mezcla 3 clases da, para cada una, el mismo resultado que transformarla sola; train+val de una misma corrida en una sola llamada no deja que la ventana cruce la brecha entre ellos; el resultado sobre una entrada combinada (3 clases × train/val) es idéntico, fila por fila, al de transformar cada corrida y partición por separado. Salida completa en `outputs/v3/tests_v3.txt`.

## 6bis. Corrección de riesgo antes de V4 (D-V3-015)

A solicitud del autor, antes de empezar V4 (que entrena con todas las clases juntas): `CausalWindow.transform()` ya no asume que recibe una sola corrida. Ahora exige `run_id` (error explícito si falta), abre un sub-segmento nuevo ante cualquier salto de `row_id` (límite de partición o brecha) o discontinuidad marcada en V1, y es seguro con índices de entrada repetidos (trabaja sobre un índice posicional propio y reetiqueta al final por posición, no por búsqueda de etiqueta). De paso se corrigió el mismo riesgo de índice duplicado en los *helpers* `filas_de`/`_filas_de` (ahora indexan por `(FDD, row_id)`, único en todo el dataset, en vez de un `RangeIndex` nuevo por llamada). Ninguna tabla ni figura de V3 cambió — el riesgo era real mirando hacia V4, no un error ya presente en los resultados ya comprometidos.

## 7. Archivos generados en este bloque

**Código:** `src/features_v3.py` · `src/v3_variables.py`

**Tablas** (`outputs/v3/tables/`): `v3_temp_diff_max_constantes.csv` · `v3_fase_constantes.csv` · `v3_ventanas_filas_perdidas.csv`

**Features serializadas:** `outputs/v3/features/constantes_transformadores.json`

**Documentación:** `docs/variables_v3.md`

**Pruebas:** `tests/test_features_v3.py` · `outputs/v3/tests_v3.txt`

## 8. Decisiones registradas

`ops/decision_log.md`: D-V3-011 (transformadores, `Temp_Diff_Max`), D-V3-012 (ventanas causales, advertencia de aliasing), D-V3-013 (`S_FASE`, advertencia de aliasing), D-V3-014 (serialización), D-V3-015 (ventanas seguras con varias corridas, corrección previa a V4).
