"""
V7 - Detectores de una clase (protocolo_v3.md Sec. 5.4, 6.2). Usa los
detectores YA CONGELADOS en V4 (D-V3-020/023): ningun detector se
reentrena ni se recalibra aqui. Reusa las predicciones ya guardadas por
V5 (`outputs/v3/predicciones/{detector}_binario_{particion}.csv`), que a
su vez usan el umbral empirico congelado -- ninguna etiqueta de falla
(F1-F8) se usa para fijar ningun parametro de los detectores.

El bloque de prueba se reporta como reevaluacion exploratoria (registrado
en el historial de aperturas, ops/decision_log.md).

PASO 1: FAR/recall por clase y por familia, umbrales numericos, N0, m,
empates -> v7_detectores.csv.
PASO 2: comparacion con T1 de los modelos supervisados (elegido,
competidor, B0-B4), marcando explicitamente que los detectores no usan
etiquetas de falla -> v7_comparacion_T1.csv.
PASO 3: version anterior de PCA (dos limites T2/SPE combinados con OR,
D-REVGM-002, `outputs/tables/f5_pca_limits.csv`), SOLO como referencia
historica -- se recalculan T2/Q con el modelo PCA ya congelado en V3/V4 y
se aplica la regla OR antigua sobre F0 de calibracion (val-pliegue3) para
mostrar su FAR conjunta REAL (nunca usada para decidir nada en v3).

Outputs:
  outputs/v3/tables/v7_detectores.csv
  outputs/v3/tables/v7_comparacion_T1.csv
  outputs/v3/tables/v7_pca_referencia_historica.csv
"""

import os
import numpy as np
import pandas as pd
import joblib

from config_v3 import OUT_V3, OUT_V3_TABLES, CLASS_ORDER, PRED_COLS, LEGACY_OUT_TABLES
from v4_comun import FAMILIA, FAMILIA_ORDER, filas_de

OUT_PRED = os.path.join(OUT_V3, "predicciones")
OUT_MODELS = os.path.join(OUT_V3, "models")
DETECTORES = ["IsolationForest", "OneClassSVM", "PCA_monitoring"]


def main():
    umbrales = pd.read_csv(os.path.join(OUT_V3_TABLES, "v4_umbrales.csv"))

    # ══════════════════════════════════════════════════════════════════
    # PASO 1 - FAR/recall por clase y por familia
    # ══════════════════════════════════════════════════════════════════
    filas = []
    for det in DETECTORES:
        u = umbrales[umbrales.detector == det].iloc[0]
        for particion_etq, particion_archivo in [("validacion_pliegue3", "val_pliegue3"), ("prueba", "prueba")]:
            pred = pd.read_csv(os.path.join(OUT_PRED, f"{det}_binario_{particion_archivo}.csv"))
            pred["familia"] = pred["y_true"].map(FAMILIA)
            for cls in CLASS_ORDER:
                sub = pred[pred["y_true"] == cls]
                if len(sub) == 0:
                    continue
                es_falla_pred = (sub["y_pred"] == "falla")
                if cls == "F0":
                    valor = float(es_falla_pred.mean())  # FAR
                    metrica = "FAR"
                else:
                    valor = float(es_falla_pred.mean())  # recall de esta clase de falla
                    metrica = "recall_falla"
                filas.append({"detector": det, "bloque": particion_etq, "nivel": "clase", "grupo": cls,
                              "n": len(sub), "metrica": metrica, "valor": valor,
                              "t": u["t"], "N0": int(u["N0"]), "m": int(u["m"]), "empates": int(u["empates"])})
            for fam in FAMILIA_ORDER:
                sub = pred[pred["familia"] == fam]
                if len(sub) == 0:
                    continue
                es_falla_pred = (sub["y_pred"] == "falla")
                metrica = "FAR" if fam == "Normal" else "recall_falla"
                filas.append({"detector": det, "bloque": particion_etq, "nivel": "familia", "grupo": fam,
                              "n": len(sub), "metrica": metrica, "valor": float(es_falla_pred.mean()),
                              "t": u["t"], "N0": int(u["N0"]), "m": int(u["m"]), "empates": int(u["empates"])})

    detectores_df = pd.DataFrame(filas)
    detectores_df.to_csv(os.path.join(OUT_V3_TABLES, "v7_detectores.csv"), index=False)
    print(f"Guardado: v7_detectores.csv ({len(detectores_df)} filas)")
    print(detectores_df[detectores_df.nivel == "familia"].pivot_table(
        index=["detector", "bloque"], columns="grupo", values="valor").round(4).to_string())

    # ══════════════════════════════════════════════════════════════════
    # PASO 2 - Comparacion con T1 de los modelos supervisados
    # ══════════════════════════════════════════════════════════════════
    t1_supervisados = pd.read_csv(os.path.join(OUT_V3_TABLES, "v5_metricas_t1.csv"))
    filas_comp = []
    for _, r in t1_supervisados.iterrows():
        filas_comp.append({
            "modelo": r["modelo"], "bloque": r["particion"], "tipo": "supervisado",
            "usa_etiquetas_de_falla": True, "FAR": r["FAR"], "recall_falla": r["recall"],
        })
    for det in DETECTORES:
        for particion_etq, particion_archivo in [("validacion_pliegue3", "val_pliegue3"), ("prueba", "prueba")]:
            pred = pd.read_csv(os.path.join(OUT_PRED, f"{det}_binario_{particion_archivo}.csv"))
            y_bin_true = (pred["y_true"] != "F0")
            y_bin_pred = (pred["y_pred"] == "falla")
            far = float((y_bin_pred[~y_bin_true]).mean()) if (~y_bin_true).any() else np.nan
            recall = float((y_bin_pred[y_bin_true]).mean()) if y_bin_true.any() else np.nan
            filas_comp.append({
                "modelo": det, "bloque": particion_etq, "tipo": "una_clase",
                "usa_etiquetas_de_falla": False, "FAR": far, "recall_falla": recall,
            })
    comparacion_df = pd.DataFrame(filas_comp)
    comparacion_df.to_csv(os.path.join(OUT_V3_TABLES, "v7_comparacion_T1.csv"), index=False)
    print(f"\nGuardado: v7_comparacion_T1.csv ({len(comparacion_df)} filas)")
    print(comparacion_df[comparacion_df.bloque == "prueba"][["modelo", "tipo", "usa_etiquetas_de_falla",
                                                               "FAR", "recall_falla"]].to_string(index=False))

    # ══════════════════════════════════════════════════════════════════
    # PASO 3 - PCA, version anterior (dos limites con OR), SOLO referencia
    # historica -- FAR conjunta real en calibracion (F0 de val-pliegue3)
    # ══════════════════════════════════════════════════════════════════
    legado = pd.read_csv(os.path.join(LEGACY_OUT_TABLES, "f5_pca_limits.csv"))
    fila_legado = legado[legado.modelo == "PCA_monitoring"].iloc[0]
    t2_limit_legado, spe_limit_legado = float(fila_legado["T2_limit"]), float(fila_legado["SPE_limit"])

    det_pca = joblib.load(os.path.join(OUT_MODELS, "PCA_monitoring.joblib"))
    val3 = filas_de("val", "3")
    f0_cal = val3[val3["FDD"] == "F0"]
    X_scaled = det_pca["scaler"].transform(f0_cal[PRED_COLS])
    scores_comp = det_pca["model"].transform(X_scaled)
    eigv = det_pca["model"].explained_variance_
    t2 = np.sum((scores_comp ** 2) / eigv, axis=1)
    recon = det_pca["model"].inverse_transform(scores_comp)
    q = np.sum((X_scaled - recon) ** 2, axis=1)

    far_t2_sola = float(np.mean(t2 > t2_limit_legado))
    far_spe_sola = float(np.mean(q > spe_limit_legado))
    far_or_conjunta = float(np.mean((t2 > t2_limit_legado) | (q > spe_limit_legado)))
    far_v3_max = float(np.mean(np.maximum(t2 / det_pca["t2_ref"], q / det_pca["q_ref"]) > det_pca["threshold"]))

    pca_hist_df = pd.DataFrame([{
        "version": "anterior (D-REVGM-002, dos limites T2/SPE con OR) -- SOLO referencia historica",
        "N0_calibracion": len(f0_cal), "T2_limit": t2_limit_legado, "SPE_limit": spe_limit_legado,
        "FAR_solo_T2": far_t2_sola, "FAR_solo_SPE": far_spe_sola,
        "FAR_conjunta_OR_real_en_calibracion_v3": far_or_conjunta,
    }, {
        "version": "vigente v3 (D-V3-020/023, score=max(T2/T2_ref, Q/Q_ref), umbral empirico unico)",
        "N0_calibracion": len(f0_cal), "T2_limit": np.nan, "SPE_limit": np.nan,
        "FAR_solo_T2": np.nan, "FAR_solo_SPE": np.nan,
        "FAR_conjunta_OR_real_en_calibracion_v3": far_v3_max,
    }])
    pca_hist_df.to_csv(os.path.join(OUT_V3_TABLES, "v7_pca_referencia_historica.csv"), index=False)
    print(f"\nGuardado: v7_pca_referencia_historica.csv")
    print(pca_hist_df.to_string(index=False))


if __name__ == "__main__":
    main()
