"""V19 - Figuras nuevas del capitulo 3 (OE1) pedidas por el director en su
documento de observaciones (puntos 13, 14, 15, 19 y 20; los puntos 16 y 18
se resuelven reemplazando `figura_correlaciones` y `figura_auc_heatmap` en
src/v15_oe1_analisis.py, no aqui).

No reentrena ningun modelo. Lee dataset_v3.csv, manifiesto_particiones.csv
y la tabla ya guardada outputs/v3/tables/oe1/oe1_t5b_termica_por_corrida.csv,
y dibuja figuras nuevas; ademas (D-V3-056) guarda una tabla CSV descriptiva
adicional (oe1_acf_regimenes_F0.csv) con la ACF de F0 separada por regimen.
Reutiliza (no copia): `region_desarrollo`, `acf_curva` y `_primer_periodo`
de src/v15_oe1_analisis.py; `amplitud_causal` y `construir_regimen_f0` de
src/v18_oe1_firmas.py, para obtener t_reg (debe salir 111,4 s, D-V3-048).

Regla comun a todas las figuras de este archivo: datos de la region de
desarrollo salvo que se indique otra cosa; ancho de 6,9 pulgadas; ningun
texto por debajo de 7 pt; sin titulo general dentro de la figura; decimales
con coma; dpi 300; PNG + PDF en outputs/v3/figures/oe1/.

Interpretacion no especificada literalmente (judgment call, documentado en
D-V3-049): para las ventanas de 30 s de Ia en F4 y F2 (figura
oe1_f8_regimen_f0, panel inferior), el enunciado fija el inicio de la
ventana de F0 en regimen (t_reg + 60 s) pero no dice donde empieza la
ventana en F4 y F2; se usan los primeros 30 s de la region de desarrollo de
cada una (t_s de su propio minimo), ya que ninguna de las dos tiene un
transitorio de arranque que haya que saltar como en F0.

Uso (desde la raiz del repositorio):
    python src/v19_oe1_figuras_capitulo3.py
Salida:
    outputs/v3/figures/oe1/{oe1_f8_regimen_f0,oe1_f9_cajas,oe1_f10_termica,
        oe1_f11_acf_ejemplos}.{png,pdf}
    outputs/v3/tables/oe1/oe1_acf_regimenes_F0.csv
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.gridspec as gridspec
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D

from config_v3 import DATASET_V3_CSV, OUT_V3, OUT_V3_TABLES, PRED_COLS
from v15_oe1_analisis import C1, C2, C3, _primer_periodo, acf_curva, guardar, region_desarrollo
from v18_oe1_firmas import amplitud_causal, construir_regimen_f0

TAB = Path(OUT_V3_TABLES) / "oe1"


def _guardar_csv(df, nombre):
    ruta_csv = TAB / f"{nombre}.csv"
    df.to_csv(ruta_csv, index=False)
    print(f"Guardado: outputs/v3/tables/oe1/{nombre}.csv ({len(df)} filas)")
    return ruta_csv

plt.rcParams.update({
    "font.size": 9, "axes.labelsize": 9, "axes.titlesize": 9, "legend.fontsize": 7,
    "xtick.labelsize": 7, "ytick.labelsize": 7, "axes.spines.top": False,
    "axes.spines.right": False, "legend.frameon": False, "axes.titlelocation": "left",
    "savefig.dpi": 300, "savefig.bbox": "tight", "xtick.direction": "out", "ytick.direction": "out",
})
INV_E = 1 / np.e
G_BRECHA = 50


def _calcular_t_reg(dev_por_clase):
    """t_reg via src/v18_oe1_firmas.py (no se recalcula aqui)."""
    f0 = dev_por_clase["F0"].reset_index(drop=True).copy()
    amp = amplitud_causal(f0, ["Ia", "Ib"])
    f0["amp_Ia"], f0["amp_Ib"] = amp["Ia"], amp["Ib"]
    resumen, _, _ = construir_regimen_f0({"F0": f0})
    return float(resumen.loc[0, "t_reg_s"])


# ---------------------------------------------------------------------------
# Punto 13 - oe1_f8_regimen_f0
# ---------------------------------------------------------------------------

def figura_regimen_f0(dev_por_clase, t_reg):
    f0 = dev_por_clase["F0"]
    fig = plt.figure(figsize=(6.9, 5.0))
    gs = gridspec.GridSpec(2, 6, figure=fig, hspace=0.6, wspace=0.7)

    ax_ia = fig.add_subplot(gs[0, 0:3])
    ax_ib = fig.add_subplot(gs[0, 3:6])
    for ax, canal in [(ax_ia, "Ia"), (ax_ib, "Ib")]:
        ax.plot(f0["t_s"], f0[canal], color=C1, lw=0.5)
        ax.axvline(t_reg, color=C2, ls=":", lw=1.0)
        ax.text(t_reg, 0.97, "cambio de régimen", transform=ax.get_xaxis_transform(),
                 color=C2, fontsize=7, ha="right", va="top", rotation=90)
        ax.set_xlabel("t_s (s)", fontsize=7)
        ax.set_ylabel(canal, fontsize=7)
        ax.tick_params(labelsize=7)

    ax_f0r = fig.add_subplot(gs[1, 0:2])
    ax_f4 = fig.add_subplot(gs[1, 2:4], sharey=ax_f0r)
    ax_f2 = fig.add_subplot(gs[1, 4:6], sharey=ax_f0r)

    ventana_f0 = f0[(f0.t_s >= t_reg + 60) & (f0.t_s < t_reg + 90)]
    f4, f2 = dev_por_clase["F4"], dev_por_clase["F2"]
    t0_f4, t0_f2 = f4.t_s.min(), f2.t_s.min()
    ventana_f4 = f4[(f4.t_s >= t0_f4) & (f4.t_s < t0_f4 + 30)]
    ventana_f2 = f2[(f2.t_s >= t0_f2) & (f2.t_s < t0_f2 + 30)]

    for ax, ventana, titulo in [(ax_f0r, ventana_f0, "F0 en régimen"),
                                 (ax_f4, ventana_f4, "F4"),
                                 (ax_f2, ventana_f2, "F2")]:
        ax.plot(ventana["t_s"] - ventana["t_s"].iloc[0], ventana["Ia"], color=C1, lw=0.6)
        ax.set_title(titulo, fontsize=8)
        ax.set_xlabel("t_s (s), relativo a la ventana", fontsize=7)
        ax.tick_params(labelsize=7)
    ax_f0r.set_ylabel("Ia", fontsize=7)
    guardar(fig, "oe1_f8_regimen_f0")


# ---------------------------------------------------------------------------
# Punto 14 - oe1_f9_cajas
# ---------------------------------------------------------------------------

def figura_cajas(dev_por_clase, t_reg):
    canales_elec = ["Ia", "Ib", "IDC", "VDC", "VD"]
    canales_term = ["T1", "T2", "T3"]
    todos = canales_elec + canales_term
    categorias = ["F0\nantes", "F0\nrégimen"] + [f"F{i}" for i in range(1, 9)]

    f0 = dev_por_clase["F0"]
    f0_antes, f0_regimen = f0[f0.t_s < t_reg], f0[f0.t_s >= t_reg]

    fig = plt.figure(figsize=(6.9, 8.0))
    filas_gs = len(canales_elec) + 1 + len(canales_term)
    altura_filas = [1] * len(canales_elec) + [0.45] + [1] * len(canales_term)
    gs = gridspec.GridSpec(filas_gs, 1, height_ratios=altura_filas, hspace=0.25, figure=fig)
    idx_fila = list(range(len(canales_elec))) + list(range(len(canales_elec) + 1, filas_gs))

    axs, primero = [], None
    for fila, canal in zip(idx_fila, todos):
        ax = fig.add_subplot(gs[fila, 0], sharex=primero)
        primero = primero or ax
        datos = [f0_antes[canal].to_numpy(), f0_regimen[canal].to_numpy()]
        datos += [dev_por_clase[f"F{i}"][canal].to_numpy() for i in range(1, 9)]
        ax.boxplot(datos, showfliers=False, widths=0.6,
                   medianprops={"color": C1}, boxprops={"color": "#444444"})
        ax.set_ylabel(canal, fontsize=7)
        ax.tick_params(labelsize=7)
        if fila != idx_fila[-1]:
            ax.tick_params(labelbottom=False)
        axs.append(ax)

    axs[-1].set_xticks(range(1, len(categorias) + 1), categorias, fontsize=7)
    y_sep = (axs[len(canales_elec) - 1].get_position().y0 + axs[len(canales_elec)].get_position().y1) / 2
    fig.text(0.015, axs[0].get_position().y1 + 0.012, "Variables eléctricas", fontsize=8, fontweight="bold")
    fig.text(0.015, y_sep + 0.012, "Variables térmicas", fontsize=8, fontweight="bold")
    fig.supylabel("Cuentas ADC", fontsize=8)
    guardar(fig, "oe1_f9_cajas")


# ---------------------------------------------------------------------------
# Puntos 15 y 19 - oe1_f10_termica
# ---------------------------------------------------------------------------

def figura_termica(t5b):
    t5b = t5b.sort_values("hora_inicio").reset_index(drop=True)
    etiquetas = [f"{r.clase}\n{r.hora_inicio[:5]}" for r in t5b.itertuples()]
    x = np.arange(len(t5b))

    fig, axs = plt.subplots(4, 1, figsize=(6.9, 7.0), sharex=True)
    for ax, canal in zip(axs[:3], ["T1", "T2", "T3"]):
        ini, fin = t5b[f"{canal}_inicial"].to_numpy(), t5b[f"{canal}_final"].to_numpy()
        for xi, a, b in zip(x, ini, fin):
            ax.annotate("", xy=(xi, b), xytext=(xi, a),
                        arrowprops={"arrowstyle": "->", "color": C1, "lw": 1.0})
        ax.set_ylabel(canal, fontsize=7)
        ax.tick_params(labelsize=7)
        margen = 0.08 * (max(ini.max(), fin.max()) - min(ini.min(), fin.min()))
        ax.set_ylim(min(ini.min(), fin.min()) - margen, max(ini.max(), fin.max()) + margen)
    axs[0].set_xlim(-0.6, len(t5b) - 0.4)
    axs[0].text(0.01, 0.03, "NTC inverso: menos cuentas = más temperatura",
                transform=axs[0].transAxes, fontsize=7, color="#444444")

    ax4 = axs[3]
    cols_ini = ["T1_inicial", "T2_inicial", "T3_inicial"]
    cols_fin = ["T1_final", "T2_final", "T3_final"]
    rango_ini = t5b[cols_ini].max(axis=1) - t5b[cols_ini].min(axis=1)
    rango_fin = t5b[cols_fin].max(axis=1) - t5b[cols_fin].min(axis=1)
    ax4.scatter(x, rango_ini, facecolor="white", edgecolor=C1, s=18, zorder=2)
    ax4.scatter(x, rango_fin, facecolor=C1, edgecolor=C1, s=18, zorder=2)
    ax4.set_ylabel("Rango T1-T3", fontsize=7)
    ax4.tick_params(labelsize=7)

    axs[-1].set_xticks(x, etiquetas, fontsize=7)
    handles = [
        Line2D([], [], marker="o", ls="", mfc="white", mec="#444444", ms=4, label="Inicio"),
        Line2D([], [], marker="o", ls="", mfc="#444444", mec="#444444", ms=4, label="Fin"),
    ]
    fig.legend(handles=handles, loc="lower center", bbox_to_anchor=(0.5, -0.02), ncol=2, fontsize=7)
    guardar(fig, "oe1_f10_termica")


# ---------------------------------------------------------------------------
# Punto 20 - oe1_f11_acf_ejemplos y oe1_acf_regimenes_F0 (D-V3-056)
# ---------------------------------------------------------------------------

def _primer_cruce_1_e(rho, umbral=INV_E, limite=99):
    """Primer rezago (1-indexado) con |rho| < umbral, buscando SOLO antes
    del rezago 100 (indices 0..limite-1); NaN si no ocurre en ese rango.
    Distinto de `_primer_periodo` (que exige primero un minimo y luego un
    maximo significativos): aqui es solo el primer cruce hacia abajo del
    umbral de decorrelacion, sin exigir una forma de ciclo completo."""
    for i in range(min(limite, len(rho))):
        if not np.isnan(rho[i]) and abs(rho[i]) < umbral:
            return i + 1
    return np.nan


def construir_acf_regimenes_f0(f0_antes, f0_despues):
    """oe1_acf_regimenes_F0.csv: ACF de los 8 canales de F0, calculada POR
    SEPARADO para el regimen inicial (t < t_reg) y el regimen estable
    (t >= t_reg): n_filas, rho(50), primer rezago con |rho|<1/e (o NaN si
    no ocurre antes del rezago 100) y periodo aparente (solo Ia/Ib, via
    `_primer_periodo`, NaN para los demas canales)."""
    filas = []
    for nombre, g in [("inicial", f0_antes), ("estable", f0_despues)]:
        for canal in PRED_COLS:
            rho = acf_curva(g[canal].to_numpy(dtype=float), h_max=100)
            rho_50 = float(rho[49]) if not np.isnan(rho[49]) else np.nan
            periodo = _primer_periodo(rho) if canal in ("Ia", "Ib") else np.nan
            filas.append({
                "canal": canal, "regimen": nombre, "n_filas": len(g),
                "rho_50": round(rho_50, 4) if not np.isnan(rho_50) else np.nan,
                "primer_rezago_menor_1_e": _primer_cruce_1_e(rho),
                "periodo_aparente_muestras": round(periodo, 1) if not np.isnan(periodo) else np.nan,
            })
    df = pd.DataFrame(filas)
    assert len(df) == 2 * len(PRED_COLS), (
        f"oe1_acf_regimenes_F0 deberia tener {2 * len(PRED_COLS)} filas (8 canales x 2 regimenes), tiene {len(df)}"
    )
    return df


def figura_acf_ejemplos(dev_por_clase, f0_antes, f0_despues):
    """D-V3-056/058: dos paneles (corrientes: Ia; termicas: T1) con la
    misma escala vertical [-1, 1]; lineas +-1/e grises y punteadas, con su
    etiqueta en el borde derecho; en el panel de corrientes (NO en el de
    termicas, no aplica), una linea vertical por clase con el periodo
    aparente medido (primer maximo local de la ACF tras el primer cruce,
    `_primer_periodo`), anotada en muestras; y la ACF de Ia/T1 de F0
    separada por regimen (estilos distinguibles), ademas de la curva de F0
    completo ya existente (se conserva por continuidad con el resto del
    capitulo, que usa F0 sin separar por regimen; D-V3-056 pide anadir, no
    reemplazar, las curvas por regimen). D-V3-058 (legibilidad): la
    leyenda de las 5 curvas va DEBAJO de los dos paneles, en una sola fila
    compartida; las etiquetas de "brecha G = 50" y del periodo aparente se
    ponen en la parte inferior de cada panel (fuera del rango donde las
    curvas oscilan en h=36-50), para no cruzar ninguna curva. Como G=50 y el
    periodo agrupado F7/F4 (~45-46) quedan a solo ~4 muestras de distancia,
    sus etiquetas se escalonan en altura (brecha mas arriba) para que no se
    superpongan entre si."""
    clases = ["F0", "F4", "F7"]
    colores_cls = {"F0": C1, "F4": C2, "F7": C3}
    canales = ["Ia", "T1"]
    titulos = {"Ia": "Corrientes (Ia)", "T1": "Térmicas (T1)"}

    fig, axs = plt.subplots(1, 2, figsize=(6.9, 3.8))
    for ax, canal in zip(axs, canales):
        for clase in clases:
            rho = acf_curva(dev_por_clase[clase][canal].to_numpy(dtype=float), h_max=100)
            ax.plot(np.arange(1, 101), rho, color=colores_cls[clase], lw=1.0, label=clase)

        rho_ini = acf_curva(f0_antes[canal].to_numpy(dtype=float), h_max=100)
        rho_est = acf_curva(f0_despues[canal].to_numpy(dtype=float), h_max=100)
        ax.plot(np.arange(1, 101), rho_ini, color=C1, lw=0.8, ls="--", label="F0 (régimen inicial)")
        ax.plot(np.arange(1, 101), rho_est, color=C1, lw=0.8, ls="-.", label="F0 (régimen estable)")

        ax.axhline(INV_E, color="#999999", ls=":", lw=0.8)
        ax.axhline(-INV_E, color="#999999", ls=":", lw=0.8)
        ax.text(101, INV_E, "+1/e", color="#999999", fontsize=6, ha="left", va="center", clip_on=False)
        ax.text(101, -INV_E, "−1/e", color="#999999", fontsize=6, ha="left", va="center", clip_on=False)

        ax.axvline(G_BRECHA, color="#444444", ls=":", lw=0.8)
        ax.text(G_BRECHA, -0.55, f"brecha G = {G_BRECHA}", color="#444444", fontsize=6,
                ha="center", va="bottom", rotation=90, backgroundcolor="white", clip_on=False)

        if canal == "Ia":
            periodos = {}
            for clase in clases:
                rho = acf_curva(dev_por_clase[clase]["Ia"].to_numpy(dtype=float), h_max=100)
                p = _primer_periodo(rho)
                if not np.isnan(p):
                    periodos[clase] = int(p)
            # Periodos a <= 2 muestras entre si producen la misma linea
            # visual: se agrupan en una sola marca para no superponer texto.
            grupos = []
            for clase, p in sorted(periodos.items(), key=lambda kv: kv[1]):
                if grupos and abs(p - grupos[-1][1]) <= 2:
                    grupos[-1][0].append(clase)
                    grupos[-1][1] = int(round(np.mean([periodos[c] for c in grupos[-1][0]])))
                else:
                    grupos.append([[clase], p])
            for clases_grupo, p_centro in grupos:
                color = colores_cls[clases_grupo[0]] if len(clases_grupo) == 1 else "#333333"
                ax.axvline(p_centro, color=color, ls=":", lw=0.8)
                etiqueta = "/".join(clases_grupo) + "=" + ",".join(str(periodos[c]) for c in clases_grupo)
                ax.text(p_centro, -0.99, etiqueta, color=color, fontsize=6, ha="center", va="bottom",
                        rotation=90, backgroundcolor="white", clip_on=False)
            # En el panel de T1 NO se dibuja la linea vertical del periodo:
            # no aplica (el periodo aparente solo se mide en Ia/Ib).

        ax.set_ylim(-1, 1)
        ax.set_xlabel("Rezago h (muestras)", fontsize=7)
        ax.set_title(titulos[canal], fontsize=8)
        ax.tick_params(labelsize=7)
    axs[0].set_ylabel("ρ(h) (estimador sesgado)", fontsize=7)

    handles, labels = axs[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", bbox_to_anchor=(0.5, -0.08), ncol=5, fontsize=6.5)
    guardar(fig, "oe1_f11_acf_ejemplos")


def main():
    d = pd.read_csv(DATASET_V3_CSV)
    manifiesto = pd.read_csv(Path(OUT_V3) / "manifiesto_particiones.csv")
    t5b = pd.read_csv(Path(OUT_V3_TABLES) / "oe1" / "oe1_t5b_termica_por_corrida.csv")

    dev_por_clase, dev_ids = region_desarrollo(d, manifiesto)
    t_reg = _calcular_t_reg(dev_por_clase)
    assert round(t_reg, 1) == 111.4, f"t_reg deberia ser 111,4 s (D-V3-048), salio {t_reg:.3f}"
    f0 = dev_por_clase["F0"]
    f0_antes, f0_despues = f0[f0.t_s < t_reg], f0[f0.t_s >= t_reg]

    figura_regimen_f0(dev_por_clase, t_reg)
    figura_cajas(dev_por_clase, t_reg)
    figura_termica(t5b)
    figura_acf_ejemplos(dev_por_clase, f0_antes, f0_despues)

    acf_regimenes = construir_acf_regimenes_f0(f0_antes, f0_despues)
    _guardar_csv(acf_regimenes, "oe1_acf_regimenes_F0")

    print(f"V19 completo (t_reg = {t_reg:.3f} s).")


if __name__ == "__main__":
    main()
