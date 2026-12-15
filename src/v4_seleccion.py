"""
V4 PASO 4 - Regla de seleccion (protocolo_v3.md Sec. 5.3).

D-V3-022 (correccion, 2026-12-01): la version anterior (D-V3-017) aplicaba
una CASCADA de desempates sobre las ~27-53 configuraciones que cumplian la
restriccion, actualizando el campeon y el margen en cada paso. El texto del
protocolo no dice eso: "Entre las configuraciones que cumplen la
restriccion gana la de mayor macro-F1. Si la diferencia CON LA SEGUNDA es
menor que la desviacion estandar entre pliegues del lider, se consideran
equivalentes y se prefiere la de menor FAR; si persiste el empate, la de
menor tiempo de entrenamiento." Es una comparacion LIDER CONTRA SEGUNDA
unicamente (dos configuraciones), no una banda sobre todo el universo. Se
corrige aqui, ANTES de abrir el bloque de prueba (V5 no se ha ejecutado).

Interpretacion documentada (protocolo no lo precisa): "competidor
principal" = la mejor configuracion de una familia de modelo DISTINTA a la
elegida que tambien cumple la restriccion (asi se definio en REV-GM:
RandomForest/HistGradientBoosting como par candidato-competidor).

D-V3-059 (bis, 2026-12-15): el ULTIMO desempate de aplicar_regla_seleccion
(antes "si persiste el empate, la de menor tiempo de entrenamiento") se
sustituye por "la de menor complejidad" (columna "complejidad" de
v4_busqueda_completa.csv, calculada en v4_busqueda.py). El tiempo de
ajuste (fit_time_s) NO es reproducible entre maquinas -- depende de
hardware y carga del sistema, no del modelo -- por lo que no es un
criterio de decision valido para una regla que debe dar el mismo resultado
en cualquier entorno. La complejidad (hojas/coeficientes/vectores de
soporte) conserva la intencion original del desempate: preferir, entre
configuraciones ya empatadas en macro-F1(T3) y FAR, la mas simple.
_regla_banda_descriptiva() NO se toca: reproduce intencionalmente la
interpretacion ANTERIOR (D-V3-017) solo para el log, y ya no decide nada.
"""
import os
import json
import pandas as pd

from config_v3 import OUT_V3_TABLES


def aplicar_regla_seleccion(df, far_max=0.10, recall_min=0.95):
    """D-V3-022: comparacion UNICAMENTE entre el lider (mayor macro-F1(T3))
    y la segunda configuracion (la siguiente en macro-F1(T3)), nunca una
    cascada sobre todo el universo."""
    df = df.copy()
    df["cumple_restriccion"] = (df["FAR_T1"] <= far_max) & (df["recall_falla_T1"] >= recall_min)
    universo = df[df["cumple_restriccion"]] if df["cumple_restriccion"].any() else df.copy()
    restriccion_cumplida = bool(df["cumple_restriccion"].any())
    ordenado = universo.sort_values("macro_f1_T3", ascending=False).reset_index(drop=True)

    lider = ordenado.iloc[0]
    campeon = lider
    if len(ordenado) > 1:
        segunda = ordenado.iloc[1]
        margen = float(lider["std_macro_f1_T3"])
        diff = float(lider["macro_f1_T3"] - segunda["macro_f1_T3"])
        if diff < margen:  # equivalentes: decide FAR, luego complejidad (D-V3-059 bis)
            if segunda["FAR_T1"] < lider["FAR_T1"]:
                campeon = segunda
            elif segunda["FAR_T1"] == lider["FAR_T1"] and segunda["complejidad"] < lider["complejidad"]:
                campeon = segunda
    return campeon, ordenado, restriccion_cumplida


def _regla_banda_descriptiva(ordenado):
    """Solo para comparacion descriptiva en el log (D-V3-022): reproduce la
    interpretacion ANTERIOR (cascada/banda sobre todo el universo), que ya
    no se usa para decidir. No se usa su resultado en ningun lado mas."""
    campeon = ordenado.iloc[0]
    margen = float(campeon["std_macro_f1_T3"])
    for i in range(1, len(ordenado)):
        cand = ordenado.iloc[i]
        diff = cand["macro_f1_T3"] - campeon["macro_f1_T3"]
        if diff > margen:
            campeon = cand
            margen = float(campeon["std_macro_f1_T3"])
        elif diff >= -margen:
            if cand["FAR_T1"] < campeon["FAR_T1"]:
                campeon = cand
            elif cand["FAR_T1"] == campeon["FAR_T1"] and cand["fit_time_s"] < campeon["fit_time_s"]:
                campeon = cand
    return campeon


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

    campeon_banda = _regla_banda_descriptiva(ordenado)
    print(f"\n(Descriptivo, D-V3-022 -- NO se usa para decidir) Bajo la interpretacion de banda "
          f"anterior (D-V3-017), el elegido habria sido: {campeon_banda['modelo']} "
          f"{campeon_banda['parametros']} (macro_f1_T3={campeon_banda['macro_f1_T3']:.4f}, "
          f"FAR_T1={campeon_banda['FAR_T1']:.4f})")
    print("\nGuardado: v4_seleccion.json, v4_seleccion_top10.csv")


if __name__ == "__main__":
    main()
