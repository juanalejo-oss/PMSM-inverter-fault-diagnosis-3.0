"""
V10 - Reproducibilidad y cierre (alcance acordado con el autor): manifiesto
de hashes de outputs/v3/, y exportacion a LaTeX (coma decimal, 3 decimales,
booktabs) de las tablas principales de V4-V9. No reentrena ni reevalua
nada; solo lee los CSV/JSON ya generados.

Outputs:
  outputs/v3/tables/v10_manifiesto_resultados.csv
  outputs/v3/latex/{nombre}.tex
"""

import os
import hashlib
import pandas as pd

from config_v3 import OUT_V3, OUT_V3_TABLES

OUT_LATEX = os.path.join(OUT_V3, "latex")
os.makedirs(OUT_LATEX, exist_ok=True)

TABLAS_LATEX = [
    ("v4_modelos_hashes", "Hashes SHA-256 de los modelos congelados (D-V3-023)"),
    ("v5_resumen_global", "Resumen global de métricas, validación-pliegue3 y prueba (V5)"),
    ("v5_metricas_t1", "Métricas de la tarea T1 (detección F0 vs. falla), validación-pliegue3 y prueba (V5)"),
    ("v6_ablacion", "Ablación de conjuntos de variables, las 5 tareas (V6)"),
    ("v7_comparacion_T1", "Comparación T1: modelos supervisados vs. detectores de una clase (V7)"),
    ("v8_politicas", "Políticas P1/P2, umbrales y métricas, validación-pliegue3 y prueba (V8)"),
    ("v9_perturbaciones", "Sensibilidad a perturbaciones sintéticas, resumen por escenario y nivel (V9)"),
]


def _sha256_archivo(ruta):
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for bloque in iter(lambda: f.read(1 << 20), b""):
            h.update(bloque)
    return h.hexdigest()


def construir_manifiesto_resultados():
    filas = []
    for raiz, _, archivos in os.walk(OUT_V3):
        for nombre in sorted(archivos):
            ruta = os.path.join(raiz, nombre)
            ruta_rel = os.path.relpath(ruta, OUT_V3).replace("\\", "/")
            filas.append({
                "archivo": ruta_rel, "sha256": _sha256_archivo(ruta),
                "tamano_bytes": os.path.getsize(ruta),
            })
    df = pd.DataFrame(filas).sort_values("archivo")
    ruta_out = os.path.join(OUT_V3_TABLES, "v10_manifiesto_resultados.csv")
    df.to_csv(ruta_out, index=False)
    print(f"Guardado: v10_manifiesto_resultados.csv ({len(df)} archivos de outputs/v3/ hasheados)")
    return df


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


def df_a_booktabs(df, caption, label):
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


def exportar_latex():
    exportadas = 0
    for nombre, caption in TABLAS_LATEX:
        ruta_csv = os.path.join(OUT_V3_TABLES, f"{nombre}.csv")
        if not os.path.exists(ruta_csv):
            print(f"  AVISO: {nombre}.csv no existe, se omite.")
            continue
        df = pd.read_csv(ruta_csv)
        tex = df_a_booktabs(df, caption=caption, label=f"tab:v3:{nombre}")
        ruta_out = os.path.join(OUT_LATEX, f"{nombre}.tex")
        with open(ruta_out, "w", encoding="utf-8") as f:
            f.write(tex + "\n")
        print(f"  Exportado: outputs/v3/latex/{nombre}.tex ({len(df)} filas)")
        exportadas += 1
    print(f"\nTotal tablas exportadas a LaTeX: {exportadas}/{len(TABLAS_LATEX)}")


def main():
    exportar_latex()
    construir_manifiesto_resultados()  # despues del LaTeX, para incluir esos .tex en el manifiesto


if __name__ == "__main__":
    main()
