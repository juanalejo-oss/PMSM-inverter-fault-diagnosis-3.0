# RESUMEN V0 — Rama, entorno y registro del protocolo (revisión Prof. Gabriel Mejía, protocolo v3)

**Rama:** `rev-gm2` · **Fecha:** 2026-12-01.

No se ejecutó ningún análisis de los bloques V2–V10 antes de este registro.

## 1. Protocolo congelado

`ops/protocolo_v3.md` (movido desde la raíz, sin cambiar contenido).

- **Hash SHA-256 original (D-V3-000):** `8b4e09cc225ec2f9d1576aaf902f874c77e86affcf512b4cb5d631a52f493eec`
- **Hash tras la enmienda "no reescribir ingesta" (D-V3-001, §13):** `765c5dc87574b36f52a12eab1918c6732f526b0b8d93ed61a50e6f66d4c12281`
- **Hash tras dejar sin efecto esa enmienda, D-V3-002 (verificado: el lector sí funciona sobre los 9 archivos originales):** `1d81cfb521fc51951c1943d8022f06ec4e3d4a763df934ca6d01b4855c148c0e`

**Entorno registrado:** `requirements-lock.txt` (raíz) y `outputs/v3/ENTORNO.md` (Python 3.14.4; Windows 11 Home Single Language, build 10.0.26200).

## 2. Historial de aperturas del bloque de prueba (reconstruido en V0)

| Fecha y hora | Versión / commit | Qué se miró |
|---|---|---|
| 2026-09-07 20:30:12 -0500 | Protocolo original — cierre de F6 (`790b4ac`) | Apertura única del test (D-F6-001/002): métricas finales, matriz de confusión, ablación térmica F6–F8, robustez (% del rango del propio test). |
| 2026-09-07 → 2026-11-25 11:33:49 -0500 | Contacto accidental, no deliberado — corte 70/15/15 de `split_sensitivity_check()` | Metía observaciones del test oficial en la "validation" alternativa de esa prueba de sensibilidad. Corregido en D-REVGM-003 (`42cda79`). |
| 2026-11-25 11:53:07 -0500 | REV-GM ronda 1 (D-REVGM-005, `3b9e107`) | Reapertura por corrección de protocolo: GAP=50, evaluación de los 7 modelos, robustez corregida, Wilson CI retirado. |

Ninguna fila quedó "fecha no determinable".

## 3. Problemas encontrados (y su resolución)

**Problema 1 (inicialmente marcado bloqueante, luego resuelto como NO bloqueante):** los metadatos de §4.1 (`timestamp_raw`, `row_id`, `t_s`, `dt_s`) no estaban conectados al pipeline — `build_dataset.py` leía `raw_data/dataset_CSV.csv` (sin timestamp). Verificación posterior (D-V3-002): el lector propuesto SÍ funciona sin errores sobre los 9 archivos originales, con filas idénticas en orden y valores a `dataset_CSV.csv`. Implementado en V1.

**Problema 2 (recursos, sin cambios en el protocolo):** costo computacional de la búsqueda en rejilla completa de §5.2 (SVM con `probability=True`, 3 pliegues, 10 semillas, bootstrap de 1000). Se usará `n_jobs=-1` donde el estimador lo permita; si alguna etapa de V4 supera 2 horas, se detiene la ejecución y se avisa antes de seguir.

**Problema 3 (aclaración):** la coincidencia de `row_id` con el bloque de prueba histórico (§3.1) no se asume — se verifica explícitamente en V2 PASO 1 (ver `outputs/v3/RESUMEN_V2.md`).

## 4. Decisiones registradas

`ops/decision_log.md`: D-V3-000 (protocolo congelado), D-V3-001 (enmienda inicial, luego sin efecto), D-V3-002 (verificación técnica, Problema 1 resuelto).
