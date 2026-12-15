"""V15 - Analisis de OE1: separabilidad (AUC), correlacion, tramos
electricos, resumen de dependencia temporal (ACF) y aliasing, construidos
SOLO a partir de archivos ya guardados en el repositorio (dataset_v3.csv,
manifiesto_particiones.csv y v1_calidad_temporal.csv).

REGLA (obligatoria para este script): todo analisis que sirva para
seleccionar variables (separabilidad AUC, correlacion/redundancia, resumen
ACF) usa SOLO la region de desarrollo: las filas cuyo row_id NO tiene
pliegue "final" en manifiesto_particiones.csv (puede aparecer varias veces
en el manifiesto, una por pliegue de validacion cruzada en el que
participa; se deduplica por row_id antes de usarlo). Los tramos electricos
(Sec. 3) y el periodo medido para el aliasing (Sec. 5) son descriptivos, no
sirven para seleccionar variables, y por eso no estan sujetos a esta regla
de la misma forma estricta: los tramos usan TODAS las filas de cada corrida
(se indica explicitamente), y el periodo medido (Sec. 5) SI se calcula
sobre la region de desarrollo (reutiliza la misma ACF de la Sec. 4) por
consistencia y porque no hay razon para incluir el bloque final en un
calculo exploratorio de periodicidad.

No reentrena ningun modelo y no abre las predicciones del bloque final.
Las rutas de salida se leen de config_v3 para respetar V3_OUTPUT_ROOT bajo
`run_all_v3.py --verificar`. Estilo de figuras: el mismo de
src/v11_figuras_tesis.py y src/v13_oe1_tablas.py.

D-V3-056 (observaciones del director, punto E): ademas se calcula, sin
atribuir causa, una tabla de aliasing con las DOS frecuencias de muestreo
disponibles (fs_mediana_hz = 1/mediana(dt), de oe1_t3_auditoria_corridas;
fs_duracion_hz = (n-1)/duracion_s) y los tiempos reales (Lomb-Scargle sobre
t_s, sin asumir muestreo uniforme), tambien sobre la region de desarrollo
(F0 restringido al regimen estable).

Uso (desde la raiz del repositorio):
    python src/v15_oe1_analisis.py
Salida:
    outputs/v3/tables/oe1/{oe1_auc_pares,oe1_auc_resumen_por_canal,
        oe1_correlaciones_pearson_spearman,oe1_redundancia,
        oe1_tramos_electricos,oe1_aliasing,oe1_aliasing_mejor_ajuste,
        oe1_aliasing_fs,oe1_lombscargle_picos}.csv
    outputs/v3/latex/oe1/{oe1_auc_resumen_por_canal,oe1_redundancia,
        oe1_aliasing_mejor_ajuste}.tex
    outputs/v3/figures/oe1/{oe1_f3_auc_heatmap,oe1_f3b_ecdf,
        oe1_f4_correlaciones,oe1_f4b_correlaciones_por_clase,oe1_f2b_tramos,
        oe1_f5_acf_resumen}.{png,pdf}
    outputs/v3/RESUMEN_V15.md
"""
import hashlib
import os
from itertools import combinations
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import FuncFormatter
from scipy.signal import lombscargle
from sklearn.metrics import roc_auc_score

from config_v3 import CLASS_ORDER, DATASET_V3_CSV, OUT_V3, OUT_V3_FIGURES, OUT_V3_TABLES, PRED_COLS

FE_NOMINAL_HZ = 6 * 10 / (2 * np.pi)  # 6 pares de polos, 10 rad/s mecanicos nominales (D-V3-056)

TAB = Path(OUT_V3_TABLES) / "oe1"
LAT = Path(OUT_V3) / "latex" / "oe1"
FIG = Path(OUT_V3_FIGURES) / "oe1"
for carpeta in (TAB, LAT, FIG):
    carpeta.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({
    "font.size": 9, "axes.labelsize": 9, "axes.titlesize": 9, "legend.fontsize": 8,
    "xtick.labelsize": 7, "ytick.labelsize": 7, "axes.spines.top": False,
    "axes.spines.right": False, "legend.frameon": False, "axes.titlelocation": "left",
    "savefig.dpi": 300, "savefig.bbox": "tight", "xtick.direction": "out", "ytick.direction": "out",
})
COMA = FuncFormatter(lambda v, p: f"{v:g}".replace(".", ","))
W = 6.9
C1, C2, C3 = "#1f4e79", "#c55a11", "#7f7f7f"
INV_E = 1 / np.e
H_MAX = 200
PARES_CLASES = list(combinations(CLASS_ORDER, 2))  # 36 pares, orden F0-F1, F0-F2, ..., F7-F8


def letra(ax, s, dx=-0.18, dy=1.02):
    ax.text(dx, dy, s, transform=ax.transAxes, fontsize=10, fontweight="bold", va="bottom")


def guardar(fig, nombre):
    fig.savefig(FIG / f"{nombre}.png")
    fig.savefig(FIG / f"{nombre}.pdf")
    plt.close(fig)


def _sha256_archivo(ruta):
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for bloque in iter(lambda: f.read(1 << 20), b""):
            h.update(bloque)
    return h.hexdigest()


def _a_segundos(ts):
    h, m, s = str(ts).split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


# ---------------------------------------------------------------------------
# LaTeX (mismo formato que src/v10_cierre.py y src/v13_oe1_tablas.py)
# ---------------------------------------------------------------------------

def _escapar(valor):
    s = str(valor)
    for a, b in [("\\", r"\textbackslash{}"), ("_", r"\_"), ("%", r"\%"), ("&", r"\&"), ("#", r"\#")]:
        s = s.replace(a, b)
    return s


def _formatear_celda(valor):
    if isinstance(valor, float):
        if pd.isna(valor):
            return ""
        return f"{valor:.3f}".replace(".", ",")
    if isinstance(valor, (bool, np.bool_)):
        return "si" if valor else "no"
    return _escapar(valor)


def _df_a_booktabs(df, caption, label):
    n_cols = len(df.columns)
    lineas = [
        r"\begin{table}[htbp]", r"\centering",
        f"\\caption{{{_escapar(caption)}}}", f"\\label{{{label}}}",
        f"\\begin{{tabular}}{{{'l' * n_cols}}}", r"\toprule",
        " & ".join(_escapar(c) for c in df.columns) + r" \\",
        r"\midrule",
    ]
    for _, fila in df.iterrows():
        lineas.append(" & ".join(_formatear_celda(v) for v in fila) + r" \\")
    lineas += [r"\bottomrule", r"\end{tabular}", r"\end{table}"]
    return "\n".join(lineas)


def _guardar_tabla(df, nombre, caption):
    """CSV + LaTeX (booktabs). Solo para tablas pequenas, listas para incluir
    en la tesis; las tablas grandes (288/1280/225 filas) se guardan solo
    como CSV con _guardar_csv, porque un .tex de esa longitud no es
    utilizable en el documento."""
    ruta_csv = TAB / f"{nombre}.csv"
    df.to_csv(ruta_csv, index=False)
    tex = _df_a_booktabs(df, caption=caption, label=f"tab:v3:oe1:{nombre}")
    (LAT / f"{nombre}.tex").write_text(tex + "\n", encoding="utf-8")
    print(f"Guardado: outputs/v3/tables/oe1/{nombre}.csv ({len(df)} filas) + latex/oe1/{nombre}.tex")
    return ruta_csv


def _guardar_csv(df, nombre):
    ruta_csv = TAB / f"{nombre}.csv"
    df.to_csv(ruta_csv, index=False)
    print(f"Guardado: outputs/v3/tables/oe1/{nombre}.csv ({len(df)} filas)")
    return ruta_csv


# ---------------------------------------------------------------------------
# Region de desarrollo (REGLA de este script) y orden cronologico de corridas
# ---------------------------------------------------------------------------

def region_desarrollo(d, manifiesto):
    """Filas con row_id SIN pliegue 'final' en el manifiesto, por clase
    (deduplicadas por row_id). Devuelve dict clase->DataFrame (ordenado por
    row_id) y el propio conjunto de (clase,row_id) de desarrollo."""
    manifiesto = manifiesto.copy()
    manifiesto["pliegue"] = manifiesto["pliegue"].astype(str)
    dev_ids = manifiesto.loc[manifiesto.pliegue != "final", ["clase", "row_id"]].drop_duplicates()
    dev_por_clase = {}
    for clase, ids in dev_ids.groupby("clase")["row_id"]:
        sub = d[(d.FDD == clase) & (d.row_id.isin(ids))].sort_values("row_id").reset_index(drop=True)
        n_manifiesto = int((dev_ids.clase == clase).sum())
        assert len(sub) == n_manifiesto, (
            f"Region de desarrollo de {clase}: {len(sub)} filas, el manifiesto indica {n_manifiesto}"
        )
        dev_por_clase[clase] = sub
    assert set(dev_por_clase) == set(CLASS_ORDER)
    return dev_por_clase, dev_ids


def orden_cronologico(d):
    filas = []
    for clase, g in d.groupby("FDD"):
        g = g.sort_values("row_id")
        filas.append({"clase": clase, "archivo": g.run_id.iloc[0], "hora_inicio": g.timestamp_raw.iloc[0]})
    orden = pd.DataFrame(filas)
    orden["_s"] = orden.hora_inicio.map(_a_segundos)
    return orden.sort_values("_s").reset_index(drop=True)


def acf_curva(x, h_max=H_MAX):
    """Copiada de src/v2_acf_neff.py::acf_curva (D-V3-045: corregida junto
    con el original al estimador sesgado estandar, numerador y denominador
    normalizados por n)."""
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


# ---------------------------------------------------------------------------
# 1 - Separabilidad (AUC simetrizado), region de desarrollo
# ---------------------------------------------------------------------------

def construir_auc(dev_por_clase):
    filas = []
    for ci, cj in PARES_CLASES:
        for canal in PRED_COLS:
            xi = dev_por_clase[ci][canal].to_numpy(dtype=float)
            xj = dev_por_clase[cj][canal].to_numpy(dtype=float)
            y = np.concatenate([np.zeros(len(xi)), np.ones(len(xj))])
            x = np.concatenate([xi, xj])
            auc = float(roc_auc_score(y, x))
            auc_sim = max(auc, 1 - auc)
            filas.append({
                "canal": canal, "clase_i": ci, "clase_j": cj,
                "n_i": len(xi), "n_j": len(xj),
                "auc": round(auc, 4), "auc_sim": round(auc_sim, 4),
            })
    df = pd.DataFrame(filas)
    assert len(df) == 288, f"oe1_auc_pares deberia tener 288 filas (36 pares x 8 canales), tiene {len(df)}"
    assert df.auc_sim.between(0.5, 1.0 + 1e-9).all(), "auc_sim fuera de [0,5, 1]"
    return df


def resumen_auc_por_canal(auc_df):
    resumen = (
        auc_df.groupby("canal")
        .agg(
            mediana_auc_sim=("auc_sim", "median"),
            minimo_auc_sim=("auc_sim", "min"),
            n_pares_auc_sim_ge_0_9=("auc_sim", lambda s: int((s >= 0.9).sum())),
            n_pares_auc_sim_le_0_6=("auc_sim", lambda s: int((s <= 0.6).sum())),
        )
        .reset_index()
    )
    resumen["mediana_auc_sim"] = resumen["mediana_auc_sim"].round(4)
    resumen["minimo_auc_sim"] = resumen["minimo_auc_sim"].round(4)
    return resumen.sort_values("canal").reset_index(drop=True)


def figura_auc_heatmap(auc_df):
    """D-V3-049 (punto 18): las 36 filas se reordenan en tres grupos -
    (a) F0 frente a cada falla, (b) pares dentro de las fallas electricas
    F1-F5, (c) el resto - separados por una linea horizontal y una
    etiqueta de grupo; dentro de cada grupo se conserva el orden natural
    de PARES_CLASES."""
    FALLAS_ELECTRICAS = ["F1", "F2", "F3", "F4", "F5"]
    grupo_a = [(ci, cj) for ci, cj in PARES_CLASES if ci == "F0"]
    grupo_b = [(ci, cj) for ci, cj in PARES_CLASES if ci in FALLAS_ELECTRICAS and cj in FALLAS_ELECTRICAS]
    grupo_c = [p for p in PARES_CLASES if p not in grupo_a and p not in grupo_b]
    orden_pares = grupo_a + grupo_b + grupo_c
    assert len(orden_pares) == len(PARES_CLASES) == 36

    etiquetas_pares = [f"{ci}-{cj}" for ci, cj in orden_pares]
    piv = auc_df.pivot(index=["clase_i", "clase_j"], columns="canal", values="auc_sim")
    piv.index = [f"{ci}-{cj}" for ci, cj in piv.index]
    piv = piv.reindex(index=etiquetas_pares, columns=PRED_COLS)

    fig, ax = plt.subplots(figsize=(6.9, 8.5))
    im = ax.imshow(piv.to_numpy(), aspect="auto", cmap="YlGnBu", vmin=0.5, vmax=1.0)
    for i in range(piv.shape[0]):
        for j in range(piv.shape[1]):
            if piv.iat[i, j] >= 0.9:
                ax.scatter(j, i, color="black", s=8, zorder=3)
    ax.set_xticks(range(len(PRED_COLS)), PRED_COLS, fontsize=7)
    ax.set_yticks(range(len(etiquetas_pares)), etiquetas_pares, fontsize=7)
    ax.set_xlabel("Canal", fontsize=7)
    for s in ax.spines.values():
        s.set_visible(False)

    n_a, n_b, n_c = len(grupo_a), len(grupo_b), len(grupo_c)
    n_total = n_a + n_b + n_c
    for y in (n_a - 0.5, n_a + n_b - 0.5):
        ax.axhline(y, color="black", lw=0.8)
    grupos_etiqueta = [
        ("F0 frente a cada falla", n_a / 2 - 0.5),
        ("Entre fallas eléctricas", n_a + n_b / 2 - 0.5),
        ("Resto", n_a + n_b + n_c / 2 - 0.5),
    ]
    for nombre, i_centro in grupos_etiqueta:
        y_frac = 1 - (i_centro + 0.5) / n_total
        ax.text(-0.17, y_frac, nombre, transform=ax.transAxes, fontsize=7,
                 ha="right", va="center", rotation=90)

    cb = fig.colorbar(im, ax=ax, fraction=0.03, pad=0.02)
    cb.set_label("AUC simetrizado = max(AUC, 1-AUC) (• = AUC simetrizado >= 0,9)", fontsize=7)
    cb.ax.tick_params(labelsize=7)
    cb.ax.yaxis.set_major_formatter(COMA)
    guardar(fig, "oe1_f3_auc_heatmap")


def figura_ecdf(dev_por_clase):
    pares = [("F0", "F1"), ("F0", "F2"), ("F1", "F2"), ("F3", "F4")]
    canales = ["Ia", "Ib", "T1"]
    fig, axs = plt.subplots(len(canales), len(pares), figsize=(6.9, 6.0), sharex=False, sharey=True)
    for i, canal in enumerate(canales):
        for j, (ci, cj) in enumerate(pares):
            ax = axs[i, j]
            for clase, color in [(ci, C1), (cj, C2)]:
                x = np.sort(dev_por_clase[clase][canal].to_numpy(dtype=float))
                y = np.arange(1, len(x) + 1) / len(x)
                ax.step(x, y, where="post", color=color, lw=0.9, label=clase)
            ax.tick_params(labelsize=7)
            if i == 0:
                ax.set_title(f"{ci}-{cj}", fontsize=7)
                ax.legend(fontsize=7, loc="lower right", handlelength=1.2, borderaxespad=0.2)
            if j == 0:
                ax.set_ylabel(canal, fontsize=7)
    fig.supxlabel("Valor del canal (unidades crudas; región de desarrollo)", fontsize=7)
    fig.supylabel("Proporción acumulada (ECDF)", fontsize=7)
    guardar(fig, "oe1_f3b_ecdf")


# ---------------------------------------------------------------------------
# 2 - Correlacion (Pearson y Spearman), region de desarrollo
# ---------------------------------------------------------------------------

def construir_correlaciones(dev_por_clase):
    global_df = pd.concat(dev_por_clase.values(), ignore_index=True)[PRED_COLS]
    n_por_alcance = {"global": len(global_df)}
    for clase in CLASS_ORDER:
        n_por_alcance[clase] = len(dev_por_clase[clase])

    matrices = {}
    for tipo in ["pearson", "spearman"]:
        matrices[(tipo, "global")] = global_df.corr(method=tipo)
        for clase in CLASS_ORDER:
            matrices[(tipo, clase)] = dev_por_clase[clase][PRED_COLS].corr(method=tipo)

    assert len(matrices) == 20, f"Deberia haber 20 matrices (2 tipos x 10 alcances), hay {len(matrices)}"

    filas = []
    for (tipo, alcance), mat in matrices.items():
        for a in PRED_COLS:
            for b in PRED_COLS:
                filas.append({
                    "tipo": tipo, "alcance": alcance, "canal_a": a, "canal_b": b,
                    "n_filas": n_por_alcance[alcance], "r": round(float(mat.loc[a, b]), 4),
                })
    df = pd.DataFrame(filas)
    assert len(df) == 20 * len(PRED_COLS) * len(PRED_COLS), (
        f"oe1_correlaciones deberia tener {20 * len(PRED_COLS) * len(PRED_COLS)} filas, tiene {len(df)}"
    )
    return df, matrices


def construir_redundancia(matrices):
    m_global = matrices[("pearson", "global")]
    filas = []
    for i, a in enumerate(PRED_COLS):
        for b in PRED_COLS[i + 1:]:
            r_global = float(m_global.loc[a, b])
            if abs(r_global) >= 0.7:
                r_intraclase = float(np.mean([matrices[("pearson", c)].loc[a, b] for c in CLASS_ORDER]))
                filas.append({
                    "canal_a": a, "canal_b": b,
                    "r_pearson_global": round(r_global, 4),
                    "r_pearson_promedio_intraclase": round(r_intraclase, 4),
                })
    return pd.DataFrame(filas)


def figura_correlaciones(matrices):
    """D-V3-049 (punto 16): solo las 2 matrices globales de la region de
    desarrollo (Pearson, Spearman); se quito el promedio intraclase."""
    paneles = [
        ("Pearson, global (desarrollo)", matrices[("pearson", "global")]),
        ("Spearman, global (desarrollo)", matrices[("spearman", "global")]),
    ]
    fig, axs = plt.subplots(1, 2, figsize=(6.9, 3.6))
    for ax, (titulo, mat) in zip(axs, paneles):
        im = ax.imshow(mat.loc[PRED_COLS, PRED_COLS].to_numpy(), cmap="RdBu_r", vmin=-1, vmax=1)
        for i in range(len(PRED_COLS)):
            for j in range(len(PRED_COLS)):
                v = mat.loc[PRED_COLS[i], PRED_COLS[j]]
                ax.text(j, i, f"{v:.2f}".replace(".", ","), ha="center", va="center", fontsize=7,
                        color="white" if abs(v) > 0.6 else "black")
        ax.set_xticks(range(len(PRED_COLS)), PRED_COLS, fontsize=7)
        ax.set_yticks(range(len(PRED_COLS)), PRED_COLS, fontsize=7)
        ax.set_title(titulo, fontsize=8)
        for s in ax.spines.values():
            s.set_visible(False)
    cb = fig.colorbar(im, ax=axs, fraction=0.025, pad=0.02)
    cb.set_label("Coeficiente de correlación", fontsize=7)
    cb.ax.tick_params(labelsize=7)
    cb.ax.yaxis.set_major_formatter(COMA)
    guardar(fig, "oe1_f4_correlaciones")


def figura_correlaciones_por_clase(matrices):
    fig, axs = plt.subplots(3, 3, figsize=(6.9, 7.6))
    for ax, clase in zip(axs.flat, CLASS_ORDER):
        mat = matrices[("spearman", clase)].loc[PRED_COLS, PRED_COLS]
        im = ax.imshow(mat.to_numpy(), cmap="RdBu_r", vmin=-1, vmax=1)
        ax.set_xticks(range(len(PRED_COLS)), PRED_COLS, fontsize=7)
        ax.set_yticks(range(len(PRED_COLS)), PRED_COLS, fontsize=7)
        ax.set_title(clase, fontsize=8)
        for s in ax.spines.values():
            s.set_visible(False)
    cb = fig.colorbar(im, ax=axs, fraction=0.025, pad=0.02)
    cb.set_label("Spearman (región de desarrollo)", fontsize=7)
    cb.ax.tick_params(labelsize=7)
    cb.ax.yaxis.set_major_formatter(COMA)
    guardar(fig, "oe1_f4b_correlaciones_por_clase")


# ---------------------------------------------------------------------------
# 3 - Tramos electricos (todas las filas de cada corrida, descriptivo)
# ---------------------------------------------------------------------------

def _pendiente_por_segundo(t, x):
    if len(t) < 2 or np.ptp(t) == 0:
        return np.nan
    A = np.vstack([t, np.ones(len(t))]).T
    m, _ = np.linalg.lstsq(A, x, rcond=None)[0]
    return float(m)


def construir_tramos(d):
    canales = ["Ia", "Ib", "IDC", "VDC", "VD"]
    nombres = ["inicial", "intermedio", "final"]
    filas = []
    for clase, g in d.groupby("FDD"):
        g = g.sort_values("row_id").reset_index(drop=True)
        archivo = g.run_id.iloc[0]
        partes = np.array_split(np.arange(len(g)), 3)
        for nombre, idx in zip(nombres, partes):
            sub = g.iloc[idx]
            t = sub["t_s"].to_numpy(dtype=float)
            for canal in canales:
                x = sub[canal].to_numpy(dtype=float)
                mediana = float(np.median(x))
                iqr = float(np.percentile(x, 75) - np.percentile(x, 25))
                pendiente = _pendiente_por_segundo(t, x)
                filas.append({
                    "clase": clase, "archivo": archivo, "tercio": nombre, "canal": canal,
                    "n": len(sub), "mediana": round(mediana, 4), "IQR": round(iqr, 4),
                    "pendiente_por_s": round(pendiente, 6) if not np.isnan(pendiente) else np.nan,
                })
    df = pd.DataFrame(filas)
    assert len(df) == 9 * 3 * len(canales), (
        f"oe1_tramos_electricos deberia tener {9 * 3 * len(canales)} filas, tiene {len(df)}"
    )
    return df


def figura_tramos(tramos, orden):
    canales = ["Ia", "Ib", "IDC", "VDC", "VD"]
    etiquetas = [f"{r.clase}\n{r.hora_inicio[:5]}" for r in orden.itertuples()]
    x = np.arange(len(orden))
    off = {"inicial": -0.25, "intermedio": 0.0, "final": 0.25}
    colores = {"inicial": C1, "intermedio": C2, "final": C3}

    fig, axs = plt.subplots(len(canales), 1, figsize=(W, 8.0), sharex=True)
    for ax, canal in zip(axs, canales):
        sub_canal = tramos[tramos.canal == canal].set_index(["clase", "tercio"])
        for tercio in ["inicial", "intermedio", "final"]:
            xi = x + off[tercio]
            med, iqr = [], []
            for r in orden.itertuples():
                fila = sub_canal.loc[(r.clase, tercio)]
                med.append(fila.mediana)
                iqr.append(fila.IQR)
            med, iqr = np.array(med), np.array(iqr)
            ax.vlines(xi, med - iqr / 2, med + iqr / 2, color=colores[tercio], lw=1.0, zorder=1)
            ax.scatter(xi, med, color=colores[tercio], s=10, zorder=2, label=tercio)
        ax.set_ylabel(canal, fontsize=8)
    axs[0].legend(loc="upper center", bbox_to_anchor=(0.5, 1.45), ncol=3, fontsize=7)
    axs[-1].set_xticks(x, etiquetas, fontsize=7)
    axs[-1].set_xlabel("Corrida (orden cronológico); mediana y barra de IQR por tercio")
    guardar(fig, "oe1_f2b_tramos")


# ---------------------------------------------------------------------------
# 4 - Resumen de dependencia temporal (ACF), region de desarrollo
# ---------------------------------------------------------------------------

def figura_acf_resumen(dev_por_clase):
    orden = [(canal, clase) for canal in PRED_COLS for clase in CLASS_ORDER]
    mat = np.array([np.abs(acf_curva(dev_por_clase[clase][canal].to_numpy(dtype=float))) for canal, clase in orden])
    etiquetas = [f"{canal}-{clase}" for canal, clase in orden]

    fig, ax = plt.subplots(figsize=(W, 8.0))
    im = ax.imshow(mat, aspect="auto", cmap="viridis", vmin=0, vmax=1,
                    extent=[0.5, H_MAX + 0.5, len(orden) - 0.5, -0.5])
    ax.axvline(46, color="white", ls="--", lw=0.8)
    ax.axvline(50, color="white", ls=":", lw=0.8)
    ax.set_yticks(range(len(orden)), etiquetas, fontsize=7)
    ax.set_xlabel("Rezago h (muestras)")
    ax.set_title("Líneas verticales: h = 46 (discontinua), h = 50 = G (punteada)", fontsize=7)
    cb = fig.colorbar(im, ax=ax, fraction=0.025, pad=0.02)
    cb.set_label("|ρ(h)| (región de desarrollo)")
    cb.ax.yaxis.set_major_formatter(COMA)
    guardar(fig, "oe1_f5_acf_resumen")


# ---------------------------------------------------------------------------
# 5 - Aliasing (calculo, sin atribuir causa), region de desarrollo
# ---------------------------------------------------------------------------

def _primer_periodo(rho, umbral=INV_E):
    """Rezago del primer maximo local 'significativo' de la ACF despues del
    primer minimo local 'significativo'. Se exige |rho| > 1/e (el mismo
    umbral de decorrelacion usado en todo el protocolo, D-V2/D-V3) tanto
    para el minimo como para el maximo, para no confundir el periodo lento
    de interes con un pequeno vaiven de alta frecuencia dentro del ruido.
    Devuelve NaN si no se encuentra (no se fuerza un valor)."""
    n = len(rho)
    imin = None
    for i in range(1, n - 1):
        if np.isnan(rho[i - 1]) or np.isnan(rho[i]) or np.isnan(rho[i + 1]):
            continue
        if rho[i] < -umbral and rho[i] < rho[i - 1] and rho[i] <= rho[i + 1]:
            imin = i
            break
    if imin is None:
        return np.nan
    for j in range(imin + 1, n - 1):
        if np.isnan(rho[j - 1]) or np.isnan(rho[j]) or np.isnan(rho[j + 1]):
            continue
        if rho[j] > umbral and rho[j] > rho[j - 1] and rho[j] >= rho[j + 1]:
            return j + 1
    return np.nan


def _periodo_y_fa_por_clase(dev_por_clase, calidad):
    """fs, periodo medido (Ia/Ib, promedio) y fa = fs/periodo, por clase.
    Compartido entre la rejilla de referencia y la solucion analitica."""
    info = {}
    for clase in CLASS_ORDER:
        fs = float(calidad.loc[calidad.clase == clase, "frecuencia_efectiva_hz"].iloc[0])
        periodos = {}
        for canal in ["Ia", "Ib"]:
            rho = acf_curva(dev_por_clase[clase][canal].to_numpy(dtype=float))
            periodos[canal] = _primer_periodo(rho)
        validos = [v for v in periodos.values() if not np.isnan(v)]
        periodo_prom = float(np.mean(validos)) if validos else np.nan
        fa = fs / periodo_prom if validos else np.nan
        info[clase] = {"fs": fs, "periodos": periodos, "periodo_prom": periodo_prom, "fa": fa}
    return info


def construir_aliasing_rejilla(info):
    """Tabla de referencia (D-V3-040): barrido de omega en rejilla de 0,05
    rad/s y su alias correspondiente, por clase. Ya NO se usa para elegir
    una 'mejor' velocidad (D-V3-041: eso se calcula de forma analitica en
    construir_aliasing_analitico); se conserva solo como referencia visual
    de como varia el alias con omega."""
    omegas = np.round(np.arange(9.5, 10.7 + 1e-9, 0.05), 2)
    filas = []
    for clase in CLASS_ORDER:
        fs, fa = info[clase]["fs"], info[clase]["fa"]
        periodos, periodo_prom = info[clase]["periodos"], info[clase]["periodo_prom"]
        for omega in omegas:
            fe = 6 * omega / (2 * np.pi)
            alias = abs(fe - round(fe / fs) * fs)
            filas.append({
                "clase": clase, "fs_hz": round(fs, 4),
                "periodo_Ia_muestras": periodos["Ia"], "periodo_Ib_muestras": periodos["Ib"],
                "periodo_promedio_muestras": round(periodo_prom, 2) if not np.isnan(periodo_prom) else np.nan,
                "fa_hz": round(fa, 4) if not np.isnan(fa) else np.nan,
                "omega_rad_s": omega, "fe_hz": round(fe, 4), "alias_hz": round(alias, 4),
            })
    df = pd.DataFrame(filas)
    assert len(df) == 9 * len(omegas), f"oe1_aliasing deberia tener {9 * len(omegas)} filas, tiene {len(df)}"
    return df


def construir_aliasing_analitico(info):
    """D-V3-041: en vez de elegir una velocidad por busqueda en rejilla,
    resuelve analiticamente las DOS soluciones exactas de la ecuacion de
    aliasing para fe cercano a fs (la banda donde cayo la busqueda en
    rejilla, D-V3-040): fe = fs - fa y fe = fs + fa (alias(fe) = fa en
    ambos casos, dentro de esa banda). omega = 2*pi*fe/6 (inversa de
    fe = 6*omega/(2*pi)). Los datos (fa) no permiten distinguir cual de las
    dos es la velocidad real; no se elige ninguna ni se atribuye causa."""
    NOTA_GENERICA = "los datos no permiten elegir entre las dos; no se atribuye causa"
    NOTA_F0 = "periodo no representativo: el primer tercio de F0 no oscila"
    filas = []
    for clase in CLASS_ORDER:
        fs, fa = info[clase]["fs"], info[clase]["fa"]
        periodos, periodo_prom = info[clase]["periodos"], info[clase]["periodo_prom"]
        if np.isnan(fa):
            fe_menor = fe_mayor = omega_menor = omega_mayor = pct_menor = pct_mayor = np.nan
        else:
            fe_menor, fe_mayor = fs - fa, fs + fa
            omega_menor, omega_mayor = 2 * np.pi * fe_menor / 6, 2 * np.pi * fe_mayor / 6
            pct_menor, pct_mayor = (omega_menor / 10 - 1) * 100, (omega_mayor / 10 - 1) * 100
        filas.append({
            "clase": clase, "fs_hz": round(fs, 4),
            "periodo_Ia_muestras": periodos["Ia"], "periodo_Ib_muestras": periodos["Ib"],
            "periodo_promedio_muestras": round(periodo_prom, 2) if not np.isnan(periodo_prom) else np.nan,
            "fa_hz": round(fa, 4) if not np.isnan(fa) else np.nan,
            "omega_menor_rad_s": round(omega_menor, 4) if not np.isnan(omega_menor) else np.nan,
            "fe_menor_hz": round(fe_menor, 4) if not np.isnan(fe_menor) else np.nan,
            "pct_omega_menor_respecto_10": round(pct_menor, 2) if not np.isnan(pct_menor) else np.nan,
            "omega_mayor_rad_s": round(omega_mayor, 4) if not np.isnan(omega_mayor) else np.nan,
            "fe_mayor_hz": round(fe_mayor, 4) if not np.isnan(fe_mayor) else np.nan,
            "pct_omega_mayor_respecto_10": round(pct_mayor, 2) if not np.isnan(pct_mayor) else np.nan,
            "nota": NOTA_F0 if clase == "F0" else NOTA_GENERICA,
        })
    df = pd.DataFrame(filas)
    assert len(df) == 9, f"oe1_aliasing_mejor_ajuste deberia tener 9 filas (una por clase), tiene {len(df)}"
    return df


# ---------------------------------------------------------------------------
# 5b - Aliasing con las dos fs y Lomb-Scargle sobre los tiempos reales
# (D-V3-056, observacion del director; sin atribuir causa)
# ---------------------------------------------------------------------------

def _t_reg_f0(dev_por_clase):
    """t_reg de F0 (cambio de regimen), recalculado aqui con la MISMA
    logica de src/v18_oe1_firmas.py::construir_regimen_f0 (ventana causal
    W=46, ddof=1, sub-segmentos cortados por salto de row_id O columna
    'discontinuidad', umbral 20 cuentas de amplitud de Ia). Se duplica esta
    porcion minima de codigo (en vez de importarla) para evitar un import
    circular: v18 ya importa `region_desarrollo` de este archivo. Debe dar
    111,4 s (D-V3-048), igual que en src/v18_oe1_firmas.py y
    src/v19_oe1_figuras_capitulo3.py."""
    f0 = dev_por_clase["F0"].reset_index(drop=True)
    row_id = f0["row_id"].to_numpy()
    salto_row_id = np.r_[True, np.diff(row_id) != 1]
    if "discontinuidad" in f0.columns:
        disc = f0["discontinuidad"].astype(bool).to_numpy()
    else:
        disc = np.zeros(len(f0), dtype=bool)
    segmento_id = np.cumsum(salto_row_id | disc)
    x = f0["Ia"].to_numpy(dtype=float)
    amp = np.full(len(x), np.nan)
    w = 46
    for seg in np.unique(segmento_id):
        idx = np.where(segmento_id == seg)[0]
        if len(idx) < w:
            continue
        amp[idx] = pd.Series(x[idx]).rolling(window=w, min_periods=w).std(ddof=1).to_numpy()
    mask = amp > 20.0
    assert mask.any(), "Ninguna fila de F0 supera el umbral de regimen (20 cuentas de amplitud de Ia)"
    idx_reg = int(np.argmax(mask))
    return float(f0.loc[idx_reg, "t_s"])


def _periodo_predicho(fs, fe):
    """Periodo aparente predicho P = fs / |fe - k*fs|, con k el entero mas
    cercano a fe/fs (D-V3-056)."""
    k = int(round(fe / fs))
    denom = abs(fe - k * fs)
    return (fs / denom if denom != 0 else np.nan), k


def construir_aliasing_fs(info, t3):
    """oe1_aliasing_fs.csv (D-V3-056, punto E): una fila por condicion, sin
    atribuir causa, con las dos frecuencias de muestreo (fs_mediana_hz,
    de oe1_t3_auditoria_corridas; fs_duracion_hz = (n-1)/duracion_s), el
    periodo medido ya calculado (Sec. 5), fe_nominal_hz y, para cada fs, el
    periodo aparente predicho a partir de fe_nominal y la(s) fe
    compatible(s) con el periodo medido (dos ramas: fe = k*fs +- fs/P)."""
    filas = []
    for clase in CLASS_ORDER:
        fila_t3 = t3.loc[t3.clase == clase].iloc[0]
        fs_mediana = float(fila_t3["frecuencia_efectiva_hz"])
        duracion = float(fila_t3["duracion_s"])
        n = int(fila_t3["filas_retenidas"])
        fs_duracion = (n - 1) / duracion

        periodo_medido = info[clase]["periodo_prom"]
        periodo_pred_mediana, k_mediana = _periodo_predicho(fs_mediana, FE_NOMINAL_HZ)
        periodo_pred_duracion, k_duracion = _periodo_predicho(fs_duracion, FE_NOMINAL_HZ)

        if np.isnan(periodo_medido) or periodo_medido == 0:
            fe_med_menor = fe_med_mayor = fe_dur_menor = fe_dur_mayor = np.nan
        else:
            fe_med_menor = k_mediana * fs_mediana - fs_mediana / periodo_medido
            fe_med_mayor = k_mediana * fs_mediana + fs_mediana / periodo_medido
            fe_dur_menor = k_duracion * fs_duracion - fs_duracion / periodo_medido
            fe_dur_mayor = k_duracion * fs_duracion + fs_duracion / periodo_medido

        filas.append({
            "clase": clase,
            "fs_mediana_hz": round(fs_mediana, 4),
            "fs_duracion_hz": round(fs_duracion, 4),
            "periodo_medido_muestras": round(periodo_medido, 2) if not np.isnan(periodo_medido) else np.nan,
            "fe_nominal_hz": round(FE_NOMINAL_HZ, 4),
            "k_fs_mediana": k_mediana,
            "periodo_pred_fs_mediana": round(periodo_pred_mediana, 2) if not np.isnan(periodo_pred_mediana) else np.nan,
            "k_fs_duracion": k_duracion,
            "periodo_pred_fs_duracion": round(periodo_pred_duracion, 2) if not np.isnan(periodo_pred_duracion) else np.nan,
            "fe_fs_mediana_rama_menor_hz": round(fe_med_menor, 4) if not np.isnan(fe_med_menor) else np.nan,
            "fe_fs_mediana_rama_mayor_hz": round(fe_med_mayor, 4) if not np.isnan(fe_med_mayor) else np.nan,
            "fe_fs_duracion_rama_menor_hz": round(fe_dur_menor, 4) if not np.isnan(fe_dur_menor) else np.nan,
            "fe_fs_duracion_rama_mayor_hz": round(fe_dur_mayor, 4) if not np.isnan(fe_dur_mayor) else np.nan,
        })
    df = pd.DataFrame(filas)
    assert len(df) == 9, f"oe1_aliasing_fs deberia tener 9 filas (una por clase), tiene {len(df)}"
    return df


def construir_lombscargle(dev_por_clase, t_reg, aliasing_fs):
    """oe1_lombscargle_picos.csv (D-V3-056, punto E): Lomb-Scargle sobre
    los tiempos reales t_s (sin asumir muestreo uniforme) de Ia e Ib, por
    condicion (F0 restringido al regimen estable, t_s >= t_reg); se
    eliminan marcas de tiempo repetidas (se conserva la primera) y se
    centra la senal antes de aplicar scipy.signal.lombscargle en una
    rejilla de 0,01 a 15 Hz (paso 0,001 Hz). Se guardan los 3 picos
    principales (frecuencia, potencia normalizada) por condicion y canal,
    con una columna descriptiva (sin atribuir causa) que indica si ESE
    pico esta a menos de 0,05 Hz de fe_nominal o de su alias con fs_mediana
    o con fs_duracion."""
    freqs_hz = np.arange(0.01, 15.0 + 1e-9, 0.001)
    angular = 2 * np.pi * freqs_hz
    filas = []
    for clase in CLASS_ORDER:
        sub = dev_por_clase[clase]
        if clase == "F0":
            sub = sub[sub.t_s >= t_reg]
        fila_fs = aliasing_fs.loc[aliasing_fs.clase == clase].iloc[0]
        fs_mediana, fs_duracion = float(fila_fs["fs_mediana_hz"]), float(fila_fs["fs_duracion_hz"])
        alias_mediana = abs(FE_NOMINAL_HZ - round(FE_NOMINAL_HZ / fs_mediana) * fs_mediana)
        alias_duracion = abs(FE_NOMINAL_HZ - round(FE_NOMINAL_HZ / fs_duracion) * fs_duracion)

        t = sub["t_s"].to_numpy(dtype=float)
        t_unico, idx_unico = np.unique(t, return_index=True)
        for canal in ["Ia", "Ib"]:
            x = sub[canal].to_numpy(dtype=float)[idx_unico]
            x = x - x.mean()
            potencia = lombscargle(t_unico, x, angular, normalize=True)
            orden_picos = np.argsort(potencia)[::-1][:3]
            for rango, i in enumerate(orden_picos, start=1):
                f_pico = float(freqs_hz[i])
                cerca = (
                    abs(f_pico - FE_NOMINAL_HZ) < 0.05
                    or abs(f_pico - alias_mediana) < 0.05
                    or abs(f_pico - alias_duracion) < 0.05
                )
                filas.append({
                    "clase": clase, "canal": canal, "rango_pico": rango,
                    "frecuencia_hz": round(f_pico, 4),
                    "potencia_normalizada": round(float(potencia[i]), 4),
                    "cerca_de_fe_nominal_o_alias": bool(cerca),
                })
    df = pd.DataFrame(filas)
    assert len(df) == 9 * 2 * 3, f"oe1_lombscargle_picos deberia tener {9 * 2 * 3} filas, tiene {len(df)}"
    return df


# ---------------------------------------------------------------------------
# Resumen y manifiesto local de esta tarea
# ---------------------------------------------------------------------------

def escribir_resumen(auc_resumen, redundancia, aliasing_mejor, n_dev_por_clase):
    archivos = sorted(
        list(TAB.glob("*.csv")) + list(LAT.glob("*.tex")) + list(FIG.glob("*.png")) + list(FIG.glob("*.pdf"))
    )
    lineas = [
        "# RESUMEN V15 - Analisis de OE1 (separabilidad, correlacion, tramos, ACF, aliasing)\n",
        "Generado por `src/v15_oe1_analisis.py` a partir de `dataset_v3.csv`, "
        "`manifiesto_particiones.csv` y `v1_calidad_temporal.csv`. No se reentrena "
        "ningun modelo ni se abren las predicciones del bloque final. Separabilidad, "
        "correlacion y resumen ACF usan SOLO la region de desarrollo (filas sin pliegue "
        "'final'); los tramos electricos usan todas las filas de cada corrida.\n",
        "## Archivos generados (SHA-256)\n",
    ]
    for ruta in archivos:
        rel = ruta.relative_to(Path(OUT_V3))
        lineas.append(f"- `{str(rel).replace(os.sep, '/')}`: `{_sha256_archivo(ruta)}`")

    lineas.append("\n## Números clave\n")
    lineas.append("Filas de la región de desarrollo por clase (deben coincidir con el manifiesto):\n")
    for clase in CLASS_ORDER:
        lineas.append(f"- {clase}: {n_dev_por_clase[clase]} filas")

    lineas.append("\n### Separabilidad (AUC simetrizado), por canal\n")
    lineas.append("| Canal | Mediana | Mínimo | Pares AUC_sim≥0,9 | Pares AUC_sim≤0,6 |")
    lineas.append("|---|---:|---:|---:|---:|")
    for r in auc_resumen.itertuples():
        lineas.append(
            f"| {r.canal} | {r.mediana_auc_sim:.3f} | {r.minimo_auc_sim:.3f} | "
            f"{r.n_pares_auc_sim_ge_0_9} | {r.n_pares_auc_sim_le_0_6} |".replace(".", ",")
        )

    lineas.append("\n### Redundancia (|r_Pearson| ≥ 0,7, global, región de desarrollo)\n")
    if len(redundancia):
        lineas.append("| Canal A | Canal B | r global | r promedio intraclase |")
        lineas.append("|---|---|---:|---:|")
        for r in redundancia.itertuples():
            lineas.append(
                f"| {r.canal_a} | {r.canal_b} | {r.r_pearson_global:.3f} | "
                f"{r.r_pearson_promedio_intraclase:.3f} |".replace(".", ",")
            )
    else:
        lineas.append("Ningún par de canales supera |r| ≥ 0,7 en Pearson global.")

    lineas.append(
        "\n### Aliasing: las dos soluciones analíticas de velocidad (D-V3-041)\n"
    )
    lineas.append(
        "Para cada clase, fa = fs/periodo (periodo medido de Ia/Ib) admite dos "
        "soluciones exactas para la frecuencia eléctrica real fe cercana a fs: "
        "fe = fs − fa (ω menor) y fe = fs + fa (ω mayor), con ω = 2π·fe/6. Los datos "
        "no permiten elegir entre las dos; no se atribuye causa. La tabla de barrido "
        "en rejilla (`oe1_aliasing.csv`, 225 filas) se conserva como referencia pero "
        "ya no se usa para elegir una velocidad.\n"
    )
    lineas.append("| Clase | fs (Hz) | Periodo medido | fa (Hz) | ω menor (rad/s) | % vs 10 | ω mayor (rad/s) | % vs 10 | Nota |")
    lineas.append("|---|---:|---:|---:|---:|---:|---:|---:|---|")
    for r in aliasing_mejor.itertuples():
        periodo_txt = f"{r.periodo_promedio_muestras:.2f}" if pd.notna(r.periodo_promedio_muestras) else "NaN"
        fa_txt = f"{r.fa_hz:.3f}" if pd.notna(r.fa_hz) else "NaN"
        om_txt = f"{r.omega_menor_rad_s:.3f}" if pd.notna(r.omega_menor_rad_s) else "NaN"
        pm_txt = f"{r.pct_omega_menor_respecto_10:.2f}" if pd.notna(r.pct_omega_menor_respecto_10) else "NaN"
        oM_txt = f"{r.omega_mayor_rad_s:.3f}" if pd.notna(r.omega_mayor_rad_s) else "NaN"
        pM_txt = f"{r.pct_omega_mayor_respecto_10:.2f}" if pd.notna(r.pct_omega_mayor_respecto_10) else "NaN"
        lineas.append(
            f"| {r.clase} | {r.fs_hz:.3f} | {periodo_txt} | {fa_txt} | "
            f"{om_txt} | {pm_txt} | {oM_txt} | {pM_txt} | {r.nota} |".replace(".", ",")
        )
    lineas.append(
        "\nNota: el periodo medido no se pudo estimar con el umbral de significancia "
        "1/e (ver docstring de `_primer_periodo`) para algún canal/clase; en ese caso "
        "`fa_hz` y ambas soluciones quedan en NaN para esa clase y NO se fuerza un "
        "valor. No se atribuye causa física al periodo medido ni al aliasing; solo se "
        "reporta el cálculo."
    )
    (Path(OUT_V3) / "RESUMEN_V15.md").write_text("\n".join(lineas) + "\n", encoding="utf-8")
    print("Guardado: outputs/v3/RESUMEN_V15.md")


def main():
    d = pd.read_csv(DATASET_V3_CSV)
    manifiesto = pd.read_csv(Path(OUT_V3) / "manifiesto_particiones.csv")
    calidad = pd.read_csv(Path(OUT_V3_TABLES) / "v1_calidad_temporal.csv")

    dev_por_clase, dev_ids = region_desarrollo(d, manifiesto)
    n_dev_por_clase = {c: len(dev_por_clase[c]) for c in CLASS_ORDER}
    orden = orden_cronologico(d)

    # 1. Separabilidad
    auc_df = construir_auc(dev_por_clase)
    _guardar_csv(auc_df, "oe1_auc_pares")
    auc_resumen = resumen_auc_por_canal(auc_df)
    _guardar_tabla(auc_resumen, "oe1_auc_resumen_por_canal",
                    "OE1 - Resumen de separabilidad (AUC simetrizado) por canal, región de desarrollo")
    figura_auc_heatmap(auc_df)
    figura_ecdf(dev_por_clase)

    # 2. Correlacion
    corr_df, matrices = construir_correlaciones(dev_por_clase)
    _guardar_csv(corr_df, "oe1_correlaciones_pearson_spearman")
    redundancia = construir_redundancia(matrices)
    _guardar_tabla(redundancia, "oe1_redundancia",
                    "OE1 - Pares de canales redundantes (|r_Pearson| >= 0,7, global, región de desarrollo)")
    figura_correlaciones(matrices)
    figura_correlaciones_por_clase(matrices)

    # 3. Tramos electricos (todas las filas de cada corrida)
    tramos = construir_tramos(d)
    _guardar_csv(tramos, "oe1_tramos_electricos")
    figura_tramos(tramos, orden)

    # 4. Resumen ACF (region de desarrollo)
    figura_acf_resumen(dev_por_clase)

    # 5. Aliasing (region de desarrollo, calculo sin atribuir causa)
    info_aliasing = _periodo_y_fa_por_clase(dev_por_clase, calidad)
    aliasing = construir_aliasing_rejilla(info_aliasing)
    _guardar_csv(aliasing, "oe1_aliasing")
    aliasing_mejor = construir_aliasing_analitico(info_aliasing)
    _guardar_tabla(aliasing_mejor, "oe1_aliasing_mejor_ajuste",
                    "OE1 - Las dos soluciones analíticas de velocidad (D-V3-041), por clase")

    # 5b. Aliasing con las dos fs y Lomb-Scargle (D-V3-056, sin atribuir causa)
    t3 = pd.read_csv(TAB / "oe1_t3_auditoria_corridas.csv")
    t_reg = _t_reg_f0(dev_por_clase)
    assert round(t_reg, 1) == 111.4, f"t_reg deberia ser 111,4 s (D-V3-048), salio {t_reg:.3f}"
    aliasing_fs = construir_aliasing_fs(info_aliasing, t3)
    _guardar_csv(aliasing_fs, "oe1_aliasing_fs")
    lombscargle_picos = construir_lombscargle(dev_por_clase, t_reg, aliasing_fs)
    _guardar_csv(lombscargle_picos, "oe1_lombscargle_picos")

    escribir_resumen(auc_resumen, redundancia, aliasing_mejor, n_dev_por_clase)
    print("V15 completo.")


if __name__ == "__main__":
    main()
