"""
F7 - Cierre, documentacion e informe

Este script NO reentrena ni reevalua ningun modelo: consolida, en forma
reproducible, los artefactos de cierre exigidos por Plan_Maestro_Ejecutar.md
F7 a partir de decisiones y resultados YA aprobados en ops/decision_log.md y
ops/test_results.md (F1-F6). No introduce ninguna metrica nueva ni toca
data/processed/dataset_split.csv ni el test final.

Decisiones F7 aplicadas (ver ops/decision_log.md, seccion F7):
  - D-F7-001: consolidacion de limitaciones y su efecto sobre las conclusiones.
  - D-F7-002: mapa objetivo-evidencia-resultado final (OE1-OE3).
  - D-F7-003: diagrama de arquitectura final del pipeline de diagnostico.

Outputs generados:
  outputs/tables/f7_limitations.csv
  outputs/tables/f7_objective_evidence_map.csv
  outputs/figures/f7_pipeline_architecture.png

Ejecucion: python src/close_f7.py
Requisito previo: F1-F6 completadas (G1, G2, G3 aprobados; test evaluado una
unica vez en F6, ver D-F6-001/D-F6-002).
"""

import os
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_TABLES = os.path.join(ROOT, "outputs", "tables")
OUT_FIGS = os.path.join(ROOT, "outputs", "figures")
os.makedirs(OUT_TABLES, exist_ok=True)
os.makedirs(OUT_FIGS, exist_ok=True)


def build_limitations_table():
    rows = [
        {
            "id": "L1",
            "limitacion": "Unidad experimental unica: cada clase F0-F8 proviene de una sola "
                           "corrida (n_corridas_independientes=1 para las 9 clases).",
            "evidencia": "outputs/tables/f4_experimental_unit.csv (D-F4-REV-002)",
            "efecto_sobre_conclusiones": "Las metricas se reportan como validacion temporal "
                                          "intra-corrida, nunca como generalizacion a nuevas "
                                          "realizaciones experimentales (D-F4-REV-001/006).",
        },
        {
            "id": "L2",
            "limitacion": "Alta autocorrelacion temporal (0.93-0.99 en clases de falla); N "
                           "efectivo AR(1) entre 2 y 24 observaciones independientes en train, "
                           "muy por debajo del N bruto reportado.",
            "evidencia": "outputs/tables/f4_temporal_dependence.csv (D-F4-REV-003)",
            "efecto_sobre_conclusiones": "El N bruto sobreestima la precision estadistica real; "
                                          "los intervalos de confianza por clase se interpretan "
                                          "con cautela, no como muestreo independiente.",
        },
        {
            "id": "L3",
            "limitacion": "Confound termico F6-F8: el modelo clasifica por nivel termico "
                           "absoluto (T1+T2+T3 = 0.80 de importancia; recall F6-F8 colapsa de "
                           "1.00 a 0.20-0.28 al remover las temperaturas), no por una firma "
                           "dinamica diferencial de la falla.",
            "evidencia": "outputs/tables/f5_feature_importance.csv, "
                         "outputs/tables/thermal_ablation.csv (D-F5-005, D-F6-004)",
            "efecto_sobre_conclusiones": "El claim de 'deteccion de falla' en F6-F8 se reformula "
                                          "como 'clasificacion por nivel termico de regimen "
                                          "permanente'; no se afirma deteccion de una dinamica "
                                          "de sobretemperatura ni deteccion temprana.",
        },
        {
            "id": "L4",
            "limitacion": "Calibracion ADC -> grados Celsius de los termistores no verificada "
                           "externamente; el dataset canonico mantiene cuentas ADC.",
            "evidencia": "ops/decision_log.md D-F2-002, D-F2-007b",
            "efecto_sobre_conclusiones": "No se reportan valores en grados Celsius ni claims "
                                          "fisicos cuantitativos en unidades de temperatura.",
        },
        {
            "id": "L5",
            "limitacion": "Instrumentacion: solo 2 de 3 fases de corriente medidas (Ia, Ib); la "
                           "fase C se infiere indirectamente.",
            "evidencia": "outputs/tables/top_confusions.csv (D-F6-006): F3->F4 en 31.7% de F3",
            "efecto_sobre_conclusiones": "Resolucion limitada para distinguir la rama exacta "
                                          "dentro de fallas OC/SC; la confusion F3<->F4 se "
                                          "declara como limitacion de instrumentacion, no como "
                                          "error de modelado corregible con mas datos.",
        },
        {
            "id": "L6",
            "limitacion": "Clase F4 con N efectivo de test bajo (68 muestras, <80).",
            "evidencia": "outputs/tables/split_sizes.csv, "
                         "outputs/tables/final_per_class_metrics.csv (D-F4-007, D-F6-003)",
            "efecto_sobre_conclusiones": "Su recall/F1 se reporta con intervalo de confianza "
                                          "Wilson; ninguna conclusion principal del trabajo "
                                          "depende exclusivamente del desempeno de F4.",
        },
        {
            "id": "L7",
            "limitacion": "Degradacion sustancial de desempeno ante ruido de medicion "
                           "(macro-F1 cae de 0.902 a 0.512 con 10% de ruido, sin reentrenar).",
            "evidencia": "outputs/tables/robustness_test.csv (D-F6-005)",
            "efecto_sobre_conclusiones": "No se afirma robustez del modelo ante sensores "
                                          "ruidosos o mal calibrados sin reentrenamiento.",
        },
        {
            "id": "L8",
            "limitacion": "No existen corridas independientes de entrenamiento; modulo VEX "
                           "(validacion externa) no activado.",
            "evidencia": "ops/decision_log.md D-F1-003",
            "efecto_sobre_conclusiones": "No se afirma generalizacion a otros bancos, a otros "
                                          "sistemas PMSM ni a nuevas realizaciones experimentales.",
        },
        {
            "id": "L9",
            "limitacion": "El dataset captura regimen permanente de cada condicion, no la "
                           "transicion normal->falla.",
            "evidencia": "ops/decision_log.md D-F1-007; Plan_Maestro_Ejecutar.md seccion 1.3",
            "efecto_sobre_conclusiones": "No se afirma deteccion temprana ni deteccion del "
                                          "inicio de una falla.",
        },
        {
            "id": "L10",
            "limitacion": "No se realizo busqueda de hiperparametros (grid/random search); se "
                           "compararon configuraciones fijas por tipo de modelo.",
            "evidencia": "ops/decision_log.md D-F5-002; ops/test_results.md T5",
            "efecto_sobre_conclusiones": "El desempeno reportado corresponde a configuraciones "
                                          "razonables fijas, no al optimo alcanzable; no se "
                                          "afirma desempeno maximo posible del algoritmo.",
        },
    ]
    df = pd.DataFrame(rows)
    path = os.path.join(OUT_TABLES, "f7_limitations.csv")
    df.to_csv(path, index=False)
    print(f"Tabla guardada: {os.path.relpath(path, ROOT)} ({len(df)} limitaciones)")
    return df


def build_objective_evidence_map():
    rows = [
        {
            "objetivo_id": "OE1",
            "objetivo_desc": "Especificar variables, condiciones y criterios de diagnostico F0-F8",
            "fases": "F1-F3",
            "evidencia_clave": "Inventario y taxonomia (D-F2-001); diccionario de 8 "
                                "predictores validado (D-F2-002/003); dataset canonico "
                                "reproducible de 10 875 filas (D-F3-005); diagnostico de "
                                "confound F6-F8 con AUC>=0.998 (QA-F2-01)",
            "resultado_final": "Dataset canonico regenerable desde raw con predictores "
                                "Nivel 1 (Ia, Ib, VDC, IDC, T1, T2, T3, VD) + Temp_Diff_Max; "
                                "taxonomia F0-F8 trazable a componente y tipo de falla",
            "limitaciones_asociadas": "L3, L4",
        },
        {
            "objetivo_id": "OE2",
            "objetivo_desc": "Implementar algoritmo de aprendizaje automatico para "
                              "clasificacion de fallas",
            "fases": "F4-F5",
            "evidencia_clave": "Split temporal bloqueado 60/20/20 sin fuga (T3-T5 PASS); "
                                "baseline fisico y supervisado simple (D-F5-001/002); "
                                "HistGradientBoosting seleccionado en validation "
                                "(macro-F1=0.984, D-F5-004) sin abrir test",
            "resultado_final": "Modelo candidato HistGradientBoosting congelado "
                                "(outputs/models/HistGradientBoosting.joblib); ML mejora "
                                "sustancialmente sobre baseline fisico (macro-F1 0.222->0.984 "
                                "en validation) y sobre baseline supervisado simple (0.899)",
            "limitaciones_asociadas": "L1, L2, L10",
        },
        {
            "objetivo_id": "OE3",
            "objetivo_desc": "Evaluar desempeno binario y multiclase del modelo candidato "
                              "seleccionado",
            "fases": "F6-F7",
            "evidencia_clave": "Test abierto una unica vez (D-F6-001/002): macro-F1=0.902, "
                                "recall_falla=0.9985; ablacion termica (D-F6-004); robustez a "
                                "ruido (D-F6-005); confusiones explicadas fisicamente "
                                "(D-F6-006); matriz de claims completa (T8 PASS)",
            "resultado_final": "Desempeno binario y multiclase cuantificado para las 9 clases, "
                                "con limitaciones explicitas y claims ajustados a la evidencia "
                                "disponible; Gate G4 aprobado",
            "limitaciones_asociadas": "L1, L2, L3, L5, L6, L7, L8, L9",
        },
    ]
    df = pd.DataFrame(rows)
    path = os.path.join(OUT_TABLES, "f7_objective_evidence_map.csv")
    df.to_csv(path, index=False)
    print(f"Tabla guardada: {os.path.relpath(path, ROOT)} ({len(df)} objetivos)")
    return df


def make_pipeline_architecture_figure():
    fig, ax = plt.subplots(figsize=(10, 13))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 15.5)
    ax.axis("off")

    box_style = dict(boxstyle="round,pad=0.12", linewidth=1.3)

    def box(cx, cy, w, h, text, facecolor, fontsize=9, fontweight="normal"):
        x, y = cx - w / 2, cy - h / 2
        patch = FancyBboxPatch((x, y), w, h, facecolor=facecolor,
                                edgecolor="#333333", **box_style)
        ax.add_patch(patch)
        ax.text(cx, cy, text, ha="center", va="center",
                 fontsize=fontsize, fontweight=fontweight)
        return {"top": (cx, y + h), "bottom": (cx, y),
                "left": (x, cy), "right": (x + w, cy), "cx": cx, "cy": cy}

    def arrow(p_from, p_to, label=None, label_dx=0.25):
        a = FancyArrowPatch(p_from, p_to, arrowstyle="-|>", mutation_scale=13,
                             color="#333333", linewidth=1.1,
                             connectionstyle="arc3,rad=0.0")
        ax.add_patch(a)
        if label:
            mx, my = (p_from[0] + p_to[0]) / 2, (p_from[1] + p_to[1]) / 2
            ax.text(mx + label_dx, my, label, fontsize=7.2, color="#555555",
                     style="italic", ha="left", va="center")

    # Columna F1-F4 (flujo vertical, arriba hacia abajo)
    raw = box(5, 14.6, 4.2, 1.0, "raw_data/  (solo lectura)\nF0-F8, 9 archivos", "#E8E8E8")
    build = box(5, 13.0, 4.2, 1.0, "build_dataset.py  (F3)", "#CFE2F3")
    canon = box(5, 11.4, 4.2, 1.0, "dataset_canonical.csv\n10 875 filas, 0 nulos/infinitos", "#D9EAD3")
    split = box(5, 9.7, 5.2, 1.1, "train_models.py — split temporal\n60/20/20 + antifuga  (F4, D-F4-001..008)", "#CFE2F3")

    arrow(raw["bottom"], build["top"])
    arrow(build["bottom"], canon["top"])
    arrow(canon["bottom"], split["top"])

    # F5: tres ramas de modelado, lado a lado
    base = box(1.7, 7.6, 2.9, 1.3, "Baselines (F5)\nfisico + Log. Reg.\n(D-F5-001/002)", "#FCE5CD")
    cand = box(5.0, 7.6, 2.9, 1.3, "Candidatos (F5)\nRandomForest / HGB\n(D-F5-002)", "#FCE5CD")
    oneclass = box(8.3, 7.6, 2.9, 1.3, "One-class (F5 Rama B)\nIsoForest/OCSVM/PCA\nsolo F0-train", "#FCE5CD")

    arrow(split["bottom"], base["top"], "validation", -1.6)
    arrow(split["bottom"], cand["top"])
    arrow(split["bottom"], oneclass["top"], "validation (F0-train)", 0.15)

    # Modelo final congelado
    frozen = box(5.0, 5.7, 4.6, 1.1, "Modelo congelado: HistGradientBoosting\n(D-F6-001)", "#F4CCCC", fontweight="bold")
    arrow(cand["bottom"], frozen["top"], "seleccionado por\nmacro-F1 en validation\n(D-F5-004)", 0.2)

    # F6: evaluacion sobre test (apertura unica)
    evaluate = box(5.0, 4.0, 4.6, 1.1, "evaluate_models.py\ntest — apertura unica  (F6, D-F6-002)", "#CFE2F3")
    arrow(frozen["bottom"], evaluate["top"], "test (D-F6-001)", 0.2)

    # Figuras y tablas finales
    figs_tables = box(5.0, 2.3, 4.6, 1.1, "outputs/tables/  +  outputs/figures/\n(make_figures.py, F6)", "#D9EAD3")
    arrow(evaluate["bottom"], figs_tables["top"], "metricas, ablacion,\nrobustez, confusiones", 0.2)

    # Cierre F7
    closure = box(5.0, 0.6, 6.6, 1.1,
                   "Cierre F7: limitaciones + mapa objetivo-evidencia\n+ Gate G4  (ops/decision_log.md)",
                   "#FFF2CC", fontweight="bold")
    arrow(figs_tables["bottom"], closure["top"])

    ax.text(5, 15.2, "Arquitectura final del pipeline de diagnostico PMSM (F1-F7)",
             fontsize=13, fontweight="bold", ha="center")

    plt.tight_layout()
    path = os.path.join(OUT_FIGS, "f7_pipeline_architecture.png")
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"Figura guardada: {os.path.relpath(path, ROOT)}")


def main():
    build_limitations_table()
    build_objective_evidence_map()
    make_pipeline_architecture_figure()
    print("F7 - close_f7.py completado (consolidacion de cierre, sin reentrenar ni reabrir test).")


if __name__ == "__main__":
    main()
