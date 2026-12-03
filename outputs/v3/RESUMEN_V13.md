# RESUMEN V13 - Tablas y figuras de OE1

Generado por `src/v13_oe1_tablas.py` a partir de archivos ya guardados (dataset_v3.csv, tablas de V1/V2/V6 y los 9 archivos crudos originales). No se reentrena ningun modelo ni se abre el bloque de prueba.

## Archivos generados (SHA-256)

- `figures/oe1/oe1_f5b_intervalos.pdf`: `b2945364e1da20006008ed3667a09a453af85b5b86f72d85ec4b6444c6e59a54`
- `figures/oe1/oe1_f5b_intervalos.png`: `005bc6c3e8e698f88d8d325cd53847c1bce7e1c194d555ab6dd6c069b579ee94`
- `figures/oe1/oe1_f6_confusion_termica.pdf`: `16d8349279ab801631891afe1dde26a93e2abfeaa90c40399648a0a364dcaa09`
- `figures/oe1/oe1_f6_confusion_termica.png`: `141cd34f5057727e2aee394c5c265a3700b81851697eb5c73afbb531ff13d221`
- `latex/oe1/oe1_t3_auditoria_corridas.tex`: `5a6f03a07d881a2dc0579b601834054b227ef010be8fcf1bcc9dfab90f939c80`
- `latex/oe1/oe1_t4_descriptivos_72.tex`: `2a41d2a1e471cec0e5630aa727786d48c7090ae22e127382c5be8ac428068d0a`
- `latex/oe1/oe1_t4_resumen.tex`: `f4a6313ac874cfc63a31b24ae7d4a0225d9326d6b38d5bc820adde6aea0f21db`
- `latex/oe1/oe1_t5_dependencia.tex`: `443bd0bab02045230650d857ecd6d67bd4a745ec0ffa14b45a9f4a87e732ca78`
- `latex/oe1/oe1_t5b_termica_por_corrida.tex`: `f4d758eb63405f536e9922a72c8139ee7f84f7e5f9c4f17868d626f482040d5c`
- `tables/oe1/oe1_t3_auditoria_corridas.csv`: `da2ee7b2e0072625e010dbe115d9cb02da00835583fe3c53532a3e0849832043`
- `tables/oe1/oe1_t4_descriptivos_72.csv`: `df45a99d855638191803711ebd80aa0a078c4a3a6d1d36327690c905eb390dfe`
- `tables/oe1/oe1_t4_resumen.csv`: `1edd0c8c6bc0438f97ca931ec150fa30a8823538d93b6d2d0e351c115f6b394d`
- `tables/oe1/oe1_t5_dependencia.csv`: `99f64cb48dd7a8cc64999bda3ebe32977d3895698d965999bc25f8148318d844`
- `tables/oe1/oe1_t5b_termica_por_corrida.csv`: `41ce2af56ffcf47955d7ccd4230014a42ab0c23c6b2d542ed548fb94e71c6849`

## Numeros clave

Filas por corrida (orden cronologico), `oe1_t3_auditoria_corridas.csv`:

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

Combinaciones canal-clase que NO decorrelacionan en G = 50 (|rho_50| >= 1/e): **25** de 72 (`oe1_t5_dependencia.csv`).

Pausas entre el fin de una corrida y el inicio de la siguiente (orden cronologico, 8 pausas; la primera corrida -F0- no tiene corrida anterior): entre **82.9 s** (antes de F7, `HB1&2_OVER_TEMP.csv`) y **1413.2 s** (antes de F8, `HB3_OVER_TEMP.csv`). Detalle en `oe1_t5b_termica_por_corrida.csv`.

## Discrepancias encontradas frente a lo esperado

Ninguna: los 37 intervalos nulos y la discontinuidad de 3,92 s en F6, y las 25 combinaciones no decorrelacionadas en G = 50, coinciden con lo ya reportado en v1_calidad_temporal.csv y v2_acf_resumen.csv.
