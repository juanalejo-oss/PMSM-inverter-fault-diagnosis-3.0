"""V12 - Figuras complementarias de la tesis (figuras mínimas sugeridas 4, 6, 7, 11, 12, 15 y 17).

Igual que V11: no entrena, no predice y no abre el bloque final de nuevo. Solo lee
archivos ya guardados en el repositorio (dataset, manifiesto, predicciones y tablas)
y dibuja figuras. Las rutas se leen de config_v3 para respetar `run_all_v3.py --verificar`.

Uso (desde la raíz del repositorio):
    python src/v12_figuras_tesis_complementarias.py
Salida (PNG en outputs/v3/figures/tesis/):
    series_temporales_v3, correlaciones_v3, particiones_termicas_v3, comparacion_modelos_v3,
    confusion_B4_v3, roc_operacion_v3, sensibilidad_brecha_v3
Tabla auxiliar (outputs/v3/tables/):
    v12_medianas_termicas_por_particion.csv
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import FuncFormatter

from config_v3 import OUT_V3, DATASET_V3_CSV

OUT = Path(OUT_V3)
FIG = OUT / "figures" / "tesis"
TAB = OUT / "tables"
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
CLASES = [f"F{i}" for i in range(9)]
CANALES = ["Ia", "Ib", "VDC", "IDC", "T1", "T2", "T3", "VD"]
ETQ = {"Ia": "$I_a$", "Ib": "$I_b$", "VDC": "$V_{DC}$", "IDC": "$I_{DC}$",
       "T1": "$T_1$", "T2": "$T_2$", "T3": "$T_3$", "VD": "$V_D$"}


def letra(ax, s, dx=-0.18, dy=1.02):
    ax.text(dx, dy, s, transform=ax.transAxes, fontsize=10, fontweight="bold", va="bottom")


def guardar(fig, nombre):
    fig.savefig(FIG / f"{nombre}.png")
    plt.close(fig)


def series_temporales(d):
    """Figura sugerida 4: ocho señales (filas) por nueve corridas (columnas), escala común por canal."""
    fig, axs = plt.subplots(8, 9, figsize=(W, 8.4), sharey="row", sharex="col",
                            gridspec_kw={"wspace": 0.08, "hspace": 0.12})
    for j, c in enumerate(CLASES):
        g = d[d.FDD == c].sort_values("row_id")
        for i, ch in enumerate(CANALES):
            ax = axs[i, j]
            ax.plot(g.t_s.values, g[ch].values, lw=0.3, color=C1 if ch in ("Ia", "Ib") else
                    (C2 if ch.startswith("T") else C3))
            if j > 0:
                ax.tick_params(labelleft=False)
            if i == 0:
                ax.set_title(f"{c}\n{g.t_s.max():.0f} s", fontsize=7, loc="center")
            if j == 0:
                ax.set_ylabel(ETQ[ch], fontsize=8)
            if i == 7:
                tmax = g.t_s.max()
                ax.set_xticks([0, round(tmax / 2, -1) if tmax > 60 else round(tmax / 2)])
            ax.tick_params(labelsize=6, length=2)
    fig.supxlabel("Tiempo transcurrido en cada corrida (s); eje vertical en cuentas ADC, común por fila",
                  fontsize=8, y=0.06)
    guardar(fig, "series_temporales_v3")


def correlaciones(d):
    """Figura sugerida 6: Spearman global frente a promedio de las correlaciones dentro de cada clase."""
    glob = d[CANALES].corr(method="spearman").values
    intra = np.mean([d[d.FDD == c][CANALES].corr(method="spearman").values for c in CLASES], axis=0)
    fig, axs = plt.subplots(1, 2, figsize=(W, 3.2), gridspec_kw={"wspace": 0.35})
    for ax, mat, tit in [(axs[0], glob, "Todas las filas"),
                         (axs[1], intra, "Promedio dentro de cada clase")]:
        im = ax.imshow(mat, cmap="RdBu_r", vmin=-1, vmax=1)
        for i in range(8):
            for j in range(8):
                ax.text(j, i, f"{mat[i, j]:.2f}".replace(".", ","), ha="center", va="center", fontsize=5.5,
                        color="white" if abs(mat[i, j]) > 0.6 else "black")
        ax.set_xticks(range(8), [ETQ[c] for c in CANALES], fontsize=7, rotation=90)
        ax.set_yticks(range(8), [ETQ[c] for c in CANALES], fontsize=7)
        ax.set_title(tit, fontsize=8)
        for s in ax.spines.values():
            s.set_visible(False)
    cb = fig.colorbar(im, ax=axs, fraction=0.025, pad=0.02, ticks=[-1, -0.5, 0, 0.5, 1])
    cb.set_label("Correlación de Spearman")
    cb.ax.yaxis.set_major_formatter(COMA)
    letra(axs[0], "a", -0.25)
    letra(axs[1], "b", -0.25)
    guardar(fig, "correlaciones_v3")


def particiones_termicas(d, m):
    """Figura sugerida 7: ECDF de T1-T3 en F0, F1 y F2 por partición (pliegue 3 y bloque final)."""
    parts = {"Entrenamiento (pliegue 3)": ("train", "3"), "Validación (pliegue 3)": ("val", "3"),
             "Bloque final": ("test", "final")}
    m = m.copy()
    m["pliegue"] = m.pliegue.astype(str)
    filas = []
    fig, axs = plt.subplots(3, 3, figsize=(W, 5.6), gridspec_kw={"wspace": 0.3, "hspace": 0.55})
    for i, c in enumerate(["F0", "F1", "F2"]):
        dc = d[d.FDD == c].set_index("row_id")
        for j, ch in enumerate(["T1", "T2", "T3"]):
            ax = axs[i, j]
            for (nom, (p, f)), col in zip(parts.items(), [C1, C3, C2]):
                ids = m[(m.clase == c) & (m.particion == p) & (m.pliegue == f)].row_id
                x = np.sort(dc.loc[ids, ch].values)
                ax.step(x, np.arange(1, len(x) + 1) / len(x), where="post", color=col, lw=1.1, label=nom)
                filas.append({"clase": c, "canal": ch, "particion": nom, "n": len(x),
                              "mediana_cuentas": float(np.median(x))})
            ax.set_title(f"{c}, {ETQ[ch]}", fontsize=8)
            ax.yaxis.set_major_formatter(COMA)
            ax.tick_params(labelsize=6)
            if j == 0:
                ax.set_ylabel("Proporción acumulada", fontsize=7)
            if i == 2:
                ax.set_xlabel("Cuentas ADC", fontsize=7)
    h, l = axs[0, 0].get_legend_handles_labels()
    fig.legend(h, l, loc="upper center", ncol=3, bbox_to_anchor=(0.5, 0.03))
    guardar(fig, "particiones_termicas_v3")
    t = pd.DataFrame(filas)
    piv = t.pivot_table(index=["clase", "canal"], columns="particion", values="mediana_cuentas")
    piv["final_menos_entrenamiento"] = piv["Bloque final"] - piv["Entrenamiento (pliegue 3)"]
    piv.reset_index().to_csv(TAB / "v12_medianas_termicas_por_particion.csv", index=False)


def comparacion_modelos():
    """Figura sugerida 11: comparación de métodos por tarea, validación frente a bloque final."""
    g = pd.read_csv(TAB / "v5_resumen_global.csv")
    t1 = pd.read_csv(TAB / "v7_comparacion_T1.csv")
    nombres = {"elegido": "Random Forest (elegido)", "competidor": "HistGradientBoosting",
               "B0": "B0, mayoría", "B1": "B1, heurística histórica", "B2": "B2, heurística por ventanas",
               "B3_centroide": "B3, centroide", "B4_LR_termica": "B4, LR térmica",
               "IsolationForest": "Isolation Forest", "OneClassSVM": "One-Class SVM", "PCA_monitoring": "Monitor PCA"}
    orden = list(nombres)
    t1["modelo"] = t1.modelo.str.replace("_binario", "", regex=False)
    bl = {"validation_pliegue3": "val", "prueba": "final"}
    t1["b"] = t1.bloque.map(lambda s: "val" if "val" in s else "final")
    g["b"] = g.particion.map(bl)
    paneles = [("macro_f1_T3", "T3: macro-F1", g, {"B2", "IsolationForest", "OneClassSVM", "PCA_monitoring"}),
               ("macro_f1_T2", "T2: macro-F1", g, {"IsolationForest", "OneClassSVM", "PCA_monitoring"}),
               ("FAR", "T1: falsas alarmas", t1, set()),
               ("recall_falla", "T1: recall de falla", t1, set())]
    fig, axs = plt.subplots(1, 4, figsize=(W, 3.4), sharey=True, gridspec_kw={"wspace": 0.12})
    y = np.arange(len(orden))[::-1]
    for ax, (col, tit, df, na) in zip(axs, paneles):
        for yy, mod in zip(y, orden):
            if mod in na:
                ax.text(0.5, yy, "no aplica", ha="center", va="center", fontsize=6, color=C3)
                continue
            fila = df[df.modelo == mod]
            v = fila.set_index("b")[col]
            ax.plot([v["val"], v["final"]], [yy, yy], color="#cccccc", lw=1, zorder=1)
            ax.scatter(v["val"], yy, color=C1, s=14, zorder=2)
            ax.scatter(v["final"], yy, color=C2, marker="D", s=12, zorder=3)
        ax.set_xlim(-0.03, 1.03)
        ax.set_xticks([0, 0.5, 1])
        ax.xaxis.set_major_formatter(COMA)
        ax.set_title(tit, fontsize=7.5)
        ax.axhline(7.5, color="#dddddd", lw=0.8)
        ax.axhline(2.5, color="#dddddd", lw=0.8)
    axs[0].set_yticks(y, [nombres[k] for k in orden], fontsize=7)
    axs[0].scatter([], [], color=C1, s=14, label="Validación, pliegue 3")
    axs[0].scatter([], [], color=C2, marker="D", s=12, label="Bloque final (exploratorio)")
    fig.legend(loc="upper center", ncol=2, bbox_to_anchor=(0.55, 0.02))
    guardar(fig, "comparacion_modelos_v3")


def confusion_b4():
    """Figura sugerida 12 (complemento): matriz de confusión de la referencia B4 en el bloque final."""
    p = pd.read_csv(OUT / "predicciones" / "B4_LR_termica_P1_prueba.csv")
    cm = pd.crosstab(p.y_true, p.y_pred).reindex(index=CLASES, columns=CLASES, fill_value=0).values
    cmn = cm / cm.sum(1, keepdims=True)
    fig, ax = plt.subplots(figsize=(4.2, 3.8))
    im = ax.imshow(cmn, cmap="Blues", vmin=0, vmax=1)
    for i in range(9):
        for j in range(9):
            if cm[i, j]:
                ax.text(j, i, str(cm[i, j]), ha="center", va="center", fontsize=7,
                        color="white" if cmn[i, j] > 0.55 else "black")
    ax.set_xticks(range(9), CLASES)
    ax.set_yticks(range(9), CLASES)
    ax.set_xlabel("Clase predicha")
    ax.set_ylabel("Clase real")
    for s in ax.spines.values():
        s.set_visible(False)
    cb = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.03)
    cb.set_label("Proporción de la clase real")
    cb.ax.yaxis.set_major_formatter(COMA)
    guardar(fig, "confusion_B4_v3")


def roc_operacion():
    """Figura sugerida 15: ROC de T1 (zona operativa) con puntos de P1, P2, detectores y B4; scores por clase."""
    t1 = pd.read_csv(TAB / "v7_comparacion_T1.csv")
    t1["modelo"] = t1.modelo.str.replace("_binario", "", regex=False)
    fig, axs = plt.subplots(1, 2, figsize=(W, 3.0), gridspec_kw={"wspace": 0.32})
    ax = axs[0]
    for mod, col, nom in [("elegido", C1, "Random Forest"), ("competidor", C2, "HistGradientBoosting")]:
        for bloque, ls in [("val_pliegue3", "--"), ("prueba", "-")]:
            p = pd.read_csv(OUT / "predicciones" / f"{mod}_P2_{bloque}.csv")
            y = (p.y_true != "F0").values
            s = p.score_fault.values
            ts = np.unique(s)[::-1]
            far = [((s > t) & ~y).sum() / (~y).sum() for t in ts]
            rec = [((s > t) & y).sum() / y.sum() for t in ts]
            ax.plot([0] + far, [0] + rec, ls=ls, color=col, lw=1,
                    label=f"{nom}, {'validación' if bloque != 'prueba' else 'bloque final'}")
    fin = t1[t1.bloque == "prueba"].set_index("modelo")
    marcas = [("elegido", "o", C1, "RF, P1"), ("competidor", "o", C2, "HGB, P1"),
              ("B4_LR_termica", "^", "k", "B4, LR térmica"), ("IsolationForest", "s", "#6a3d9a", "Isolation Forest"),
              ("OneClassSVM", "P", "#33a02c", "One-Class SVM"), ("PCA_monitoring", "X", "#b15928", "Monitor PCA")]
    for mod, mk, col, nom in marcas:
        ax.scatter(fin.loc[mod, "FAR"], fin.loc[mod, "recall_falla"], marker=mk, color=col, s=28,
                   edgecolor="white", lw=0.5, zorder=4, label=f"{nom} (final)")
    p2 = pd.read_csv(TAB / "v8_politicas.csv")
    r = p2[(p2.modelo == "elegido") & (p2.politica == "P2") & (~p2.bloque.str.contains("val"))]
    ax.scatter(r.FAR.iloc[0], r.recall.iloc[0], marker="s", facecolor="none", edgecolor=C1, s=34,
               zorder=4, label="RF, P2 (final)")
    ax.set_xlim(0, 0.55)
    ax.set_ylim(0.70, 1.005)
    ax.set_xlabel("Tasa de falsas alarmas")
    ax.set_ylabel("Recall de muestras de falla")
    ax.xaxis.set_major_formatter(COMA)
    ax.yaxis.set_major_formatter(COMA)
    ax.legend(loc="lower right", fontsize=5.8, ncol=1)
    ax.set_title("Curva ROC de T1 en la zona operativa", fontsize=8)
    ax = axs[1]
    for bloque, ls in [("val_pliegue3", "--"), ("prueba", "-")]:
        p = pd.read_csv(OUT / "predicciones" / f"elegido_P2_{bloque}.csv")
        for grupo, col in [("F0", C1), ("falla", C2)]:
            s = np.sort(p[(p.y_true == "F0") if grupo == "F0" else (p.y_true != "F0")].score_fault.values)
            ax.step(s, np.arange(1, len(s) + 1) / len(s), where="post", color=col, ls=ls, lw=1,
                    label=f"{'F0' if grupo == 'F0' else 'Fallas'}, {'validación' if bloque != 'prueba' else 'bloque final'}")
    ax.set_xlabel("Score de falla s = 1 − P(F0), Random Forest")
    ax.set_ylabel("Proporción acumulada")
    ax.xaxis.set_major_formatter(COMA)
    ax.yaxis.set_major_formatter(COMA)
    ax.legend(loc="upper left", fontsize=6)
    ax.set_title("Distribución del score por grupo", fontsize=8)
    letra(axs[0], "a")
    letra(axs[1], "b")
    guardar(fig, "roc_operacion_v3")


def sensibilidad_brecha():
    """Figura sugerida 17: macro-F1 por pliegue para G = 25, 50, 100, ambos candidatos (solo desarrollo)."""
    s = pd.read_csv(TAB / "v4_sensibilidad_gap.csv")
    s = s[s.modelo.isin(["elegido", "competidor"])]
    fig, axs = plt.subplots(1, 2, figsize=(W, 2.6), gridspec_kw={"wspace": 0.3})
    for k, (mod, col, nom) in enumerate([("elegido", C1, "Random Forest"), ("competidor", C2, "HistGradientBoosting")]):
        sm = s[s.modelo == mod]
        off = -0.08 if k == 0 else 0.08
        for metr, ax in [("macro_f1_T3", axs[0]), ("FAR_T1", axs[1])]:
            for pl, mk in zip([1, 2, 3], ["o", "s", "^"]):
                r = sm[sm.pliegue == pl].sort_values("G")
                ax.scatter(np.arange(3) + off, r[metr], marker=mk, color=col, s=16, alpha=0.8,
                           label=f"{nom}, pliegue {pl}" if metr == "macro_f1_T3" else None)
            med = sm.groupby("G")[metr].mean().sort_index()
            ax.plot(np.arange(3) + off, med.values, color=col, lw=1)
    for ax, yl in [(axs[0], "Macro-F1 (T3)"), (axs[1], "Tasa de falsas alarmas (T1)")]:
        ax.set_xticks(range(3), ["25", "50 (adoptada)", "100"])
        ax.set_xlabel("Brecha G (filas)")
        ax.set_ylabel(yl)
        ax.yaxis.set_major_formatter(COMA)
    axs[0].set_title("Desempeño por pliegue (línea: promedio)", fontsize=8)
    axs[1].set_title("Falsas alarmas por pliegue", fontsize=8)
    fig.legend(loc="upper center", ncol=3, bbox_to_anchor=(0.5, -0.06), fontsize=6.5)
    letra(axs[0], "a")
    letra(axs[1], "b")
    guardar(fig, "sensibilidad_brecha_v3")


def main():
    d = pd.read_csv(DATASET_V3_CSV)
    m = pd.read_csv(OUT / "manifiesto_particiones.csv")
    series_temporales(d)
    correlaciones(d)
    particiones_termicas(d, m)
    comparacion_modelos()
    confusion_b4()
    roc_operacion()
    sensibilidad_brecha()
    print("Figuras complementarias escritas en", FIG)


if __name__ == "__main__":
    main()
