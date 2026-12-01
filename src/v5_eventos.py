"""
V5 PASO 5 y 6 - Eventos (rachas) y descomposicion de errores
(protocolo_v3.md Sec. 8), desde las predicciones ya guardadas. Modelo
elegido (RandomForest), politica P1, persistencia k=1 (ya elegida en V4:
equivale a "sin persistencia").

Outputs:
  outputs/v3/tables/v5_rachas.csv
  outputs/v3/tables/v5_descomposicion_errores.csv
  outputs/v3/figures/v5_errores_en_el_tiempo.{pdf,png}
"""

import os
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from config_v3 import OUT_V3, OUT_V3_TABLES, OUT_V3_FIGURES, DATASET_V3_CSV, CLASS_ORDER, THERMAL_COLS
from v4_comun import FAMILIA

OUT_PRED = os.path.join(OUT_V3, "predicciones")

with open(os.path.join(OUT_V3_TABLES, "v4_k_elegido.json")) as f:
    K_ELEGIDO = json.load(f)["k_elegido"]


def rachas_binarias(serie_bin, t_s):
    """Numero de rachas, longitud mediana/maxima (en muestras) y fraccion
    de tiempo (usando t_s) en que la serie binaria vale 1."""
    x = serie_bin.to_numpy()
    if len(x) == 0:
        return {"n_rachas": 0, "longitud_mediana": np.nan, "longitud_maxima": np.nan, "fraccion_tiempo": np.nan}
    cambios = np.diff(x.astype(int))
    inicios = np.where(cambios == 1)[0] + 1
    if x[0] == 1:
        inicios = np.concatenate([[0], inicios])
    finales = np.where(cambios == -1)[0] + 1
    if x[-1] == 1:
        finales = np.concatenate([finales, [len(x)]])
    longitudes = finales - inicios
    duracion_total = t_s.iloc[-1] - t_s.iloc[0] if len(t_s) > 1 else np.nan
    fraccion = float(x.sum() / len(x))
    return {
        "n_rachas": len(longitudes),
        "longitud_mediana": float(np.median(longitudes)) if len(longitudes) else np.nan,
        "longitud_maxima": float(np.max(longitudes)) if len(longitudes) else np.nan,
        "fraccion_tiempo": fraccion,
    }


def main():
    df_v3 = pd.read_csv(DATASET_V3_CSV)[["FDD", "row_id", "run_id", "t_s"]]

    rachas_rows = []
    for particion in ["val_pliegue3", "prueba"]:
        pred = pd.read_csv(os.path.join(OUT_PRED, f"elegido_P1_{particion}.csv"))
        pred = pred.merge(df_v3, on=["FDD", "row_id", "run_id"], how="left")

        # -- Rachas de falsas alarmas en F0 --
        f0 = pred[pred["y_true"] == "F0"].sort_values(["run_id", "row_id"])
        for run_id, g in f0.groupby("run_id"):
            es_alarma = (g["y_pred"] != "F0")
            r = rachas_binarias(es_alarma, g["t_s"])
            rachas_rows.append({"particion": particion, "tipo": "falsa_alarma_en_F0", "run_id": run_id, **r})

        # -- Rachas de fallas NO detectadas (y_true != F0, prediccion == F0) --
        falla = pred[pred["y_true"] != "F0"].sort_values(["run_id", "row_id"])
        for run_id, g in falla.groupby("run_id"):
            no_detectada = (g["y_pred"] == "F0")
            r = rachas_binarias(no_detectada, g["t_s"])
            rachas_rows.append({"particion": particion, "tipo": "falla_no_detectada", "run_id": run_id, **r})

    rachas_df = pd.DataFrame(rachas_rows)
    rachas_df["persistencia_k"] = K_ELEGIDO
    rachas_df["nota_persistencia"] = f"k={K_ELEGIDO} equivale a 'sin persistencia' (ya elegido en V4, D-V3-018)"
    rachas_df["latencia_deteccion"] = "no evaluable (protocolo v3 Sec. 1: sin transiciones normal->falla etiquetadas)"
    rachas_df.to_csv(os.path.join(OUT_V3_TABLES, "v5_rachas.csv"), index=False)
    print(f"Guardado: v5_rachas.csv ({len(rachas_df)} filas)")
    print(rachas_df.groupby(["particion", "tipo"])[["n_rachas", "longitud_mediana", "longitud_maxima",
                                                       "fraccion_tiempo"]].mean().to_string())

    # ══════════════════════════════════════════════════════════════════════
    # PASO 6 - Descomposicion de errores: deteccion, familia, localizacion
    # ══════════════════════════════════════════════════════════════════════
    descomp_rows = []
    for particion in ["val_pliegue3", "prueba"]:
        pred = pd.read_csv(os.path.join(OUT_PRED, f"elegido_P1_{particion}.csv"))
        for cls in CLASS_ORDER:
            sub = pred[pred["y_true"] == cls]
            n = len(sub)
            if n == 0:
                continue
            if cls == "F0":
                error_deteccion = int((sub["y_pred"] != "F0").sum())
                descomp_rows.append({"particion": particion, "clase": cls, "n": n,
                                      "error_deteccion_F0_a_falla": error_deteccion,
                                      "error_deteccion_falla_a_F0": 0, "error_familia": 0, "error_localizacion": 0})
                continue
            error_det = int((sub["y_pred"] == "F0").sum())
            resto = sub[sub["y_pred"] != "F0"]
            fam_real = FAMILIA[cls]
            error_familia = int((resto["y_pred"].map(FAMILIA) != fam_real).sum())
            error_localizacion = int(((resto["y_pred"].map(FAMILIA) == fam_real) & (resto["y_pred"] != cls)).sum())
            descomp_rows.append({"particion": particion, "clase": cls, "n": n,
                                  "error_deteccion_F0_a_falla": 0, "error_deteccion_falla_a_F0": error_det,
                                  "error_familia": error_familia, "error_localizacion": error_localizacion})
    descomp_df = pd.DataFrame(descomp_rows)
    descomp_df.to_csv(os.path.join(OUT_V3_TABLES, "v5_descomposicion_errores.csv"), index=False)
    print(f"\nGuardado: v5_descomposicion_errores.csv ({len(descomp_df)} filas)")
    print(descomp_df.to_string(index=False))

    # -- Figura: clase predicha en el tiempo para F0, F1, F2 (prueba) ------
    pred_prueba = pd.read_csv(os.path.join(OUT_PRED, "elegido_P1_prueba.csv")).merge(
        df_v3, on=["FDD", "row_id", "run_id"], how="left")
    df_full = pd.read_csv(DATASET_V3_CSV)

    fig, axes = plt.subplots(3, 1, figsize=(12, 9), sharex=False)
    for ax, cls in zip(axes, ["F0", "F1", "F2"]):
        sub_pred = pred_prueba[pred_prueba["y_true"] == cls].sort_values("row_id")
        sub_raw = df_full[(df_full["FDD"] == cls) & (df_full["row_id"].isin(sub_pred["row_id"]))].sort_values("row_id")
        ax2 = ax.twinx()
        ax2.plot(sub_raw["t_s"], sub_raw["Ia"], color="#4C72B0", lw=0.5, alpha=0.6, label="Ia")
        ax2.plot(sub_raw["t_s"], sub_raw["Ib"], color="#DD8452", lw=0.5, alpha=0.6, label="Ib")
        for tcol, color in zip(THERMAL_COLS, ["#C44E52", "#55A868", "#8172B2"]):
            ax2.plot(sub_raw["t_s"], sub_raw[tcol], color=color, lw=0.4, alpha=0.4)
        aciertos = sub_pred["y_pred"] == cls
        ax.scatter(sub_pred["t_s"], (~aciertos).astype(int), s=6, color="red", label="predicción ≠ real")
        ax.set_ylim(-0.2, 1.2)
        ax.set_yticks([0, 1])
        ax.set_yticklabels(["acierto", "error"])
        ax.set_title(f"Clase real = {cls} (bloque de prueba)", fontsize=10)
        ax.spines[["top"]].set_visible(False)
    axes[0].legend(fontsize=7, loc="upper right")
    fig.supxlabel("t_s (s)", fontsize=10)
    fig.suptitle("Errores de clasificación en el tiempo (izquierda: acierto/error; "
                 "derecha, fondo: Ia, Ib, T1-T3) — bloque de prueba", fontsize=11)
    plt.tight_layout()
    fig.savefig(os.path.join(OUT_V3_FIGURES, "v5_errores_en_el_tiempo.pdf"), bbox_inches="tight")
    fig.savefig(os.path.join(OUT_V3_FIGURES, "v5_errores_en_el_tiempo.png"), dpi=150, bbox_inches="tight")
    plt.close(fig)
    print("\nGuardada: v5_errores_en_el_tiempo.pdf / .png")


if __name__ == "__main__":
    main()
