"""
V6 PASO 1, 2 y 5 - Ablacion de conjuntos de variables y confusion termica
(protocolo_v3.md Sec. 9).

Mismo modelo y configuracion seleccionados en 5.3 (RandomForest, D-V3-023):
se reentrena SOLO cambiando el conjunto de variables, con los MISMOS
hiperparametros y semilla (RANDOM_STATE=42). Mismas particiones de V2
(pliegues 1-3 de desarrollo + bloque de prueba). Politica P1 (argmax).
NINGUN modelo congelado en V4 (elegido_RF.joblib, competidor_HGB.joblib,
etc.) se modifica ni se reentrena aqui: estos son modelos NUEVOS, propios
de la ablacion, con otro proposito (medir sensibilidad al conjunto de
variables, no seleccionar modelo).

El bloque de prueba se evalua, pero solo como "reevaluacion exploratoria
del bloque final" (protocolo Sec. 3.1) -- no se usa para elegir nada aqui.

T4/T5 se calculan como VISTA FILTRADA del mismo modelo de 9 clases
entrenado por conjunto (igual criterio que V4/V5: no hay un modelo T4/T5
separado).

Outputs:
  outputs/v3/tables/v6_ablacion.csv
  outputs/v3/tables/v6_ablacion_por_familia.csv
  outputs/v3/tables/v6_ctrl_predicciones.csv (D-V3-029/D-V3-033: distribucion
    de las predicciones de S_CTRL, derivada de v6_matrices/S_CTRL.csv -- antes
    de D-V3-033 esta tabla no tenia script que la regenerara)
  outputs/v3/v6_matrices/{conjunto}.csv (T3, val_pliegue3 y prueba, formato largo)
"""

import os
import sys
import json
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config_v3 import OUT_V3, OUT_V3_TABLES, CLASS_ORDER, CONJUNTO_PRINCIPAL
from v4_comun import filas_de, pesos_clase, obtener_factory, FAMILIA, FAMILIA_ORDER
from features_v3 import CONJUNTOS, filas_validas
from v5_metricas import (matriz_confusion, metricas_por_clase_desde_matriz,
                          macro_f1_balanced_acc, metricas_t1_desde_matriz_binaria,
                          matriz_confusion_con_otra, macro_f1_balanced_acc_con_otra,
                          T4_CLASES, T5_CLASES)

OUT_MATRICES = os.path.join(OUT_V3, "v6_matrices")
os.makedirs(OUT_MATRICES, exist_ok=True)

# D-V3-060 (OE3, regla 1d): con CONJUNTO_PRINCIPAL=S_RAW_STD46, el conjunto
# "completo" pasa a ser S_RAW_STD46 (el que de verdad entrena el modelo
# elegido/competidor, ver v4_final.py); se agregan "S_RAW" tal cual (ahora
# leido como "sin amplitud") y "S_ELEC_AMPLITUD" ("solo electricas +
# amplitud"). El resto de la ablacion (S_ELEC, S_CORR, ...) queda igual. Con
# "S_RAW" (por defecto) la lista es EXACTAMENTE la de antes (control a).
CONJUNTO_COMPLETO_V6 = "S_RAW_STD46" if CONJUNTO_PRINCIPAL == "S_RAW_STD46" else "S_RAW"
if CONJUNTO_PRINCIPAL == "S_RAW_STD46":
    CONJUNTOS_V6 = ["S_RAW_STD46", "S_RAW", "S_ELEC_AMPLITUD", "S_ELEC", "S_CORR", "S_BUS", "S_TABS",
                    "S_T1", "S_T2", "S_T3", "S_TREL", "S_ELEC_TREL", "S_HIST", "S_CTRL"]
else:
    CONJUNTOS_V6 = ["S_RAW", "S_ELEC", "S_CORR", "S_BUS", "S_TABS", "S_T1", "S_T2", "S_T3",
                    "S_TREL", "S_ELEC_TREL", "S_HIST", "S_CTRL"]

with open(os.path.join(OUT_V3_TABLES, "v4_seleccion.json")) as f:
    SEL = json.load(f)
assert SEL["modelo_elegido"] == "RF"
import ast
PARAMS_ELEGIDO = ast.literal_eval(SEL["parametros_elegidos"])


def calcular_fila(y_true, y_pred, conjunto, bloque):
    y_pred = pd.Series(np.asarray(y_pred), index=y_true.index)

    m3 = matriz_confusion(y_true, y_pred, CLASS_ORDER)
    mf1_3, bacc_3 = macro_f1_balanced_acc(m3, CLASS_ORDER)
    pc3 = metricas_por_clase_desde_matriz(m3, CLASS_ORDER)
    f0 = pc3[pc3["clase"] == "F0"].iloc[0]

    fam_true, fam_pred = y_true.map(FAMILIA), y_pred.map(FAMILIA)
    m2 = matriz_confusion(fam_true, fam_pred, FAMILIA_ORDER)
    mf1_2, bacc_2 = macro_f1_balanced_acc(m2, FAMILIA_ORDER)

    t1 = metricas_t1_desde_matriz_binaria(y_true, y_pred)

    # D-V3-046: vista filtrada T4/T5 con matriz_confusion_con_otra, igual
    # que en V5 (v5_metricas.py) -- una prediccion fuera del subconjunto ya
    # no se descarta en silencio, cuenta como FN de la clase real.
    mf1_4 = bacc_4 = mf1_5 = bacc_5 = np.nan
    n_otra_4 = n_otra_5 = 0
    mask4 = y_true.isin(T4_CLASES)
    if mask4.any():
        m4 = matriz_confusion_con_otra(y_true[mask4], y_pred[mask4], T4_CLASES)
        mf1_4, bacc_4, n_otra_4 = macro_f1_balanced_acc_con_otra(m4, T4_CLASES)
    mask5 = y_true.isin(T5_CLASES)
    if mask5.any():
        m5 = matriz_confusion_con_otra(y_true[mask5], y_pred[mask5], T5_CLASES)
        mf1_5, bacc_5, n_otra_5 = macro_f1_balanced_acc_con_otra(m5, T5_CLASES)

    fila = {
        "conjunto": conjunto, "bloque": bloque, "n": len(y_true),
        "macro_f1_T3": mf1_3, "balanced_accuracy_T3": bacc_3,
        "recall_F0": f0["recall"], "f1_F0": f0["f1"], "soporte_F0": f0["soporte"],
        "macro_f1_T2": mf1_2, "balanced_accuracy_T2": bacc_2,
        "TP_T1": t1["TP"], "FP_T1": t1["FP"], "FN_T1": t1["FN"], "TN_T1": t1["TN"],
        "precision_T1": t1["precision"], "recall_falla_T1": t1["recall"],
        "especificidad_T1": t1["especificidad"], "FAR_T1": t1["FAR"],
        "FNR_T1": t1["FNR"], "F1_T1": t1["F1"],
        "macro_f1_T4": mf1_4, "balanced_accuracy_T4": bacc_4,
        "macro_f1_T5": mf1_5, "balanced_accuracy_T5": bacc_5,
        "n_filas_fuera_del_subconjunto_T4": n_otra_4, "n_filas_fuera_del_subconjunto_T5": n_otra_5,
    }
    return fila, m3, pc3


def main():
    test = filas_de("test", "final")
    filas_ablacion, filas_familia, filas_matrices = [], [], []

    for conjunto in CONJUNTOS_V6:
        filas_dev_por_pliegue = []
        modelo_pliegue3 = transformer_pliegue3 = None

        for p in ["1", "2", "3"]:
            train = filas_de("train", p)
            val = filas_de("val", p)
            transformer = CONJUNTOS[conjunto]()
            transformer.fit(train)
            X_tr = transformer.transform(train)
            X_va = transformer.transform(val)
            y_tr, y_va = train["FDD"], val["FDD"]

            # D-V3-060 (regla 1a): filas sin ventana/std completa (p.ej. las
            # primeras W-1 de cada sub-segmento con S_RAW_STD46/S_ELEC_AMPLITUD)
            # se excluyen del entrenamiento; la validacion NUNCA debe perder
            # filas (si alguna quedara, se detiene aqui). Con los conjuntos
            # preexistentes (sin NaN) esto es un no-op (mascaras siempre True).
            m_tr, m_va = filas_validas(X_tr), filas_validas(X_va)
            assert m_va.all(), (
                f"D-V3-060: {int((~m_va).sum())} fila(s) de validacion (conjunto "
                f"{conjunto}, pliegue {p}) sin ventana/std completa."
            )
            X_tr, y_tr = X_tr[m_tr], y_tr[m_tr]

            w = pesos_clase(y_tr)
            sw = y_tr.map(w).to_numpy()
            estim = obtener_factory("RF", PARAMS_ELEGIDO)()
            estim.fit(X_tr, y_tr, sample_weight=sw)

            y_pred_va = estim.predict(X_va)
            fila, m3, pc3 = calcular_fila(y_va, y_pred_va, conjunto, f"pliegue_{p}")
            filas_dev_por_pliegue.append(fila)

            if p == "3":
                modelo_pliegue3, transformer_pliegue3 = estim, transformer
                fila_val3 = dict(fila, bloque="validacion_pliegue3")
                filas_ablacion.append(fila_val3)
                for _, row in pc3.iterrows():
                    filas_familia.append({"conjunto": conjunto, "bloque": "validacion_pliegue3",
                                           "tipo": "clase", "grupo": row["clase"],
                                           "recall": row["recall"], "f1": row["f1"], "soporte": row["soporte"]})
                for i, real in enumerate(CLASS_ORDER):
                    for j, pred in enumerate(CLASS_ORDER):
                        if m3[i, j] > 0:
                            filas_matrices.append({"conjunto": conjunto, "bloque": "validacion_pliegue3",
                                                    "real": real, "predicha": pred, "conteo": int(m3[i, j])})

        dev_df = pd.DataFrame(filas_dev_por_pliegue)
        cols_num = [c for c in dev_df.columns if c not in ("conjunto", "bloque")]
        fila_prom = {c: float(dev_df[c].mean()) for c in cols_num}
        fila_prom["conjunto"], fila_prom["bloque"] = conjunto, "desarrollo_promedio_3_pliegues"
        filas_ablacion.append(fila_prom)

        X_te = transformer_pliegue3.transform(test)
        y_te = test["FDD"]
        # D-V3-060 (regla 1a): la std del bloque de prueba es causal e
        # incluye las filas anteriores de la MISMA corrida (train, brecha,
        # val) -- exactamente lo disponible en operacion; nunca debe faltar.
        m_te = filas_validas(X_te)
        assert m_te.all(), (
            f"D-V3-060: {int((~m_te).sum())} fila(s) del bloque de prueba (conjunto "
            f"{conjunto}) sin ventana/std completa."
        )
        y_pred_te = modelo_pliegue3.predict(X_te)
        fila_test, m3_te, pc3_te = calcular_fila(y_te, y_pred_te, conjunto, "prueba")
        filas_ablacion.append(fila_test)
        for _, row in pc3_te.iterrows():
            filas_familia.append({"conjunto": conjunto, "bloque": "prueba", "tipo": "clase",
                                   "grupo": row["clase"], "recall": row["recall"], "f1": row["f1"],
                                   "soporte": row["soporte"]})
        for i, real in enumerate(CLASS_ORDER):
            for j, pred in enumerate(CLASS_ORDER):
                if m3_te[i, j] > 0:
                    filas_matrices.append({"conjunto": conjunto, "bloque": "prueba", "real": real,
                                            "predicha": pred, "conteo": int(m3_te[i, j])})

        pd.DataFrame([r for r in filas_matrices if r["conjunto"] == conjunto]).to_csv(
            os.path.join(OUT_MATRICES, f"{conjunto}.csv"), index=False)

        print(f"{conjunto}: val_pliegue3 macro-F1(T3)={fila_val3['macro_f1_T3']:.4f} FAR(T1)={fila_val3['FAR_T1']:.4f} "
              f"| prueba macro-F1(T3)={fila_test['macro_f1_T3']:.4f} FAR(T1)={fila_test['FAR_T1']:.4f}")

    ablacion_df = pd.DataFrame(filas_ablacion)
    ablacion_df.to_csv(os.path.join(OUT_V3_TABLES, "v6_ablacion.csv"), index=False)
    print(f"\nGuardado: v6_ablacion.csv ({len(ablacion_df)} filas)")

    # -- PASO 2: resumen por FAMILIA (promedio de recall/f1 de las clases de
    #    cada familia, por conjunto y bloque) y por subproblema T4/T5 --------
    familia_clase_df = pd.DataFrame(filas_familia)
    familia_clase_df["familia"] = familia_clase_df["grupo"].map(FAMILIA)
    resumen_familia = (familia_clase_df.groupby(["conjunto", "bloque", "familia"])
                        .agg(recall_medio=("recall", "mean"), f1_medio=("f1", "mean"),
                             soporte_total=("soporte", "sum")).reset_index())
    resumen_familia.insert(3, "tipo", "familia_T3")

    sub = ablacion_df[ablacion_df["bloque"].isin(["validacion_pliegue3", "prueba",
                                                   "desarrollo_promedio_3_pliegues"])]
    filas_sub = []
    for _, r in sub.iterrows():
        filas_sub.append({"conjunto": r["conjunto"], "bloque": r["bloque"], "tipo": "subproblema",
                           "familia": "T4_F0-F5", "recall_medio": r["balanced_accuracy_T4"],
                           "f1_medio": r["macro_f1_T4"], "soporte_total": np.nan})
        filas_sub.append({"conjunto": r["conjunto"], "bloque": r["bloque"], "tipo": "subproblema",
                           "familia": "T5_F6-F8", "recall_medio": r["balanced_accuracy_T5"],
                           "f1_medio": r["macro_f1_T5"], "soporte_total": np.nan})
    por_familia_df = pd.concat([resumen_familia, pd.DataFrame(filas_sub)], ignore_index=True)
    por_familia_df.to_csv(os.path.join(OUT_V3_TABLES, "v6_ablacion_por_familia.csv"), index=False)
    print(f"Guardado: v6_ablacion_por_familia.csv ({len(por_familia_df)} filas)")

    # -- Pregunta explicita: cuanto del desempeno en T4 (F0-F5) se conserva
    #    sin variables termicas (S_ELEC, S_CORR no incluyen T1-T3) ----------
    base_raw = ablacion_df[(ablacion_df.conjunto == CONJUNTO_COMPLETO_V6)].set_index("bloque")["macro_f1_T4"]
    print(f"\n--- Retencion de macro-F1(T4) sin variables termicas, respecto a {CONJUNTO_COMPLETO_V6} ---")
    for conj in ["S_ELEC", "S_CORR"]:
        fila_conj = ablacion_df[(ablacion_df.conjunto == conj)].set_index("bloque")["macro_f1_T4"]
        for bloque in ["validacion_pliegue3", "prueba"]:
            retenido = fila_conj[bloque] / base_raw[bloque] if base_raw[bloque] else np.nan
            print(f"{conj} / {bloque}: macro-F1(T4)={fila_conj[bloque]:.4f} vs S_RAW={base_raw[bloque]:.4f} "
                  f"-> retenido={retenido:.1%}")

    # -- PASO 5: control negativo S_CTRL --------------------------------
    ctrl = ablacion_df[ablacion_df.conjunto == "S_CTRL"]
    print("\n--- Control negativo S_CTRL (t_s solo) ---")
    print(ctrl[["bloque", "macro_f1_T3", "FAR_T1"]].to_string(index=False))

    # Distribucion de las predicciones de S_CTRL por clase (D-V3-029,
    # correccion de reporte): derivada de la matriz de confusion ya
    # calculada arriba (filas_matrices), sumando sobre la clase real para
    # quedarse solo con la clase predicha, en val_pliegue3 y prueba.
    matriz_ctrl = pd.DataFrame([r for r in filas_matrices if r["conjunto"] == "S_CTRL"
                                 and r["bloque"] in ("validacion_pliegue3", "prueba")])
    filas_pred_ctrl = []
    for bloque in ["validacion_pliegue3", "prueba"]:
        sub_b = matriz_ctrl[matriz_ctrl.bloque == bloque]
        total_b = sub_b["conteo"].sum()
        por_clase = sub_b.groupby("predicha")["conteo"].sum()
        for clase in CLASS_ORDER:
            n = int(por_clase.get(clase, 0))
            filas_pred_ctrl.append({"bloque": bloque, "clase_predicha": clase, "n": n,
                                     "fraccion": round(n / total_b, 4) if total_b else np.nan})
    ctrl_pred_df = pd.DataFrame(filas_pred_ctrl)
    ctrl_pred_df.to_csv(os.path.join(OUT_V3_TABLES, "v6_ctrl_predicciones.csv"), index=False)
    print(f"\nGuardado: v6_ctrl_predicciones.csv ({len(ctrl_pred_df)} filas)")


if __name__ == "__main__":
    main()
