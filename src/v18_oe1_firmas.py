"""V18 - Cuantificacion de la firma electrica de cada falla (observacion 6
del director) y banda de control para el cambio de regimen no estacionario
de F0 (observacion 7), SOLO en la region de desarrollo (region_desarrollo
de src/v15_oe1_analisis.py, mismo dataset_v3.csv y manifiesto_particiones.csv).

No reentrena ningun modelo y no cambia ningun resultado existente del
repositorio; es un analisis descriptivo adicional.

Amplitud (Sec. 1): desviacion estandar movil CAUSAL (ventana W=46 filas,
un periodo del patron aliasado reportado en oe1_aliasing_mejor_ajuste,
ddof=1) de cada canal electrico (Ia, Ib, IDC, VDC, VD), calculada dentro de
cada SUB-SEGMENTO contiguo de la region de desarrollo: se abre un
sub-segmento nuevo cuando hay un salto de row_id (row_id actual - anterior
!= 1) O cuando la fila esta marcada "discontinuidad" (V1, dt > 0,3 s dentro
de row_id contiguos). Ninguna ventana cruza ninguno de los dos casos (D-V3-
056, observacion del director: antes solo se cortaba por salto de row_id,
lo que permitia que la ventana de F6 cruzara su discontinuidad de 3,92 s).
Las primeras W-1 filas de cada sub-segmento quedan sin valor (NaN,
excluidas de medianas/bootstrap/AUC). Es una envolvente de la senal
submuestreada, no un valor eficaz (RMS).

Regimen de F0 (Sec. 2): F0 arranca con un transitorio (rampa de velocidad)
y luego entra en un regimen estable; t_reg es el primer t_s de F0 en el que
la amplitud de Ia supera 20 cuentas, y F0_en_regimen son las filas de F0
con t_s >= t_reg. Esa parte estable de F0 es la referencia "sin falla" del
resto del analisis.

Banda de control (Sec. 3, D-V3-056): se reemplaza el margen fijo de 1
cuenta ADC sobre el minimo/maximo de 6 medianas puntuales por una banda con
justificacion estadistica. Para cada uno de seis BLOQUES DE CONTROL - los
tres tercios de F0_en_regimen (por orden de row_id, particionados con
np.array_split DESPUES de calcular la amplitud sobre la region contigua) y
las regiones de desarrollo completas de F6, F7 y F8 (D-V3-048: estas tres
corridas no tienen falla electrica, solo termica/mecanica) - se calcula la
mediana de la amplitud y su intervalo de confianza del 95% con BOOTSTRAP DE
BLOQUES CIRCULAR (Politis y Romano, 1992; bloque = 92 filas = 2W, porque la
amplitud movil esta autocorrelada al menos W filas; 2000 replicas; semilla
42; sobre las filas validas en orden de row_id; D-V3-058: circular, no
moviles-no-circular como en D-V3-056, que submuestreaba los extremos de
series cortas). banda_inf/banda_sup = minimo de los limites
inferiores / maximo de los limites superiores de los 6 bloques. La misma
rutina de bootstrap se usa para la mediana e IC95% de cada condicion F1-F8
(Sec. 4).

Firma por falla (Sec. 4, D-V3-056): para F1-F8 y cada canal, resultado_
banda es "por debajo de la banda" si el IC95% completo de la condicion cae
por debajo de banda_inf, "por encima de la banda" si cae por completo por
encima de banda_sup, y "solapa la banda" en otro caso; para F6-F8 se
escribe "control" (son el propio control, no fallas a clasificar). Tambien
se reportan Q1/Q3 de la amplitud y auc_vs_control = AUC simetrizado de la
condicion frente al conjunto de los bloques de control (si la condicion es
uno de los bloques de control, F6/F7/F8, se compara contra los OTROS cinco
bloques, para no comparar un bloque contra si mismo). La columna
"firma_concluyente" (booleana + "control") se reemplaza por "resultado_
banda" (las tres cadenas anteriores, o "control"); la palabra "concluyente"
ya no aparece en ningun archivo de salida de este script.

Uso (desde la raiz del repositorio):
    python src/v18_oe1_firmas.py
Salida:
    outputs/v3/tables/oe1/{oe1_firmas_electricas,oe1_regimen_F0}.csv
    outputs/v3/figures/oe1/oe1_f7_firmas.{png,pdf}
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

from config_v3 import CLASS_ORDER, DATASET_V3_CSV, OUT_V3, OUT_V3_FIGURES, OUT_V3_TABLES
from v15_oe1_analisis import region_desarrollo

TAB = Path(OUT_V3_TABLES) / "oe1"
FIG = Path(OUT_V3_FIGURES) / "oe1"
for carpeta in (TAB, FIG):
    carpeta.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({
    "font.size": 9, "axes.labelsize": 9, "axes.titlesize": 9, "legend.fontsize": 7,
    "xtick.labelsize": 7, "ytick.labelsize": 7, "axes.spines.top": False,
    "axes.spines.right": False, "legend.frameon": False, "axes.titlelocation": "left",
    "savefig.dpi": 300, "savefig.bbox": "tight", "xtick.direction": "out", "ytick.direction": "out",
})
C1 = "#1f4e79"
C2 = "#c55a11"
W = 46
CANALES = ["Ia", "Ib", "IDC", "VDC", "VD"]
UMBRAL_REGIMEN = 20.0
FALLAS = [c for c in CLASS_ORDER if c != "F0"]
BLOQUE_BOOTSTRAP = 2 * W  # 92 filas: la amplitud movil esta autocorrelada al menos W filas
N_REP_BOOTSTRAP = 2000
SEMILLA_BOOTSTRAP = 42
BLOQUES_CONTROL = ["F0_tercio1", "F0_tercio2", "F0_tercio3", "F6", "F7", "F8"]


def _guardar_csv(df, nombre):
    ruta_csv = TAB / f"{nombre}.csv"
    df.to_csv(ruta_csv, index=False)
    print(f"Guardado: outputs/v3/tables/oe1/{nombre}.csv ({len(df)} filas)")
    return ruta_csv


def guardar_figura(fig, nombre):
    fig.savefig(FIG / f"{nombre}.png")
    fig.savefig(FIG / f"{nombre}.pdf")
    plt.close(fig)


def amplitud_causal(sub, canales, w=W):
    """Desviacion estandar movil causal (ventana w filas, ddof=1) de cada
    canal, calculada dentro de cada sub-segmento contiguo: se abre un
    sub-segmento nuevo cuando hay un salto de row_id (row_id actual -
    anterior != 1) O cuando la fila esta marcada "discontinuidad" (dt >
    0,3 s dentro de row_id contiguos; D-V3-056). Ninguna ventana cruza
    ninguno de los dos casos. Las primeras w-1 filas de cada sub-segmento
    quedan en NaN."""
    row_id = sub["row_id"].to_numpy()
    salto_row_id = np.r_[True, np.diff(row_id) != 1]
    if "discontinuidad" in sub.columns:
        disc = sub["discontinuidad"].astype(bool).to_numpy()
    else:
        disc = np.zeros(len(sub), dtype=bool)
    nuevo_segmento = salto_row_id | disc
    segmento_id = np.cumsum(nuevo_segmento)
    resultado = {}
    for canal in canales:
        x = sub[canal].to_numpy(dtype=float)
        amp = np.full(len(x), np.nan)
        for seg in np.unique(segmento_id):
            idx = np.where(segmento_id == seg)[0]
            if len(idx) < w:
                continue
            serie = pd.Series(x[idx])
            amp[idx] = serie.rolling(window=w, min_periods=w).std(ddof=1).to_numpy()
        resultado[canal] = amp
    return resultado


def auc_simetrizado(x_ref, x_otro):
    y = np.concatenate([np.zeros(len(x_ref)), np.ones(len(x_otro))])
    x = np.concatenate([x_ref, x_otro])
    auc = float(roc_auc_score(y, x))
    return max(auc, 1 - auc)


def bootstrap_mediana_ic(x, bloque=BLOQUE_BOOTSTRAP, n_rep=N_REP_BOOTSTRAP, seed=SEMILLA_BOOTSTRAP):
    """Mediana e intervalo de confianza del 95% (percentiles 2,5/97,5 de
    n_rep replicas) por bootstrap de BLOQUES CIRCULAR (Politis y Romano,
    1992; D-V3-058, corrige D-V3-056): cada replica concatena bloques de
    longitud `bloque`, cuyo inicio se elige con reemplazo entre TODAS las
    posiciones 0..n-1 (sin restringir a 0..n-bloque) y que CONTINUAN desde
    el inicio de la serie al pasar el final (indices modulo n), hasta
    cubrir >= n filas, recortando a las primeras n. D-V3-056 usaba un
    bootstrap de bloques moviles NO circular (inicio en 0..n-bloque), que
    submuestreaba los extremos de una serie corta -- se detecto porque en
    F4/Ib la mediana muestral (9,748) quedaba FUERA de su propio IC95%
    [9,655; 9,724]. Si hay menos de `bloque` filas validas, el IC no se
    puede estimar y se devuelve NaN."""
    x = np.asarray(x, dtype=float)
    x = x[~np.isnan(x)]
    n = len(x)
    mediana = float(np.median(x)) if n else np.nan
    if n < bloque:
        return mediana, np.nan, np.nan
    rng = np.random.default_rng(seed)
    n_bloques = int(np.ceil(n / bloque))
    idx_rel = np.arange(bloque)
    medianas_boot = np.empty(n_rep)
    for r in range(n_rep):
        inicios = rng.integers(0, n, size=n_bloques)
        posiciones = (inicios[:, None] + idx_rel[None, :]) % n
        muestra = x[posiciones.ravel()][:n]
        medianas_boot[r] = np.median(muestra)
    ic_inf, ic_sup = np.percentile(medianas_boot, [2.5, 97.5])
    return mediana, float(ic_inf), float(ic_sup)


def construir_regimen_f0(amp_por_clase):
    f0 = amp_por_clase["F0"]
    mask = f0["amp_Ia"] > UMBRAL_REGIMEN
    assert mask.any(), "Ninguna fila de F0 supera el umbral de regimen (20 cuentas de amplitud de Ia)"
    idx_reg = mask.idxmax()
    t_reg = float(f0.loc[idx_reg, "t_s"])
    antes = f0[f0.t_s < t_reg].reset_index(drop=True)
    despues = f0[f0.t_s >= t_reg].reset_index(drop=True)
    resumen = pd.DataFrame([{
        "t_reg_s": round(t_reg, 3),
        "n_filas_antes": len(antes),
        "n_filas_despues": len(despues),
        "mediana_amplitud_Ia_antes": round(float(antes["amp_Ia"].median()), 3),
        "mediana_amplitud_Ia_despues": round(float(despues["amp_Ia"].median()), 3),
        "mediana_amplitud_Ib_antes": round(float(antes["amp_Ib"].median()), 3),
        "mediana_amplitud_Ib_despues": round(float(despues["amp_Ib"].median()), 3),
    }])
    return resumen, antes, despues


def construir_banda(f0_en_regimen, amp_por_clase, canales):
    """Seis bloques de control (3 tercios de F0_en_regimen + F6 + F7 + F8):
    mediana e IC95% por bootstrap de bloques circular (bootstrap_mediana_ic)
    de cada uno, por canal. banda_inf/banda_sup = minimo de los limites
    inferiores / maximo de los limites superiores de los 6 bloques.
    Devuelve (bandas, detalle): bandas[canal] = {"banda_inf", "banda_sup",
    "pool": {nombre_bloque: array_de_amplitudes_validas}}; detalle es un
    DataFrame con la mediana/IC95% de cada bloque (para el registro de la
    decision, no se guarda como tabla del repositorio)."""
    terc_idx = np.array_split(np.arange(len(f0_en_regimen)), 3)
    bandas = {}
    filas_detalle = []
    for canal in canales:
        pool = {}
        for i, idx in enumerate(terc_idx):
            x = f0_en_regimen.loc[idx, f"amp_{canal}"].to_numpy(dtype=float)
            pool[f"F0_tercio{i + 1}"] = x
        for c in ["F6", "F7", "F8"]:
            pool[c] = amp_por_clase[c][f"amp_{canal}"].to_numpy(dtype=float)

        ic_inf_list, ic_sup_list = [], []
        for nombre in BLOQUES_CONTROL:
            x = pool[nombre]
            mediana, ic_inf, ic_sup = bootstrap_mediana_ic(x)
            filas_detalle.append({
                "canal": canal, "bloque": nombre,
                "n_validos": int(np.sum(~np.isnan(x))),
                "mediana": round(mediana, 3) if not np.isnan(mediana) else np.nan,
                "ic95_inf": round(ic_inf, 3) if not np.isnan(ic_inf) else np.nan,
                "ic95_sup": round(ic_sup, 3) if not np.isnan(ic_sup) else np.nan,
            })
            ic_inf_list.append(ic_inf)
            ic_sup_list.append(ic_sup)
        bandas[canal] = {
            "banda_inf": float(min(ic_inf_list)),
            "banda_sup": float(max(ic_sup_list)),
            "pool": {nombre: pool[nombre][~np.isnan(pool[nombre])] for nombre in BLOQUES_CONTROL},
        }
    return bandas, pd.DataFrame(filas_detalle)


def construir_firmas(amp_por_clase, f0_en_regimen, bandas, canales):
    filas = []
    for clase in FALLAS:
        sub = amp_por_clase[clase]
        for canal in canales:
            x_amp = sub[f"amp_{canal}"].dropna().to_numpy(dtype=float)
            mediana, ic_inf, ic_sup = bootstrap_mediana_ic(x_amp)
            q1 = float(np.percentile(x_amp, 25))
            q3 = float(np.percentile(x_amp, 75))
            mediana_nivel = float(sub[canal].median())
            mediana_nivel_f0 = float(f0_en_regimen[canal].median())
            banda_inf, banda_sup = bandas[canal]["banda_inf"], bandas[canal]["banda_sup"]
            pool = bandas[canal]["pool"]

            if clase in ("F6", "F7", "F8"):
                resultado_banda = "control"
                pool_comparacion = np.concatenate(
                    [v for nombre, v in pool.items() if nombre != clase]
                )
            else:
                pool_comparacion = np.concatenate(list(pool.values()))
                if not np.isnan(ic_inf) and not np.isnan(ic_sup) and ic_sup < banda_inf:
                    resultado_banda = "por debajo de la banda"
                elif not np.isnan(ic_inf) and not np.isnan(ic_sup) and ic_inf > banda_sup:
                    resultado_banda = "por encima de la banda"
                else:
                    resultado_banda = "solapa la banda"
            auc_vs_control = auc_simetrizado(pool_comparacion, x_amp)

            filas.append({
                "falla": clase, "canal": canal,
                "mediana": round(mediana, 3) if not np.isnan(mediana) else np.nan,
                "mediana_nivel": round(mediana_nivel, 3),
                "mediana_nivel_F0_en_regimen": round(mediana_nivel_f0, 3),
                "ic95_inf": round(ic_inf, 3) if not np.isnan(ic_inf) else np.nan,
                "ic95_sup": round(ic_sup, 3) if not np.isnan(ic_sup) else np.nan,
                "q1": round(q1, 3), "q3": round(q3, 3),
                "banda_inf": round(banda_inf, 3), "banda_sup": round(banda_sup, 3),
                "auc_vs_control": round(auc_vs_control, 4),
                "resultado_banda": resultado_banda,
            })
    df = pd.DataFrame(filas)
    assert len(df) == len(FALLAS) * len(canales), (
        f"Se esperaban {len(FALLAS) * len(canales)} filas (8 fallas x {len(canales)} canales), hay {len(df)}"
    )
    assert not df["resultado_banda"].astype(str).str.contains("concluyente").any()
    return df


def figura_firmas(amp_por_clase, f0_antes, f0_en_regimen, bandas):
    """Diagramas de caja (Q1-Q3, mediana, bigotes en percentiles 5/95, sin
    atipicos) de la amplitud de Ia e Ib, con la MISMA escala vertical en
    los dos paneles (sharey). Orden de categorias: F0 regimen inicial, F0
    en regimen, F1-F5, F6-F8. Banda de control (franja gris) y cajas de
    control (F0 regimen inicial, F0 en regimen, F6, F7, F8) en gris; cajas
    de falla (F1-F5) en color (D-V3-056, judgment call: F0 regimen inicial
    no es uno de los 6 bloques que definen la banda, pero tampoco es una
    falla a diagnosticar, por lo que se dibuja en gris junto al resto de
    F0 y los controles termicos/mecanicos F6-F8)."""
    categorias = ["F0_antes", "F0_despues", "F1", "F2", "F3", "F4", "F5", "F6", "F7", "F8"]
    etiquetas = ["F0\ninic.", "F0\nrég.", "F1", "F2", "F3", "F4", "F5", "F6", "F7", "F8"]
    control_set = {"F0_antes", "F0_despues", "F6", "F7", "F8"}

    fig, axs = plt.subplots(1, 2, figsize=(6.9, 4.0), sharey=True)
    for ax, canal in zip(axs, ["Ia", "Ib"]):
        datos = []
        for cat in categorias:
            if cat == "F0_antes":
                x = f0_antes[f"amp_{canal}"].dropna().to_numpy()
            elif cat == "F0_despues":
                x = f0_en_regimen[f"amp_{canal}"].dropna().to_numpy()
            else:
                x = amp_por_clase[cat][f"amp_{canal}"].dropna().to_numpy()
            datos.append(x)

        banda_inf, banda_sup = bandas[canal]["banda_inf"], bandas[canal]["banda_sup"]
        ax.axhspan(banda_inf, banda_sup, color="#d9d9d9", zorder=0)
        bp = ax.boxplot(datos, whis=(5, 95), showfliers=False, widths=0.6, patch_artist=True,
                         medianprops={"color": "black", "lw": 1.2}, zorder=2)
        for patch, cat in zip(bp["boxes"], categorias):
            if cat in control_set:
                patch.set_facecolor("#bfbfbf")
                patch.set_edgecolor("#444444")
            else:
                patch.set_facecolor(C2)
                patch.set_alpha(0.85)
                patch.set_edgecolor(C2)
        ax.set_xticks(range(1, len(categorias) + 1), etiquetas, fontsize=7)
        ax.tick_params(labelsize=7)
        ax.set_title(canal, fontsize=8)
        for s in ax.spines.values():
            s.set_visible(False)
    axs[0].set_ylabel("Amplitud (cuentas ADC, ventana de 46 muestras)", fontsize=7)
    guardar_figura(fig, "oe1_f7_firmas")


def main():
    d = pd.read_csv(DATASET_V3_CSV)
    manifiesto = pd.read_csv(Path(OUT_V3) / "manifiesto_particiones.csv")
    dev_por_clase, dev_ids = region_desarrollo(d, manifiesto)

    amp_por_clase = {}
    for clase in CLASS_ORDER:
        sub = dev_por_clase[clase].reset_index(drop=True)
        amp = amplitud_causal(sub, CANALES)
        for canal in CANALES:
            sub[f"amp_{canal}"] = amp[canal]
        amp_por_clase[clase] = sub

    regimen_resumen, f0_antes, f0_en_regimen = construir_regimen_f0(amp_por_clase)
    _guardar_csv(regimen_resumen, "oe1_regimen_F0")

    bandas, detalle_bloques = construir_banda(f0_en_regimen, amp_por_clase, CANALES)
    print("\nBootstrap de bloques circular (92 filas, 2000 replicas, semilla 42) por bloque de control:")
    print(detalle_bloques.to_string(index=False))
    print("\nBanda de control (IC95% de los 6 bloques):")
    for canal in CANALES:
        print(f"  {canal}: [{bandas[canal]['banda_inf']:.3f}, {bandas[canal]['banda_sup']:.3f}]")

    firmas_df = construir_firmas(amp_por_clase, f0_en_regimen, bandas, CANALES)
    _guardar_csv(firmas_df, "oe1_firmas_electricas")

    figura_firmas(amp_por_clase, f0_antes, f0_en_regimen, bandas)

    print("V18 completo.")


if __name__ == "__main__":
    main()
