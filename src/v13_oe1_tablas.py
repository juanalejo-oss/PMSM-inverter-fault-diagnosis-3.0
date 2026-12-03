"""V13 - Tablas y figuras del objetivo especifico OE1 (auditoria de corridas,
descriptivos por clase-canal, dependencia temporal y confusion termica entre
ramas), construidas SOLO a partir de archivos ya guardados en el repositorio.

No reentrena ningun modelo, no modifica ninguna salida ya existente y no abre
las predicciones del bloque final (solo usa dataset_v3.csv y tablas de
V1/V2/V6, todas anteriores al congelamiento de V4 y a la apertura del bloque
de prueba en V5). Las rutas de salida se leen de config_v3 para respetar
V3_OUTPUT_ROOT bajo `run_all_v3.py --verificar`; los archivos crudos de
raw_data/ se leen siempre de la raiz real del repositorio (son de solo
lectura y config_v3 no los redirige).

Uso (desde la raiz del repositorio):
    python src/v13_oe1_tablas.py
Salida:
    outputs/v3/tables/oe1/{oe1_t3_auditoria_corridas,oe1_t4_descriptivos_72,
        oe1_t4_resumen,oe1_t5_dependencia,oe1_t5b_termica_por_corrida}.csv
    outputs/v3/latex/oe1/{mismos nombres}.tex
    outputs/v3/figures/oe1/{oe1_f6_confusion_termica,oe1_f5b_intervalos}.{png,pdf}
    outputs/v3/RESUMEN_V13.md
"""
import hashlib
import os
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import FuncFormatter

from config_v3 import (
    CLASS_ORDER, DATASET_V3_CSV, OUT_V3, OUT_V3_FIGURES, OUT_V3_TABLES,
    PRED_COLS, RAW_DATA_DIR, SOURCE_SUBDIR_F0, SOURCE_SUBDIR_FAULT,
)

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
W = 6.3
C1, C2, C3 = "#1f4e79", "#c55a11", "#7f7f7f"
INV_E = 1 / np.e


def letra(ax, s, dx=-0.18, dy=1.02):
    ax.text(dx, dy, s, transform=ax.transAxes, fontsize=10, fontweight="bold", va="bottom")


def guardar(fig, nombre):
    fig.savefig(FIG / f"{nombre}.png")
    fig.savefig(FIG / f"{nombre}.pdf")
    plt.close(fig)


def _a_segundos(ts):
    """'HH:MM:SS.sss' (hora del dia, sin cambio de fecha en esta captura) -> segundos."""
    h, m, s = str(ts).split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def _contar_lineas(ruta):
    """Cuenta registros igual que la ingesta (itera lineas de texto: cuenta la
    ultima linea aunque el archivo no termine en salto de linea)."""
    with open(ruta, "r", encoding="utf-8", errors="replace") as f:
        return sum(1 for _ in f)


def _ruta_cruda(archivo, clase):
    subdir = SOURCE_SUBDIR_F0 if clase == "F0" else SOURCE_SUBDIR_FAULT
    return os.path.join(RAW_DATA_DIR, subdir, archivo)


def _sha256_archivo(ruta):
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for bloque in iter(lambda: f.read(1 << 20), b""):
            h.update(bloque)
    return h.hexdigest()


# ---------------------------------------------------------------------------
# LaTeX (mismo formato que src/v10_cierre.py: coma decimal, 3 decimales, booktabs)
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
    ruta_csv = TAB / f"{nombre}.csv"
    df.to_csv(ruta_csv, index=False)
    tex = _df_a_booktabs(df, caption=caption, label=f"tab:v3:oe1:{nombre}")
    (LAT / f"{nombre}.tex").write_text(tex + "\n", encoding="utf-8")
    print(f"Guardado: outputs/v3/tables/oe1/{nombre}.csv ({len(df)} filas) + latex/oe1/{nombre}.tex")
    return ruta_csv


# ---------------------------------------------------------------------------
# T3 - auditoria de corridas
# ---------------------------------------------------------------------------

def construir_t3(d, calidad):
    filas = []
    for clase, g in d.groupby("FDD"):
        g = g.sort_values("row_id")
        archivo = g.run_id.iloc[0]
        ts_ini, ts_fin = g.timestamp_raw.iloc[0], g.timestamp_raw.iloc[-1]
        s_ini, s_fin = _a_segundos(ts_ini), _a_segundos(ts_fin)

        vec = g[PRED_COLS].to_numpy()
        igual_consecutivo = (vec[1:] == vec[:-1]).all(axis=1)
        n_rep_consecutivos = int(igual_consecutivo.sum())

        claves = [tuple(f) for f in vec]
        g2 = g.assign(_clave=claves)
        tam = g2.groupby("_clave")["timestamp_raw"].transform("size")
        n_ts_distintos = g2.groupby("_clave")["timestamp_raw"].transform("nunique")
        n_vector_repetido = int(((tam > 1) & (n_ts_distintos > 1)).sum())

        disc = g[g.discontinuidad == True]  # noqa: E712 (bool explicito, columna puede venir como object)
        max_disc = float(disc.dt_s.max()) if len(disc) else np.nan

        fila = {
            "clase": clase, "archivo": archivo,
            "lineas_archivo_original": _contar_lineas(_ruta_cruda(archivo, clase)),
            "filas_retenidas": len(g),
            "hora_inicio": ts_ini, "hora_fin": ts_fin,
            "_hora_inicio_s": s_ini, "_hora_fin_s": s_fin,
            "n_filas_repetidas_consecutivas": n_rep_consecutivos,
            "n_filas_con_vector_repetido_en_la_corrida": n_vector_repetido,
            "max_discontinuidad_s": max_disc,
        }
        filas.append(fila)
    t3 = pd.DataFrame(filas).merge(
        calidad.rename(columns={"n_discontinuidad": "n_discontinuidades"})[
            ["clase", "duracion_s", "frecuencia_efectiva_hz", "dt_mediana_s",
             "dt_min_s", "dt_max_s", "n_dt_nulo", "n_discontinuidades"]
        ],
        on="clase", how="left",
    )
    t3 = t3.sort_values("_hora_inicio_s").reset_index(drop=True)

    assert int(t3.filas_retenidas.sum()) == 10892, (
        f"filas_retenidas deberia sumar 10892, suma {int(t3.filas_retenidas.sum())}"
    )
    assert (t3.filas_retenidas == t3.lineas_archivo_original).all(), (
        "filas_retenidas difiere de lineas_archivo_original en al menos una corrida:\n"
        f"{t3[t3.filas_retenidas != t3.lineas_archivo_original][['clase', 'archivo', 'filas_retenidas', 'lineas_archivo_original']]}"
    )

    orden_cols = [
        "clase", "archivo", "lineas_archivo_original", "filas_retenidas",
        "hora_inicio", "hora_fin", "duracion_s", "frecuencia_efectiva_hz",
        "dt_mediana_s", "dt_min_s", "dt_max_s", "n_dt_nulo", "n_discontinuidades",
        "max_discontinuidad_s", "n_filas_repetidas_consecutivas",
        "n_filas_con_vector_repetido_en_la_corrida",
    ]
    return t3[orden_cols + ["_hora_inicio_s", "_hora_fin_s"]], t3[orden_cols]


# ---------------------------------------------------------------------------
# T4 - descriptivos de las 72 combinaciones canal-clase
# ---------------------------------------------------------------------------

def construir_t4(d, descriptivos):
    base = descriptivos.rename(columns={
        "variable": "canal", "n": "N", "desv_std": "desv_std", "iqr": "IQR", "mad": "MAD",
        "n_atipicos_3_5_mad": "n_atipicos_3_5_MAD",
    })[["clase", "canal", "N", "media", "desv_std", "mediana", "IQR", "MAD", "min", "max",
        "p5", "p95", "n_atipicos_3_5_MAD"]].copy()

    unicos = (
        d.melt(id_vars=["FDD"], value_vars=PRED_COLS, var_name="canal", value_name="valor")
        .groupby(["FDD", "canal"])["valor"].nunique().rename("n_valores_unicos").reset_index()
        .rename(columns={"FDD": "clase"})
    )
    t4 = base.merge(unicos, on=["clase", "canal"], how="left")

    assert len(t4) == 72, f"oe1_t4 deberia tener 72 filas (9 clases x 8 canales), tiene {len(t4)}"
    n_original = descriptivos.set_index(["clase", "variable"])["n"]
    n_reconstruido = t4.set_index(["clase", "canal"])["N"]
    assert n_original.reindex(n_reconstruido.index).equals(n_reconstruido), (
        "La columna N de oe1_t4 no coincide con 'n' de v1_descriptivos_por_clase.csv"
    )

    orden_cols = ["clase", "canal", "N", "media", "desv_std", "mediana", "IQR", "MAD",
                  "min", "max", "p5", "p95", "n_valores_unicos", "n_atipicos_3_5_MAD"]
    t4 = t4[orden_cols].sort_values(["canal", "clase"]).reset_index(drop=True)

    resumen = (
        t4.groupby("canal")
        .agg(rango_mediana_entre_clases=("mediana", lambda s: float(s.max() - s.min())),
             rango_iqr_entre_clases=("IQR", lambda s: float(s.max() - s.min())))
        .reset_index().sort_values("canal")
    )
    return t4, resumen


# ---------------------------------------------------------------------------
# T5 - dependencia temporal (ACF) de las 72 combinaciones canal-clase
# ---------------------------------------------------------------------------

def construir_t5(acf, tamano_efectivo):
    t5 = acf[["clase", "canal", "rho_1", "rho_50", "primer_h_decorrelacion"]].copy()
    t5["decorrelado_en_G50"] = np.where(t5.rho_50.abs() < INV_E, "si", "no")

    # "Region de desarrollo" = particion pliegue_3_val de v2_tamano_efectivo.csv (el
    # pliegue de validacion mas reciente antes del bloque de prueba; el bloque de
    # prueba -particion "prueba"- esta congelado y no se usa para decisiones).
    # Estimador N_ef = n_efectivo (AR(1) de referencia, columna
    # n_efectivo_AR1_comparacion, no se usa aqui).
    dev = tamano_efectivo[tamano_efectivo.particion == "pliegue_3_val"][
        ["clase", "canal", "n_bruto", "n_efectivo"]
    ].rename(columns={"n_bruto": "N", "n_efectivo": "N_ef"})
    t5 = t5.merge(dev, on=["clase", "canal"], how="left")

    assert len(t5) == 72, f"oe1_t5 deberia tener 72 filas (9 clases x 8 canales), tiene {len(t5)}"

    n_no_decorrelado = int((t5.decorrelado_en_G50 == "no").sum())
    orden_cols = ["clase", "canal", "rho_1", "rho_50", "primer_h_decorrelacion",
                  "decorrelado_en_G50", "N", "N_ef"]
    return t5[orden_cols].sort_values(["canal", "clase"]).reset_index(drop=True), n_no_decorrelado


# ---------------------------------------------------------------------------
# T5b - historia termica por corrida (orden cronologico)
# ---------------------------------------------------------------------------

def construir_t5b(historia, t3_interno):
    h = historia[historia.canal.isin(["T1", "T2", "T3"])].copy()
    h["cambio"] = h.valor_final - h.valor_inicial

    piv_ini = h.pivot(index="run_id", columns="canal", values="valor_inicial")
    piv_fin = h.pivot(index="run_id", columns="canal", values="valor_final")
    piv_cam = h.pivot(index="run_id", columns="canal", values="cambio")
    piv_pen = h.pivot(index="run_id", columns="canal", values="pendiente_por_s")

    base = t3_interno[["clase", "archivo", "hora_inicio", "_hora_inicio_s", "_hora_fin_s"]].copy()
    base = base.sort_values("_hora_inicio_s").reset_index(drop=True)
    base["pausa_desde_corrida_anterior_s"] = base["_hora_inicio_s"] - base["_hora_fin_s"].shift(1)

    filas = []
    for _, fila in base.iterrows():
        rid = fila.archivo
        reg = {
            "clase": fila.clase, "archivo": rid, "hora_inicio": fila.hora_inicio,
            "pausa_desde_corrida_anterior_s": fila.pausa_desde_corrida_anterior_s,
        }
        for ch in ["T1", "T2", "T3"]:
            reg[f"{ch}_inicial"] = piv_ini.loc[rid, ch]
            reg[f"{ch}_final"] = piv_fin.loc[rid, ch]
            reg[f"{ch}_cambio"] = piv_cam.loc[rid, ch]
            reg[f"{ch}_pendiente_por_s"] = piv_pen.loc[rid, ch]
        reg["dif_T1_T2_inicial"] = piv_ini.loc[rid, "T1"] - piv_ini.loc[rid, "T2"]
        reg["dif_T1_T3_inicial"] = piv_ini.loc[rid, "T1"] - piv_ini.loc[rid, "T3"]
        reg["dif_T2_T3_inicial"] = piv_ini.loc[rid, "T2"] - piv_ini.loc[rid, "T3"]
        reg["dif_T1_T2_final"] = piv_fin.loc[rid, "T1"] - piv_fin.loc[rid, "T2"]
        reg["dif_T1_T3_final"] = piv_fin.loc[rid, "T1"] - piv_fin.loc[rid, "T3"]
        reg["dif_T2_T3_final"] = piv_fin.loc[rid, "T2"] - piv_fin.loc[rid, "T3"]
        filas.append(reg)
    t5b = pd.DataFrame(filas)

    assert len(t5b) == 9, f"oe1_t5b deberia tener 9 filas (una por corrida), tiene {len(t5b)}"
    return t5b


# ---------------------------------------------------------------------------
# Figuras
# ---------------------------------------------------------------------------

def figura_confusion_termica(t5b):
    from matplotlib.lines import Line2D

    etiquetas = [f"{r.clase}\n{r.hora_inicio[:5]}" for r in t5b.itertuples()]
    x = np.arange(len(t5b))
    off = {"T1": -0.2, "T2": 0.0, "T3": 0.2}
    colores = {"T1": C1, "T2": C2, "T3": C3}

    fig, axs = plt.subplots(1, 2, figsize=(7.4, 3.8), gridspec_kw={"wspace": 0.42})
    ax = axs[0]
    for ch in ["T1", "T2", "T3"]:
        xi = x + off[ch]
        ini, fin = t5b[f"{ch}_inicial"].to_numpy(), t5b[f"{ch}_final"].to_numpy()
        ax.vlines(xi, np.minimum(ini, fin), np.maximum(ini, fin), color=colores[ch], lw=0.8, zorder=1)
        ax.scatter(xi, ini, facecolor="white", edgecolor=colores[ch], s=16, zorder=2)
        ax.scatter(xi, fin, facecolor=colores[ch], edgecolor=colores[ch], s=16, zorder=2)
    ax.set_xticks(x, etiquetas)
    ax.set_ylabel("Cuentas ADC")
    ax.set_title("Por rama", fontsize=8)
    ax.text(0.98, 0.04, "NTC inverso: menos cuentas = mas temperatura", transform=ax.transAxes,
            fontsize=6, color="#444444", ha="right")
    handles_a = (
        [Line2D([], [], marker="o", ls="", mfc="white", mec="#444444", ms=4, label="Inicio")]
        + [Line2D([], [], marker="o", ls="", mfc="#444444", mec="#444444", ms=4, label="Fin")]
        + [Line2D([], [], marker="o", ls="", mfc=colores[c], mec=colores[c], ms=4, label=c) for c in ["T1", "T2", "T3"]]
    )
    ax.legend(handles=handles_a, loc="upper center", bbox_to_anchor=(0.5, -0.32), ncol=5, fontsize=6.5)

    ax = axs[1]
    pares = [("dif_T1_T2", "T1-T2"), ("dif_T1_T3", "T1-T3"), ("dif_T2_T3", "T2-T3")]
    colores2 = {"T1-T2": C1, "T1-T3": C2, "T2-T3": C3}
    offs2 = {"T1-T2": -0.2, "T1-T3": 0.0, "T2-T3": 0.2}
    for pref, nom in pares:
        xi = x + offs2[nom]
        ini, fin = t5b[f"{pref}_inicial"].to_numpy(), t5b[f"{pref}_final"].to_numpy()
        ax.vlines(xi, np.minimum(ini, fin), np.maximum(ini, fin), color=colores2[nom], lw=0.8, zorder=1)
        ax.scatter(xi, ini, facecolor="white", edgecolor=colores2[nom], s=16, zorder=2)
        ax.scatter(xi, fin, facecolor=colores2[nom], edgecolor=colores2[nom], s=16, zorder=2)
    ax.axhline(0, color="#999999", lw=0.6, ls=":")
    ax.set_xticks(x, etiquetas)
    ax.set_ylabel("Diferencia (cuentas ADC)")
    ax.set_title("Diferencia entre ramas", fontsize=8)
    handles_b = [Line2D([], [], marker="o", ls="", mfc=colores2[n], mec=colores2[n], ms=4, label=n) for n in ["T1-T2", "T1-T3", "T2-T3"]]
    ax.legend(handles=handles_b, loc="upper center", bbox_to_anchor=(0.5, -0.32), ncol=3, fontsize=6.5)

    letra(axs[0], "a", dx=-0.16)
    letra(axs[1], "b", dx=-0.16)
    guardar(fig, "oe1_f6_confusion_termica")


def figura_intervalos(d, t3):
    orden = t3.sort_values("hora_inicio").clase.tolist()
    etiquetas = [f"{r.clase}\n{r.hora_inicio[:5]}" for r in t3.sort_values("hora_inicio").itertuples()]
    datos = [d[(d.FDD == c) & (d.dt_s > 0)].dt_s.dropna().to_numpy() for c in orden]

    fig, ax = plt.subplots(figsize=(W, 3.4))
    ax.boxplot(datos, orientation="horizontal", widths=0.6, showfliers=True,
               flierprops={"marker": ".", "markersize": 2, "alpha": 0.4, "color": C3},
               medianprops={"color": C1}, boxprops={"color": "#444444"})
    ax.set_xscale("log")
    ax.axvline(0.101, color=C1, ls="--", lw=1, label="Mediana global (0,101 s)")
    ax.axvline(0.3, color=C2, ls="--", lw=1, label="Umbral de discontinuidad (0,3 s)")
    ax.set_yticks(range(1, len(orden) + 1), etiquetas)
    ax.invert_yaxis()
    ax.set_xlabel("Intervalo entre muestras dt (s), escala log; dt = 0 excluido del grafico")
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:g}".replace(".", ",")))

    fila_f6 = t3[t3.clase == "F6"].iloc[0]
    ax.text(0.99, 0.02,
            f"F6: {int(fila_f6.n_dt_nulo)} intervalos nulos (dt=0, no graficados) y "
            f"una discontinuidad de {fila_f6.max_discontinuidad_s:.2f} s".replace(".", ","),
            transform=ax.transAxes, fontsize=6.5, ha="right", color="#444444")
    ax.legend(loc="lower right", bbox_to_anchor=(1.0, 0.1), fontsize=7)
    guardar(fig, "oe1_f5b_intervalos")


# ---------------------------------------------------------------------------
# Resumen y manifiesto local de esta tarea
# ---------------------------------------------------------------------------

def escribir_resumen(t3, t5b, n_no_decorrelado, discrepancias):
    archivos = sorted(
        list(TAB.glob("*.csv")) + list(LAT.glob("*.tex")) + list(FIG.glob("*.png")) + list(FIG.glob("*.pdf"))
    )
    lineas = [
        "# RESUMEN V13 - Tablas y figuras de OE1\n",
        "Generado por `src/v13_oe1_tablas.py` a partir de archivos ya guardados "
        "(dataset_v3.csv, tablas de V1/V2/V6 y los 9 archivos crudos originales). "
        "No se reentrena ningun modelo ni se abre el bloque de prueba.\n",
        "## Archivos generados (SHA-256)\n",
    ]
    for ruta in archivos:
        rel = ruta.relative_to(Path(OUT_V3))
        lineas.append(f"- `{str(rel).replace(os.sep, '/')}`: `{_sha256_archivo(ruta)}`")
    lineas.append("\n## Numeros clave\n")
    lineas.append("Filas por corrida (orden cronologico), `oe1_t3_auditoria_corridas.csv`:\n")
    for r in t3.itertuples():
        lineas.append(f"- {r.clase} (`{r.archivo}`, inicio {r.hora_inicio}): {r.filas_retenidas} filas")
    lineas.append(f"\nTotal de filas: {int(t3.filas_retenidas.sum())} (esperado: 10 892).")
    lineas.append(
        f"\nCombinaciones canal-clase que NO decorrelacionan en G = 50 "
        f"(|rho_50| >= 1/e): **{n_no_decorrelado}** de 72 (`oe1_t5_dependencia.csv`)."
    )
    pausas = t5b.pausa_desde_corrida_anterior_s.dropna()
    fila_min = t5b.loc[pausas.idxmin()]
    fila_max = t5b.loc[pausas.idxmax()]
    lineas.append(
        f"\nPausas entre el fin de una corrida y el inicio de la siguiente (orden "
        f"cronologico, 8 pausas; la primera corrida -{t5b.iloc[0].clase}- no tiene "
        f"corrida anterior): entre **{pausas.min():.1f} s** (antes de {fila_min.clase}, "
        f"`{fila_min.archivo}`) y **{pausas.max():.1f} s** (antes de {fila_max.clase}, "
        f"`{fila_max.archivo}`). Detalle en `oe1_t5b_termica_por_corrida.csv`."
    )
    lineas.append("\n## Discrepancias encontradas frente a lo esperado\n")
    if discrepancias:
        for disc in discrepancias:
            lineas.append(f"- {disc}")
    else:
        lineas.append(
            "Ninguna: los 37 intervalos nulos y la discontinuidad de 3,92 s en F6, y las "
            "25 combinaciones no decorrelacionadas en G = 50, coinciden con lo ya reportado "
            "en v1_calidad_temporal.csv y v2_acf_resumen.csv."
        )
    (Path(OUT_V3) / "RESUMEN_V13.md").write_text("\n".join(lineas) + "\n", encoding="utf-8")
    print("Guardado: outputs/v3/RESUMEN_V13.md")


def main():
    d = pd.read_csv(DATASET_V3_CSV)
    calidad = pd.read_csv(Path(OUT_V3_TABLES) / "v1_calidad_temporal.csv")
    descriptivos = pd.read_csv(Path(OUT_V3_TABLES) / "v1_descriptivos_por_clase.csv")
    acf = pd.read_csv(Path(OUT_V3_TABLES) / "v2_acf_resumen.csv")
    tamano_efectivo = pd.read_csv(Path(OUT_V3_TABLES) / "v2_tamano_efectivo.csv")
    historia = pd.read_csv(Path(OUT_V3_TABLES) / "v6_historia_termica.csv")

    t3_interno, t3 = construir_t3(d, calidad)
    _guardar_tabla(t3, "oe1_t3_auditoria_corridas",
                    "OE1 - Auditoria de las 9 corridas (orden cronologico)")

    t4, t4_resumen = construir_t4(d, descriptivos)
    _guardar_tabla(t4, "oe1_t4_descriptivos_72",
                    "OE1 - Descriptivos de las 72 combinaciones canal-clase")
    _guardar_tabla(t4_resumen, "oe1_t4_resumen",
                    "OE1 - Rango de medianas y de IQR entre clases, por canal")

    t5, n_no_decorrelado = construir_t5(acf, tamano_efectivo)
    _guardar_tabla(t5, "oe1_t5_dependencia",
                    "OE1 - Dependencia temporal (ACF) de las 72 combinaciones canal-clase")

    t5b = construir_t5b(historia, t3_interno)
    _guardar_tabla(t5b, "oe1_t5b_termica_por_corrida",
                    "OE1 - Historia termica por corrida (orden cronologico)")

    figura_confusion_termica(t5b)
    figura_intervalos(d, t3)

    discrepancias = []
    if n_no_decorrelado != 25:
        discrepancias.append(
            f"El numero de combinaciones no decorrelacionadas en G=50 es {n_no_decorrelado}, "
            "no 25 como se esperaba; no se forzo el valor, se reporta el real."
        )
    fila_f6 = t3[t3.clase == "F6"].iloc[0]
    if int(fila_f6.n_dt_nulo) != 37 or abs(fila_f6.max_discontinuidad_s - 3.921) > 0.01:
        discrepancias.append(
            f"F6 tiene {int(fila_f6.n_dt_nulo)} intervalos nulos y una discontinuidad maxima de "
            f"{fila_f6.max_discontinuidad_s:.3f} s, distinto de lo esperado (37 y 3,92 s); "
            "se reportan los valores reales."
        )
    escribir_resumen(t3, t5b, n_no_decorrelado, discrepancias)
    print("V13 completo.")


if __name__ == "__main__":
    main()
