# RESUMEN V15 - Analisis de OE1 (separabilidad, correlacion, tramos, ACF, aliasing)

Generado por `src/v15_oe1_analisis.py` a partir de `dataset_v3.csv`, `manifiesto_particiones.csv` y `v1_calidad_temporal.csv`. No se reentrena ningun modelo ni se abren las predicciones del bloque final. Separabilidad, correlacion y resumen ACF usan SOLO la region de desarrollo (filas sin pliegue 'final'); los tramos electricos usan todas las filas de cada corrida.

## Archivos generados (SHA-256)

- `figures/oe1/oe1_f10_termica.pdf`: `3bb2b5b3128dc8de83cb2c656be1e42bc391f08d7febc1973d7942689c06b72a`
- `figures/oe1/oe1_f10_termica.png`: `7f38617a4f8d3908dbcb1dc075965cd248594130a630ebdce9207783a9c6a19d`
- `figures/oe1/oe1_f11_acf_ejemplos.pdf`: `dbb38f19c040b0323a8f9f09ff1ba85eaa88f9b6afe1c1349009771e7c793db0`
- `figures/oe1/oe1_f11_acf_ejemplos.png`: `d67dd590b85f2859bada3683272c8774dea3b7f4f806027ccc69831bfcc33bb5`
- `figures/oe1/oe1_f2b_tramos.pdf`: `5d823dbb32bb1dc5385f4c912bf62e8de0e01c6c2c4b42948b952d4189e4ae33`
- `figures/oe1/oe1_f2b_tramos.png`: `678cffd0e3795ff49bd4eb1fa0d27d18e1caabf268d10502e9265ecc33c9d48f`
- `figures/oe1/oe1_f3_auc_heatmap.pdf`: `e47ec280094607d382ca40d743a7a88358edbc2baaf2a4b6e5cea22eca133fbe`
- `figures/oe1/oe1_f3_auc_heatmap.png`: `1b7e73fb0cc62885eadd21728d949be6b49e85194c3311c69393eeacc8c8a2ee`
- `figures/oe1/oe1_f3b_ecdf.pdf`: `8235f35c2b76b0b879ec1ff6886af46e9b0396fa737c7d160dbff924c3dca35f`
- `figures/oe1/oe1_f3b_ecdf.png`: `aa950a7fd683d53c93038fe23ee6b701a29b5263d2f82559b618c834118977f0`
- `figures/oe1/oe1_f4_correlaciones.pdf`: `f49bdf05cda4c7e21b5ad94d36fcbc6130eb2e86110c1a85e3bea57d8be359e2`
- `figures/oe1/oe1_f4_correlaciones.png`: `8455e1b3d3b38a64b654bd8fb066ce6b2bb8e7a56a3023caed211fc6cb31329a`
- `figures/oe1/oe1_f4b_correlaciones_por_clase.pdf`: `3ccd1cbb5dfed7eeaccf18e10df6d594ba7cbf5fd2210bd0573b9bdb62436a04`
- `figures/oe1/oe1_f4b_correlaciones_por_clase.png`: `a122ddb6c4bf3139f2a099ee5910ccb04ad9d0f45cd4dd501c8e7d342a987fb3`
- `figures/oe1/oe1_f5_acf_resumen.pdf`: `5aad27191545ec71f63ade0ddd1a4c04040832d6eb553a1d86ee515ca8a81fab`
- `figures/oe1/oe1_f5_acf_resumen.png`: `7e4c744b9c2eca978347b3209094c2bd476456a2453b93fdef7236be9a562c52`
- `figures/oe1/oe1_f5b_intervalos.pdf`: `3eb0461e764b9a8251f7cf4c4eae1384693c85c0b44c0fe203ee236ea26a8619`
- `figures/oe1/oe1_f5b_intervalos.png`: `51d80882bd77194d3fdf844d358ddb593a2293f476776c82409545108cd61ede`
- `figures/oe1/oe1_f6_confusion_termica.pdf`: `56ca7d82f0b5dcda8543573c1ce64d85abe025a3aea214c783c98480ac61a861`
- `figures/oe1/oe1_f6_confusion_termica.png`: `854e440497eab3013afa8d546d345a8bc49178756dc2cfa0c1bac40494bf9167`
- `figures/oe1/oe1_f7_firmas.pdf`: `7b3ec6a40ddef9948c5ab5e2e5dc9d2ad9ea1a20c71870baa481effec1994dff`
- `figures/oe1/oe1_f7_firmas.png`: `60f730eba243669fb0f1d782e67c4530cce1a23ed7b2ab6d097491a86ed7f63a`
- `figures/oe1/oe1_f8_regimen_f0.pdf`: `0c87d0ccacc868f7f7e5fb263721fdeea84f09231f6229d8dac44eb05bc57494`
- `figures/oe1/oe1_f8_regimen_f0.png`: `30d1a318cf939edb8a3d4534222b0f30bec87fd75bf4cd04eff9c7b12606d30a`
- `figures/oe1/oe1_f9_cajas.pdf`: `2acfb8579cd08c32b64bbe879dee4e6d4f9a16aaafc5addb6b551e8c9b33af9d`
- `figures/oe1/oe1_f9_cajas.png`: `da3615dc841b8aa0962079558b21c3cc8ae2632bf89d9593c7071e3769229756`
- `latex/oe1/oe1_aliasing_mejor_ajuste.tex`: `7e26d62644aad0db20081206d8ec87d5ef6ff8a5fe82727e71166064fb51ab32`
- `latex/oe1/oe1_auc_resumen_por_canal.tex`: `1749e2544c3cacf1f0e6ba77500d53372ff7b56c21d06aca1c398c75f310eec3`
- `latex/oe1/oe1_redundancia.tex`: `3f9ed8afa083a897c308e95d29b60803c3465eba8b08aa7c872b76f820ff0229`
- `latex/oe1/oe1_t3_auditoria_corridas.tex`: `011fb01e423f21a70c70bc2c393f41f886d19c4cca79503443598e861dd13d17`
- `latex/oe1/oe1_t4_descriptivos_72.tex`: `2a41d2a1e471cec0e5630aa727786d48c7090ae22e127382c5be8ac428068d0a`
- `latex/oe1/oe1_t4_resumen.tex`: `f4a6313ac874cfc63a31b24ae7d4a0225d9326d6b38d5bc820adde6aea0f21db`
- `latex/oe1/oe1_t5_dependencia.tex`: `0f5682970bfbff1766b96a7250c0b00512ceb87177347cd3f4dd6050ebc01377`
- `latex/oe1/oe1_t5b_termica_por_corrida.tex`: `e994d3a2b4690543908c8f53fef91a359dd698cc1ceefe971b72fe54a467966c`
- `tables/oe1/oe1_aliasing.csv`: `994c29fe3cc9a539d77414bca297827f8f33d4d58a23963258ea5945f99dc5a4`
- `tables/oe1/oe1_aliasing_fs.csv`: `14cf43e34c5f178dd680a5f2799ca742764a6a27214077e62d72846623842fad`
- `tables/oe1/oe1_aliasing_mejor_ajuste.csv`: `b05bb01859c4b554bf52235c9116ff80c24ae6dcb6fa8cfa68c4c265d16ae608`
- `tables/oe1/oe1_auc_pares.csv`: `9e32331a9ba122f0f29da49c60d4d124b2a0e0fb3611137371784b8433f5d510`
- `tables/oe1/oe1_auc_resumen_por_canal.csv`: `f03b28192b9fac5059811aa1a0d7b0bec8b971100e7d02327dcb8c1dd9d4ef91`
- `tables/oe1/oe1_correlaciones_pearson_spearman.csv`: `a3cceac675ac6a4244c970272186f6117b0d5e20f814a46a0c316d161d1e08ff`
- `tables/oe1/oe1_firmas_electricas.csv`: `60912001b3c0b9a4c66797a10c1664cdb76db2895f6a8f18d0390fc69ef71756`
- `tables/oe1/oe1_lombscargle_picos.csv`: `2d092cf934afc3edd7c85b8a7d53228452aacc77192a52946be3923987680546`
- `tables/oe1/oe1_redundancia.csv`: `6c4a1f3298b85ac154a17971743b8ee5ecea4a20fb4ed8c66d20e314a6b23b2a`
- `tables/oe1/oe1_regimen_F0.csv`: `eefae97deead7b296f97ee4823aa62863df1a760d9c5070f9eabc313458910c1`
- `tables/oe1/oe1_t3_auditoria_corridas.csv`: `083cd4f67e59af72485bcfae62e7dc7bf72642c2b682ae878eb78445ea5a73d6`
- `tables/oe1/oe1_t4_descriptivos_72.csv`: `df45a99d855638191803711ebd80aa0a078c4a3a6d1d36327690c905eb390dfe`
- `tables/oe1/oe1_t4_resumen.csv`: `1edd0c8c6bc0438f97ca931ec150fa30a8823538d93b6d2d0e351c115f6b394d`
- `tables/oe1/oe1_t5_dependencia.csv`: `0bb40414d9699a3a922c4881429ac9bf8937ae52c0c63811cec56a02ed75f62c`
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

### Aliasing: las dos soluciones analíticas de velocidad (D-V3-041)

Para cada clase, fa = fs/periodo (periodo medido de Ia/Ib) admite dos soluciones exactas para la frecuencia eléctrica real fe cercana a fs: fe = fs − fa (ω menor) y fe = fs + fa (ω mayor), con ω = 2π·fe/6. Los datos no permiten elegir entre las dos; no se atribuye causa. La tabla de barrido en rejilla (`oe1_aliasing.csv`, 225 filas) se conserva como referencia pero ya no se usa para elegir una velocidad.

| Clase | fs (Hz) | Periodo medido | fa (Hz) | ω menor (rad/s) | % vs 10 | ω mayor (rad/s) | % vs 10 | Nota |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| F0 | 9,901 | 36,00 | 0,275 | 10,080 | 0,80 | 10,656 | 6,56 | periodo no representativo: el primer tercio de F0 no oscila |
| F1 | 9,901 | 46,00 | 0,215 | 10,143 | 1,43 | 10,594 | 5,94 | los datos no permiten elegir entre las dos; no se atribuye causa |
| F2 | 9,901 | 45,00 | 0,220 | 10,138 | 1,38 | 10,599 | 5,99 | los datos no permiten elegir entre las dos; no se atribuye causa |
| F3 | 9,901 | 46,00 | 0,215 | 10,143 | 1,43 | 10,594 | 5,94 | los datos no permiten elegir entre las dos; no se atribuye causa |
| F4 | 9,901 | 46,00 | 0,215 | 10,143 | 1,43 | 10,594 | 5,94 | los datos no permiten elegir entre las dos; no se atribuye causa |
| F5 | 9,901 | 46,00 | 0,215 | 10,143 | 1,43 | 10,594 | 5,94 | los datos no permiten elegir entre las dos; no se atribuye causa |
| F6 | 9,901 | 45,00 | 0,220 | 10,138 | 1,38 | 10,599 | 5,99 | los datos no permiten elegir entre las dos; no se atribuye causa |
| F7 | 9,901 | 45,00 | 0,220 | 10,138 | 1,38 | 10,599 | 5,99 | los datos no permiten elegir entre las dos; no se atribuye causa |
| F8 | 9,901 | 43,00 | 0,230 | 10,127 | 1,27 | 10,609 | 6,09 | los datos no permiten elegir entre las dos; no se atribuye causa |

Nota: el periodo medido no se pudo estimar con el umbral de significancia 1/e (ver docstring de `_primer_periodo`) para algún canal/clase; en ese caso `fa_hz` y ambas soluciones quedan en NaN para esa clase y NO se fuerza un valor. No se atribuye causa física al periodo medido ni al aliasing; solo se reporta el cálculo.
