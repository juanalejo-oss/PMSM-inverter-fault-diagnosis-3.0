# RESUMEN V1 — Datos y procedencia (revisión Prof. Gabriel Mejía, protocolo v3)

**Rama:** `rev-gm2` · **Fecha:** 2026-12-01 · **Sigue:** `ops/protocolo_v3.md` §1, §4.1, §11.

No se modificó `raw_data/` ni ningún output de versiones anteriores. No se entrenó ni evaluó ningún modelo.

## 1. Manifiesto de los 9 archivos originales (hash SHA-256)

| Clase | Archivo | SHA-256 | Tamaño (bytes) | Líneas |
|---|---|---|---:|---:|
| F0 | normal_operation/NORMAL_OP.csv | `b85cb598c069b08795459728d10a5b294f56b9033b748d0dfcf71ad320e86146` | 249109 | 4295 |
| F1 | fault_scenarios/HB2_HIGH_SIDE_OC.csv | `daf09471ef2ca0374b9041cf4af02b2379fd4335c0708938739b01487ac61b63` | 40135 | 692 |
| F2 | fault_scenarios/HB3_LOW_SIDE_OC.csv | `355286e7cb480a8aa23ff5cad7722b8eacaad545328ceea965012b73630be216` | 65075 | 1122 |
| F3 | fault_scenarios/HB1_LOW_SIDE_SC.csv | `e827ab496623b7486c67a6a4f922dc0cdddb5bcff3cf5eea3b64826a77e9c5ef` | 23603 | 407 |
| F4 | fault_scenarios/HB2_HIGH_SIDE_SC.csv | `82d35f81cb65a318793748fe7addcf205e8dacd3cd200639c6fac3cb41d11a21` | 19777 | 341 |
| F5 | fault_scenarios/HB3_HIGH_SIDE_SC.csv | `d38c3e91baf04a2cc63db3d1239c20948e89a882a0d5cc802a9df581e4b43379` | 23895 | 412 |
| F6 | fault_scenarios/HB1_OVER_TEMP.csv | `e4103969fda756f15699deedf7113886d2bdc06a60e13100768462f3d62c8022` | 49531 | 854 |
| F7 | fault_scenarios/HB1&2_OVER_TEMP.csv | `a3dd1a10450add407dd6fb0b0f9151fa0e5344a910693437158589f5989e0846` | 100629 | 1735 |
| F8 | fault_scenarios/HB3_OVER_TEMP.csv | `ce3529400801924d4700e6353479749f12a67e8c4a142254c53263c2b2df16a9` | 59971 | 1034 |

**DOI del dataset:** `10.5281/zenodo.14482932`. **Verificación de versión contra Zenodo:** no intentada en esta ejecución (sin consulta de red); se declara explícitamente, no se asume coincidencia.

## 2. Filas por clase: antes y después

| Clase | Original (sin dedup) | Política vieja (`build_dataset.py`, D-F2-004) | Política nueva (protocolo v3, run_id+timestamp+8 valores) | Idéntico en orden y valores a `dataset_CSV.csv` |
|---|---:|---:|---:|---|
| F0 | 4295 | 4289 (−6) | 4295 (−0) | Sí |
| F1 | 692 | 692 (−0) | 692 (−0) | Sí |
| F2 | 1122 | 1121 (−1) | 1122 (−0) | Sí |
| F3 | 407 | 407 (−0) | 407 (−0) | Sí |
| F4 | 341 | 334 (−7) | 341 (−0) | Sí |
| F5 | 412 | 410 (−2) | 412 (−0) | Sí |
| F6 | 854 | 854 (−0) | 854 (−0) | Sí |
| F7 | 1735 | 1734 (−1) | 1735 (−0) | Sí |
| F8 | 1034 | 1034 (−0) | 1034 (−0) | Sí |
| **Total** | **10892** | **10875** (−17) | **10892** (−0) | **9/9** |

**Hallazgo clave (V1 PASO 3, D-V3-004):** las 17 filas que la política vieja eliminaba por tener los mismos 8 valores que otra fila de la misma clase **no comparten `timestamp_raw`** con esa fila — son lecturas idénticas en instantes distintos (plausible con valores ADC de rango acotado), no errores de registro duplicado. Bajo la política nueva del protocolo v3, ninguna se elimina: `data/processed/dataset_v3.csv` tiene **10 892 filas**, las mismas que el total original sin deduplicar. Detalle fila por fila en `outputs/v3/tables/v1_duplicados_previos.csv`.

## 3. Calidad temporal por corrida

| Clase | n | Duración (s) | dt mediana (s) | dt p5 | dt p95 | dt mín | dt máx | dt nulos | Discontinuidades (>0,3s) | Timestamps distintos | f_s efectiva (Hz) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| F0 | 4295 | 438,955 | 0,101 | 0,100 | 0,104 | 0,066 | 0,137 | 0 | 0 | 4295 | 9,901 |
| F1 | 692 | 70,623 | 0,101 | 0,100 | 0,104 | 0,068 | 0,136 | 0 | 0 | 692 | 9,901 |
| F2 | 1122 | 114,582 | 0,101 | 0,100 | 0,104 | 0,066 | 0,136 | 0 | 0 | 1122 | 9,901 |
| F3 | 407 | 41,513 | 0,101 | 0,100 | 0,104 | 0,066 | 0,136 | 0 | 0 | 407 | 9,901 |
| F4 | 341 | 34,755 | 0,101 | 0,100 | 0,104 | 0,068 | 0,136 | 0 | 0 | 341 | 9,901 |
| F5 | 412 | 42,016 | 0,101 | 0,100 | 0,104 | 0,068 | 0,135 | 0 | 0 | 412 | 9,901 |
| **F6** | **854** | 87,188 | 0,101 | 0,099 | 0,1034 | 0,000 | **3,921** | **37** | 1 | **817** | 9,901 |
| F7 | 1735 | 177,270 | 0,101 | 0,100 | 0,104 | 0,066 | 0,137 | 0 | 0 | 1735 | 9,901 |
| F8 | 1034 | 105,588 | 0,101 | 0,100 | 0,1034 | 0,067 | 0,137 | 0 | 0 | 1034 | 9,901 |

**Confirmación explícita de la cifra del profesor (F6, HB1_OVER_TEMP.csv):** n=854, timestamps distintos=817, dt nulos=37, dt máximo=3,921 s — **las cuatro coinciden exactamente**. CONFIRMADO.

**Frecuencia efectiva:** ~9,9 Hz en las 9 corridas, consistente con el `delay(100)` del firmware (`code/dataAcq.cpp`) más un pequeño overhead de registro.

## 4. Confirmado y no confirmado sobre timestamps y sensores

**Confirmado** (desde `code/dataAcq.cpp`):
- El orden de las 8 señales en el código (pines 0–7) coincide exactamente con `Ia, Ib, VDC, IDC, T1, T2, T3, VD`.
- El pin 7 (`VD`) corresponde a la variable de código `Driver_voltage`, **no** "tensión diferencial" — corregido en `metadata/sensor_specs.csv`.
- El firmware **no genera ningún timestamp**: no hay `millis()`, RTC ni campo de tiempo en `Serial.println`. El prefijo `HH:MM:SS.mmm` de los archivos originales **no puede venir del dispositivo** — debe haberlo agregado el programa que registró el puerto serie en el equipo de adquisición, con el reloj de ese equipo.

**No confirmado (declarado explícitamente, sin inventar):**
- Qué programa exacto generó las marcas de tiempo (monitor serial de Arduino IDE u otro).
- V_ref del ADC, sensibilidad real calibrada de cada ACS712, circuito exacto de `VD`.
- Si hay un retardo de buffer entre la lectura real y el registro de la marca de tiempo.

Detalle completo: `docs/diccionario_datos.md`.

## 5. Auditoría descriptiva global (integridad, no selección de variables)

Variación intraclase (promedio) vs. entre clases, por variable (sin p-valores):

| Variable | Varianza intraclase (prom.) | Varianza entre clases | Razón entre/intra |
|---|---:|---:|---:|
| Ia | 3899,82 | 380,45 | 0,098 |
| Ib | 4040,16 | 505,08 | 0,125 |
| VDC | 1,33 | 0,09 | 0,067 |
| IDC | 1,64 | 0,03 | 0,019 |
| **T1** | 41,98 | **4836,93** | **115,2** |
| T2 | 144,28 | 706,20 | 4,89 |
| T3 | 93,41 | 1320,08 | 14,13 |
| VD | 1,33 | 0,01 | 0,005 |

Las tres variables térmicas (T1–T3) concentran casi toda la varianza "entre clases" frente a su propia varianza intraclase; las eléctricas (Ia, Ib) y de bus (VDC, IDC, VD) varían más dentro de cada clase que entre clases. **Esto es una observación descriptiva de integridad, no una selección de variables para modelado** (eso es tarea de V3/V4).

0 variables saturadas de forma generalizada (0 o 1023); sin atípicos masivos (ver `v1_descriptivos_por_clase.csv`, columna `n_atipicos_3_5_mad`, marcados sin eliminar).

**Observación sin inferencia causal:** en los perfiles térmicos (`v1_perfiles_termicos.png`), T1 en F6 y T2 en F7 muestran una caída inicial seguida de una leve recuperación antes de terminar la corrida, en vez de una tendencia monótona — se deja como observación para quien redacte el capítulo de resultados.

**Corrección de figuras (2026-12-01, a solicitud del autor, sin tocar datos ni tablas):**
- `v1_perfiles_termicos`: los marcadores de inicio (▶) y fin (■) ahora caen sobre cada una de las tres curvas T1, T2 y T3 (color de la curva), no en su promedio.
- `v1_cronologia_corridas`: las barras se ordenan por hora real de inicio (no por clase) y se dibujan sobre un eje de hora del día real. **Orden real de los ensayos:** **F0 → F1 → F2 → F6 → F7 → F8 → F3 → F4 → F5.**

## 6. Archivos generados en este bloque

**Datos:** `data/processed/dataset_v3.csv` (10892 filas) · `src/config_v3.py` · `src/ingest_raw.py` · `src/v1_calidad_duplicados.py` · `src/v1_auditoria_descriptiva.py`

**Tablas** (`outputs/v3/tables/`): `v1_filas_no_interpretables.csv` (0 filas) · `v1_correspondencia_por_clase.csv` · `v1_manifiesto_archivos.csv` · `v1_calidad_temporal.csv` · `v1_duplicados_previos.csv` (17 filas) · `v1_duplicados_politica_nueva.csv` · `v1_descriptivos_por_clase.csv` (72 filas) · `v1_variacion_intra_entre.csv`

**Figuras** (`outputs/v3/figures/`, PDF + PNG): `v1_series_temporales` · `v1_perfiles_termicos` · `v1_distribuciones_por_clase` · `v1_cronologia_corridas`

**Documentación:** `docs/diccionario_datos.md` · `metadata/sensor_specs.csv` (corregido)

**Pruebas:** `tests/test_ingesta_v3.py` · `outputs/v3/tests_v1.txt`

## 7. Resultado de las pruebas

```
8 passed in 1.40s
```

Las 8 pruebas verifican: filas por clase coinciden con la correspondencia reportada; hashes de `raw_data/` sin cambios desde el manifiesto; ningún metadato en la lista de predictores; `dataset_v3.csv` sin `Temp_Diff_Max`; sin `row_id` repetidos por `run_id`; `t_s` no decreciente salvo filas con bandera `dt_negativo`; el manifiesto cubre las 9 corridas; 0 líneas no interpretables. Salida completa en `outputs/v3/tests_v1.txt`.

## 8. Decisiones registradas

`ops/decision_log.md`: D-V3-003 (ingesta), D-V3-004 (duplicados), D-V3-005 (diccionario/sensor_specs/origen del timestamp), D-V3-006 (auditoría descriptiva, aclaración de integridad vs. selección).
