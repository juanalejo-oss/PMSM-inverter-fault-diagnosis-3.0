"""V11 - Figuras de la tesis generadas desde los resultados congelados de entrega-v3.

No entrena ni reevalúa nada: solo lee archivos ya guardados en el repositorio
(dataset, manifiesto, predicciones y tablas) y dibuja cinco figuras.
No abre el bloque final de nuevo: usa predicciones guardadas por V5/V8 y tablas de V6/V9.

Las rutas se leen de config_v3 (OUT_V3, DATASET_V3_CSV), igual que el resto
del pipeline v3, para respetar V3_OUTPUT_ROOT bajo `run_all_v3.py
--verificar` (si no, este paso escribiría siempre en el outputs/v3/ real,
incluso en modo de verificacion aislada).

Uso (desde la raíz del repositorio):
    python src/v11_figuras_tesis.py
Salida:
    outputs/v3/figures/tesis/{acf_v3,confusion_v3,ablacion_v3,deriva_F0_v3,perturbaciones_v3}.png
"""
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import FuncFormatter

from config_v3 import OUT_V3, DATASET_V3_CSV, CONJUNTO_PRINCIPAL

OUT = Path(OUT_V3)
FIG = OUT / "figures" / "tesis"
FIG.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({
    "font.size": 9, "axes.labelsize": 9, "axes.titlesize": 9, "legend.fontsize": 8,
    "xtick.labelsize": 7, "ytick.labelsize": 7, "axes.spines.top": False,
    "axes.spines.right": False, "legend.frameon": False, "axes.titlelocation": "left",
    "savefig.dpi": 400, "savefig.bbox": "tight", "xtick.direction": "out", "ytick.direction": "out",
})
COMA = FuncFormatter(lambda v, p: f"{v:g}".replace(".", ","))
W = 6.3
C1, C2, C3 = "#1f4e79", "#c55a11", "#7f7f7f"


def letra(ax, s, dx=-0.18):
    ax.text(dx, 1.02, s, transform=ax.transAxes, fontsize=10, fontweight="bold", va="bottom")


def _base_sin_perturbar(out_dir):
    """D-V3-061: desempeño del modelo ELEGIDO ya congelado, SIN perturbar, en
    el bloque final (nivel 0 de la figura de perturbaciones), desde
    v5_resumen_global.csv (particion='prueba', modelo='elegido') -- NUNCA de
    la fila 'S_RAW' de v6_ablacion.csv (que en S_RAW_STD46 es el RF
    reentrenado SIN amplitud, no el modelo elegido; en S_RAW coincide con
    esta cifra por construcción, verificado, así que usar esta función no
    cambia la figura de outputs/v3/)."""
    g = pd.read_csv(Path(out_dir) / "tables" / "v5_resumen_global.csv")
    fila = g[(g.particion == "prueba") & (g.modelo == "elegido")].iloc[0]
    return float(fila.macro_f1_T3), float(fila.FAR_T1)


def acf(x, H=200):
    x = np.asarray(x, float) - np.mean(x)
    den = np.sum(x * x)
    return np.array([np.sum(x[:-h] * x[h:]) / den for h in range(1, H + 1)])


def main():
    d = pd.read_csv(DATASET_V3_CSV)
    m = pd.read_csv(OUT / "manifiesto_particiones.csv")

    # 1. Autocorrelación en la región de desarrollo (filas antes del bloque final menos la brecha G=50)
    testmin = m[m.particion == "test"].groupby("clase").row_id.min()
    dev = {c: g[g.row_id < testmin[c] - 50].sort_values("row_id") for c, g in d.groupby("FDD")}
    hs = np.arange(1, 201)
    fig, axs = plt.subplots(1, 2, figsize=(W, 2.8), sharey=True, gridspec_kw={"wspace": 0.08})
    for c, col in zip(["F0", "F2", "F7"], [C1, C2, C3]):
        axs[0].plot(hs, acf(dev[c].Ia), color=col, lw=1, label=c)
    for (c, ch), col in zip([("F6", "T1"), ("F7", "T2"), ("F8", "T3")], [C1, C2, C3]):
        axs[1].plot(hs, acf(dev[c][ch]), color=col, lw=1.2, label=f"{c} ({ch})")
    for ax in axs:
        ax.axhline(1 / np.e, color="k", ls=":", lw=0.8)
        ax.axhline(-1 / np.e, color="k", ls=":", lw=0.8)
        ax.axvline(50, color="#999999", ls="--", lw=0.8)
        ax.set_xlabel("Rezago h (muestras)")
        ax.set_ylim(-1.05, 1.05)
        ax.set_xlim(0, 202)
        ax.yaxis.set_major_formatter(COMA)
        ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.25), ncol=3, handlelength=1.2)
    axs[0].set_ylabel("Autocorrelación ρ(h)")
    axs[0].set_title("Ia: periódica (~46 muestras)")
    axs[1].set_title("Térmica de la rama afectada")
    letra(axs[0], "a")
    letra(axs[1], "b", -0.06)
    fig.savefig(FIG / "acf_v3.png")
    plt.close(fig)

    # 2. Matriz de confusión del modelo elegido (P1) en el bloque final, desde predicciones guardadas
    p = pd.read_csv(OUT / "predicciones" / "elegido_P1_prueba.csv")
    labs = [f"F{i}" for i in range(9)]
    cm = pd.crosstab(p.y_true, p.y_pred).reindex(index=labs, columns=labs, fill_value=0).values
    cmn = cm / cm.sum(1, keepdims=True)
    fig, ax = plt.subplots(figsize=(4.2, 3.8))
    im = ax.imshow(cmn, cmap="Blues", vmin=0, vmax=1)
    for i in range(9):
        for j in range(9):
            if cm[i, j]:
                ax.text(j, i, str(cm[i, j]), ha="center", va="center", fontsize=7,
                        color="white" if cmn[i, j] > 0.55 else "black")
    ax.set_xticks(range(9), labs)
    ax.set_yticks(range(9), labs)
    ax.set_xlabel("Clase predicha")
    ax.set_ylabel("Clase real")
    for s in ax.spines.values():
        s.set_visible(False)
    cb = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.03)
    cb.set_label("Proporción de la clase real")
    cb.ax.yaxis.set_major_formatter(COMA)
    fig.savefig(FIG / "confusion_v3.png")
    plt.close(fig)

    # 3. Ablación desde v6_ablacion.csv
    a = pd.read_csv(OUT / "tables" / "v6_ablacion.csv")
    # D-V3-061: el conjunto principal y su etiqueta en esta figura se toman
    # de config_v3.CONJUNTO_PRINCIPAL, sin texto fijo. En S_RAW_STD46 se
    # agregan las filas S_RAW_STD46 (principal) y S_ELEC_AMPLITUD (D-V3-060);
    # en S_RAW (por defecto) la lista/etiquetas y el titulo quedan
    # EXACTAMENTE igual que antes de D-V3-061 (para no cambiar la figura ya
    # verificada de outputs/v3/).
    if CONJUNTO_PRINCIPAL == "S_RAW_STD46":
        order = ["S_RAW_STD46", "S_RAW", "S_HIST", "S_TABS", "S_ELEC_TREL", "S_TREL", "S_T2", "S_T3",
                 "S_T1", "S_ELEC_AMPLITUD", "S_CORR", "S_ELEC", "S_BUS", "S_CTRL"]
        names = {"S_RAW_STD46": "S_RAW + amplitud de Ia e Ib (principal)",
                 "S_RAW": "S_RAW (sin amplitud)", "S_HIST": "S_RAW + Temp_Diff_Max",
                 "S_TABS": "Solo T1, T2, T3", "S_ELEC_TREL": "Eléctricas + diferencias térmicas",
                 "S_TREL": "Solo diferencias térmicas", "S_T1": "Solo T1", "S_T2": "Solo T2",
                 "S_T3": "Solo T3", "S_ELEC_AMPLITUD": "Eléctricas + amplitud",
                 "S_CORR": "Solo Ia, Ib", "S_ELEC": "Eléctricas (sin térmicas)",
                 "S_BUS": "Solo bus (VDC, IDC, VD)", "S_CTRL": "Control: solo tiempo t_s"}
        titulo_ablacion = "Macro-F1 de T3 por conjunto de variables"
    else:
        order = ["S_RAW", "S_HIST", "S_TABS", "S_ELEC_TREL", "S_TREL", "S_T2", "S_T3", "S_T1",
                 "S_CORR", "S_ELEC", "S_BUS", "S_CTRL"]
        names = {"S_RAW": "S_RAW: 8 señales (principal)", "S_HIST": "S_RAW + Temp_Diff_Max",
                 "S_TABS": "Solo T1, T2, T3", "S_ELEC_TREL": "Eléctricas + diferencias térmicas",
                 "S_TREL": "Solo diferencias térmicas", "S_T1": "Solo T1", "S_T2": "Solo T2",
                 "S_T3": "Solo T3", "S_CORR": "Solo Ia, Ib", "S_ELEC": "Eléctricas (sin térmicas)",
                 "S_BUS": "Solo bus (VDC, IDC, VD)", "S_CTRL": "Control: solo tiempo t_s"}
        titulo_ablacion = "Sin temperaturas el desempeño cae a menos de la mitad"
    dv = a[a.bloque == "desarrollo_promedio_3_pliegues"].set_index("conjunto").macro_f1_T3
    te = a[a.bloque == "prueba"].set_index("conjunto").macro_f1_T3
    fig, ax = plt.subplots(figsize=(5.6, 3.3))
    y = np.arange(len(order))[::-1]
    for yy, k in zip(y, order):
        ax.plot([dv[k], te[k]], [yy, yy], color="#cccccc", lw=1, zorder=1)
    ax.scatter([dv[k] for k in order], y, color=C1, s=22, zorder=2, label="Desarrollo (3 pliegues)")
    ax.scatter([te[k] for k in order], y, color=C2, marker="D", s=20, zorder=3,
               label="Bloque final (exploratorio)")
    ax.set_yticks(y, [names[k] for k in order])
    ax.set_xlim(0, 1.02)
    ax.set_xlabel("Macro-F1 (9 clases)")
    ax.xaxis.set_major_formatter(COMA)
    ax.legend(loc="lower right")
    ax.set_title(titulo_ablacion)
    fig.savefig(FIG / "ablacion_v3.png")
    plt.close(fig)

    # 4. Deriva del score en F0 (P2): validación pliegue 3 frente a bloque final, desde predicciones guardadas
    t = float(json.loads((OUT / "tables" / "v5_umbrales_p2.json").read_text(encoding="utf-8"))["elegido"])
    pv = pd.read_csv(OUT / "predicciones" / "elegido_P2_val_pliegue3.csv")
    pt = pd.read_csv(OUT / "predicciones" / "elegido_P2_prueba.csv")
    sv = np.sort(pv[pv.y_true == "F0"].score_fault.values)
    st = np.sort(pt[pt.y_true == "F0"].score_fault.values)
    fig, ax = plt.subplots(figsize=(4.2, 2.8))
    ax.step(sv, np.arange(1, len(sv) + 1) / len(sv), where="post", color=C1, lw=1.3,
            label=f"Validación, pliegue 3 (n = {len(sv)})")
    ax.step(st, np.arange(1, len(st) + 1) / len(st), where="post", color=C2, lw=1.3,
            label=f"Bloque final (n = {len(st)})")
    ax.axvline(t, color="k", ls="--", lw=0.8)
    ax.text(t + 0.015, 0.12, f"umbral P2\nt = {t:.2f}".replace(".", ","), fontsize=7)
    ax.set_xlabel("Score de falla s = 1 − P(F0)")
    ax.set_ylabel("Proporción acumulada de F0")
    ax.xaxis.set_major_formatter(COMA)
    ax.yaxis.set_major_formatter(COMA)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1.02)
    ax.legend(loc="center right", bbox_to_anchor=(1.0, 0.42))
    fig.savefig(FIG / "deriva_F0_v3.png")
    plt.close(fig)

    # 5. Perturbaciones del modelo elegido (S_RAW) en el bloque final, desde v9_perturbaciones.csv
    v = pd.read_csv(OUT / "tables" / "v9_perturbaciones.csv")
    v = v[(v.modelo == "S_RAW") & (v.bloque == "prueba")]
    f1_0, far_0 = _base_sin_perturbar(OUT)

    def lvl(s):
        return float(str(s).split("=")[-1].replace("%", ""))

    off = v[v.escenario == "offset_termico_comun"].copy()
    off["x"] = off.nivel.map(lvl)
    off = pd.concat([off, pd.DataFrame({"x": [0.0], "macro_f1_T3_mediana": [f1_0],
                                        "FAR_T1_mediana": [far_0]})]).sort_values("x")
    gn = v[v.escenario == "ruido_gaussiano"].copy()
    gn["x"] = gn.nivel.map(lvl)
    gn = pd.concat([pd.DataFrame({"x": [0.0], "macro_f1_T3_mediana": [f1_0], "macro_f1_T3_p5": [f1_0],
                                  "macro_f1_T3_p95": [f1_0], "FAR_T1_mediana": [far_0],
                                  "FAR_T1_p5": [far_0], "FAR_T1_p95": [far_0]}), gn]).sort_values("x")
    fig, axs = plt.subplots(1, 2, figsize=(W, 2.9), gridspec_kw={"wspace": 0.35})
    l1, = axs[0].plot(off.x, off.macro_f1_T3_mediana, "o-", color=C1, ms=4)
    l2, = axs[0].plot(off.x, off.FAR_T1_mediana, "s--", color=C2, ms=4)
    axs[0].set_xlabel("Desplazamiento común de T1–T3 (cuentas ADC)")
    axs[0].set_xticks([-20, -10, -5, 0, 5, 10, 20])
    axs[0].set_title("Desplazamiento térmico común")
    axs[1].fill_between(gn.x, gn.macro_f1_T3_p5, gn.macro_f1_T3_p95, color=C1, alpha=0.2, lw=0)
    axs[1].plot(gn.x, gn.macro_f1_T3_mediana, "o-", color=C1, ms=4)
    axs[1].fill_between(gn.x, gn.FAR_T1_p5, gn.FAR_T1_p95, color=C2, alpha=0.2, lw=0)
    axs[1].plot(gn.x, gn.FAR_T1_mediana, "s--", color=C2, ms=4)
    axs[1].set_xlabel("Desviación del ruido σ (cuentas ADC)")
    axs[1].set_xticks([0, 1, 2, 5, 10])
    axs[1].set_title("Ruido gaussiano por canal")
    for ax in axs:
        ax.set_ylim(0, 1.02)
        ax.yaxis.set_major_formatter(COMA)
        ax.set_ylabel("Valor de la métrica")
    fig.legend([l1, l2], ["Macro-F1 (9 clases)", "Tasa de falsas alarmas (F0 → falla)"],
               loc="upper center", ncol=2, bbox_to_anchor=(0.5, -0.02))
    letra(axs[0], "a")
    letra(axs[1], "b")
    fig.savefig(FIG / "perturbaciones_v3.png")
    plt.close(fig)
    print("Figuras de la tesis escritas en", FIG)


if __name__ == "__main__":
    main()
