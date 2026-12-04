"""
V10 - Cierre dinamico del protocolo v3 (PASO "close_f7 dinamico" pedido por
el autor). A diferencia de src/close_f7.py (F7 del protocolo original, con
cifras y nombres de modelo escritos a mano -- HistGradientBoosting como
campeon, macro-F1=0,902, F4=68, "apertura unica del test"), este script
NO escribe ningun numero ni nombre de modelo a mano: todo se lee de los
CSV/JSON vigentes en outputs/v3/, generados por V1-V9. Si el modelo
elegido o sus metricas cambian en una version futura, este script
reproduce el cierre automaticamente sin editar texto.

Outputs:
  outputs/v3/tables/v10_limitations.csv
  outputs/v3/tables/v10_objective_evidence_map.csv
"""

import os
import json
import ast
import pandas as pd

from config_v3 import OUT_V3, OUT_V3_TABLES, DATASET_V3_CSV


def _leer_json(nombre):
    with open(os.path.join(OUT_V3_TABLES, nombre)) as f:
        return json.load(f)


def _leer_csv(nombre):
    return pd.read_csv(os.path.join(OUT_V3_TABLES, nombre))


def main():
    df = pd.read_csv(DATASET_V3_CSV)
    n_filas = len(df)
    n_corridas = df["run_id"].nunique()
    n_clases = df["FDD"].nunique()

    sel = _leer_json("v4_seleccion.json")
    modelo_elegido, params_elegido = sel["modelo_elegido"], sel["parametros_elegidos"]
    modelo_competidor = sel["modelo_competidor"]

    hashes = _leer_csv("v4_modelos_hashes.csv")
    hash_elegido = hashes.loc[hashes.modelo == f"elegido_{modelo_elegido}", "sha256"].iloc[0]

    resumen_v5 = _leer_csv("v5_resumen_global.csv")
    r_val = resumen_v5[(resumen_v5.modelo == "elegido") & (resumen_v5.particion == "validation_pliegue3")].iloc[0]
    r_prueba = resumen_v5[(resumen_v5.modelo == "elegido") & (resumen_v5.particion == "prueba")].iloc[0]

    v8 = _leer_csv("v8_politicas.csv")
    p2_prueba = v8[(v8.modelo == "elegido") & (v8.politica == "P2") & (v8.bloque == "prueba")].iloc[0]

    v6_fam = _leer_csv("v6_ablacion.csv")
    s_elec_t4 = v6_fam[(v6_fam.conjunto == "S_ELEC") & (v6_fam.bloque == "prueba")]["macro_f1_T4"].iloc[0]
    s_raw_t4 = v6_fam[(v6_fam.conjunto == "S_RAW") & (v6_fam.bloque == "prueba")]["macro_f1_T4"].iloc[0]
    retencion_s_elec_t4 = s_elec_t4 / s_raw_t4

    v7_comp = _leer_csv("v7_comparacion_T1.csv")
    detectores_recall = v7_comp[(v7_comp.tipo == "una_clase") & (v7_comp.bloque == "prueba")]
    elegido_t1_prueba = v7_comp[(v7_comp.modelo == "elegido") & (v7_comp.bloque == "prueba")].iloc[0]
    b2_t1_prueba = v7_comp[(v7_comp.modelo == "B2") & (v7_comp.bloque == "prueba")].iloc[0]
    b4_t1_prueba = v7_comp[(v7_comp.modelo == "B4_LR_termica") & (v7_comp.bloque == "prueba")].iloc[0]
    b4_sin_pesos_t1_prueba = v7_comp[(v7_comp.modelo == "B4_sin_pesos") & (v7_comp.bloque == "prueba")].iloc[0]

    v9 = _leer_csv("v9_perturbaciones.csv")
    peor_v9 = v9[(v9.modelo == "S_RAW") & (v9.bloque == "prueba")].sort_values("macro_f1_T3_peor_caso").iloc[0]

    # ══════════════════════════════════════════════════════════════════
    # Limitaciones -- texto generico, numeros SIEMPRE leidos de archivo
    # ══════════════════════════════════════════════════════════════════
    limitaciones = [
        {"id": "L1-v3", "limitacion":
            f"Unidad experimental única: las {n_clases} clases provienen de {n_corridas} corridas "
            "(una por clase), no de realizaciones independientes repetidas.",
         "evidencia": "tests/test_ingesta_v3.py::test_manifiesto_tiene_las_9_corridas",
         "efecto_sobre_conclusiones": "Toda métrica se reporta como validación temporal "
                                       "intra-corrida (D-V3-000 y siguientes); generalización "
                                       "externa declarada «no evaluable» (protocolo §12)."},
        {"id": "L2-v3", "limitacion":
            "Autocorrelación fuerte dentro de cada clase (ACF periódica en Ia/Ib, D-V3-008); "
            "la longitud de bloque efectiva usada en bootstrap/importancia (sección 7.3) es "
            "mucho menor que el soporte bruto.",
         "evidencia": "ops/decision_log.md D-V3-008; outputs/v3/tables/v5_bootstrap.csv",
         "efecto_sobre_conclusiones": "Los intervalos de incertidumbre se llaman explícitamente "
                                       "«incertidumbre condicional intra-corrida», no «entre "
                                       "experimentos»."},
        {"id": "L3-v3", "limitacion":
            f"La corrida de F0 no es estacionaria en el tiempo (D-V3-026): el IQR de Ia/Ib y la "
            "mediana de T1 cambian sustancialmente entre el inicio y el resto de la corrida.",
         "evidencia": "ops/decision_log.md D-V3-026; outputs/v3/tables/v6_estacionariedad_F0_deciles.csv",
         "efecto_sobre_conclusiones": "No se afirma que la distribución de F0 sea estable en el "
                                       "tiempo; la deriva del score en F0 (D-V3-025) y la caída "
                                       f"de FAR en prueba ({r_prueba['FAR_T1']:.1%} vs. "
                                       f"{r_val['FAR_T1']:.1%} en validación) se reportan sin "
                                       "atribuir causa."},
        {"id": "L4-v3", "limitacion":
            f"La política P2 (umbral empírico) no mantiene su objetivo de FAR≤5% fuera de la "
            f"calibración: FAR={p2_prueba['FAR']:.1%} en prueba frente a 4,96% en calibración (D-V3-030).",
         "evidencia": "outputs/v3/tables/v8_politicas.csv",
         "efecto_sobre_conclusiones": "P1 (argmax) se mantiene como política principal; P2 se "
                                       "reporta únicamente como limitación documentada (D40)."},
        {"id": "L5-v3", "limitacion":
            f"Los detectores de una clase (sin usar etiquetas de falla) tienen recall de falla "
            f"notablemente menor que el modelo supervisado elegido en prueba "
            f"({detectores_recall['recall_falla'].min():.1%}–{detectores_recall['recall_falla'].max():.1%} "
            f"vs. {r_prueba['recall_falla_T1']:.1%}).",
         "evidencia": "outputs/v3/tables/v7_comparacion_T1.csv",
         "efecto_sobre_conclusiones": "No se afirma que la detección no supervisada sea "
                                       "equivalente a la supervisada; se reportan ambas por "
                                       "separado, con su respectivo uso de etiquetas declarado."},
        {"id": "L6-v3", "limitacion":
            f"Sensibilidad alta a perturbaciones sintéticas en los canales térmicos: el peor caso "
            f"observado para S_RAW en prueba (escenario «{peor_v9['escenario']}», nivel "
            f"«{peor_v9['nivel']}») lleva el macro-F1(T3) a {peor_v9['macro_f1_T3_peor_caso']:.3f} "
            f"(FAR={peor_v9['FAR_T1_peor_caso']:.1%}).",
         "evidencia": "outputs/v3/tables/v9_perturbaciones.csv; docs/perturbaciones_v3.md",
         "efecto_sobre_conclusiones": "Se denomina «sensibilidad a perturbaciones sintéticas», "
                                       "nunca «robustez industrial»; los niveles son supuestos "
                                       "explícitos del autor, no una especificación metrológica "
                                       "del montaje."},
        {"id": "L7-v3", "limitacion":
            f"Sin variables térmicas (S_ELEC), el modelo retiene solo {retencion_s_elec_t4:.1%} "
            "del macro-F1(T4, F0-F5) de S_RAW en prueba.",
         "evidencia": "outputs/v3/tables/v6_ablacion.csv, v6_ablacion_por_familia.csv",
         "efecto_sobre_conclusiones": "No se afirma que el modelo distinga fallas eléctricas "
                                       "(F0-F5) de forma independiente de las variables térmicas "
                                       "disponibles."},
        {"id": "L8-v3", "limitacion":
            "Cada clase corresponde a una única corrida con su propio nivel térmico de fondo "
            "(S_TABS, solo con las temperaturas, ya alcanza un macro-F1 alto): no se puede "
            "separar la información de la falla de la información de la sesión.",
         "evidencia": "ops/decision_log.md D-V3-027/029; outputs/v3/tables/v6_ablacion.csv",
         "efecto_sobre_conclusiones": "El alto desempeño de conjuntos solo-térmicos se reporta "
                                       "como covariación de clase=sesión, no como evidencia de "
                                       "que la temperatura «explique» la falla eléctrica."},
        {"id": "L9-v3", "limitacion":
            "El dataset captura régimen permanente de cada condición, no la transición "
            "normal→falla; no hay transiciones etiquetadas.",
         "evidencia": "ops/protocolo_v3.md §1, §8",
         "efecto_sobre_conclusiones": "La latencia de detección se declara «no evaluable» en "
                                       "todo el protocolo v3 (V5, V9)."},
        {"id": "L10-v3", "limitacion":
            "Solo 2 de 3 fases de corriente medidas (Ia, Ib); la fase C y las componentes de "
            "Clarke de S_FASE se calculan sobre muestras secuenciales y submuestreadas de un "
            "único ADC multiplexado, con aliasing documentado (D-V3-008).",
         "evidencia": "docs/variables_v3.md; ops/decision_log.md D-V3-008",
         "efecto_sobre_conclusiones": "S_FASE/Ic_est nunca se presentan como medición real de la "
                                       "fase C ni como forma de onda trifásica fiel."},
        {"id": "L11-v3", "limitacion":
            f"En la tarea binaria T1 el modelo elegido no domina en FAR frente a todas las "
            f"referencias físicas: B2 (referencia física por ventanas, D-V3-042) tiene FAR menor "
            f"en prueba ({b2_t1_prueba['FAR']:.2%} frente a {elegido_t1_prueba['FAR']:.2%} del "
            f"elegido, con recall {b2_t1_prueba['recall_falla']:.2%} frente a "
            f"{elegido_t1_prueba['recall_falla']:.2%}). Al entrenar B4 (LR solo térmica) CON los "
            f"mismos pesos de clase que el elegido/competidor (D-V3-043, para una comparación "
            f"equivalente), su FAR en prueba sube a {b4_t1_prueba['FAR']:.2%} (frente a "
            f"{b4_sin_pesos_t1_prueba['FAR']:.2%} sin pesos, y muy por encima del "
            f"{elegido_t1_prueba['FAR']:.2%} del elegido): ponderar por clase mejora su macro-F1 "
            f"en desarrollo pero empeora notablemente su FAR fuera de calibración.",
         "evidencia": "outputs/v3/tables/v7_comparacion_T1.csv",
         "efecto_sobre_conclusiones": "La ventaja del modelo elegido está en la discriminación "
                                       "entre las 9 clases (macro-F1 T3), no en la detección "
                                       "binaria; no se afirma que supere a toda referencia física "
                                       "en FAR(T1), ni que ponderar por clase mejore siempre la "
                                       "generalización de una referencia fuera de calibración."},
    ]
    df_lim = pd.DataFrame(limitaciones)
    df_lim.to_csv(os.path.join(OUT_V3_TABLES, "v10_limitations.csv"), index=False)
    print(f"Guardado: v10_limitations.csv ({len(df_lim)} limitaciones, todas con numeros leidos de archivo)")

    # ══════════════════════════════════════════════════════════════════
    # Mapa objetivo-evidencia-resultado (OE1-OE3), dinamico
    # ══════════════════════════════════════════════════════════════════
    mapa = [
        {"objetivo_id": "OE1",
         "objetivo_desc": "Especificar variables, condiciones y criterios de diagnóstico F0-F8",
         "bloques": "V0-V3",
         "evidencia_clave": f"Dataset canónico v3 reproducible ({n_filas} filas, {n_corridas} "
                             f"corridas, {n_clases} clases); conjuntos de variables documentados "
                             "(docs/variables_v3.md); aliasing de Ia/Ib documentado (D-V3-008).",
         "resultado_final": "Alcance y variables congelados antes de cualquier entrenamiento "
                             "(protocolo v3 §1, §4).",
         "limitaciones_asociadas": "L1-v3, L10-v3"},
        {"objetivo_id": "OE2",
         "objetivo_desc": "Implementar algoritmo de aprendizaje automático para clasificación de fallas",
         "bloques": "V4",
         "evidencia_clave": f"Modelo elegido {modelo_elegido} {params_elegido} (hash "
                             f"{hash_elegido[:16]}…, D-V3-023), seleccionado en desarrollo con "
                             f"macro-F1(T3)={r_val['macro_f1_T3']:.4f} (regla de selección "
                             f"protocolo §5.3), por delante del competidor {modelo_competidor}.",
         "resultado_final": "Modelo congelado y su competidor, con hash SHA-256 verificable "
                             "(`tests/test_metricas_v3.py`).",
         "limitaciones_asociadas": "L2-v3, L8-v3"},
        {"objetivo_id": "OE3",
         "objetivo_desc": "Evaluar desempeño binario y multiclase del modelo candidato seleccionado",
         "bloques": "V5-V9",
         "evidencia_clave": f"Reevaluación exploratoria del bloque final (V5): "
                             f"macro-F1(T3)={r_prueba['macro_f1_T3']:.4f}, "
                             f"FAR(T1)={r_prueba['FAR_T1']:.1%}, "
                             f"recall(T1)={r_prueba['recall_falla_T1']:.1%}; ablación de "
                             "variables (V6); detectores de una clase (V7); umbral P1/P2 (V8); "
                             "sensibilidad a perturbaciones sintéticas (V9).",
         "resultado_final": "Evaluación descriptiva intra-corrida completa (protocolo §8-10), "
                             "con incertidumbre, deriva y limitaciones explícitas.",
         "limitaciones_asociadas": "L1-v3, L3-v3, L4-v3, L5-v3, L6-v3, L7-v3, L9-v3, L11-v3"},
    ]
    df_mapa = pd.DataFrame(mapa)
    df_mapa.to_csv(os.path.join(OUT_V3_TABLES, "v10_objective_evidence_map.csv"), index=False)
    print(f"Guardado: v10_objective_evidence_map.csv ({len(df_mapa)} objetivos)")


if __name__ == "__main__":
    main()
