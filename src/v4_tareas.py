"""
V4 PASO 6 - Tareas T1, T2, T4 y T5 en desarrollo, con la configuracion
elegida (misma de v4_seleccion.json) y las referencias aplicables
(protocolo_v3.md Sec. 2, tabla 5.1). El bloque de prueba NO se usa.

T1/T2 del modelo elegido ya estan en v4_busqueda_completa.csv (se
reconsolidan aqui); T4 (F0-F5) y T5 (F6-F8) requieren reentrenar SOLO con
ese subconjunto de clases, por pliegue.

D-V3-043: B4 (LR solo termica) se entrena CON los mismos pesos de clase que
el modelo elegido/competidor (w_c=N/(K*n_c)); se agrega B4_sin_pesos para
mostrar el efecto. B3 (NearestCentroid) sigue sin pesos porque su .fit no
acepta sample_weight.

Outputs:
  outputs/v3/tables/v4_tareas_desarrollo.csv
"""

import os
import ast
import json
import numpy as np
import pandas as pd
from sklearn.neighbors import NearestCentroid
from sklearn.linear_model import LogisticRegression

from config_v3 import OUT_V3_TABLES, PRED_COLS, THERMAL_COLS
from v4_comun import (
    filas_de, pesos_clase, obtener_factory, construir_pipeline, macro_f1,
    balanced_accuracy, RANDOM_STATE,
)
from v4_referencias import b0_fit, b0_predict, ELECTRICAL_CLASSES
from features_v3 import columnas_modelo_validas

with open(os.path.join(OUT_V3_TABLES, "v4_seleccion.json")) as f:
    SEL = json.load(f)
MODELO_ELEGIDO, PARAMS_ELEGIDOS = SEL["modelo_elegido"], ast.literal_eval(SEL["parametros_elegidos"])
ESTANDARIZAR_ELEGIDO = MODELO_ELEGIDO in ("LR", "SVM")

T4_CLASES = ["F0", "F1", "F2", "F3", "F4", "F5"]
T5_CLASES = ["F6", "F7", "F8"]


def _b3_factory():
    return NearestCentroid()


def _b4_factory():
    return LogisticRegression(solver="lbfgs", max_iter=5000, random_state=RANDOM_STATE)


def evaluar_subproblema(clases_subset, nombre_tarea):
    filas = []
    for p in ["1", "2", "3"]:
        train = filas_de("train", p)
        val = filas_de("val", p)
        train = train[train["FDD"].isin(clases_subset)]
        val = val[val["FDD"].isin(clases_subset)]
        if len(train) == 0 or len(val) == 0:
            continue
        y_tr, y_va = train["FDD"], val["FDD"]
        w = pesos_clase(y_tr)
        sw = y_tr.map(w).to_numpy()

        modelos = {
            # D-V3-059 (OE2): "elegido" es uno de los 4 clasificadores
            # supervisados, se especializa abajo para usar columnas_modelo
            # (S_RAW o S_RAW+std_Ia_46+std_Ib_46); `feats`=None, no se usa.
            "elegido": (obtener_factory(MODELO_ELEGIDO, PARAMS_ELEGIDOS), ESTANDARIZAR_ELEGIDO, None, True),
            "B0": (None, None, None, None),
            # D-V3-043: B3 (NearestCentroid) NO acepta sample_weight (no
            # tiene ese parametro en su .fit de scikit-learn) -- con_peso
            # queda en False para B3 por esa razon, no por simetria con B4.
            # B3/B4 son referencias (B0-B4): NO usan columnas_modelo (D-V3-059).
            "B3_centroide": (_b3_factory, True, PRED_COLS, False),
            "B4_LR_termica": (_b4_factory, True, THERMAL_COLS, True),
            "B4_sin_pesos": (_b4_factory, True, THERMAL_COLS, False),
        }
        for nombre, (factory, estandarizar, feats, con_peso) in modelos.items():
            if nombre == "B0":
                clase_mayor = b0_fit(y_tr)
                y_pred = b0_predict(clase_mayor, len(val))
            elif nombre == "elegido":
                X_tr_full, m_tr = columnas_modelo_validas(train)
                X_va_full, m_va = columnas_modelo_validas(val)
                assert m_va.all(), (
                    f"D-V3-059: {int((~m_va).sum())} fila(s) de validacion "
                    f"({nombre_tarea}, pliegue {p}) sin valor de std46."
                )
                y_tr_e = y_tr[m_tr]
                w_e = pesos_clase(y_tr_e)
                sw_e = y_tr_e.map(w_e).to_numpy()
                pipe = construir_pipeline(factory(), estandarizar)
                pipe.fit(X_tr_full[m_tr], y_tr_e, clf__sample_weight=sw_e)
                y_pred = pipe.predict(X_va_full)
            else:
                pipe = construir_pipeline(factory(), estandarizar)
                if con_peso:
                    pipe.fit(train[feats], y_tr, clf__sample_weight=sw)
                else:
                    pipe.fit(train[feats], y_tr)
                y_pred = pipe.predict(val[feats])
            mf1 = macro_f1(y_va, y_pred, clases_subset)
            bacc = balanced_accuracy(y_va, y_pred)
            # D-V3-059: para "elegido" en modo S_RAW_STD46, n_train/n_val
            # reportan las filas REALMENTE usadas (tras excluir las sin
            # valor de std46), no len(train)/len(val) sin filtrar.
            n_train_fila = int(m_tr.sum()) if nombre == "elegido" else len(train)
            n_val_fila = int(m_va.sum()) if nombre == "elegido" else len(val)
            filas.append({"tarea": nombre_tarea, "pliegue": p, "modelo": nombre,
                           "n_train": n_train_fila, "n_val": n_val_fila,
                           "macro_f1": mf1, "balanced_accuracy": bacc})
    return filas


def main():
    filas = []
    filas += evaluar_subproblema(T4_CLASES, "T4_electrico_F0_F5")
    filas += evaluar_subproblema(T5_CLASES, "T5_termico_F6_F8")

    # T1/T2 del modelo elegido: se reconsolidan desde v4_busqueda_completa.csv
    busq = pd.read_csv(os.path.join(OUT_V3_TABLES, "v4_busqueda_completa.csv"))
    fila_elegida = busq[(busq["modelo"] == MODELO_ELEGIDO) & (busq["parametros"] == str(PARAMS_ELEGIDOS))].iloc[0]
    filas.append({"tarea": "T1_deteccion", "pliegue": "promedio_1_2_3", "modelo": "elegido",
                   "n_train": np.nan, "n_val": np.nan, "macro_f1": np.nan,
                   "balanced_accuracy": np.nan, "FAR_T1": fila_elegida["FAR_T1"],
                   "recall_falla_T1": fila_elegida["recall_falla_T1"]})
    filas.append({"tarea": "T2_familia", "pliegue": "promedio_1_2_3", "modelo": "elegido",
                   "n_train": np.nan, "n_val": np.nan, "macro_f1": fila_elegida["macro_f1_T2"],
                   "balanced_accuracy": np.nan})

    tareas_df = pd.DataFrame(filas)
    tareas_df.to_csv(os.path.join(OUT_V3_TABLES, "v4_tareas_desarrollo.csv"), index=False)
    print(f"Guardado: v4_tareas_desarrollo.csv ({len(tareas_df)} filas)")
    resumen = tareas_df.groupby(["tarea", "modelo"])[["macro_f1"]].mean()
    print(resumen.to_string())


if __name__ == "__main__":
    main()
