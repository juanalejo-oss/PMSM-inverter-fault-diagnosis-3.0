# RESUMEN V15 - Analisis de OE1 (separabilidad, correlacion, tramos, ACF, aliasing)

Generado por `src/v15_oe1_analisis.py` a partir de `dataset_v3.csv`, `manifiesto_particiones.csv` y `v1_calidad_temporal.csv`. No se reentrena ningun modelo ni se abren las predicciones del bloque final. Separabilidad, correlacion y resumen ACF usan SOLO la region de desarrollo (filas sin pliegue 'final'); los tramos electricos usan todas las filas de cada corrida.

## Archivos generados (SHA-256)

- `figures/oe1/oe1_f2b_tramos.pdf`: `8b4a972b4aeae0fe512a2ba81dbcf7d4a7b9544a21eefef0dece4d78ada824cd`
- `figures/oe1/oe1_f2b_tramos.png`: `4af810c21e65f7174ff4462490ab707d51065d1399864a29b57e13a0739d8d66`
- `figures/oe1/oe1_f3_auc_heatmap.pdf`: `db831951233f1553de43304c82a7bed3776abe354018a45b71989326d3bd998d`
- `figures/oe1/oe1_f3_auc_heatmap.png`: `31545eb75d20b2966b1143aabe16b23aca90f83dad519fd8df4843a79bf569b9`
- `figures/oe1/oe1_f3b_ecdf.pdf`: `644f239ba5c1d6b5c138854e2d6c1556caa7610826b5a26f3a47320b0bc09370`
- `figures/oe1/oe1_f3b_ecdf.png`: `ccf977dcb382cd6ea6c329857ccc21c452bd054a2b94eb082d7e22ba8686ae9a`
- `figures/oe1/oe1_f4_correlaciones.pdf`: `b4e2becd5cb062e8e7c1a9b51a7244b0e9dda6c5d70ae831b7d9575a25f9dc72`
- `figures/oe1/oe1_f4_correlaciones.png`: `d286cc0274a2ca5888ca2f33f1f4a95359d03d04185d45f4cbf54419821dc166`
- `figures/oe1/oe1_f4b_correlaciones_por_clase.pdf`: `c71604cff0e3534f93601e3a4f6f361e0f469aab17de0b470c7122517e20fb68`
- `figures/oe1/oe1_f4b_correlaciones_por_clase.png`: `88d013e2bd85e4a6105ae939731f3abcdcef25623e2f2a81ddba130c51f992f9`
- `figures/oe1/oe1_f5_acf_resumen.pdf`: `2780305007ac7b75d75f4e7e50c0aa96bf9b74c197aeeda50a5750683d4f7bbb`
- `figures/oe1/oe1_f5_acf_resumen.png`: `944706c7e04fdc373b4e2d701d57476a424e912c48ac7409b3f2edd6ef6e6cbf`
- `figures/oe1/oe1_f5b_intervalos.pdf`: `c6a9ac8ec094bbbe02d9a5ce9e5fd6eef2cb5497cdce07a419c81b7932780ad9`
- `figures/oe1/oe1_f5b_intervalos.png`: `54740b7d2eadb194389c15ceabe3098bef4a7a731d6ca67d074f85dcfb8b4c9c`
- `figures/oe1/oe1_f6_confusion_termica.pdf`: `599573642c6a7eea3ad0537e0a3798ea823113b52b7223f38fb0d5a7a4485a8d`
- `figures/oe1/oe1_f6_confusion_termica.png`: `7cb062f7dcabb03ad98f2449a353489bfa4278b53e876ba7ed08a35a87893e96`
- `latex/oe1/oe1_aliasing_mejor_ajuste.tex`: `a3ac29dd57dc48acdd1aa9f1c24d5bd99c7f336dcbfaf9f3f4deaa1667a0d881`
- `latex/oe1/oe1_auc_resumen_por_canal.tex`: `1749e2544c3cacf1f0e6ba77500d53372ff7b56c21d06aca1c398c75f310eec3`
- `latex/oe1/oe1_redundancia.tex`: `3f9ed8afa083a897c308e95d29b60803c3465eba8b08aa7c872b76f820ff0229`
- `latex/oe1/oe1_t3_auditoria_corridas.tex`: `011fb01e423f21a70c70bc2c393f41f886d19c4cca79503443598e861dd13d17`
- `latex/oe1/oe1_t4_descriptivos_72.tex`: `2a41d2a1e471cec0e5630aa727786d48c7090ae22e127382c5be8ac428068d0a`
- `latex/oe1/oe1_t4_resumen.tex`: `f4a6313ac874cfc63a31b24ae7d4a0225d9326d6b38d5bc820adde6aea0f21db`
- `latex/oe1/oe1_t5_dependencia.tex`: `5b58358a83059baf43861e3d85e861d86d882eda8398e0a10ecbc9ffe73f1855`
- `latex/oe1/oe1_t5b_termica_por_corrida.tex`: `e994d3a2b4690543908c8f53fef91a359dd698cc1ceefe971b72fe54a467966c`
- `tables/oe1/oe1_aliasing.csv`: `c399e622a3c2a9d601868ea442390dd363bc0d8d43bbc38c725025b976adbe81`
- `tables/oe1/oe1_aliasing_mejor_ajuste.csv`: `d2dfbfbbd4fdf24f9db5e74dd2ebd4c3ddd5bb6593a85f3ad41975dd90189df1`
- `tables/oe1/oe1_auc_pares.csv`: `9e32331a9ba122f0f29da49c60d4d124b2a0e0fb3611137371784b8433f5d510`
- `tables/oe1/oe1_auc_resumen_por_canal.csv`: `f03b28192b9fac5059811aa1a0d7b0bec8b971100e7d02327dcb8c1dd9d4ef91`
- `tables/oe1/oe1_correlaciones_pearson_spearman.csv`: `a3cceac675ac6a4244c970272186f6117b0d5e20f814a46a0c316d161d1e08ff`
- `tables/oe1/oe1_redundancia.csv`: `6c4a1f3298b85ac154a17971743b8ee5ecea4a20fb4ed8c66d20e314a6b23b2a`
- `tables/oe1/oe1_t3_auditoria_corridas.csv`: `083cd4f67e59af72485bcfae62e7dc7bf72642c2b682ae878eb78445ea5a73d6`
- `tables/oe1/oe1_t4_descriptivos_72.csv`: `df45a99d855638191803711ebd80aa0a078c4a3a6d1d36327690c905eb390dfe`
- `tables/oe1/oe1_t4_resumen.csv`: `1edd0c8c6bc0438f97ca931ec150fa30a8823538d93b6d2d0e351c115f6b394d`
- `tables/oe1/oe1_t5_dependencia.csv`: `e5959ab1c218dc1fb386a012404b194d04aef96f3418512c69cb7917869d9be6`
- `tables/oe1/oe1_t5b_termica_por_corrida.csv`: `41ce2af56ffcf47955d7ccd4230014a42ab0c23c6b2d542ed548fb94e71c6849`
- `tables/oe1/oe1_tramos_electricos.csv`: `391a94b5c11614a7bfe0ea0e9f89bd8ee65dfc0792e6bbf4ae9417517b8cc757`

## Números clave

Filas de la región de desarrollo por clase (deben coincidir con el manifiesto):

- F0: 3386 filas
- F1: 503 filas
- F2: 847 filas
- F3: 275 filas
- F4: 222 filas
- F5: 279 filas
- F6: 633 filas
- F7: 1338 filas
- F8: 777 filas

### Separabilidad (AUC simetrizado), por canal

| Canal | Mediana | Mínimo | Pares AUC_sim≥0,9 | Pares AUC_sim≤0,6 |
|---|---:|---:|---:|---:|
| IDC | 0,551 | 0,500 | 0 | 26 |
| Ia | 0,567 | 0,503 | 0 | 24 |
| Ib | 0,595 | 0,502 | 4 | 18 |
| T1 | 0,993 | 0,770 | 32 | 0 |
| T2 | 0,992 | 0,689 | 33 | 0 |
| T3 | 0,985 | 0,590 | 27 | 1 |
| VD | 0,537 | 0,502 | 0 | 36 |
| VDC | 0,590 | 0,500 | 0 | 23 |

### Redundancia (|r_Pearson| ≥ 0,7, global, región de desarrollo)

| Canal A | Canal B | r global | r promedio intraclase |
|---|---|---:|---:|
| Ia | Ib | -0,782 | -0,857 |

### Aliasing: velocidad mecánica que mejor reproduce el periodo medido

| Clase | fs (Hz) | Periodo medido (muestras) | fa (Hz) | ω mejor ajuste (rad/s) | alias (Hz) |
|---|---:|---:|---:|---:|---:|
| F0 | 9,901 | 36,00 | 0,275 | 10,65 | 0,269 |
| F1 | 9,901 | 46,00 | 0,215 | 10,60 | 0,221 |
| F2 | 9,901 | 45,00 | 0,220 | 10,60 | 0,221 |
| F3 | 9,901 | 46,00 | 0,215 | 10,60 | 0,221 |
| F4 | 9,901 | 46,00 | 0,215 | 10,60 | 0,221 |
| F5 | 9,901 | 46,00 | 0,215 | 10,60 | 0,221 |
| F6 | 9,901 | 45,00 | 0,220 | 10,60 | 0,221 |
| F7 | 9,901 | 45,00 | 0,220 | 10,60 | 0,221 |
| F8 | 9,901 | 43,00 | 0,230 | 10,60 | 0,221 |

Nota: el periodo medido no se pudo estimar con el umbral de significancia 1/e (ver docstring de `_primer_periodo`) para algún canal/clase; en ese caso `fa_hz` y el ajuste de velocidad quedan en NaN para esa clase y NO se fuerza un valor. No se atribuye causa física al periodo medido ni al aliasing; solo se reporta el cálculo.
