"""
REV-GM (pasos finales): exporta a LaTeX, con estilo booktabs y coma decimal,
las tablas principales afectadas por los CAMBIO 1-5 de la revision del
director, para pegarlas directamente en el manuscrito de Overleaf.

No usa pandas.DataFrame.to_latex() (en esta instalacion de pandas 3.0
requiere jinja2, no disponible): genera manualmente un .tex equivalente
con \\toprule/\\midrule/\\bottomrule.

Outputs generados: outputs/latex/{nombre}.tex, uno por tabla en TABLES.
Ejecucion: python src/export_latex.py
Requisito previo: train_models.py y evaluate_models.py ya ejecutados.
"""

import os
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_TABLES = os.path.join(ROOT, "outputs", "tables")
OUT_LATEX = os.path.join(ROOT, "outputs", "latex")
os.makedirs(OUT_LATEX, exist_ok=True)

TABLES = [
    "validation_comparison", "final_test_comparison", "final_per_class_metrics",
    "thermal_ablation", "robustness_test", "top_confusions",
    "f4_split_sensitivity", "split_sizes",
]


def _escape(value):
    s = str(value)
    for a, b in [("\\", r"\textbackslash{}"), ("_", r"\_"), ("%", r"\%"), ("&", r"\&"), ("#", r"\#")]:
        s = s.replace(a, b)
    return s


def _format_cell(value):
    if isinstance(value, float):
        if pd.isna(value):
            return ""
        return f"{value:.4f}".replace(".", ",")
    return _escape(value)


def df_to_booktabs(df, caption, label):
    n_cols = len(df.columns)
    lines = [
        r"\begin{table}[htbp]", r"\centering",
        f"\\caption{{{_escape(caption)}}}", f"\\label{{{label}}}",
        f"\\begin{{tabular}}{{{'l' * n_cols}}}", r"\toprule",
        " & ".join(_escape(c) for c in df.columns) + r" \\",
        r"\midrule",
    ]
    for _, row in df.iterrows():
        lines.append(" & ".join(_format_cell(v) for v in row) + r" \\")
    lines += [r"\bottomrule", r"\end{tabular}", r"\end{table}"]
    return "\n".join(lines)


def main():
    for name in TABLES:
        csv_path = os.path.join(OUT_TABLES, f"{name}.csv")
        if not os.path.exists(csv_path):
            print(f"  AVISO: {name}.csv no existe, se omite.")
            continue
        df = pd.read_csv(csv_path)
        tex = df_to_booktabs(df, caption=name.replace("_", " "), label=f"tab:{name}")
        out_path = os.path.join(OUT_LATEX, f"{name}.tex")
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(tex + "\n")
        print(f"  Exportado: outputs/latex/{name}.tex")


if __name__ == "__main__":
    main()
