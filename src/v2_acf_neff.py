"""
V2 PASO 2 y PASO 5 - ACF en desarrollo y tamano efectivo (protocolo_v3.md
Sec. 7.1 y 7.2).

No abre el bloque de prueba mas que para contar/usar filas ya reservadas
como 'test' en el manifiesto (sin ver metricas de ningun modelo). No
entrena ni evalua modelos.

Outputs:
  outputs/v3/tables/v2_acf_resumen.csv
  outputs/v3/tables/v2_tamano_efectivo.csv
  outputs/v3/figures/v2_acf_curvas.{pdf,png}
"""

import os
import sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib as mpl

from config_v3 import DATASET_V3_CSV, OUT_V3, OUT_V3_TABLES, OUT_V3_FIGURES, CLASS_ORDER, PRED_COLS

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
from train_models import estimate_autocorrelation_and_neff as neff_viejo  # noqa: E402

mpl.rcParams["font.size"] = 10
H_MAX = 200

df = pd.read_csv(DATASET_V3_CSV)
manifiesto = pd.read_csv(os.path.join(OUT_V3, "manifiesto_particiones.csv"))
# La columna 'pliegue' mezcla enteros (1,2,3) y el texto 'final'; al releer
# el CSV queda como texto para toda la columna. Se normaliza a str aqui.
manifiesto["pliegue"] = manifiesto["pliegue"].astype(str)


def acf_curva(x, h_max=H_MAX):
    """D-V3-045: estimador SESGADO estandar (ambas sumas normalizadas por
    n; equivalente a dividir la suma cruzada entre dot(x, x), ya que las n
    se cancelan). Antes se dividia la suma cruzada entre (n - h) y dot(x, x)
    entre n -- normalizacion distinta en numerador y denominador -- lo que
    podia dar |rho| > 1 (imposible para una correlacion)."""
    x = x - x.mean()
    n = len(x)
    var0 = np.dot(x, x) / n
    if var0 == 0 or n < 5:
        return np.full(h_max, np.nan)
    hs = np.arange(1, min(h_max, n - 1) + 1)
    rhos = np.array([np.dot(x[:-h], x[h:]) / (n * var0) for h in hs])
    if len(rhos) < h_max:
        rhos = np.concatenate([rhos, np.full(h_max - len(rhos), np.nan)])
    return rhos


def pendiente_lineal(x):
    t = np.arange(len(x))
    if len(x) < 2:
        return np.nan
    A = np.vstack([t, np.ones(len(t))]).T
    m, _ = np.linalg.lstsq(A, x, rcond=None)[0]
    return float(m)


# ══════════════════════════════════════════════════════════════════════════
# PASO 2 - ACF en el desarrollo PROVISIONAL (filas anteriores al bloque de
# prueba; protocolo Sec. 7.1 explicitamente no resta todavia la brecha G)
# ══════════════════════════════════════════════════════════════════════════
DEV_FRAC = 0.80
dev_por_clase = {}
for cls in CLASS_ORDER:
    sub = df[df["FDD"] == cls].sort_values("row_id")
    n_dev = int(np.floor(len(sub) * DEV_FRAC))
    dev_por_clase[cls] = sub.iloc[:n_dev]

acf_rows = []
curvas = {}  # (clase, canal) -> array de rho(1..200)
for cls in CLASS_ORDER:
    dev = dev_por_clase[cls]
    discontinuidades_en_dev = int(dev["discontinuidad"].sum())
    for var in PRED_COLS:
        x = dev[var].to_numpy(dtype=float)
        rhos = acf_curva(x)
        curvas[(cls, var)] = rhos
        primer_h = next((h for h in range(1, len(rhos) + 1) if not np.isnan(rhos[h - 1]) and abs(rhos[h - 1]) < 1 / np.e), None)
        acf_rows.append({
            "clase": cls, "canal": var,
            "rho_1": round(float(rhos[0]), 4) if not np.isnan(rhos[0]) else np.nan,
            "rho_25": round(float(rhos[24]), 4) if len(rhos) > 24 and not np.isnan(rhos[24]) else np.nan,
            "rho_50": round(float(rhos[49]), 4) if len(rhos) > 49 and not np.isnan(rhos[49]) else np.nan,
            "rho_100": round(float(rhos[99]), 4) if len(rhos) > 99 and not np.isnan(rhos[99]) else np.nan,
            "primer_h_decorrelacion": primer_h if primer_h is not None else "no alcanzado",
            "pendiente_lineal": round(pendiente_lineal(x), 6),
            "discontinuidades_en_desarrollo": discontinuidades_en_dev,
        })
acf_df = pd.DataFrame(acf_rows)
acf_df.to_csv(os.path.join(OUT_V3_TABLES, "v2_acf_resumen.csv"), index=False)
print(f"Guardado: v2_acf_resumen.csv ({len(acf_df)} filas)")
print(acf_df[["clase", "canal", "rho_1", "rho_25", "rho_50", "rho_100", "primer_h_decorrelacion"]].to_string(index=False))

# -- Comparacion con la funcion vieja (train_models.py) ---------------------
print("\nComparacion con estimate_autocorrelation_and_neff() (train_models.py, tope censurado en h=50):")
comparacion_vieja = []
for cls in CLASS_ORDER:
    dev = dev_por_clase[cls]
    r_vieja = neff_viejo(dev, "Ia", max_lag=50)
    fila_nueva = acf_df[(acf_df["clase"] == cls) & (acf_df["canal"] == "Ia")].iloc[0]
    tope_censurado = (r_vieja["lag_decorrelacion"] == 50) and (fila_nueva["primer_h_decorrelacion"] == "no alcanzado" or (isinstance(fila_nueva["primer_h_decorrelacion"], (int, float)) and fila_nueva["primer_h_decorrelacion"] >= 50))
    comparacion_vieja.append({
        "clase": cls, "lag_decorrelacion_funcion_vieja_Ia": r_vieja["lag_decorrelacion"],
        "primer_h_funcion_nueva_Ia": fila_nueva["primer_h_decorrelacion"],
        "tope_de_50_era_censurado": bool(tope_censurado),
    })
comp_df = pd.DataFrame(comparacion_vieja)
print(comp_df.to_string(index=False))
print("\nNota: la funcion vieja limitaba max_lag=50 y devolvia 50 como 'lag_decorrelacion' "
      "cuando NO se alcanzaba |rho|<1/e dentro de ese tope (tope censurado, no decorrelacion real). "
      "La funcion nueva busca hasta h=200 y declara 'no alcanzado' explicitamente si no se cumple.")

# -- Figura: curvas ACF por canal, un panel por clase ------------------------
fig, axes = plt.subplots(3, 3, figsize=(14, 11), sharex=True, sharey=True)
colors = plt.cm.tab10(np.linspace(0, 1, len(PRED_COLS)))
for ax, cls in zip(axes.flat, CLASS_ORDER):
    for var, color in zip(PRED_COLS, colors):
        ax.plot(np.arange(1, H_MAX + 1), curvas[(cls, var)], lw=0.8, color=color, label=var)
    ax.axhline(1 / np.e, color="black", lw=0.7, ls=":")
    ax.axhline(-1 / np.e, color="black", lw=0.7, ls=":")
    for h in [25, 50, 100]:
        ax.axvline(h, color="gray", lw=0.5, ls="--", alpha=0.6)
    ax.set_title(cls, fontsize=10)
    ax.set_ylim(-0.3, 1.05)
    ax.spines[["top", "right"]].set_visible(False)
axes[0, 0].legend(fontsize=7, ncol=2, loc="upper right")
fig.supxlabel("Rezago h (muestras)", fontsize=11)
fig.supylabel("Autocorrelación ρ(h)", fontsize=11)
fig.suptitle("ACF por canal y clase, en el desarrollo (líneas punteadas negras: ±1/e; grises: h=25,50,100)", fontsize=12)
plt.tight_layout()
fig.savefig(os.path.join(OUT_V3_FIGURES, "v2_acf_curvas.pdf"), bbox_inches="tight")
fig.savefig(os.path.join(OUT_V3_FIGURES, "v2_acf_curvas.png"), dpi=150, bbox_inches="tight")
plt.close(fig)
print("\nGuardada: v2_acf_curvas.pdf / .png")


# ══════════════════════════════════════════════════════════════════════════
# PASO 5 - Tamano efectivo N_ef (protocolo Sec. 7.2), pliegue 3 y bloque de
# prueba, por canal/clase/particion.
# ══════════════════════════════════════════════════════════════════════════
def n_efectivo_protocolo(x):
    """N_ef = N / (1 + 2*sum((1 - h/N) * rho(h))), sumando SOLO mientras
    rho(h) > 0, empezando en h=1; se detiene en el primer h con rho(h) <= 0
    (incluido h=1, en cuyo caso la suma es 0 y N_ef = N) o en h=H_MAX=200.
    Correccion D-V3-039: la version anterior solo detectaba un cambio de
    signo desde h=2 en adelante, de modo que si rho(1) <= 0 ese primer
    termino (negativo o nulo) se sumaba igual, pudiendo dar denom < 1 y por
    lo tanto N_ef > N. Con esta regla todos los terminos sumados son > 0,
    asi que denom >= 1 y N_ef <= N siempre.
    Correccion D-V3-045: rho(h) usa ahora el estimador sesgado estandar
    (numerador y denominador normalizados por n, no por (n - h) y n por
    separado -- ver acf_curva), evitando |rho| > 1."""
    x = x - x.mean()
    n = len(x)
    var0 = np.dot(x, x) / n
    if var0 == 0 or n < 5:
        return np.nan, np.nan
    suma = 0.0
    for h in range(1, min(H_MAX, n - 1) + 1):
        rho_h = float(np.dot(x[:-h], x[h:]) / (n * var0))
        if rho_h <= 0:
            break
        suma += (1 - h / n) * rho_h
    denom = 1 + 2 * suma
    n_ef = n / denom if denom > 0 else n
    # AR(1), como comparacion
    rho1 = float(np.dot(x[:-1], x[1:]) / (n * var0))
    n_ef_ar1 = n * (1 - rho1) / (1 + rho1) if -1 < rho1 < 1 else n
    return float(n_ef), float(n_ef_ar1)


neff_rows = []
for particion_nombre, pliegue_sel in [("pliegue_3_val", 3), ("prueba", "final")]:
    for cls in CLASS_ORDER:
        m_cls = manifiesto[manifiesto["clase"] == cls]
        if particion_nombre == "pliegue_3_val":
            ids = m_cls[(m_cls["pliegue"] == "3") & (m_cls["particion"] == "val")]["row_id"]
        else:
            ids = m_cls[(m_cls["pliegue"] == "final") & (m_cls["particion"] == "test")]["row_id"]
        sub = df[(df["FDD"] == cls) & (df["row_id"].isin(ids))].sort_values("row_id")
        for var in PRED_COLS:
            x = sub[var].to_numpy(dtype=float)
            n_bruto = len(x)
            n_ef, n_ef_ar1 = n_efectivo_protocolo(x)
            neff_rows.append({
                "particion": particion_nombre, "clase": cls, "canal": var,
                "n_bruto": n_bruto, "n_efectivo": round(n_ef, 2) if not np.isnan(n_ef) else np.nan,
                "n_efectivo_AR1_comparacion": round(n_ef_ar1, 2) if not np.isnan(n_ef_ar1) else np.nan,
                "n_corridas": 1,
            })
neff_df = pd.DataFrame(neff_rows)
neff_df.to_csv(os.path.join(OUT_V3_TABLES, "v2_tamano_efectivo.csv"), index=False)
print(f"\nGuardado: v2_tamano_efectivo.csv ({len(neff_df)} filas)")
print("Nota: se elimina el umbral fijo N_EFFECTIVE_MIN=80 del codigo nuevo; "
      "si se menciona en texto, se llama 'soporte bruto orientativo' (protocolo Sec. 7.2).")
print(neff_df[neff_df["canal"] == "Ia"].to_string(index=False))
