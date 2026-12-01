# RESUMEN V2 — Particiones y dependencia temporal (revisión Prof. Gabriel Mejía, protocolo v3)

**Rama:** `rev-gm2` · **Fecha:** 2026-12-01 · **Sigue:** `ops/protocolo_v3.md` §3, §7.1–7.2.

No se abrió el bloque de prueba para nada que no fuera contar filas. No se eligió nada por desempeño de clasificación. No se modificó `raw_data/` ni ningún output de versiones anteriores. No se entrenó ni evaluó ningún modelo.

## 1. G elegido y justificación

**G = 50.**

Ningún candidato de {25, 50, 100} decorrelaciona (|ρ(G)|<1/e) en **todos** los canales y las 9 clases dentro del horizonte evaluado (h hasta 200):

| G candidato | Decorrelación en TODOS canal×clase | Combinaciones sin decorrelar | Viable por soporte (pliegue 1 ≥50) | Soporte mínimo (clase) |
|---:|---|---:|---|---:|
| 25 | No | 24 | Sí | 99 (F4) |
| 50 | No | 25 | Sí | 61 (F4) |
| 100 | No | 20 | **No** | −12 (F4) |

Por la regla del protocolo v3 §3.3 ("si ningún candidato cumple la decorrelación: se usa G=50 y se declara explícitamente 'decorrelación no alcanzada dentro del horizonte evaluado'"), **se elige G=50**. Se declara explícitamente: **decorrelación no alcanzada dentro del horizonte evaluado (h≤200) para 25 combinaciones canal×clase.** G=100 además deja de ser viable por soporte en F3, F4 y F5 (clases más pequeñas; F4 llega a soporte **negativo** en el pliegue 1).

## 2. Hallazgo relevante sobre la ACF de Ia/Ib: posible aliasing

`outputs/v3/figures/v2_acf_curvas.png` muestra que **Ia e Ib tienen un patrón periódico** en su ACF (vuelven a ρ≈1 cada ~45–50 muestras, en casi todas las clases), en vez de decaer monótonamente. Dado el muestreo efectivo confirmado en V1 (~9,9 Hz), esto **es compatible con aliasing** de la frecuencia eléctrica real de las corrientes de fase (muy por encima de la frecuencia de muestreo) — **no se puede confirmar la frecuencia eléctrica real** sin un dato que no está en este repositorio; se dice como hipótesis compatible con la evidencia, nunca como hecho confirmado. Las térmicas (T1–T3 en F6–F8) sí muestran la decadencia lenta y monótona esperada de una deriva térmica, sin este patrón periódico.

Comparación con la función vieja `estimate_autocorrelation_and_neff()` (tope `max_lag=50`): para Ia, el `lag_decorrelacion` que devolvía **coincide** con el `primer_h` de la función nueva en las 9 clases (~8–9) — en este canal el tope de 50 no estaba censurando nada. El riesgo de censura sí se confirma en los canales térmicos de F6–F8, donde la ACF real tarda mucho más que 50 en decaer (ver tabla siguiente).

## 3. ACF resumida (tabla completa en `v2_acf_resumen.csv`)

| Clase | Canal | ρ(1) | ρ(25) | ρ(50) | ρ(100) | Primer h decorrelación |
|---|---|---:|---:|---:|---:|---|
| F6 | T1 | 0,981 | 0,915 | 0,817 | 0,560 | 141 |
| F7 | T1 | 0,912 | 0,891 | 0,867 | 0,795 | no alcanzado |
| F7 | T2 | 0,979 | 0,943 | 0,896 | 0,790 | no alcanzado |
| F8 | T2 | 0,757 | 0,703 | 0,658 | 0,530 | 152 |
| F8 | T3 | 0,938 | 0,768 | 0,535 | 0,176 | 71 |
| F0 | Ia | — | — | — | — | 9 (periódico después) |
| F7 | Ia | 0,954 | −0,942 | 0,820 | 0,440 | 9 (periódico después) |

La fila completa de las 72 combinaciones (9 clases × 8 canales) está en `outputs/v3/tables/v2_acf_resumen.csv`.

## 4. Tamaños por clase y pliegue

| Clase | Pliegue 1 (train/gap/val) | Pliegue 2 (train/gap/val) | Pliegue 3 (train/gap/val) | Brecha final / Prueba |
|---|---|---|---|---|
| F0 | 1644/50/564 | 2208/50/564 | 2772/50/564 | 50/859 |
| F1 | 204/50/83 | 287/50/83 | 370/50/83 | 50/139 |
| F2 | 374/50/141 | 515/50/141 | 656/50/141 | 50/225 |
| F3 | 90/50/45 | 135/50/45 | 180/50/45 | 50/82 |
| F4 | 61/50/37 | 98/50/37 | 135/50/37 | 50/69 |
| F5 | 91/50/46 | 137/50/46 | 183/50/46 | 50/83 |
| F6 | 268/50/105 | 373/50/105 | 478/50/105 | 50/171 |
| F7 | 619/50/223 | 842/50/223 | 1065/50/223 | 50/347 |
| F8 | 340/50/129 | 469/50/129 | 598/50/129 | 50/207 |

**Manifiesto:** `outputs/v3/manifiesto_particiones.csv` (23 293 filas). **SHA-256:** `5c1ae4bd59af7de0ff4a8f122471fe573157d5d57ed95078a3b652770dfbda60`.

## 5. Tamaño efectivo (N_ef, canal Ia; tabla completa en `v2_tamano_efectivo.csv`)

| Clase | N bruto (val. pliegue 3) | N efectivo (val. pliegue 3) | N bruto (prueba) | N efectivo (prueba) |
|---|---:|---:|---:|---:|
| F0 | 564 | 38,8 | 859 | 58,9 |
| F1 | 83 | 6,9 | 139 | 11,3 |
| F2 | 141 | 9,7 | 225 | 15,8 |
| F3 | 45 | 3,2 | 82 | 6,4 |
| F4 | 37 | 3,0 | 69 | 5,4 |
| F5 | 46 | 2,8 | 83 | 6,0 |
| F6 | 105 | 7,4 | 171 | 12,3 |
| F7 | 223 | 15,7 | 347 | 24,5 |
| F8 | 129 | 9,3 | 207 | 14,6 |

El N bruto sigue sobreestimando sustancialmente la información independiente real (igual que en REV-GM, ahora con una fórmula que no censura el horizonte en 50). **Se elimina el umbral fijo `N_EFFECTIVE_MIN=80`**; en texto se llama "soporte bruto orientativo" (protocolo §7.2).

## 6. Coincidencia del bloque de prueba v3 con la versión anterior (REV-GM)

| Clase | N prueba v3 | N prueba REV-GM (reconstruido) | Coincidentes por `row_id` | % coincidencia |
|---|---:|---:|---:|---:|
| F0 | 859 | 839 | 839 | 97,67% |
| F1 | 139 | 119 | 119 | 85,61% |
| F2 | 225 | 205 | 205 | 91,11% |
| F3 | 82 | 62 | 62 | 75,61% |
| F4 | 69 | 48 | 48 | 69,57% |
| F5 | 83 | 62 | 62 | 74,70% |
| F6 | 171 | 152 | 152 | 88,89% |
| F7 | 347 | 328 | 328 | 94,52% |
| F8 | 207 | 188 | 188 | 90,82% |

Coincidencia alta pero no total (69,6%–97,7%), esperable porque el bloque de prueba v3 se calcula sobre las 10 892 filas sin deduplicar (política nueva, D-V3-004: 0 filas eliminadas) mientras que el de REV-GM se calculaba sobre 10 875 filas deduplicadas (política vieja) con su propio `GAP=50`; el "último 20%" se desplaza unas pocas filas por esa diferencia de base. Se verificó que los tamaños reconstruidos de la versión anterior coinciden exactamente con `data/processed/dataset_split.csv` (`split=='test'`), confirmando que la reconstrucción del split anterior es correcta.

## 7. Resultado de las pruebas

```
18 passed in 2.31s
```

(8 de V1 + 10 de V2: ningún `row_id` en dos particiones del mismo pliegue; validación siempre posterior al entrenamiento en `t_s` (3 pliegues); la brecha tiene exactamente G=50 filas en cada pliegue y en la brecha final; el bloque de prueba es único y no varía por pliegue; la suma pliegue 3 + brecha final + prueba = total por clase.) Salida completa en `outputs/v3/tests_v2.txt`.

## 8. Archivos generados en este bloque

**Código:** `src/v2_particiones.py` · `src/v2_acf_neff.py`

**Tablas** (`outputs/v3/tables/`): `v2_coincidencia_prueba_anterior.csv` · `v2_eleccion_gap.csv` · `v2_g_elegido.txt` · `v2_tamanos_particiones.csv` · `v2_sensibilidad_gap_soporte.csv` · `v2_acf_resumen.csv` · `v2_tamano_efectivo.csv`

**Manifiesto:** `outputs/v3/manifiesto_particiones.csv`

**Figura:** `outputs/v3/figures/v2_acf_curvas.{pdf,png}`

**Pruebas:** `tests/test_particiones_v3.py` · `outputs/v3/tests_v2.txt`

## 9. Decisiones registradas

`ops/decision_log.md`: D-V3-007 (bloque de prueba y coincidencia), D-V3-008 (ACF y elección de G, hallazgo de periodicidad/aliasing en Ia-Ib), D-V3-009 (manifiesto, tamaño efectivo, sensibilidad al soporte).
