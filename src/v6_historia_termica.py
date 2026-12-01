"""
V6 PASO 4 - Diagnostico de la historia termica por corrida (protocolo_v3.md
Sec. 9): inicio, fin, pendiente y pausas de T1-T3, usando t_s. Usa el
dataset COMPLETO (no particiones de desarrollo/prueba): es un diagnostico
fisico descriptivo de cada corrida, no una evaluacion de modelo. En este
dataset cada run_id es exactamente una clase (9 corridas = 9 clases,
verificado en tests/test_ingesta_v3.py).

Tambien produce la tabla por deciles que respalda D-V3-026 (observacion
registrada por el autor, sin atribuir causa): en F0, el primer ~20% de la
corrida tiene Ia/Ib casi constantes, y desde ~130s el IQR sube de forma
marcada mientras T1 baja; F1 y F2 no muestran ese patron.

Outputs:
  outputs/v3/tables/v6_historia_termica.csv
  outputs/v3/figures/v6_historia_termica.{pdf,png}
  outputs/v3/tables/v6_estacionariedad_F0_deciles.csv (D-V3-026)
"""

import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from config_v3 import OUT_V3_TABLES, OUT_V3_FIGURES, DATASET_V3_CSV, CLASS_ORDER, THERMAL_COLS

COLORES_T = {"T1": "#C44E52", "T2": "#55A868", "T3": "#8172B2"}


def main():
    df = pd.read_csv(DATASET_V3_CSV)

    # -- PASO 4: historia termica por corrida (= por clase) ----------------
    filas = []
    for cls in CLASS_ORDER:
        sub = df[df["FDD"] == cls].sort_values("t_s")
        t = sub["t_s"].to_numpy()
        pausas_n = int(sub["discontinuidad"].sum())
        pausas_total_s = float(sub.loc[sub["discontinuidad"], "dt_s"].sum())
        for canal in THERMAL_COLS:
            x = sub[canal].to_numpy()
            pendiente = float(np.polyfit(t, x, 1)[0]) if len(t) > 1 else np.nan
            filas.append({
                "clase": cls, "run_id": sub["run_id"].iloc[0], "canal": canal,
                "n": len(sub), "t_s_inicio": float(t[0]), "t_s_fin": float(t[-1]),
                "valor_inicial": float(x[0]), "valor_final": float(x[-1]),
                "pendiente_por_s": pendiente,
                "pausas_n": pausas_n, "pausas_total_s": pausas_total_s,
            })
    historia_df = pd.DataFrame(filas)
    historia_df.to_csv(os.path.join(OUT_V3_TABLES, "v6_historia_termica.csv"), index=False)
    print(f"Guardado: v6_historia_termica.csv ({len(historia_df)} filas)")
    print(historia_df[["clase", "canal", "valor_inicial", "valor_final", "pendiente_por_s",
                        "pausas_n", "pausas_total_s"]].to_string(index=False))

    # -- Figura: T1-T3 vs t_s, 3x3 (una corrida por subplot) --------------
    fig, axes = plt.subplots(3, 3, figsize=(13, 10), sharey=False)
    for ax, cls in zip(axes.flat, CLASS_ORDER):
        sub = df[df["FDD"] == cls].sort_values("t_s")
        for canal in THERMAL_COLS:
            ax.plot(sub["t_s"], sub[canal], color=COLORES_T[canal], lw=0.7, label=canal)
        pausas = sub[sub["discontinuidad"]]
        for ts in pausas["t_s"]:
            ax.axvline(ts, color="gray", lw=0.4, alpha=0.5, ls=":")
        ax.set_title(cls, fontsize=10)
        ax.set_xlabel("t_s (s)", fontsize=8)
    axes.flat[0].legend(fontsize=7)
    fig.suptitle("Historia térmica por corrida (T1-T3 vs t_s; líneas grises = pausas marcadas)", fontsize=11)
    plt.tight_layout()
    fig.savefig(os.path.join(OUT_V3_FIGURES, "v6_historia_termica.pdf"), bbox_inches="tight")
    fig.savefig(os.path.join(OUT_V3_FIGURES, "v6_historia_termica.png"), dpi=150, bbox_inches="tight")
    plt.close(fig)
    print("\nGuardada: v6_historia_termica.pdf / .png")

    # -- D-V3-026: tabla por deciles de t_s, F0/F1/F2 (Ia/Ib IQR, T1 mediana) --
    filas_dec = []
    for cls in ["F0", "F1", "F2"]:
        sub = df[df["FDD"] == cls].sort_values("t_s").copy()
        sub["decil"] = pd.qcut(sub["t_s"], 10, labels=False, duplicates="drop")
        g = sub.groupby("decil").agg(
            t_s_min=("t_s", "min"), t_s_max=("t_s", "max"), n=("t_s", "size"),
            Ia_IQR=("Ia", lambda x: x.quantile(0.75) - x.quantile(0.25)),
            Ib_IQR=("Ib", lambda x: x.quantile(0.75) - x.quantile(0.25)),
            T1_mediana=("T1", "median"),
        ).reset_index()
        g.insert(0, "clase", cls)
        filas_dec.append(g)
    deciles_df = pd.concat(filas_dec, ignore_index=True)
    deciles_df.to_csv(os.path.join(OUT_V3_TABLES, "v6_estacionariedad_F0_deciles.csv"), index=False)
    print(f"\nGuardado: v6_estacionariedad_F0_deciles.csv ({len(deciles_df)} filas, D-V3-026)")
    print(deciles_df.to_string(index=False))


if __name__ == "__main__":
    main()
