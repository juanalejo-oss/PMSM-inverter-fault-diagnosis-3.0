"""V18 - Cuantificacion de la firma electrica de cada falla (observacion 6
del director) y banda de control para el cambio de regimen no estacionario
de F0 (observacion 7), SOLO en la region de desarrollo (region_desarrollo
de src/v15_oe1_analisis.py, mismo dataset_v3.csv y manifiesto_particiones.csv).

No reentrena ningun modelo y no cambia ningun resultado existente del
repositorio; es un analisis descriptivo adicional.

Amplitud (Sec. 1): desviacion estandar movil CAUSAL (ventana W=46 filas,
un periodo del patron aliasado reportado en oe1_aliasing_mejor_ajuste,
ddof=1) de cada canal electrico (Ia, Ib, IDC, VDC, VD), calculada dentro de
cada segmento contiguo de row_id de la region de desarrollo: una ventana
nunca cruza un salto de row_id, y las primeras W-1 filas de cada segmento
quedan sin valor (NaN, excluidas de medianas/AUC). Es una envolvente de la
senal submuestreada, no un valor eficaz (RMS).

Regimen de F0 (Sec. 2): F0 arranca con un transitorio (rampa de velocidad)
y luego entra en un regimen estable; t_reg es el primer t_s de F0 en el que
la amplitud de Ia supera 20 cuentas, y F0_en_regimen son las filas de F0
con t_s >= t_reg. Esa parte estable de F0 es la referencia "sin falla" del
resto del analisis.

Banda de control (Sec. 3): se forma con las medianas de amplitud en seis
bloques sin falla electrica conocida: los tres tercios de F0_en_regimen
(por orden de row_id, particionados con np.array_split DESPUES de calcular
la amplitud sobre la region contigua; no se reinicia la ventana en cada
tercio) y las regiones de desarrollo completas de F6, F7 y F8 (D-V3-048:
estas tres corridas no tienen falla electrica, solo termica/mecanica).
banda_min/banda_max = minimo/maximo de esas seis medianas. Sirve para
distinguir una firma electrica real de la variacion normal entre corridas.

Firma por falla (Sec. 4): para F1-F8 y cada canal, firma_concluyente es
True si la mediana de amplitud de la falla cae fuera de la banda con un
margen de 1 cuenta ADC (< banda_min-1 o > banda_max+1); para F6-F8 se
escribe la cadena "control" en vez de True/False, porque esas corridas son
el propio control, no fallas a clasificar.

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
W = 46
CANALES = ["Ia", "Ib", "IDC", "VDC", "VD"]
UMBRAL_REGIMEN = 20.0
MARGEN = 1.0
FALLAS = [c for c in CLASS_ORDER if c != "F0"]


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
    canal, calculada dentro de cada segmento contiguo de row_id (una
    ventana nunca cruza un salto de row_id). Las primeras w-1 filas de cada
    segmento quedan en NaN."""
    row_id = sub["row_id"].to_numpy()
    nuevo_segmento = np.r_[True, np.diff(row_id) != 1]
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


def construir_regimen_f0(amp_por_clase):
    f0 = amp_por_clase["F0"]
    mask = f0["amp_Ia"] > UMBRAL_REGIMEN
    assert mask.any(), "Ninguna fila de F0 supera el umbral de regimen (20 cuentas de amplitud de Ia)"
    idx_reg = mask.idxmax()
    t_reg = float(f0.loc[idx_reg, "t_s"])
    antes = f0[f0.t_s < t_reg]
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
    return resumen, despues


def construir_banda(f0_en_regimen, amp_por_clase, canales):
    bandas = {}
    terc = np.array_split(np.arange(len(f0_en_regimen)), 3)
    for canal in canales:
        medianas_tercios = [float(f0_en_regimen.loc[idx, f"amp_{canal}"].median()) for idx in terc]
        medianas_ctrl = [float(amp_por_clase[c][f"amp_{canal}"].median()) for c in ["F6", "F7", "F8"]]
        seis = medianas_tercios + medianas_ctrl
        bandas[canal] = (min(seis), max(seis))
    return bandas


def construir_firmas(amp_por_clase, f0_en_regimen, bandas, canales):
    filas = []
    for clase in FALLAS:
        sub = amp_por_clase[clase]
        for canal in canales:
            mediana_amplitud = float(sub[f"amp_{canal}"].median())
            mediana_nivel = float(sub[canal].median())
            mediana_nivel_f0 = float(f0_en_regimen[canal].median())
            banda_min, banda_max = bandas[canal]
            x_amp = sub[f"amp_{canal}"].dropna().to_numpy()
            x_amp_f0 = f0_en_regimen[f"amp_{canal}"].dropna().to_numpy()
            auc_sim = auc_simetrizado(x_amp_f0, x_amp)
            if clase in ("F6", "F7", "F8"):
                firma_concluyente = "control"
            else:
                firma_concluyente = bool(
                    mediana_amplitud < banda_min - MARGEN or mediana_amplitud > banda_max + MARGEN
                )
            filas.append({
                "falla": clase, "canal": canal,
                "mediana_amplitud": round(mediana_amplitud, 3),
                "mediana_nivel": round(mediana_nivel, 3),
                "mediana_nivel_F0_en_regimen": round(mediana_nivel_f0, 3),
                "banda_min": round(banda_min, 3),
                "banda_max": round(banda_max, 3),
                "auc_simetrizado": round(auc_sim, 4),
                "firma_concluyente": firma_concluyente,
            })
    df = pd.DataFrame(filas)
    assert len(df) == len(FALLAS) * len(canales), (
        f"Se esperaban {len(FALLAS) * len(canales)} filas (8 fallas x {len(canales)} canales), hay {len(df)}"
    )
    return df


def figura_firmas(firmas_df, bandas, mediana_f0):
    fig, axs = plt.subplots(1, 2, figsize=(6.9, 4.0))
    for ax, canal in zip(axs, ["Ia", "Ib"]):
        banda_min, banda_max = bandas[canal]
        ax.axhspan(banda_min, banda_max, color="#d9d9d9", zorder=0)
        sub = firmas_df[firmas_df.canal == canal].set_index("falla")
        for i, clase in enumerate(CLASS_ORDER):
            if clase == "F0":
                y = mediana_f0[canal]
                relleno = False
            else:
                y = sub.loc[clase, "mediana_amplitud"]
                relleno = sub.loc[clase, "firma_concluyente"] is True
            ax.scatter(i, y, s=22, zorder=3, linewidth=1.0, edgecolor=C1,
                       facecolor=C1 if relleno else "none")
        ax.set_xticks(range(len(CLASS_ORDER)), CLASS_ORDER, fontsize=7)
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

    regimen_resumen, f0_en_regimen = construir_regimen_f0(amp_por_clase)
    _guardar_csv(regimen_resumen, "oe1_regimen_F0")

    bandas = construir_banda(f0_en_regimen, amp_por_clase, CANALES)
    firmas_df = construir_firmas(amp_por_clase, f0_en_regimen, bandas, CANALES)
    _guardar_csv(firmas_df, "oe1_firmas_electricas")

    mediana_f0 = {canal: float(f0_en_regimen[f"amp_{canal}"].median()) for canal in ["Ia", "Ib"]}
    figura_firmas(firmas_df, bandas, mediana_f0)

    print("V18 completo.")


if __name__ == "__main__":
    main()
