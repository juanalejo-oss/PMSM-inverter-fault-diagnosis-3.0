"""
F2 - Auditoría física y de datos
Genera todas las tablas y figuras de la Fase F2.

Outputs generados:
  outputs/tables/f2_data_quality.csv
  outputs/tables/f2_class_distribution.csv
  outputs/tables/f2_variable_ranges.csv
  outputs/tables/f2_thermal_stats_by_class.csv
  outputs/tables/f2_thermal_confound_auc.csv
  outputs/tables/f2_temporal_confound_auc.csv
  outputs/figures/f2_class_distribution.png
  outputs/figures/f2_thermal_signatures_by_class.png
  outputs/figures/f2_temporal_order_by_class.png

Fuente de datos: raw_data/dataset_CSV.csv
Ejecución: python src/analyze_data.py
"""

import os
import sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
from sklearn.metrics import roc_auc_score
import warnings
warnings.filterwarnings("ignore")

# ── Rutas ──────────────────────────────────────────────────────────────────────
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_CSV   = os.path.join(ROOT, "raw_data", "dataset_CSV.csv")
OUT_TABLES = os.path.join(ROOT, "outputs", "tables")
OUT_FIGS   = os.path.join(ROOT, "outputs", "figures")

os.makedirs(OUT_TABLES, exist_ok=True)
os.makedirs(OUT_FIGS,   exist_ok=True)

# ── Source_file mapping (clase → archivo raw de origen) ───────────────────────
SOURCE_MAP = {
    "F0": "NORMAL_OP.csv",
    "F1": "HB2_HIGH_SIDE_OC.csv",
    "F2": "HB3_LOW_SIDE_OC.csv",
    "F3": "HB1_LOW_SIDE_SC.csv",
    "F4": "HB2_HIGH_SIDE_SC.csv",
    "F5": "HB3_HIGH_SIDE_SC.csv",
    "F6": "HB1_OVER_TEMP.csv",
    "F7": "HB1&2_OVER_TEMP.csv",
    "F8": "HB3_OVER_TEMP.csv",
}
RUN_MAP = {cls: i for i, cls in enumerate(sorted(SOURCE_MAP))}

PRED_COLS   = ["Ia", "Ib", "VDC", "IDC", "T1", "T2", "T3", "VD"]
THERMAL_COLS = ["T1", "T2", "T3"]
OT_CLASSES  = ["F6", "F7", "F8"]
CLASS_ORDER = ["F0","F1","F2","F3","F4","F5","F6","F7","F8"]

PALETTE = {
    "F0": "#4C72B0", "F1": "#DD8452", "F2": "#55A868",
    "F3": "#C44E52", "F4": "#8172B3", "F5": "#937860",
    "F6": "#DA8BC3", "F7": "#8C8C8C", "F8": "#CCB974",
}

def _auc(y_true, scores):
    a = roc_auc_score(y_true, scores)
    return max(a, 1 - a)


# ══════════════════════════════════════════════════════════════════════════════
# 1. CARGA Y METADATOS
# ══════════════════════════════════════════════════════════════════════════════
print("Cargando dataset...")
df = pd.read_csv(RAW_CSV)
df["source_file"] = df["FDD"].map(SOURCE_MAP)
df["run_id"]      = df["FDD"].map(RUN_MAP)
print(f"  Shape: {df.shape[0]} filas × {df.shape[1]} columnas")


# ══════════════════════════════════════════════════════════════════════════════
# 2. CALIDAD DE DATOS → f2_data_quality.csv
# ══════════════════════════════════════════════════════════════════════════════
print("Generando f2_data_quality.csv...")
nums = df[PRED_COLS]
quality = pd.DataFrame({
    "verificacion": [
        "Nulos (todas las columnas)",
        "Infinitos (predictores)",
        "Duplicados exactos (todas las columnas)",
        "Duplicados en predictores",
        "Columnas con varianza = 0",
        "Valores fuera de rango ADC 0–1023",
        "Total de muestras",
    ],
    "resultado": [
        int(df.isnull().sum().sum()),
        int(np.isinf(nums.values).sum()),
        int(df.duplicated().sum()),
        int(df[PRED_COLS].duplicated().sum()),
        int((nums.var() == 0).sum()),
        int(((nums < 0) | (nums > 1023)).sum().sum()),
        len(df),
    ],
    "criterio_aceptacion": [
        "= 0",
        "= 0",
        "Eliminar en build_dataset.py",
        "Confirmar en build_dataset.py",
        "= 0",
        "= 0",
        "= 10 892",
    ],
    "estado": [
        "PASS" if df.isnull().sum().sum() == 0 else "FAIL",
        "PASS" if np.isinf(nums.values).sum() == 0 else "FAIL",
        "ACCION" if df.duplicated().sum() > 0 else "PASS",
        "ACCION" if df[PRED_COLS].duplicated().sum() > 0 else "PASS",
        "PASS" if (nums.var() == 0).sum() == 0 else "FAIL",
        "PASS" if ((nums < 0) | (nums > 1023)).sum().sum() == 0 else "FAIL",
        "PASS" if len(df) == 10892 else "FAIL",
    ],
})
quality.to_csv(os.path.join(OUT_TABLES, "f2_data_quality.csv"), index=False)


# ══════════════════════════════════════════════════════════════════════════════
# 3. DISTRIBUCIÓN DE CLASES → f2_class_distribution.csv
# ══════════════════════════════════════════════════════════════════════════════
print("Generando f2_class_distribution.csv...")
dist = df["FDD"].value_counts().reindex(CLASS_ORDER)
dist_df = pd.DataFrame({
    "clase":       CLASS_ORDER,
    "muestras":    [dist[c] for c in CLASS_ORDER],
    "porcentaje":  [round(100 * dist[c] / len(df), 2) for c in CLASS_ORDER],
    "familia":     ["Normal","OC","OC","SC","SC","SC","Thermal","Thermal","Thermal"],
    "source_file": [SOURCE_MAP[c] for c in CLASS_ORDER],
})
dist_df.to_csv(os.path.join(OUT_TABLES, "f2_class_distribution.csv"), index=False)


# ══════════════════════════════════════════════════════════════════════════════
# 4. RANGOS DE VARIABLES → f2_variable_ranges.csv
# ══════════════════════════════════════════════════════════════════════════════
print("Generando f2_variable_ranges.csv...")
ranges = pd.DataFrame({
    "variable": PRED_COLS,
    "min":      [round(df[c].min(), 1) for c in PRED_COLS],
    "max":      [round(df[c].max(), 1) for c in PRED_COLS],
    "mean":     [round(df[c].mean(), 1) for c in PRED_COLS],
    "std":      [round(df[c].std(), 1)  for c in PRED_COLS],
    "varianza": [round(df[c].var(), 1)  for c in PRED_COLS],
    "tipo":     ["Corriente","Corriente","Voltaje DC","Corriente DC",
                 "Temperatura","Temperatura","Temperatura","Voltaje dif."],
    "sensor":   ["ACS712 20A","ACS712 20A","ACS712+100Ω","ACS712 20A",
                 "NTC NTCLE413","NTC NTCLE413","NTC NTCLE413","ACS712"],
})
ranges.to_csv(os.path.join(OUT_TABLES, "f2_variable_ranges.csv"), index=False)


# ══════════════════════════════════════════════════════════════════════════════
# 5. ESTADÍSTICOS TÉRMICOS POR CLASE → f2_thermal_stats_by_class.csv
# ══════════════════════════════════════════════════════════════════════════════
print("Generando f2_thermal_stats_by_class.csv...")
rows = []
for cls in CLASS_ORDER:
    sub = df[df["FDD"] == cls]
    row = {"clase": cls, "n": len(sub)}
    for col in PRED_COLS:
        row[f"{col}_mean"] = round(sub[col].mean(), 2)
        row[f"{col}_std"]  = round(sub[col].std(),  2)
    rows.append(row)
thermal_stats = pd.DataFrame(rows)
thermal_stats.to_csv(os.path.join(OUT_TABLES, "f2_thermal_stats_by_class.csv"), index=False)


# ══════════════════════════════════════════════════════════════════════════════
# 6. AUC CONFOUND TÉRMICO → f2_thermal_confound_auc.csv
# ══════════════════════════════════════════════════════════════════════════════
print("Generando f2_thermal_confound_auc.csv...")
auc_rows = []
# 6a. Entre clases OT (F6 vs F7 vs F8)
sub_ot = df[df["FDD"].isin(OT_CLASSES)].copy()
for fault in OT_CLASSES:
    y = (sub_ot["FDD"] == fault).astype(int)
    for sensor in THERMAL_COLS:
        a = _auc(y, sub_ot[sensor])
        auc_rows.append({
            "comparacion": f"{fault} vs OT_resto",
            "sensor": sensor,
            "auc": round(a, 3),
            "contexto": "Entre clases OT",
        })
# 6b. Cada clase OT vs F0
for fault in OT_CLASSES:
    sub = df[df["FDD"].isin(["F0", fault])].copy()
    y = (sub["FDD"] == fault).astype(int)
    for sensor in THERMAL_COLS:
        a = _auc(y, sub[sensor])
        auc_rows.append({
            "comparacion": f"{fault} vs F0",
            "sensor": sensor,
            "auc": round(a, 3),
            "contexto": "OT vs Normal",
        })
thermal_auc = pd.DataFrame(auc_rows)
thermal_auc.to_csv(os.path.join(OUT_TABLES, "f2_thermal_confound_auc.csv"), index=False)


# ══════════════════════════════════════════════════════════════════════════════
# 7. AUC CONFOUND TEMPORAL → f2_temporal_confound_auc.csv
# ══════════════════════════════════════════════════════════════════════════════
print("Generando f2_temporal_confound_auc.csv...")
sub_ot = df[df["FDD"].isin(OT_CLASSES)].copy().reset_index(drop=True)
temp_rows = []
for fault in OT_CLASSES:
    y = (sub_ot["FDD"] == fault).astype(int)
    a = _auc(y, sub_ot.index)
    temp_rows.append({
        "clase": fault,
        "comparacion": f"{fault} vs {{otras OT}}",
        "auc_indice_fila": round(a, 3),
        "interpretacion": (
            "Separación perfecta por posición temporal"
            if a >= 0.99 else "Sin separación temporal clara"
        ),
    })
temporal_auc = pd.DataFrame(temp_rows)
temporal_auc.to_csv(os.path.join(OUT_TABLES, "f2_temporal_confound_auc.csv"), index=False)


# ══════════════════════════════════════════════════════════════════════════════
# 8. FIGURA: DISTRIBUCIÓN DE CLASES → f2_class_distribution.png
# ══════════════════════════════════════════════════════════════════════════════
print("Generando f2_class_distribution.png...")
fig, ax = plt.subplots(figsize=(10, 5))
colors = [PALETTE[c] for c in CLASS_ORDER]
counts = [dist[c] for c in CLASS_ORDER]
bars = ax.bar(CLASS_ORDER, counts, color=colors, edgecolor="white", linewidth=0.8)

for bar, cnt in zip(bars, counts):
    pct = 100 * cnt / len(df)
    ax.text(
        bar.get_x() + bar.get_width() / 2,
        bar.get_height() + 25,
        f"{cnt}\n({pct:.1f}%)",
        ha="center", va="bottom", fontsize=8.5, color="#333333",
    )

ax.set_xlabel("Condición operativa", fontsize=11)
ax.set_ylabel("Número de muestras", fontsize=11)
ax.set_title(
    "Distribución de muestras por clase — Dataset Bacha et al. (2025)\n"
    f"Total: {len(df):,} muestras · Desbalance máx. F0/F4 = {dist['F0']/dist['F4']:.1f}:1",
    fontsize=11,
)
ax.set_ylim(0, max(counts) * 1.18)
ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{int(x):,}"))
ax.spines[["top", "right"]].set_visible(False)
ax.tick_params(axis="both", labelsize=10)

families = {"Normal": "#4C72B0", "OC": "#55A868", "SC": "#C44E52", "Thermal": "#DA8BC3"}
handles = [
    plt.Rectangle((0,0),1,1, color=c, label=f) for f, c in families.items()
]
ax.legend(handles=handles, title="Familia", fontsize=9, title_fontsize=9,
          loc="upper right", framealpha=0.85)

plt.tight_layout()
fig.savefig(os.path.join(OUT_FIGS, "f2_class_distribution.png"), dpi=150, bbox_inches="tight")
plt.close(fig)


# ══════════════════════════════════════════════════════════════════════════════
# 9. FIGURA: FIRMAS TÉRMICAS POR CLASE → f2_thermal_signatures_by_class.png
# ══════════════════════════════════════════════════════════════════════════════
print("Generando f2_thermal_signatures_by_class.png...")
fig, axes = plt.subplots(1, 3, figsize=(14, 5), sharey=False)

for ax, sensor in zip(axes, THERMAL_COLS):
    data_by_class = [df[df["FDD"] == c][sensor].values for c in CLASS_ORDER]
    bp = ax.boxplot(
        data_by_class,
        patch_artist=True,
        medianprops=dict(color="black", linewidth=1.5),
        whiskerprops=dict(linewidth=0.8),
        capprops=dict(linewidth=0.8),
        flierprops=dict(marker=".", markersize=2, alpha=0.4),
        widths=0.55,
    )
    for patch, cls in zip(bp["boxes"], CLASS_ORDER):
        patch.set_facecolor(PALETTE[cls])
        patch.set_alpha(0.85)

    ax.set_xticks(range(1, 10))
    ax.set_xticklabels(CLASS_ORDER, fontsize=9)
    ax.set_xlabel("Condición operativa", fontsize=10)
    ax.set_ylabel(f"{sensor} (cuentas ADC)", fontsize=10)
    ax.set_title(f"Sensor {sensor}", fontsize=11)
    ax.spines[["top", "right"]].set_visible(False)
    ax.tick_params(axis="y", labelsize=9)

    note = ("↓ ADC = ↑ Temp. real (NTC)", 0.02, 0.97)
    ax.text(note[1], note[2], note[0], transform=ax.transAxes,
            fontsize=7.5, color="#555555", va="top")

fig.suptitle(
    "Firmas térmicas por clase (T1=HB1, T2=HB2, T3=HB3) — cuentas ADC (0–1023)\n"
    "Valores bajos de ADC indican mayor temperatura real (termistor NTC inverso)",
    fontsize=11, y=1.02,
)
plt.tight_layout()
fig.savefig(
    os.path.join(OUT_FIGS, "f2_thermal_signatures_by_class.png"),
    dpi=150, bbox_inches="tight",
)
plt.close(fig)


# ══════════════════════════════════════════════════════════════════════════════
# 10. FIGURA: ORDEN TEMPORAL POR CLASE → f2_temporal_order_by_class.png
# ══════════════════════════════════════════════════════════════════════════════
print("Generando f2_temporal_order_by_class.png...")
fig, ax = plt.subplots(figsize=(12, 3.5))
y_ticks = []
y_labels = []
for i, cls in enumerate(CLASS_ORDER):
    idx = df[df["FDD"] == cls].index.tolist()
    y_ticks.append(i)
    y_labels.append(cls)
    ax.scatter(
        idx,
        [i] * len(idx),
        c=PALETTE[cls],
        s=1.5,
        alpha=0.6,
        linewidths=0,
    )

ax.set_yticks(y_ticks)
ax.set_yticklabels(y_labels, fontsize=10)
ax.set_xlabel("Posición (índice de fila en dataset_CSV.csv)", fontsize=10)
ax.set_title(
    "Orden de aparición de clases F0–F8 en el CSV consolidado\n"
    "Las clases están concatenadas en bloques — el índice de fila predice la clase (fuga)",
    fontsize=11,
)
ax.spines[["top", "right"]].set_visible(False)
ax.tick_params(axis="x", labelsize=9)
plt.tight_layout()
fig.savefig(
    os.path.join(OUT_FIGS, "f2_temporal_order_by_class.png"),
    dpi=150, bbox_inches="tight",
)
plt.close(fig)


# ══════════════════════════════════════════════════════════════════════════════
# 11. RESUMEN DE CONSOLA
# ══════════════════════════════════════════════════════════════════════════════
print("\n" + "="*60)
print("RESUMEN F2 — analyze_data.py completado")
print("="*60)
print(f"  Muestras totales:       {len(df):>6,}")
print(f"  Nulos:                  {int(df.isnull().sum().sum()):>6}")
print(f"  Infinitos:              {int(np.isinf(df[PRED_COLS].values).sum()):>6}")
print(f"  Duplicados exactos:     {int(df.duplicated().sum()):>6}  (-> eliminar en build_dataset.py)")
print(f"  Columnas constantes:    {int((df[PRED_COLS].var() == 0).sum()):>6}")
print()
print("  AUC confound térmico (temperatura sola vs F0):")
for cls in OT_CLASSES:
    sub = df[df["FDD"].isin(["F0", cls])]
    y   = (sub["FDD"] == cls).astype(int)
    aucs = [round(_auc(y, sub[s]), 3) for s in THERMAL_COLS]
    print(f"    {cls}: T1={aucs[0]}  T2={aucs[1]}  T3={aucs[2]}")
print()
print("  AUC confound temporal (índice fila, entre clases OT):")
sub_ot = df[df["FDD"].isin(OT_CLASSES)].reset_index(drop=True)
for cls in OT_CLASSES:
    y = (sub_ot["FDD"] == cls).astype(int)
    a = round(_auc(y, sub_ot.index), 3)
    print(f"    {cls}: {a}")
print()
print("Tablas generadas en outputs/tables/:")
for fname in sorted(os.listdir(OUT_TABLES)):
    if fname.startswith("f2_"):
        print(f"  {fname}")
print("Figuras generadas en outputs/figures/:")
for fname in sorted(os.listdir(OUT_FIGS)):
    if fname.startswith("f2_"):
        print(f"  {fname}")
