"""
V1 PASO 5 - Auditoria descriptiva global (protocolo_v3.md Sec. 11, D9, D10).

Es auditoria de INTEGRIDAD de los datos, no seleccion de variables (se deja
explicito en nombres de archivo y en el decision_log). No modifica
raw_data/ ni outputs/ anteriores. No entrena ni evalua modelos.

Outputs:
  outputs/v3/tables/v1_descriptivos_por_clase.csv
  outputs/v3/tables/v1_variacion_intra_entre.csv
  outputs/v3/figures/v1_series_temporales.{pdf,png}
  outputs/v3/figures/v1_perfiles_termicos.{pdf,png}
  outputs/v3/figures/v1_distribuciones_por_clase.{pdf,png}
  outputs/v3/figures/v1_cronologia_corridas.{pdf,png}
"""

import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib as mpl

from config_v3 import DATASET_V3_CSV, OUT_V3_TABLES, OUT_V3_FIGURES, CLASS_ORDER, PRED_COLS, THERMAL_COLS

mpl.rcParams["font.size"] = 10

os.makedirs(OUT_V3_FIGURES, exist_ok=True)

df = pd.read_csv(DATASET_V3_CSV)


def mad(x):
    med = np.median(x)
    return np.median(np.abs(x - med))


def contar_repetidos_consecutivos(x):
    x = x.to_numpy()
    if len(x) < 2:
        return 0
    return int(np.sum(x[1:] == x[:-1]))


# ══════════════════════════════════════════════════════════════════════════
# Descriptivos por clase y variable
# ══════════════════════════════════════════════════════════════════════════
rows = []
for cls in CLASS_ORDER:
    sub = df[df["FDD"] == cls]
    for var in PRED_COLS:
        x = sub[var].to_numpy()
        m = mad(x)
        rows.append({
            "clase": cls, "variable": var, "n": len(x),
            "media": round(float(np.mean(x)), 3), "desv_std": round(float(np.std(x, ddof=1)), 3),
            "mediana": float(np.median(x)),
            "iqr": round(float(np.percentile(x, 75) - np.percentile(x, 25)), 3),
            "mad": round(float(m), 3),
            "p1": float(np.percentile(x, 1)), "p5": float(np.percentile(x, 5)),
            "p95": float(np.percentile(x, 95)), "p99": float(np.percentile(x, 99)),
            "min": int(x.min()), "max": int(x.max()),
            "n_saturados_0": int(np.sum(x == 0)), "n_saturados_1023": int(np.sum(x == 1023)),
            "n_repetidos_consecutivos": contar_repetidos_consecutivos(sub[var]),
            "n_atipicos_3_5_mad": int(np.sum(np.abs(x - np.median(x)) > 3.5 * m)) if m > 0 else 0,
        })
desc_df = pd.DataFrame(rows)
desc_df.to_csv(os.path.join(OUT_V3_TABLES, "v1_descriptivos_por_clase.csv"), index=False)
print(f"Guardado: v1_descriptivos_por_clase.csv ({len(desc_df)} filas; auditoria de integridad, no seleccion de variables)")

# ══════════════════════════════════════════════════════════════════════════
# Variacion intraclase vs entre clases (sin p-valores)
# ══════════════════════════════════════════════════════════════════════════
rows = []
for var in PRED_COLS:
    medias_clase = df.groupby("FDD")[var].mean()
    var_intra = df.groupby("FDD")[var].var(ddof=1).mean()  # promedio de varianzas dentro de cada clase
    var_entre = medias_clase.var(ddof=1)  # varianza de las medias de clase
    rows.append({
        "variable": var,
        "varianza_intraclase_promedio": round(float(var_intra), 3),
        "varianza_entre_clases": round(float(var_entre), 3),
        "razon_entre_sobre_intra": round(float(var_entre / var_intra), 4) if var_intra > 0 else np.nan,
    })
variacion_df = pd.DataFrame(rows)
variacion_df.to_csv(os.path.join(OUT_V3_TABLES, "v1_variacion_intra_entre.csv"), index=False)
print("Guardado: v1_variacion_intra_entre.csv")
print(variacion_df.to_string(index=False))

# ══════════════════════════════════════════════════════════════════════════
# Figura 1: series temporales, 8 senales x 9 clases, x = t_s
# ══════════════════════════════════════════════════════════════════════════
fig, axes = plt.subplots(len(PRED_COLS), 1, figsize=(11, 20), sharex=False)
y_ranges = {var: (df[var].min(), df[var].max()) for var in PRED_COLS}
colors = plt.cm.tab10(np.linspace(0, 1, len(CLASS_ORDER)))
for ax, var in zip(axes, PRED_COLS):
    for cls, color in zip(CLASS_ORDER, colors):
        sub = df[df["FDD"] == cls]
        ax.plot(sub["t_s"], sub[var], lw=0.5, color=color, label=cls)
    ax.set_ylabel(f"{var}\n(cuentas ADC)", fontsize=10)
    ax.set_ylim(y_ranges[var])
    ax.spines[["top", "right"]].set_visible(False)
axes[0].legend(loc="upper center", bbox_to_anchor=(0.5, 1.35), ncol=9, fontsize=9, frameon=False)
axes[-1].set_xlabel("Tiempo transcurrido en la corrida, t_s (s)", fontsize=10)
fig.suptitle("Series temporales por señal y por clase (sin interpolar; cada corrida reinicia t_s=0)", fontsize=11, y=1.0)
plt.tight_layout()
fig.savefig(os.path.join(OUT_V3_FIGURES, "v1_series_temporales.pdf"), bbox_inches="tight")
fig.savefig(os.path.join(OUT_V3_FIGURES, "v1_series_temporales.png"), dpi=150, bbox_inches="tight")
plt.close(fig)
print("Guardada: v1_series_temporales.pdf / .png")

# ══════════════════════════════════════════════════════════════════════════
# Figura 2: perfiles termicos T1-T3 vs t_s, 9 corridas, inicio/fin marcados
# ══════════════════════════════════════════════════════════════════════════
fig, axes = plt.subplots(3, 3, figsize=(13, 10), sharey=False)
for ax, cls in zip(axes.flat, CLASS_ORDER):
    sub = df[df["FDD"] == cls]
    t_ini, t_fin = sub["t_s"].iloc[0], sub["t_s"].iloc[-1]
    for var, color in zip(THERMAL_COLS, ["#C44E52", "#4C72B0", "#55A868"]):
        ax.plot(sub["t_s"], sub[var], lw=0.7, color=color, label=var)
        # Corregido (solicitud del autor): el marcador de inicio/fin va SOBRE
        # cada curva (su propio valor de T1/T2/T3), no en el promedio de las 3.
        ax.scatter([t_ini], [sub[var].iloc[0]], marker=">", facecolor=color,
                   edgecolor="black", linewidth=0.6, s=28, zorder=5)
        ax.scatter([t_fin], [sub[var].iloc[-1]], marker="s", facecolor=color,
                   edgecolor="black", linewidth=0.6, s=28, zorder=5)
    ax.axvline(t_ini, color="black", lw=0.8, ls="--")
    ax.axvline(t_fin, color="black", lw=0.8, ls="--")
    ax.set_title(cls, fontsize=10)
    ax.spines[["top", "right"]].set_visible(False)
axes[0, 0].legend(fontsize=8, loc="lower left")
fig.supxlabel("Tiempo transcurrido en la corrida, t_s (s)", fontsize=10)
fig.supylabel("Temperatura (cuentas ADC, NTC inverso)", fontsize=10)
fig.suptitle("Perfiles térmicos T1–T3 por corrida (▶ inicio y ■ fin, sobre cada curva, color de la curva)", fontsize=11)
plt.tight_layout()
fig.savefig(os.path.join(OUT_V3_FIGURES, "v1_perfiles_termicos.pdf"), bbox_inches="tight")
fig.savefig(os.path.join(OUT_V3_FIGURES, "v1_perfiles_termicos.png"), dpi=150, bbox_inches="tight")
plt.close(fig)
print("Guardada: v1_perfiles_termicos.pdf / .png")

# ══════════════════════════════════════════════════════════════════════════
# Figura 3: distribuciones por clase (boxplots) de las 8 variables
# ══════════════════════════════════════════════════════════════════════════
fig, axes = plt.subplots(4, 2, figsize=(13, 16))
for ax, var in zip(axes.flat, PRED_COLS):
    data = [df[df["FDD"] == cls][var].to_numpy() for cls in CLASS_ORDER]
    ax.boxplot(data, tick_labels=CLASS_ORDER, showfliers=True, flierprops={"markersize": 2})
    ax.set_title(var, fontsize=10)
    ax.set_ylabel("cuentas ADC", fontsize=9)
    ax.spines[["top", "right"]].set_visible(False)
fig.suptitle("Distribución de cada variable por clase (boxplots, cuentas ADC crudas)", fontsize=12)
plt.tight_layout()
fig.savefig(os.path.join(OUT_V3_FIGURES, "v1_distribuciones_por_clase.pdf"), bbox_inches="tight")
fig.savefig(os.path.join(OUT_V3_FIGURES, "v1_distribuciones_por_clase.png"), dpi=150, bbox_inches="tight")
plt.close(fig)
print("Guardada: v1_distribuciones_por_clase.pdf / .png")

# ══════════════════════════════════════════════════════════════════════════
# Figura 4: cronologia de corridas, ordenada por hora REAL de inicio, sobre
# un eje de hora del dia (corregido a solicitud del autor: antes ordenaba
# por clase y el eje x era duracion desde 0, no la hora real).
# ══════════════════════════════════════════════════════════════════════════
def _timestamp_a_tod_s(ts):
    h, m, s = ts.split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


cronologia_rows = []
for cls in CLASS_ORDER:
    sub = df[df["FDD"] == cls]
    ts_ini, ts_fin = sub["timestamp_raw"].iloc[0], sub["timestamp_raw"].iloc[-1]
    cronologia_rows.append({
        "clase": cls, "run_id": sub["run_id"].iloc[0],
        "hora_inicio": ts_ini, "hora_fin": ts_fin,
        "tod_inicio_s": _timestamp_a_tod_s(ts_ini), "tod_fin_s": _timestamp_a_tod_s(ts_fin),
        "duracion_s": float(sub["t_s"].iloc[-1]), "n": len(sub),
    })
cronologia_df = pd.DataFrame(cronologia_rows).sort_values("tod_inicio_s").reset_index(drop=True)
orden_real = cronologia_df["clase"].tolist()
print(f"\nOrden real de los ensayos (por hora de inicio): {' -> '.join(orden_real)}")

fig, ax = plt.subplots(figsize=(11, 5))
for i, row in cronologia_df.iloc[::-1].reset_index(drop=True).iterrows():
    ax.barh(i, row["duracion_s"], left=row["tod_inicio_s"], height=0.6, color="#4C72B0")
    ax.text(row["tod_inicio_s"] + row["duracion_s"] + 60, i, f"{row['clase']}  n={row['n']}",
            va="center", fontsize=8)
ax.set_yticks(range(len(cronologia_df)))
ax.set_yticklabels(cronologia_df["clase"].iloc[::-1])
t_min = cronologia_df["tod_inicio_s"].min() - 120
t_max = cronologia_df["tod_fin_s"].max() + 900
tick_vals = np.arange(np.floor(t_min / 300) * 300, t_max, 300)
ax.set_xticks(tick_vals)
ax.set_xticklabels([f"{int(t // 3600):02d}:{int((t % 3600) // 60):02d}" for t in tick_vals], rotation=45, ha="right")
ax.set_xlim(t_min, t_max)
ax.set_xlabel("Hora del día (reloj del equipo de adquisición)", fontsize=10)
ax.set_title(f"Cronología real de los ensayos, ordenada por hora de inicio: {' → '.join(orden_real)}", fontsize=11)
ax.spines[["top", "right"]].set_visible(False)
plt.tight_layout()
fig.savefig(os.path.join(OUT_V3_FIGURES, "v1_cronologia_corridas.pdf"), bbox_inches="tight")
fig.savefig(os.path.join(OUT_V3_FIGURES, "v1_cronologia_corridas.png"), dpi=150, bbox_inches="tight")
plt.close(fig)
print("Guardada: v1_cronologia_corridas.pdf / .png")
print(cronologia_df.to_string(index=False))
