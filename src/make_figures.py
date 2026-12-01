"""
F6 - Figuras finales, regeneradas UNICAMENTE desde tablas ya guardadas en
outputs/tables/ (no reentrena ni vuelve a tocar el modelo o el test). Esto
permite verificar T6 (reproducibilidad) de forma independiente del pipeline
de entrenamiento/evaluacion.

Outputs generados:
  outputs/figures/confusion_matrix.png
  outputs/figures/f1_per_class.png
  outputs/figures/thermal_ablation.png
  outputs/figures/robustness.png

Ejecucion: python src/make_figures.py
Requisito previo: python src/evaluate_models.py (F6) ya ejecutado
"""

import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_TABLES = os.path.join(ROOT, "outputs", "tables")
OUT_FIGS = os.path.join(ROOT, "outputs", "figures")
os.makedirs(OUT_FIGS, exist_ok=True)

CLASS_ORDER = ["F0", "F1", "F2", "F3", "F4", "F5", "F6", "F7", "F8"]


def make_confusion_matrix_figure():
    cm = pd.read_csv(os.path.join(OUT_TABLES, "confusion_matrix_final.csv"), index_col=0)
    cm = cm.loc[CLASS_ORDER, CLASS_ORDER].to_numpy(dtype=float)
    cm_norm = cm / cm.sum(axis=1, keepdims=True)

    fig, ax = plt.subplots(figsize=(8, 7))
    im = ax.imshow(cm_norm, cmap="Blues", vmin=0, vmax=1)
    ax.set_xticks(range(len(CLASS_ORDER)))
    ax.set_yticks(range(len(CLASS_ORDER)))
    ax.set_xticklabels(CLASS_ORDER)
    ax.set_yticklabels(CLASS_ORDER)
    ax.set_xlabel("Clase predicha")
    ax.set_ylabel("Clase real")
    for i in range(len(CLASS_ORDER)):
        for j in range(len(CLASS_ORDER)):
            if cm[i, j] > 0:
                color = "white" if cm_norm[i, j] > 0.5 else "black"
                ax.text(j, i, f"{int(cm[i, j])}\n({cm_norm[i, j]:.2f})",
                        ha="center", va="center", fontsize=7, color=color)
    fig.colorbar(im, ax=ax, shrink=0.8, label="Proporcion de la clase real")
    ax.set_title("Matriz de confusion final (test) — normalizada por fila\n"
                  "Validacion temporal intra-corrida", fontsize=11)
    plt.tight_layout()
    fig.savefig(os.path.join(OUT_FIGS, "confusion_matrix.png"), dpi=150, bbox_inches="tight")
    plt.close(fig)
    print("Figura guardada: confusion_matrix.png")


def make_f1_per_class_figure():
    df = pd.read_csv(os.path.join(OUT_TABLES, "final_per_class_metrics.csv"))
    df = df.set_index("clase").loc[CLASS_ORDER].reset_index()
    fig, ax = plt.subplots(figsize=(9, 5))
    colors = ["#C44E52" if n_test < 80 else "#4C72B0" for n_test in df["n_test"]]
    bars = ax.bar(df["clase"], df["f1"], color=colors)
    for bar, n in zip(bars, df["n_test"]):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.01,
                f"n={n}", ha="center", va="bottom", fontsize=8)
    ax.set_ylim(0, 1.15)
    ax.set_ylabel("F1 (test)")
    ax.set_xlabel("Clase")
    ax.set_title("F1 por clase en test (rojo: N test < 80, interpretar con cautela — D-F4-007)",
                  fontsize=11)
    ax.spines[["top", "right"]].set_visible(False)
    plt.tight_layout()
    fig.savefig(os.path.join(OUT_FIGS, "f1_per_class.png"), dpi=150, bbox_inches="tight")
    plt.close(fig)
    print("Figura guardada: f1_per_class.png")


def make_thermal_ablation_figure():
    """Recall por clase de falla (F1-F8) y macro-F1 para las tres
    configuraciones de la ablacion termica, en una sola grafica con leyenda
    (version solicitada en la revision de la Prof. Deisy, nov. 2026)."""
    from matplotlib.ticker import FuncFormatter
    df = pd.read_csv(os.path.join(OUT_TABLES, "thermal_ablation.csv")).set_index("configuracion")
    configs = [("Full", "#4C72B0", "Todas las variables"),
               ("Solo_T", "#DD8AC4", "Solo variables térmicas"),
               ("Sin_T", "#8C8C8C", "Sin variables térmicas")]
    cols = [f"recall_F{i}" for i in range(1, 9)] + ["macro_f1"]
    cats = [f"F{i}" for i in range(1, 9)] + ["Macro-F1"]
    x = np.arange(len(cats))
    width = 0.27
    fig, ax = plt.subplots(figsize=(10, 4.2), dpi=200)
    for k, (cfg, color, label) in enumerate(configs):
        ax.bar(x + (k - 1) * width, df.loc[cfg, cols].astype(float).values, width,
               color=color, label=label, edgecolor="white", linewidth=0.5)
    ax.axvline(7.5, color="black", lw=0.8, ls="--")
    ax.set_xticks(x)
    ax.set_xticklabels(cats, fontsize=11)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:.1f}".replace(".", ",")))
    ax.set_ylabel("Recall por clase / Macro-F1", fontsize=11)
    ax.set_xlabel("Clase de falla", fontsize=11)
    ax.set_ylim(0, 1.08)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, 1.15), ncol=3, frameon=False, fontsize=10)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", alpha=0.3)
    ax.set_axisbelow(True)
    plt.tight_layout()
    fig.savefig(os.path.join(OUT_FIGS, "thermal_ablation.png"), bbox_inches="tight")
    plt.close(fig)
    print("Figura guardada: thermal_ablation.png")


def make_robustness_figure():
    # D-REVGM-005b: la columna de nivel de ruido cambio de "% del rango de
    # test" a "nivel x desviacion estandar de TRAIN" (ver evaluate_models.py).
    df = pd.read_csv(os.path.join(OUT_TABLES, "robustness_test.csv"))
    nivel_col = "nivel_ruido_x_desviacion_train"
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(df[nivel_col], df["macro_f1"], marker="o", label="Macro-F1 (multiclase)")
    ax.plot(df[nivel_col], df["recall_falla"], marker="s", label="Recall de falla (binaria)")
    ax.plot(df[nivel_col], df["false_alarm_rate"], marker="^", label="Tasa de falsas alarmas")
    ax.set_xlabel("Nivel de ruido gaussiano (x desviacion estandar de cada variable en train)")
    ax.set_ylabel("Metrica")
    ax.set_ylim(0, 1.05)
    ax.set_title("Sensibilidad del modelo congelado a ruido de medicion (test, sin reentrenar)", fontsize=11)
    ax.legend(fontsize=9)
    ax.spines[["top", "right"]].set_visible(False)
    plt.tight_layout()
    fig.savefig(os.path.join(OUT_FIGS, "robustness.png"), dpi=150, bbox_inches="tight")
    plt.close(fig)
    print("Figura guardada: robustness.png")


def main():
    make_confusion_matrix_figure()
    make_f1_per_class_figure()
    make_thermal_ablation_figure()
    make_robustness_figure()
    print("F6 - make_figures.py completado (regenerado solo desde outputs/tables/).")


if __name__ == "__main__":
    main()
