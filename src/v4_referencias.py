"""
V4 PASO 1 - Referencias B0-B4 (protocolo_v3.md Sec. 5.1). B1 y B2 son
HEURISTICAS (no modelos fisicos validados). B1 es la heuristica historica
SIN CAMBIOS (copia fit_baseline_fisico/predict_baseline_fisico de
train_models.py). El bloque de prueba NO se usa.

Outputs:
  outputs/v3/tables/v4_referencias_desarrollo.csv
  outputs/v3/tables/v4_b2_umbral.csv
"""

import os
import sys
import numpy as np
import pandas as pd

from config_v3 import OUT_V3_TABLES, PRED_COLS, THERMAL_COLS, CLASS_ORDER
from v4_comun import filas_de, macro_f1, familia_de, FAMILIA_ORDER, metricas_t1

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
    ref, cw = params["ref"], params["cw"]
    win = cw.transform(df_part)
    exc_t = _excesos_termicos(df_part, ref)
    exc_e = _excesos_electricos(win.rename(columns={"Ia_std_L10": "Ia_std_L10", "Ib_std_L10": "Ib_std_L10",
                                                      "IDC_media_L10": "IDC_media_L10"}), ref)
    score = pd.concat([exc_t, exc_e], axis=1).max(axis=1)
    valido = filas_validas(win[[f"{c}_media_L10" for c in PRED_COLS]])
    return score, valido, exc_t, exc_e


def b2_calibrar_umbral(params, train_df, val_cal_df):
    """Umbral empirico (Sec 6.2): menor t con FAR<=5% en F0 de la
    CALIBRACION (val pliegue 3), evaluando el score sobre F0-train para
    fijar el score y F0-val-pliegue3 para el umbral final."""
    score_cal, valido_cal, _, _ = b2_score(val_cal_df, params)
    f0_mask = (val_cal_df["FDD"] == "F0") & valido_cal
    s_f0 = score_cal[f0_mask].to_numpy()
    N0 = len(s_f0)
    m = int(np.floor(0.05 * N0))
    s_ordenado = np.sort(s_f0)
    t = s_ordenado[-(m + 1)] if m < N0 else s_ordenado[0]
    far_cal = float((s_f0 > t).sum() / N0) if N0 else np.nan
    return t, N0, m, far_cal


def b2_predict(df_part, params, umbral):
    """Regla termica (igual precedencia que B1, D-F2-002) tiene prioridad
    sobre la electrica; filas sin ventana L=10 completa quedan
    'no_disponible' (no se inventa una prediccion sin datos)."""
    score, valido, _, _ = b2_score(df_part, params)
    es_falla = (score > umbral) & valido

    t1_low = df_part["T1"] < params["ref"]["p1_T1"]
    t2_low = df_part["T2"] < params["ref"]["p1_T2"]
    t3_low = df_part["T3"] < params["ref"]["p1_T3"]

    pred = pd.Series("F0", index=df_part.index, dtype=object)
    pred[es_falla] = params["electrical_mode"]
    pred[(t1_low & ~t2_low)] = "F6"
    pred[(t1_low & t2_low)] = "F7"
    pred[(~t1_low & t3_low)] = "F8"
    pred[~valido] = "no_disponible"
    return pred.to_numpy()


def evaluar_b2_en(df_part, params, umbral):
    pred = b2_predict(df_part, params, umbral)
    valido = pred != "no_disponible"
    y_true = df_part.loc[valido, "FDD"]
    y_pred = pred[valido]
    mf1_t3 = macro_f1(y_true, y_pred, CLASS_ORDER)
    fam_true, fam_pred = familia_de(y_true), familia_de(pd.Series(y_pred, index=y_true.index))
    mf1_t2 = macro_f1(fam_true, fam_pred, FAMILIA_ORDER)
    m1 = metricas_t1(y_true, y_pred)
    return mf1_t3, mf1_t2, m1["FAR"], m1["recall_falla"], float(valido.mean())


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

        # -- B2 (calibrado en la propia validation del pliegue, documentado) --
        params_b2 = b2_fit(train)
        umbral, N0, m, far_cal = b2_calibrar_umbral(params_b2, train, val)
        b2_umbral_rows.append({"pliegue": p, "umbral": umbral, "N0_F0_calibracion": N0,
                                "m_max_falsas_alarmas": m, "FAR_calibracion": far_cal})
        mf1_t3, mf1_t2, far, recall, cobertura = evaluar_b2_en(val, params_b2, umbral)
        filas_resultado.append({"modelo": "B2", "pliegue": p, "macro_f1_T3": mf1_t3, "macro_f1_T2": mf1_t2,
                                 "FAR_T1": far, "recall_falla_T1": recall, "cobertura": cobertura})

    pd.DataFrame(filas_resultado).to_csv(os.path.join(OUT_V3_TABLES, "v4_referencias_desarrollo.csv"), index=False)
    pd.DataFrame(b2_umbral_rows).to_csv(os.path.join(OUT_V3_TABLES, "v4_b2_umbral.csv"), index=False)
    print("Guardado: v4_referencias_desarrollo.csv")
    print(pd.DataFrame(filas_resultado).to_string(index=False))
    print("\nGuardado: v4_b2_umbral.csv")
    print(pd.DataFrame(b2_umbral_rows).to_string(index=False))


if __name__ == "__main__":
    main()
