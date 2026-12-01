"""
V4 PASO 4 - Regla de seleccion (protocolo_v3.md Sec. 5.3), aplicada
EXACTAMENTE como esta escrita sobre las 58 configuraciones de
v4_busqueda_completa.csv.

Interpretacion documentada (protocolo no lo precisa): "competidor
principal" = la mejor configuracion de una familia de modelo DISTINTA a la
elegida que tambien cumple la restriccion (asi se definio en REV-GM:
RandomForest/HistGradientBoosting como par candidato-competidor).
"""
import os
import json
import pandas as pd

from config_v3 import OUT_V3_TABLES

MARGEN_POR_DEFECTO = None  # se usa el std del lider, no un margen fijo


def aplicar_regla_seleccion(df, far_max=0.10, recall_min=0.95):
    df = df.copy()
    df["cumple_restriccion"] = (df["FAR_T1"] <= far_max) & (df["recall_falla_T1"] >= recall_min)
    universo = df[df["cumple_restriccion"]] if df["cumple_restriccion"].any() else df.copy()
    restriccion_cumplida = bool(df["cumple_restriccion"].any())
    ordenado = universo.sort_values("macro_f1_T3", ascending=False).reset_index(drop=True)

    campeon = ordenado.iloc[0]
    margen = float(campeon["std_macro_f1_T3"])
    for i in range(1, len(ordenado)):
        cand = ordenado.iloc[i]
        diff = cand["macro_f1_T3"] - campeon["macro_f1_T3"]
        if diff > margen:
            campeon = cand
            margen = float(campeon["std_macro_f1_T3"])
        elif diff >= -margen:  # empate
            if cand["FAR_T1"] < campeon["FAR_T1"]:
                campeon = cand
            elif cand["FAR_T1"] == campeon["FAR_T1"] and cand["fit_time_s"] < campeon["fit_time_s"]:
                campeon = cand
    return campeon, ordenado, restriccion_cumplida


def main():
    df = pd.read_csv(os.path.join(OUT_V3_TABLES, "v4_busqueda_completa.csv"))
    campeon, ordenado, restriccion_cumplida = aplicar_regla_seleccion(df)
    segundo_misma_familia = ordenado[ordenado["modelo"] != campeon["modelo"]]
    if len(segundo_misma_familia):
        competidor = segundo_misma_familia.sort_values("macro_f1_T3", ascending=False).iloc[0]
    else:
        competidor = ordenado.iloc[1]

    resumen = {
        "modelo_elegido": campeon["modelo"], "parametros_elegidos": campeon["parametros"],
        "macro_f1_T3_elegido": float(campeon["macro_f1_T3"]), "FAR_T1_elegido": float(campeon["FAR_T1"]),
        "recall_falla_T1_elegido": float(campeon["recall_falla_T1"]),
        "restriccion_cumplida_FAR10_recall95": restriccion_cumplida,
        "modelo_competidor": competidor["modelo"], "parametros_competidor": competidor["parametros"],
        "macro_f1_T3_competidor": float(competidor["macro_f1_T3"]),
    }
    with open(os.path.join(OUT_V3_TABLES, "v4_seleccion.json"), "w", encoding="utf-8") as f:
        json.dump(resumen, f, indent=2, ensure_ascii=False)
    ordenado.head(10).to_csv(os.path.join(OUT_V3_TABLES, "v4_seleccion_top10.csv"), index=False)

    print("Modelo elegido:", resumen["modelo_elegido"], resumen["parametros_elegidos"])
    print(f"  macro_f1_T3={resumen['macro_f1_T3_elegido']:.4f} FAR_T1={resumen['FAR_T1_elegido']:.4f} "
          f"recall_T1={resumen['recall_falla_T1_elegido']:.4f}")
    print("Restriccion (FAR<=10% y recall>=95%) cumplida:", restriccion_cumplida)
    print("Competidor principal:", resumen["modelo_competidor"], resumen["parametros_competidor"],
          f"macro_f1_T3={resumen['macro_f1_T3_competidor']:.4f}")
    print("\nGuardado: v4_seleccion.json, v4_seleccion_top10.csv")


if __name__ == "__main__":
    main()
