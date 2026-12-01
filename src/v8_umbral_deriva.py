"""
V8 PASO 1 y 2 - Umbral y deriva de scores (protocolo_v3.md Sec. 6). Reusa
las predicciones YA GUARDADAS en V5 (P1 y P2, elegido/competidor, validacion-
pliegue3 y prueba) y el modelo elegido/competidor YA CONGELADOS en V4
(D-V3-023) -- ningun modelo se reentrena ni se recalibra. Solo se
recalculan N0/m/empates del umbral P2 (descriptivo, sobre F0 de
calibracion, ya fijado en V5) porque v5_predicciones.py no los habia
guardado.

Outputs:
  outputs/v3/tables/v8_politicas.csv
  outputs/v3/figures/v8_scores.{pdf,png}
  outputs/v3/figures/v8_puntos_operativos.{pdf,png}
"""

import os
import json
import numpy as np
import pandas as pd
from sklearn.metrics import roc_curve
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from config_v3 import OUT_V3, OUT_V3_TABLES, OUT_V3_FIGURES, CLASS_ORDER
from v4_comun import filas_de
from v4_detectores import umbral_empirico

OUT_PRED = os.path.join(OUT_V3, "predicciones")
MODELOS = ["elegido", "competidor"]


def metricas_binarias(y_true, y_pred_bin):
    """T1: F0 vs falla, desde predicciones ya binarizadas (y_pred_bin: True=falla)."""
    y_true_bin = (y_true != "F0").to_numpy()
    tp = int(np.sum(y_true_bin & y_pred_bin))
    fp = int(np.sum(~y_true_bin & y_pred_bin))
    fn = int(np.sum(y_true_bin & ~y_pred_bin))
    tn = int(np.sum(~y_true_bin & ~y_pred_bin))
    far = fp / (fp + tn) if (fp + tn) > 0 else np.nan
    recall = tp / (tp + fn) if (tp + fn) > 0 else np.nan
    precision = tp / (tp + fp) if (tp + fp) > 0 else np.nan
    fnr = fn / (fn + tp) if (fn + tp) > 0 else np.nan
    return {"FAR": far, "recall": recall, "precision": precision, "FNR": fnr}


def main():
    val3 = filas_de("val", "3")
    f0_val3_mask = (val3["FDD"] == "F0").to_numpy()

    with open(os.path.join(OUT_V3_TABLES, "v5_umbrales_p2.json")) as f:
        umbrales_p2 = json.load(f)

    filas = []
    for modelo in MODELOS:
        pred_val3_p1 = pd.read_csv(os.path.join(OUT_PRED, f"{modelo}_P1_val_pliegue3.csv"))
        score_val3 = pred_val3_p1["score_fault"].to_numpy()
        t_p2, N0, m, empates, far_cal = umbral_empirico(score_val3[f0_val3_mask])
        assert abs(t_p2 - umbrales_p2[modelo]) < 1e-9, f"Umbral P2 recalculado no coincide con v5 para {modelo}"

        for particion_etq, particion_archivo, particion_v5 in [
            ("validacion_pliegue3", "val_pliegue3", "validation_pliegue3"), ("prueba", "prueba", "prueba")]:
            # -- P1 (argmax): sin umbral numerico; metricas ya calculadas en V5 --
            t1_v5 = pd.read_csv(os.path.join(OUT_V3_TABLES, "v5_metricas_t1.csv"))
            fila_t1 = t1_v5[(t1_v5.modelo == modelo) & (t1_v5.particion == particion_v5)].iloc[0]
            filas.append({
                "modelo": modelo, "bloque": particion_etq, "politica": "P1", "t": np.nan,
                "operador": "argmax (9 clases)", "N0": np.nan, "m": np.nan, "empates": np.nan,
                "FAR": fila_t1["FAR"], "recall": fila_t1["recall"], "precision": fila_t1["precision"],
                "FNR": fila_t1["FNR"],
            })

            # -- P2 (score > t): reusa las predicciones ya guardadas en V5 --
            pred_p2 = pd.read_csv(os.path.join(OUT_PRED, f"{modelo}_P2_{particion_archivo}.csv"))
            y_pred_bin = (pred_p2["y_pred"] != "F0").to_numpy()
            m2 = metricas_binarias(pred_p2["y_true"], y_pred_bin)
            filas.append({
                "modelo": modelo, "bloque": particion_etq, "politica": "P2", "t": t_p2,
                "operador": ">", "N0": N0, "m": m, "empates": empates,
                "FAR": m2["FAR"], "recall": m2["recall"], "precision": m2["precision"], "FNR": m2["FNR"],
            })

    politicas_df = pd.DataFrame(filas)
    politicas_df.to_csv(os.path.join(OUT_V3_TABLES, "v8_politicas.csv"), index=False)
    print(f"Guardado: v8_politicas.csv ({len(politicas_df)} filas)")
    print(politicas_df.to_string(index=False))

    print("\n--- Verificacion: P2 mantiene FAR<=5% fuera de calibracion (prueba)? ---")
    for _, r in politicas_df[(politicas_df.politica == "P2") & (politicas_df.bloque == "prueba")].iterrows():
        if r["FAR"] <= 0.05 + 1e-9:
            print(f"{r['modelo']}: FAR={r['FAR']:.4f} <= 5% -- objetivo SI alcanzado fuera de calibracion")
        else:
            print(f"{r['modelo']}: FAR={r['FAR']:.4f} > 5% -- el objetivo de FAR no se alcanzo fuera de calibracion")

    # ══════════════════════════════════════════════════════════════════
    # PASO 2a - Distribucion de s=1-P(F0) por clase y bloque (figura v8_scores)
    # ══════════════════════════════════════════════════════════════════
    fig, axes = plt.subplots(2, 2, figsize=(13, 9), sharex=True)
    colores = plt.cm.tab10(np.linspace(0, 1, len(CLASS_ORDER)))
    for i, modelo in enumerate(MODELOS):
        for j, particion_archivo in enumerate(["val_pliegue3", "prueba"]):
            ax = axes[i, j]
            pred = pd.read_csv(os.path.join(OUT_PRED, f"{modelo}_P1_{particion_archivo}.csv"))
            for cls, color in zip(CLASS_ORDER, colores):
                s = pred.loc[pred["y_true"] == cls, "score_fault"]
                if len(s) == 0:
                    continue
                xs = np.sort(s.to_numpy())
                ys = np.arange(1, len(xs) + 1) / len(xs)
                ax.plot(xs, ys, color=color, lw=1, label=cls)
            fila_p2 = politicas_df[(politicas_df.modelo == modelo) & (politicas_df.politica == "P2")].iloc[0]
            ax.axvline(fila_p2["t"], color="black", ls="--", lw=1, label=f"t_P2={fila_p2['t']:.4f}")
            ax.set_title(f"{modelo} — {particion_archivo}", fontsize=10)
            ax.set_xlabel("s = 1 - P(F0)")
            ax.set_ylabel("ECDF")
    axes[0, 0].legend(fontsize=6, ncol=2)
    fig.suptitle("Distribución (ECDF) del score de falla s=1-P(F0) por clase y bloque", fontsize=11)
    plt.tight_layout()
    fig.savefig(os.path.join(OUT_V3_FIGURES, "v8_scores.pdf"), bbox_inches="tight")
    fig.savefig(os.path.join(OUT_V3_FIGURES, "v8_scores.png"), dpi=150, bbox_inches="tight")
    plt.close(fig)
    print("\nGuardada: v8_scores.pdf / .png")

    # ══════════════════════════════════════════════════════════════════
    # PASO 2b - ROC y FAR-recall con puntos operativos P1/P2 (figura v8_puntos_operativos)
    # ══════════════════════════════════════════════════════════════════
    fig2, axes2 = plt.subplots(1, 2, figsize=(12, 5.5))
    estilos = {"elegido": "-", "competidor": "--"}
    for modelo in MODELOS:
        for particion_archivo, color in [("val_pliegue3", "#4C72B0"), ("prueba", "#C44E52")]:
            pred = pd.read_csv(os.path.join(OUT_PRED, f"{modelo}_P1_{particion_archivo}.csv"))
            y_bin = (pred["y_true"] != "F0").to_numpy().astype(int)
            score = pred["score_fault"].to_numpy()
            fpr, tpr, _ = roc_curve(y_bin, score)
            axes2[0].plot(fpr, tpr, estilos[modelo], color=color, lw=1,
                           label=f"{modelo} ({particion_archivo})")
            axes2[1].plot(fpr, tpr, estilos[modelo], color=color, lw=1,
                           label=f"{modelo} ({particion_archivo})")

            for politica in ["P1", "P2"]:
                fila = politicas_df[(politicas_df.modelo == modelo) & (politicas_df.politica == politica) &
                                     (politicas_df.bloque == ("validacion_pliegue3" if particion_archivo == "val_pliegue3"
                                                               else "prueba"))].iloc[0]
                marcador = "o" if politica == "P1" else "s"
                axes2[0].scatter([fila["FAR"]], [fila["recall"]], marker=marcador, color=color,
                                  edgecolor="black", s=50, zorder=5)
                axes2[1].scatter([fila["FAR"]], [fila["recall"]], marker=marcador, color=color,
                                  edgecolor="black", s=50, zorder=5)
    axes2[0].plot([0, 1], [0, 1], color="gray", lw=0.5, ls=":")
    axes2[0].set_xlabel("FAR"); axes2[0].set_ylabel("recall"); axes2[0].set_title("ROC (T1) con puntos P1 (○) / P2 (□)")
    axes2[0].legend(fontsize=6)
    axes2[1].set_xlim(0, 0.3); axes2[1].set_ylim(0.9, 1.01)
    axes2[1].set_xlabel("FAR"); axes2[1].set_ylabel("recall"); axes2[1].set_title("Zoom FAR-recall, región operativa")
    plt.tight_layout()
    fig2.savefig(os.path.join(OUT_V3_FIGURES, "v8_puntos_operativos.pdf"), bbox_inches="tight")
    fig2.savefig(os.path.join(OUT_V3_FIGURES, "v8_puntos_operativos.png"), dpi=150, bbox_inches="tight")
    plt.close(fig2)
    print("Guardada: v8_puntos_operativos.pdf / .png")


if __name__ == "__main__":
    main()
