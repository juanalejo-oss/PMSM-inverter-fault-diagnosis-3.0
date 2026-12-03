# RESUMEN V13 - Tablas y figuras de OE1

Generado por `src/v13_oe1_tablas.py` a partir de archivos ya guardados (dataset_v3.csv, tablas de V1/V2/V6 y los 9 archivos crudos originales). No se reentrena ningun modelo ni se abre el bloque de prueba.

## Archivos generados (SHA-256)

- `figures/oe1/oe1_f5b_intervalos.pdf`: `6b8cf37fa295ecf6dd00a637592286b851b45a3ebb22264797c42a717c91f473`
- `figures/oe1/oe1_f5b_intervalos.png`: `54740b7d2eadb194389c15ceabe3098bef4a7a731d6ca67d074f85dcfb8b4c9c`
- `figures/oe1/oe1_f6_confusion_termica.pdf`: `eb4435251f16bbc73b475b4699edd2d8d5d7801eea73359ea2a70f692877e040`
- `figures/oe1/oe1_f6_confusion_termica.png`: `7cb062f7dcabb03ad98f2449a353489bfa4278b53e876ba7ed08a35a87893e96`
- `latex/oe1/oe1_t3_auditoria_corridas.tex`: `011fb01e423f21a70c70bc2c393f41f886d19c4cca79503443598e861dd13d17`
- `latex/oe1/oe1_t4_descriptivos_72.tex`: `2a41d2a1e471cec0e5630aa727786d48c7090ae22e127382c5be8ac428068d0a`
- `latex/oe1/oe1_t4_resumen.tex`: `f4a6313ac874cfc63a31b24ae7d4a0225d9326d6b38d5bc820adde6aea0f21db`
- `latex/oe1/oe1_t5_dependencia.tex`: `ab711dc8a4a4c77d787a1cd03f08b210e9cc3abc42bed4add121c9e4acf30189`
- `latex/oe1/oe1_t5b_termica_por_corrida.tex`: `e994d3a2b4690543908c8f53fef91a359dd698cc1ceefe971b72fe54a467966c`
- `tables/oe1/oe1_t3_auditoria_corridas.csv`: `083cd4f67e59af72485bcfae62e7dc7bf72642c2b682ae878eb78445ea5a73d6`
- `tables/oe1/oe1_t4_descriptivos_72.csv`: `df45a99d855638191803711ebd80aa0a078c4a3a6d1d36327690c905eb390dfe`
- `tables/oe1/oe1_t4_resumen.csv`: `1edd0c8c6bc0438f97ca931ec150fa30a8823538d93b6d2d0e351c115f6b394d`
- `tables/oe1/oe1_t5_dependencia.csv`: `d2a9ac040f38f54f973118b8d37c173ec58f8e3645b1f9a9a859fdeb51a08ee3`
- `tables/oe1/oe1_t5b_termica_por_corrida.csv`: `41ce2af56ffcf47955d7ccd4230014a42ab0c23c6b2d542ed548fb94e71c6849`

## Números clave

Filas por corrida (orden cronológico), `oe1_t3_auditoria_corridas.csv`:

- F0 (`NORMAL_OP.csv`, inicio 13:24:31.018): 4295 filas
- F1 (`HB2_HIGH_SIDE_OC.csv`, inicio 13:40:58.340): 692 filas
- F2 (`HB3_LOW_SIDE_OC.csv`, inicio 13:45:24.126): 1122 filas
- F6 (`HB1_OVER_TEMP.csv`, inicio 13:51:54.116): 854 filas
- F7 (`HB1&2_OVER_TEMP.csv`, inicio 13:54:44.222): 1735 filas
- F8 (`HB3_OVER_TEMP.csv`, inicio 14:21:14.698): 1034 filas
- F3 (`HB1_LOW_SIDE_SC.csv`, inicio 14:25:04.696): 407 filas
- F4 (`HB2_HIGH_SIDE_SC.csv`, inicio 14:27:43.060): 341 filas
- F5 (`HB3_HIGH_SIDE_SC.csv`, inicio 14:31:39.395): 412 filas

Total de filas: 10892 (esperado: 10 892).

Dos columnas distintas de filas repetidas en `oe1_t3_auditoria_corridas.csv` (mismo vector de 8 variables Ia..VD, dentro de la misma corrida): `n_filas_en_grupos_repetidos` cuenta TODAS las filas que pertenecen a un grupo con ese vector repetido y más de una marca de tiempo distinta (incluye la primera aparición de cada grupo); `n_filas_repetidas_sobrantes` cuenta solo las repeticiones después de la primera aparición de cada vector en la corrida (`DataFrame.duplicated(keep="first")`), que es el número de filas que sobrarían si se quedara solo la primera de cada grupo. Suma de `n_filas_repetidas_sobrantes` en las 9 corridas: **17**.

Combinaciones canal-clase que NO decorrelacionan en G = 50 (|rho_50| >= 1/e): **25** de 72 (`oe1_t5_dependencia.csv`).

Pausas entre el fin de una corrida y el inicio de la siguiente (orden cronológico, 8 pausas; la primera corrida -F0- no tiene corrida anterior): entre **82.9 s** (antes de F7, `HB1&2_OVER_TEMP.csv`) y **1413.2 s** (antes de F8, `HB3_OVER_TEMP.csv`). Detalle en `oe1_t5b_termica_por_corrida.csv`.

## Discrepancias encontradas frente a lo esperado

Ninguna: los 37 intervalos nulos y la discontinuidad de 3,92 s en F6, y las 25 combinaciones no decorrelacionadas en G = 50, coinciden con lo ya reportado en v1_calidad_temporal.csv y v2_acf_resumen.csv.
