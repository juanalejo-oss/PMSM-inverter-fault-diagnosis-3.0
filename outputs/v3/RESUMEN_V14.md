# RESUMEN V14 - Correccion del estimador de tamaño efectivo (D-V3-039)

## Que cambio y por que

`src/v2_acf_neff.py::n_efectivo_protocolo` (y su copia exacta en
`src/v13_oe1_tablas.py::_n_efectivo_protocolo`) calculaba:

N_ef = N / (1 + 2 * sum((1 - h/N) * rho(h)))

La version anterior solo detectaba un cambio de signo de rho(h) a partir de
h = 2 (`if h > 1 and signo distinto del anterior: detener`). Si rho(1) <= 0,
ese primer termino (negativo o nulo) se sumaba igual sin control, lo que
podia hacer que `denom = 1 + 2*suma` fuera menor que 1 y, por lo tanto,
N_ef > N (un tamaño efectivo mayor que el tamaño bruto, lo que no tiene
sentido: la correlacion no puede aumentar la informacion disponible).

Regla corregida: sumar (1 - h/N) * rho(h) SOLO mientras rho(h) > 0,
empezando en h = 1; detenerse en el primer h con rho(h) <= 0 (incluido
h = 1, caso en que la suma es 0 y N_ef = N exactamente) o en h = 200. Con
esta regla todos los terminos sumados son positivos, asi que
`denom >= 1` y **N_ef <= N siempre**.

## Impacto verificado

De las 144 combinaciones particion x clase x canal de
`v2_tamano_efectivo.csv`, **47 tenian N_ef > N antes de la correccion**
(violacion logica); **0 la tienen despues**. En todas las filas
corregidas, el nuevo N_ef es exactamente igual a N (porque rho(1) <= 0 en
esos casos, la suma queda en 0). Detalle completo, antes y despues, en
`outputs/v3/tables/v14_neff_antes_despues.csv` (144 filas: particion,
clase, canal, N, N_ef_anterior, N_ef_corregido).

`oe1_t5_dependencia.csv` (V13) hereda la correccion en sus columnas
`N_ef_desarrollo` y `N_ef_val_pliegue3`: 21 de las 72 filas cambian (las
que tenian rho(1) <= 0 en la region de desarrollo completa o en el
pliegue 3 de validacion); ninguna excede ahora su N correspondiente.
Ninguna otra columna de esa tabla (rho_1, rho_50, primer_h_decorrelacion,
decorrelado_en_G50, N_desarrollo, N_val_pliegue3) cambio, porque no
dependen de `n_efectivo_protocolo`.

## Cifras citadas en la tesis: sin cambio

Las cifras especificas que se mencionan en el documento de tesis **no
cambiaron**, porque en esos canales/clases rho(1) ya era positivo (el bug
solo se manifiesta cuando rho(1) <= 0):

| Cifra | Antes | Despues |
|---|---:|---:|
| F0 (normal), bloque final, canal Ia, N=859 | N_ef = 58,90 | N_ef = 58,90 |
| F3 (cortocircuito), bloque final, canal Ia, N=82 | N_ef = 6,42 | N_ef = 6,42 |
| F4 (cortocircuito), bloque final, canal Ia, N=69 | N_ef = 5,38 | N_ef = 5,38 |
| F5 (cortocircuito), bloque final, canal Ia, N=83 | N_ef = 5,99 | N_ef = 5,99 |

La columna de tamaño efectivo que SI cambia es `N_ef_desarrollo` /
`N_ef_val_pliegue3` de `oe1_t5_dependencia.csv`, en los canales donde
rho(1) <= 0 (sobre todo T2, T3, VDC, VD, IDC en varias clases); ver el
detalle completo en `v14_neff_antes_despues.csv`.

## Verificaciones

- **Particiones, modelos y predicciones: sin cambios.** `git status`
  despues de regenerar V2 y V13 solo muestra diferencias en
  `v2_tamano_efectivo.csv`, `oe1_t5_dependencia.csv` (y sus `.tex`/figuras
  derivadas), `v10_manifiesto_resultados.csv` (hashes actualizados) y
  `RESUMEN_V13.md`; nada en `outputs/v3/models/`,
  `outputs/v3/predicciones/` ni `manifiesto_particiones.csv`.
- **`run_all_v3.py --verificar`** (pipeline completo de 29 pasos
  regenerado en un directorio aislado, 867,4 s): 10/10 hashes de modelos
  identicos; 59/61 tablas CSV identicas con tolerancia 1e-9; 1 no
  comparable por diseño (`v10_manifiesto_resultados.csv`, documentado
  desde D-V3-036); 1 historica no regenerada por el pipeline
  (`v14_neff_antes_despues.csv`, es un antes/despues de esta correccion
  puntual, no un artefacto reproducible de una corrida nueva -- se agrego
  `TABLAS_HISTORICAS_SIN_REGENERAR` en `run_all_v3.py` para documentarlo
  y no reportarlo como "faltante" en verificaciones futuras).
- **pytest completo: 66/66.** Incluye `tests/test_v14_neff.py` (nuevo:
  N_ef <= N en `v2_tamano_efectivo.csv` y en `oe1_t5_dependencia.csv`,
  ruido blanco con N_ef ≈ N, AR(1) phi=0,9 con N_ef cercano a
  N(1-phi)/(1+phi), caso borde rho(1) <= 0 exacto) y
  `tests/test_ingesta_v3.py::test_hashes_raw_data_sin_cambios` ahora
  usando `hash_estable` (igual que `test_v13.py`, D-V3-038) en vez de un
  SHA-256 crudo, por el mismo riesgo de CRLF/LF entre sistemas operativos
  en los .csv de `data/raw/`.

## Archivos generados o modificados (SHA-256)

- `tables/v2_tamano_efectivo.csv`: `ddb4fd16531738c0ce92cdf1d9cb5f393f598fd710114a73f90aa213e6c46797`
- `tables/v14_neff_antes_despues.csv`: `1f5437f0cebe57934b03687f17f17ae741dceefb6c566397fb6f2f1454600e2b`
- `tables/oe1/oe1_t5_dependencia.csv`: `e5959ab1c218dc1fb386a012404b194d04aef96f3418512c69cb7917869d9be6`

## Discrepancias encontradas frente a lo esperado

Ninguna.
