"""
V5 PASO 2 - Predicciones sobre el bloque de prueba (APERTURA UNICA bajo el
protocolo v3) y sobre la validacion del pliegue 3 (para la tabla lado a
lado), con los 11 modelos CONGELADOS en V4 (D-V3-023, D-V3-042/043: ahora
incluye B4_sin_pesos). Politicas P1 (argmax) y P2 (score=1-P(F0), umbral
empirico) donde aplica; persistencia k=1 (ya elegida en V4: equivale a no
aplicar persistencia).

NADA de lo congelado en V4 se modifica. Esta es la reevaluacion
exploratoria v3 (protocolo Sec. 3.1), no una prueba ciega.

Outputs:
  outputs/v3/predicciones/{modelo}_{politica}_{particion}.csv
    (columnas: FDD, row_id, run_id, y_true, y_pred, score_fault)
"""

import os
import json
import numpy as np
import pandas as pd
import joblib

from config_v3 import OUT_V3, PRED_COLS, THERMAL_COLS, CLASS_ORDER
from v4_comun import filas_de
from v4_referencias import b1_predict, b2_predict
from v4_detectores import umbral_empirico
from features_v3 import columnas_modelo_validas

OUT_PRED = os.path.join(OUT_V3, "predicciones")
os.makedirs(OUT_PRED, exist_ok=True)
OUT_MODELS = os.path.join(OUT_V3, "models")


def guardar(df_part, y_pred, score_fault, modelo, politica, particion, extra_cols=None):
    datos = {
        "FDD": df_part["FDD"].to_numpy(), "row_id": df_part["row_id"].to_numpy(),
        "run_id": df_part["run_id"].to_numpy(), "y_true": df_part["FDD"].to_numpy(),
        "y_pred": y_pred,
        "score_fault": score_fault if score_fault is not None else np.nan,
    }
    if extra_cols:
        datos.update(extra_cols)
    out = pd.DataFrame(datos)
    ruta = os.path.join(OUT_PRED, f"{modelo}_{politica}_{particion}.csv")
    out.to_csv(ruta, index=False, float_format="%.17g")
    return ruta


def predecir_supervisado(pipe, df_part, t_p2=None):
    # D-V3-060 (OE3): entradas via columnas_modelo (S_RAW, o S_RAW+std_Ia_46+
    # std_Ib_46 con CONJUNTO_PRINCIPAL=S_RAW_STD46), para elegido/competidor
    # (los unicos que llaman a esta funcion). La std del bloque de prueba es
    # causal e incluye las filas anteriores de la MISMA corrida (train,
    # brecha, val), exactamente lo disponible en operacion (regla 1a).
    X, mask = columnas_modelo_validas(df_part)
    assert mask.all(), (
        f"D-V3-060: {int((~mask).sum())} fila(s) sin valor de std46 al predecir; "
        f"la causal se detiene (protocolo D-V3-060, regla 1a)."
    )
    y_pred_p1 = pipe.predict(X)
    clases = np.array(pipe.named_steps["clf"].classes_) if hasattr(pipe, "named_steps") else pipe.classes_
    f0_idx = int(np.where(clases == "F0")[0][0])
    proba = pipe.predict_proba(X)
    score_fault = 1 - proba[:, f0_idx]
    y_pred_p2 = None
    if t_p2 is not None:
        fault_cols = np.where(clases != "F0")[0]
        es_falla = score_fault > t_p2
        y_pred_p2 = np.full(len(X), "F0", dtype=object)
        if es_falla.any():
            filas = np.where(es_falla)[0]
            mejor = np.argmax(proba[np.ix_(filas, fault_cols)], axis=1)
            y_pred_p2[filas] = clases[fault_cols][mejor]
    return y_pred_p1, y_pred_p2, score_fault


def main():
    val3 = filas_de("val", "3")
    test = filas_de("test", "final")

    # -- Umbral empirico P2 para elegido/competidor (NUEVO artefacto de V5;
    #    no modifica ni reentrena los modelos congelados en V4) -----------
    with open(os.path.join(OUT_V3, "tables", "v4_seleccion.json")) as f:
        sel = json.load(f)
    pipe_elegido = joblib.load(os.path.join(OUT_MODELS, f"elegido_{sel['modelo_elegido']}.joblib"))
    pipe_competidor = joblib.load(os.path.join(OUT_MODELS, f"competidor_{sel['modelo_competidor']}.joblib"))

    train3 = filas_de("train", "3")  # SOLO para fijar cuales filas de val3 son F0 (no se reentrena nada)
    f0_val3_mask = (val3["FDD"] == "F0").to_numpy()

    _, _, score_val_elegido = predecir_supervisado(pipe_elegido, val3)
    t_p2_elegido, *_ = umbral_empirico(score_val_elegido[f0_val3_mask])
    _, _, score_val_competidor = predecir_supervisado(pipe_competidor, val3)
    t_p2_competidor, *_ = umbral_empirico(score_val_competidor[f0_val3_mask])

    umbrales_p2 = {"elegido": t_p2_elegido, "competidor": t_p2_competidor}
    with open(os.path.join(OUT_V3, "tables", "v5_umbrales_p2.json"), "w") as f:
        json.dump(umbrales_p2, f, indent=2)
    print(f"Umbral P2 (nuevo artefacto V5, calibrado en F0 de val-pliegue3): "
          f"elegido={t_p2_elegido:.6f} competidor={t_p2_competidor:.6f}")

    modelos_sup = {"elegido": (pipe_elegido, t_p2_elegido), "competidor": (pipe_competidor, t_p2_competidor)}

    for particion, df_part in [("val_pliegue3", val3), ("prueba", test)]:
        for nombre, (pipe, t_p2) in modelos_sup.items():
            y_p1, y_p2, score = predecir_supervisado(pipe, df_part, t_p2)
            guardar(df_part, y_p1, score, nombre, "P1", particion)
            guardar(df_part, y_p2, score, nombre, "P2", particion)

        # -- B0 --
        b0 = joblib.load(os.path.join(OUT_MODELS, "B0.joblib"))
        y_pred = np.full(len(df_part), b0["clase_mayoritaria"], dtype=object)
        guardar(df_part, y_pred, None, "B0", "P1", particion)

        # -- B1 --
        b1 = joblib.load(os.path.join(OUT_MODELS, "B1.joblib"))
        y_pred = b1_predict(df_part, b1)
        guardar(df_part, y_pred, None, "B1", "P1", particion)

        # -- B2 (D-V3-042: b2_predict ahora devuelve tambien la bandera de
        #    filas sin ventana electrica completa, que se guarda como
        #    columna adicional -- esas filas ya no son 'no_disponible') --
        b2 = joblib.load(os.path.join(OUT_MODELS, "B2.joblib"))
        y_pred, sin_ventana_electrica = b2_predict(df_part, b2, b2["umbral"])
        guardar(df_part, y_pred, None, "B2", "P1", particion,
                extra_cols={"sin_ventana_electrica": sin_ventana_electrica})

        # -- B3, B4, B4_sin_pesos (D-V3-043) --
        for nombre_b, feats in [("B3_centroide", PRED_COLS), ("B4_LR_termica", THERMAL_COLS),
                                 ("B4_sin_pesos", THERMAL_COLS)]:
            pipe_b = joblib.load(os.path.join(OUT_MODELS, f"{nombre_b}.joblib"))
            y_pred = pipe_b.predict(df_part[feats])
            guardar(df_part, y_pred, None, nombre_b, "P1", particion)

        # -- Detectores de una clase (binario, umbral propio de V4) -------
        for nombre_det in ["IsolationForest", "OneClassSVM", "PCA_monitoring"]:
            det = joblib.load(os.path.join(OUT_MODELS, f"{nombre_det}.joblib"))
            X_scaled = det["scaler"].transform(df_part[PRED_COLS])
            if nombre_det == "PCA_monitoring":
                scores_comp = det["model"].transform(X_scaled)
                eigv = det["model"].explained_variance_
                t2 = np.sum((scores_comp ** 2) / eigv, axis=1)
                recon = det["model"].inverse_transform(scores_comp)
                q = np.sum((X_scaled - recon) ** 2, axis=1)
                score = np.maximum(t2 / det["t2_ref"], q / det["q_ref"])
            else:
                score = -det["model"].decision_function(X_scaled)
            es_falla = score > det["threshold"]
            y_pred = np.where(es_falla, "falla", "F0")
            guardar(df_part, y_pred, score, nombre_det, "binario", particion)

        print(f"Particion '{particion}': predicciones guardadas para 11 modelos en outputs/v3/predicciones/")


if __name__ == "__main__":
    main()
