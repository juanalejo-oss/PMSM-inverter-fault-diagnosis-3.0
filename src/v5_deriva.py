"""
V5 PASO 8 - Analisis de deriva (protocolo_v3.md Sec. 6.3) entre bloques
train / validacion (pliegue 3) / prueba, y curvas ROC/PR + calibracion
para el modelo elegido y el competidor (reevaluacion exploratoria v3).

NADA de lo congelado en V4 se modifica: solo se usa predict_proba de los
pipelines ya congelados sobre cada bloque, sin reentrenar nada.

Outputs:
  outputs/v3/tables/v5_deriva.csv
  outputs/v3/figures/v5_deriva.{pdf,png}
  outputs/v3/figures/v5_roc_pr.{pdf,png}
"""

import os
import json
import numpy as np
import pandas as pd
import joblib
from scipy.stats import wasserstein_distance
from sklearn.metrics import roc_curve, auc, precision_recall_curve, brier_score_loss
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from config_v3 import OUT_V3, OUT_V3_TABLES, OUT_V3_FIGURES, PRED_COLS
from v4_comun import filas_de

OUT_MODELS = os.path.join(OUT_V3, "models")
VARS_DERIVA = ["score_fault_elegido", "Ia", "Ib", "T1", "T2", "T3"]
BLOQUES = ["train", "val_pliegue3", "prueba"]


def score_fault(pipe, X):
    clases = pipe.named_steps["clf"].classes_
    f0_idx = int(np.where(clases == "F0")[0][0])
    proba = pipe.predict_proba(X)
    return 1 - proba[:, f0_idx]


def main():
    train3 = filas_de("train", "3")
    val3 = filas_de("val", "3")
    test = filas_de("test", "final")

    with open(os.path.join(OUT_V3_TABLES, "v4_seleccion.json")) as f:
        sel = json.load(f)
    pipe_elegido = joblib.load(os.path.join(OUT_MODELS, f"elegido_{sel['modelo_elegido']}.joblib"))
    pipe_competidor = joblib.load(os.path.join(OUT_MODELS, f"competidor_{sel['modelo_competidor']}.joblib"))

    bloques_df = {"train": train3, "val_pliegue3": val3, "prueba": test}
    datos = {}
    for nombre, df in bloques_df.items():
        d = {"score_fault_elegido": score_fault(pipe_elegido, df[PRED_COLS]),
             "score_fault_competidor": score_fault(pipe_competidor, df[PRED_COLS])}
        for col in ["Ia", "Ib", "T1", "T2", "T3"]:
            d[col] = df[col].to_numpy()
        d["y_bin"] = (df["FDD"] != "F0").to_numpy().astype(int)
        datos[nombre] = d

    # -- Tabla de deriva: mediana, RIC, distancia de Wasserstein por par de bloques --
    filas = []
    pares = [("train", "val_pliegue3"), ("val_pliegue3", "prueba"), ("train", "prueba")]
    for var in VARS_DERIVA:
        stats_bloque = {}
        for b in BLOQUES:
            x = datos[b][var]
            q1, med, q3 = np.percentile(x, [25, 50, 75])
            stats_bloque[b] = {"mediana": med, "RIC": q3 - q1}
        for b1, b2 in pares:
            w = wasserstein_distance(datos[b1][var], datos[b2][var])
            filas.append({
                "variable": var, "bloque_1": b1, "bloque_2": b2,
                "mediana_1": stats_bloque[b1]["mediana"], "mediana_2": stats_bloque[b2]["mediana"],
                "diferencia_mediana": stats_bloque[b2]["mediana"] - stats_bloque[b1]["mediana"],
                "RIC_1": stats_bloque[b1]["RIC"], "RIC_2": stats_bloque[b2]["RIC"],
                "diferencia_RIC": stats_bloque[b2]["RIC"] - stats_bloque[b1]["RIC"],
                "distancia_wasserstein": w,
            })
    deriva_df = pd.DataFrame(filas)
    deriva_df.to_csv(os.path.join(OUT_V3_TABLES, "v5_deriva.csv"), index=False)
    print("Guardado: v5_deriva.csv")
    print(deriva_df[["variable", "bloque_1", "bloque_2", "diferencia_mediana", "distancia_wasserstein"]]
          .to_string(index=False))

    # -- Figura de deriva: histogramas + ECDF por bloque, para una muestra de variables --
    vars_fig = ["score_fault_elegido", "Ia", "T1"]
    fig, axes = plt.subplots(2, len(vars_fig), figsize=(13, 7))
    colores = {"train": "#4C72B0", "val_pliegue3": "#DD8452", "prueba": "#C44E52"}
    for j, var in enumerate(vars_fig):
        ax_h, ax_e = axes[0, j], axes[1, j]
        for b in BLOQUES:
            x = datos[b][var]
            ax_h.hist(x, bins=40, density=True, histtype="step", color=colores[b], label=b)
            xs = np.sort(x)
            ys = np.arange(1, len(xs) + 1) / len(xs)
            ax_e.plot(xs, ys, color=colores[b], lw=1, label=b)
        ax_h.set_title(var, fontsize=10)
        ax_h.set_ylabel("densidad" if j == 0 else "")
        ax_e.set_ylabel("ECDF" if j == 0 else "")
    axes[0, 0].legend(fontsize=7)
    fig.suptitle("Deriva entre bloques: histogramas (arriba) y ECDF (abajo)", fontsize=11)
    plt.tight_layout()
    fig.savefig(os.path.join(OUT_V3_FIGURES, "v5_deriva.pdf"), bbox_inches="tight")
    fig.savefig(os.path.join(OUT_V3_FIGURES, "v5_deriva.png"), dpi=150, bbox_inches="tight")
    plt.close(fig)
    print("\nGuardada: v5_deriva.pdf / .png")

    # -- ROC/PR + Brier + fiabilidad, elegido y competidor, val y prueba ------
    roc_pr_rows = []
    fig2, axes2 = plt.subplots(1, 3, figsize=(15, 5))
    for modelo, score_key in [("elegido", "score_fault_elegido"), ("competidor", "score_fault_competidor")]:
        for bloque in ["val_pliegue3", "prueba"]:
            y_bin = datos[bloque]["y_bin"]
            score = datos[bloque][score_key]
            fpr, tpr, _ = roc_curve(y_bin, score)
            roc_auc = auc(fpr, tpr)
            prec, rec, _ = precision_recall_curve(y_bin, score)
            pr_auc = auc(rec, prec)
            brier = brier_score_loss(y_bin, score)
            roc_pr_rows.append({"modelo": modelo, "bloque": bloque, "AUC_ROC": roc_auc,
                                 "AUC_PR": pr_auc, "brier_score": brier})
            estilo = "-" if modelo == "elegido" else "--"
            axes2[0].plot(fpr, tpr, estilo, label=f"{modelo} ({bloque}) AUC={roc_auc:.3f}")
            axes2[1].plot(rec, prec, estilo, label=f"{modelo} ({bloque}) AUC={pr_auc:.3f}")
            # Diagrama de fiabilidad (10 bins de score)
            bins = np.linspace(0, 1, 11)
            idx_bin = np.digitize(score, bins) - 1
            idx_bin = np.clip(idx_bin, 0, 9)
            frac_obs, score_medio = [], []
            for bi in range(10):
                mask = idx_bin == bi
                if mask.sum() > 0:
                    frac_obs.append(y_bin[mask].mean())
                    score_medio.append(score[mask].mean())
            axes2[2].plot(score_medio, frac_obs, estilo + "o", ms=3,
                           label=f"{modelo} ({bloque})")
    axes2[0].plot([0, 1], [0, 1], color="gray", lw=0.5, ls=":")
    axes2[0].set_xlabel("FPR"); axes2[0].set_ylabel("TPR"); axes2[0].set_title("ROC (T1)")
    axes2[0].legend(fontsize=6)
    axes2[1].set_xlabel("recall"); axes2[1].set_ylabel("precision"); axes2[1].set_title("Precision-Recall (T1)")
    axes2[1].legend(fontsize=6)
    axes2[2].plot([0, 1], [0, 1], color="gray", lw=0.5, ls=":")
    axes2[2].set_xlabel("score medio del bin"); axes2[2].set_ylabel("fraccion observada de falla")
    axes2[2].set_title("Diagrama de fiabilidad")
    axes2[2].legend(fontsize=6)
    plt.tight_layout()
    fig2.savefig(os.path.join(OUT_V3_FIGURES, "v5_roc_pr.pdf"), bbox_inches="tight")
    fig2.savefig(os.path.join(OUT_V3_FIGURES, "v5_roc_pr.png"), dpi=150, bbox_inches="tight")
    plt.close(fig2)

    roc_pr_df = pd.DataFrame(roc_pr_rows)
    roc_pr_df.to_csv(os.path.join(OUT_V3_TABLES, "v5_roc_pr_brier.csv"), index=False)
    print("\nGuardado: v5_roc_pr_brier.csv")
    print(roc_pr_df.to_string(index=False))
    print("Guardada: v5_roc_pr.pdf / .png")


if __name__ == "__main__":
    main()
