"""
V4 PASO 1 - Referencias B0-B4 (protocolo_v3.md Sec. 5.1). B1 y B2 son
HEURISTICAS (no modelos fisicos validados). B1 es la heuristica historica
SIN CAMBIOS (copia fit_baseline_fisico/predict_baseline_fisico de
train_models.py). El bloque de prueba NO se usa.

D-V3-042 (B2): el umbral se calibra con F0 del TRAIN del mismo pliegue (no
con la validation con la que se evalua, para evitar fuga); una fila es
falla solo si score>umbral (la rama termica ya no bypasea el umbral); las
filas sin ventana L=10 completa ya no quedan 'no_disponible' (se evaluan
con solo el exceso termico). D-V3-043 (B4): se entrena con y sin pesos de
clase w_c=N/(K*n_c) (B4_LR_termica / B4_sin_pesos), para que la comparacion
con RF/HGB (que si usan pesos) sea equivalente.

Outputs:
  outputs/v3/tables/v4_referencias_desarrollo.csv
  outputs/v3/tables/v4_b2_umbral.csv
"""

import os
import sys
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression

from config_v3 import OUT_V3_TABLES, PRED_COLS, THERMAL_COLS, CLASS_ORDER
from v4_comun import (
    filas_de, macro_f1, familia_de, FAMILIA_ORDER, metricas_t1,
    pesos_clase, construir_pipeline, RANDOM_STATE,
)

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
from train_models import fit_baseline_fisico, predict_baseline_fisico  # noqa: E402
from features_v3 import CausalWindow, filas_validas  # noqa: E402

ELECTRICAL_CLASSES = ["F1", "F2", "F3", "F4", "F5"]


# ══════════════════════════════════════════════════════════════════════════
# B0 - Clase mayoritaria de entrenamiento (control estadistico)
# ══════════════════════════════════════════════════════════════════════════
def b0_fit(y_train):
    return y_train.mode().iloc[0]


def b0_predict(clase_mayoritaria, n):
    return np.full(n, clase_mayoritaria, dtype=object)


# ══════════════════════════════════════════════════════════════════════════
# B1 - Heuristica historica (SIN CAMBIOS: misma logica de train_models.py)
# ══════════════════════════════════════════════════════════════════════════
def b1_fit(train_df):
    return fit_baseline_fisico(train_df)


def b1_predict(df_part, params):
    return predict_baseline_fisico(df_part, params)


# ══════════════════════════════════════════════════════════════════════════
# B2 - Referencia fisica por ventanas (L=10), umbral empirico combinado
#
# IMPLEMENTACION (el protocolo no fija la combinacion exacta de las 3
# senales electricas en un solo criterio; se documenta la interpretacion
# en docs/referencias_v3.md): se define un score combinado de anomalia =
# max(exceso_termico_normalizado, exceso_electrico_normalizado), donde:
#   - exceso_termico = max_j (percentil1_F0train[Tj] - Tj) / IQR_F0train[Tj],
#     j en {T1,T2,T3} (NTC inverso: Tj por debajo de su percentil 1 de F0
#     train es sospechoso de sobretemperatura).
#   - exceso_electrico = max(|std_Ia_L10 - mediana_F0train|/IQR_F0train,
#     |std_Ib_L10 - mediana_F0train|/IQR_F0train,
#     |media_IDC_L10 - mediana_F0train|/IQR_F0train).
# El umbral de este score combinado se elige con la MISMA regla de umbral
# empirico de la seccion 6.2 (menor t con FAR<=5% en F0 de la CALIBRACION,
# validation del pliegue 3), ajustada sobre F0-train para fijar el score y
# calibrada en F0-val-pliegue3 para el umbral final -- esto es lo que el
# protocolo describe como "percentiles ajustados para una FAR comun <=5%".
# ══════════════════════════════════════════════════════════════════════════
def _excesos_termicos(df_part, ref_f0_train):
    exceso = pd.Series(0.0, index=df_part.index)
    for j in THERMAL_COLS:
        e = (ref_f0_train[f"p1_{j}"] - df_part[j]) / ref_f0_train[f"iqr_{j}"]
        exceso = np.maximum(exceso, e)
    return exceso


def _excesos_electricos(df_win, ref_f0_train):
    exceso = pd.Series(0.0, index=df_win.index)
    for col, key in [("Ia_std_L10", "std_Ia"), ("Ib_std_L10", "std_Ib"), ("IDC_media_L10", "media_IDC")]:
        e = (df_win[col] - ref_f0_train[f"mediana_{key}"]).abs() / ref_f0_train[f"iqr_{key}"]
        exceso = np.maximum(exceso, e)
    return exceso


def b2_fit(train_df):
    """Ajusta la referencia de F0-train (percentiles termicos, mediana/IQR
    de los 3 estadisticos electricos de ventana) y el 'electrical_mode'."""
    f0 = train_df[train_df["FDD"] == "F0"]
    ref = {}
    for j in THERMAL_COLS:
        ref[f"p1_{j}"] = float(np.percentile(f0[j], 1))
        ref[f"iqr_{j}"] = float(np.percentile(f0[j], 75) - np.percentile(f0[j], 25)) or 1.0

    cw = CausalWindow(L=10).fit(train_df)
    win_f0 = cw.transform(f0)
    win_f0_validas = win_f0[filas_validas(win_f0[[f"{c}_media_L10" for c in PRED_COLS]])]
    for col, key in [("Ia_std_L10", "std_Ia"), ("Ib_std_L10", "std_Ib"), ("IDC_media_L10", "media_IDC")]:
        x = win_f0_validas[col].dropna()
        ref[f"mediana_{key}"] = float(x.median())
        ref[f"iqr_{key}"] = float(np.percentile(x, 75) - np.percentile(x, 25)) or 1.0

    electrical_mode = train_df[train_df["FDD"].isin(ELECTRICAL_CLASSES)]["FDD"].mode().iloc[0]
    return {"ref": ref, "cw": cw, "electrical_mode": electrical_mode}


def b2_score(df_part, params):
    """D-V3-042: el exceso electrico (ventana L=10) solo existe en filas con
    ventana completa; en las primeras L-1=9 filas de cada corrida/particion
    (con_ventana=False) se usa solo el exceso termico -- esas filas YA NO
    quedan 'no_disponible', se evaluan igual que las demas."""
    ref, cw = params["ref"], params["cw"]
    win = cw.transform(df_part)
    con_ventana = filas_validas(win[[f"{c}_media_L10" for c in PRED_COLS]])
    exc_t = _excesos_termicos(df_part, ref)
    exc_e = _excesos_electricos(win, ref)
    exc_e = exc_e.where(con_ventana, 0.0)
    score = pd.concat([exc_t, exc_e], axis=1).max(axis=1)
    return score, con_ventana, exc_t, exc_e


def b2_calibrar_umbral(params, calib_df):
    """Umbral empirico (Sec 6.2): menor t con FAR<=5% en F0 de calib_df.
    D-V3-042: en DESARROLLO (main(), abajo) calib_df es el TRAIN del MISMO
    pliegue (antes se calibraba con la misma validacion con la que se
    evaluaba -- fuga); en el modelo CONGELADO (src/v4_final.py) calib_df
    sigue siendo la validacion del pliegue 3, igual que los detectores
    (D-V3-023)."""
    score_cal, _, _, _ = b2_score(calib_df, params)
    f0_mask = calib_df["FDD"] == "F0"
    s_f0 = score_cal[f0_mask].to_numpy()
    N0 = len(s_f0)
    m = int(np.floor(0.05 * N0))
    s_ordenado = np.sort(s_f0)
    t = s_ordenado[-(m + 1)] if m < N0 else s_ordenado[0]
    far_cal = float((s_f0 > t).sum() / N0) if N0 else np.nan
    return t, N0, m, far_cal


def b2_predict(df_part, params, umbral):
    """D-V3-042: una fila es falla SOLO si score > umbral (la rama termica
    ya no bypasea el umbral); entre las filas declaradas falla, la familia
    (termica F6/F7/F8 o electrica = electrical_mode) se asigna despues, por
    el patron de rama. Ninguna fila queda 'no_disponible' (ver b2_score).
    Devuelve (predicciones, sin_ventana_electrica)."""
    score, con_ventana, _, _ = b2_score(df_part, params)
    es_falla = score > umbral

    t1_low = df_part["T1"] < params["ref"]["p1_T1"]
    t2_low = df_part["T2"] < params["ref"]["p1_T2"]
    t3_low = df_part["T3"] < params["ref"]["p1_T3"]

    rama = pd.Series(params["electrical_mode"], index=df_part.index, dtype=object)
    rama[(t1_low & ~t2_low)] = "F6"
    rama[(t1_low & t2_low)] = "F7"
    rama[(~t1_low & t3_low)] = "F8"

    pred = pd.Series("F0", index=df_part.index, dtype=object)
    pred[es_falla] = rama[es_falla]
    return pred.to_numpy(), (~con_ventana).to_numpy()


def evaluar_b2_en(df_part, params, umbral):
    """D-V3-042: ya no hay filas 'no_disponible' -> cobertura_nueva=1.0
    siempre; cobertura_antigua reporta que fraccion de filas SI tenia
    ventana electrica completa (lo que antes se exigia para no descartar
    la fila)."""
    pred, sin_ventana = b2_predict(df_part, params, umbral)
    y_true = df_part["FDD"]
    y_pred = pred
    mf1_t3 = macro_f1(y_true, y_pred, CLASS_ORDER)
    fam_true, fam_pred = familia_de(y_true), familia_de(pd.Series(y_pred, index=y_true.index))
    mf1_t2 = macro_f1(fam_true, fam_pred, FAMILIA_ORDER)
    m1 = metricas_t1(y_true, y_pred)
    cobertura_antigua = float((~sin_ventana).mean())
    return mf1_t3, mf1_t2, m1["FAR"], m1["recall_falla"], 1.0, cobertura_antigua


def main():
    filas_resultado = []
    b2_umbral_rows = []
    for p in ["1", "2", "3"]:
        train = filas_de("train", p)
        val = filas_de("val", p)

        # -- B0 --
        clase_mayor = b0_fit(train["FDD"])
        pred_b0 = b0_predict(clase_mayor, len(val))
        mf1_t3 = macro_f1(val["FDD"], pred_b0, CLASS_ORDER)
        fam_true, fam_pred = familia_de(val["FDD"]), familia_de(pd.Series(pred_b0, index=val.index))
        mf1_t2 = macro_f1(fam_true, fam_pred, FAMILIA_ORDER)
        m1 = metricas_t1(val["FDD"], pred_b0)
        filas_resultado.append({"modelo": "B0", "pliegue": p, "macro_f1_T3": mf1_t3, "macro_f1_T2": mf1_t2,
                                 "FAR_T1": m1["FAR"], "recall_falla_T1": m1["recall_falla"], "cobertura": 1.0})

        # -- B1 --
        params_b1 = b1_fit(train)
        pred_b1 = b1_predict(val, params_b1)
        mf1_t3 = macro_f1(val["FDD"], pred_b1, CLASS_ORDER)
        fam_true, fam_pred = familia_de(val["FDD"]), familia_de(pd.Series(pred_b1, index=val.index))
        mf1_t2 = macro_f1(fam_true, fam_pred, FAMILIA_ORDER)
        m1 = metricas_t1(val["FDD"], pred_b1)
        filas_resultado.append({"modelo": "B1", "pliegue": p, "macro_f1_T3": mf1_t3, "macro_f1_T2": mf1_t2,
                                 "FAR_T1": m1["FAR"], "recall_falla_T1": m1["recall_falla"], "cobertura": 1.0})

        # -- B2 (D-V3-042: calibrado con F0 del TRAIN del mismo pliegue, no
        #    con la validation con la que se evalua -- evita la fuga) --
        params_b2 = b2_fit(train)
        umbral, N0, m, far_cal = b2_calibrar_umbral(params_b2, train)
        b2_umbral_rows.append({"pliegue": p, "umbral": umbral, "N0_F0_calibracion": N0,
                                "m_max_falsas_alarmas": m, "FAR_calibracion": far_cal})
        mf1_t3, mf1_t2, far, recall, cobertura, cobertura_antigua = evaluar_b2_en(val, params_b2, umbral)
        filas_resultado.append({"modelo": "B2", "pliegue": p, "macro_f1_T3": mf1_t3, "macro_f1_T2": mf1_t2,
                                 "FAR_T1": far, "recall_falla_T1": recall, "cobertura": cobertura,
                                 "cobertura_antigua_con_ventana": cobertura_antigua})

        # -- B4 (D-V3-043: LR solo termica, con y sin pesos de clase
        #    w_c = N/(K*n_c), para mostrar el efecto de la ponderacion) --
        for etiqueta, con_peso in [("B4_LR_termica", True), ("B4_sin_pesos", False)]:
            pipe_b4 = construir_pipeline(
                LogisticRegression(solver="lbfgs", max_iter=5000, random_state=RANDOM_STATE), True)
            if con_peso:
                w = pesos_clase(train["FDD"])
                sw = train["FDD"].map(w).to_numpy()
                pipe_b4.fit(train[THERMAL_COLS], train["FDD"], clf__sample_weight=sw)
            else:
                pipe_b4.fit(train[THERMAL_COLS], train["FDD"])
            pred_b4 = pipe_b4.predict(val[THERMAL_COLS])
            mf1_t3 = macro_f1(val["FDD"], pred_b4, CLASS_ORDER)
            fam_true, fam_pred = familia_de(val["FDD"]), familia_de(pd.Series(pred_b4, index=val.index))
            mf1_t2 = macro_f1(fam_true, fam_pred, FAMILIA_ORDER)
            m1 = metricas_t1(val["FDD"], pred_b4)
            filas_resultado.append({"modelo": etiqueta, "pliegue": p, "macro_f1_T3": mf1_t3, "macro_f1_T2": mf1_t2,
                                     "FAR_T1": m1["FAR"], "recall_falla_T1": m1["recall_falla"], "cobertura": 1.0})

    pd.DataFrame(filas_resultado).to_csv(os.path.join(OUT_V3_TABLES, "v4_referencias_desarrollo.csv"), index=False)
    pd.DataFrame(b2_umbral_rows).to_csv(os.path.join(OUT_V3_TABLES, "v4_b2_umbral.csv"), index=False)
    print("Guardado: v4_referencias_desarrollo.csv")
    print(pd.DataFrame(filas_resultado).to_string(index=False))
    print("\nGuardado: v4_b2_umbral.csv")
    print(pd.DataFrame(b2_umbral_rows).to_string(index=False))


if __name__ == "__main__":
    main()
