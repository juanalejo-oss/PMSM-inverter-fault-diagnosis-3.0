"""
V4 PASO 8 - Modelos finales congelados (protocolo_v3.md Sec. 5.3, 7.3).
Entrena con el entrenamiento del pliegue 3 el modelo elegido, su
competidor principal, las referencias y los detectores; los guarda con
joblib + hash SHA-256. Variabilidad algoritmica (10 semillas) para elegido
y competidor, en DESARROLLO. El bloque de prueba NO se usa.

IMPORTANTE: despues de este script los modelos quedan CONGELADOS
(D-V3-xxx, ops/decision_log.md).

Outputs:
  outputs/v3/models/*.joblib
  outputs/v3/tables/v4_modelos_hashes.csv
  outputs/v3/tables/v4_semillas.csv
"""

import os
import ast
import json
import hashlib
import numpy as np
import pandas as pd
import joblib

from config_v3 import OUT_V3, OUT_V3_TABLES, PRED_COLS, CLASS_ORDER
from v4_comun import (
    filas_de, pesos_clase, obtener_factory, construir_pipeline, macro_f1, RANDOM_STATE,
)
from v4_referencias import b1_fit, b2_fit, b2_calibrar_umbral
from v4_detectores import umbral_empirico
from features_v3 import columnas_modelo_validas

OUT_V3_MODELS = os.path.join(OUT_V3, "models")
os.makedirs(OUT_V3_MODELS, exist_ok=True)

with open(os.path.join(OUT_V3_TABLES, "v4_seleccion.json")) as f:
    SEL = json.load(f)
MODELO_ELEGIDO, PARAMS_ELEGIDOS = SEL["modelo_elegido"], ast.literal_eval(SEL["parametros_elegidos"])
MODELO_COMPETIDOR, PARAMS_COMPETIDOR = SEL["modelo_competidor"], ast.literal_eval(SEL["parametros_competidor"])
ESTANDARIZAR_ELEGIDO = MODELO_ELEGIDO in ("LR", "SVM")
ESTANDARIZAR_COMPETIDOR = MODELO_COMPETIDOR in ("LR", "SVM")


def guardar_y_hashear(obj, nombre):
    ruta = os.path.join(OUT_V3_MODELS, f"{nombre}.joblib")
    joblib.dump(obj, ruta)
    with open(ruta, "rb") as f:
        h = hashlib.sha256(f.read()).hexdigest()
    return ruta, h


def main():
    train3 = filas_de("train", "3")
    val3 = filas_de("val", "3")
    y_tr3 = train3["FDD"]
    w3 = pesos_clase(y_tr3)
    sw3 = y_tr3.map(w3).to_numpy()

    # D-V3-059 (OE2): columnas de entrada de los 4 clasificadores
    # supervisados (elegido/competidor, incl. las 10 semillas mas abajo):
    # S_RAW, o S_RAW+std_Ia_46+std_Ib_46 si CONJUNTO_PRINCIPAL=S_RAW_STD46.
    # B0-B4 y los detectores (IF/OCSVM/PCA) siguen con PRED_COLS/THERMAL_COLS,
    # sin cambios (control D-V3-059: identicos entre outputs/v3 y v3_std46).
    X_tr3_full, m_tr3 = columnas_modelo_validas(train3)
    X_va3_full, m_va3 = columnas_modelo_validas(val3)
    assert m_va3.all(), (
        f"D-V3-059: {int((~m_va3).sum())} fila(s) de validacion (pliegue 3) sin valor de std46."
    )
    X_tr3_mod, y_tr3_mod = X_tr3_full[m_tr3], y_tr3[m_tr3]
    X_va3_mod = X_va3_full[m_va3]
    w3_mod = pesos_clase(y_tr3_mod)
    sw3_mod = y_tr3_mod.map(w3_mod).to_numpy()

    hashes_rows = []

    # -- Elegido y competidor, entrenados con train del pliegue 3 ----------
    pipe_elegido = construir_pipeline(obtener_factory(MODELO_ELEGIDO, PARAMS_ELEGIDOS)(), ESTANDARIZAR_ELEGIDO)
    pipe_elegido.fit(X_tr3_mod, y_tr3_mod, clf__sample_weight=sw3_mod)
    ruta, h = guardar_y_hashear(pipe_elegido, f"elegido_{MODELO_ELEGIDO}")
    hashes_rows.append({"modelo": f"elegido_{MODELO_ELEGIDO}", "archivo": ruta, "sha256": h})

    pipe_competidor = construir_pipeline(obtener_factory(MODELO_COMPETIDOR, PARAMS_COMPETIDOR)(), ESTANDARIZAR_COMPETIDOR)
    pipe_competidor.fit(X_tr3_mod, y_tr3_mod, clf__sample_weight=sw3_mod)
    ruta, h = guardar_y_hashear(pipe_competidor, f"competidor_{MODELO_COMPETIDOR}")
    hashes_rows.append({"modelo": f"competidor_{MODELO_COMPETIDOR}", "archivo": ruta, "sha256": h})

    # -- Referencias B0-B4 --------------------------------------------------
    clase_mayor_b0 = y_tr3.mode().iloc[0]
    ruta, h = guardar_y_hashear({"clase_mayoritaria": clase_mayor_b0}, "B0")
    hashes_rows.append({"modelo": "B0", "archivo": ruta, "sha256": h})

    params_b1 = b1_fit(train3)
    ruta, h = guardar_y_hashear(params_b1, "B1")
    hashes_rows.append({"modelo": "B1", "archivo": ruta, "sha256": h})

    params_b2 = b2_fit(train3)
    # D-V3-042: el modelo congelado mantiene la calibracion con la
    # validation del pliegue 3 (como los detectores, D-V3-023); la fuga
    # corregida en desarrollo (v4_referencias.py) es calibrar con train, no
    # con la particion con la que luego se evalua -- aqui val3 nunca se usa
    # para evaluar B2 (eso ocurre en V5, sobre el bloque de prueba).
    umbral_b2, N0_b2, m_b2, far_b2 = b2_calibrar_umbral(params_b2, val3)
    ruta, h = guardar_y_hashear({**params_b2, "umbral": umbral_b2}, "B2")
    hashes_rows.append({"modelo": "B2", "archivo": ruta, "sha256": h})

    from sklearn.neighbors import NearestCentroid
    from sklearn.linear_model import LogisticRegression
    from config_v3 import THERMAL_COLS

    pipe_b3 = construir_pipeline(NearestCentroid(), True)
    pipe_b3.fit(train3[PRED_COLS], y_tr3)
    ruta, h = guardar_y_hashear(pipe_b3, "B3_centroide")
    hashes_rows.append({"modelo": "B3_centroide", "archivo": ruta, "sha256": h})

    # D-V3-043: B4 se entrena CON los mismos pesos de clase w_c=N/(K*n_c)
    # que RF/HGB (antes se entrenaba sin pesos); se conserva tambien la
    # version sin pesos (B4_sin_pesos) como artefacto congelado adicional,
    # solo para comparar el efecto -- no es el B4 de referencia.
    pipe_b4 = construir_pipeline(LogisticRegression(solver="lbfgs", max_iter=5000, random_state=RANDOM_STATE), True)
    pipe_b4.fit(train3[THERMAL_COLS], y_tr3, clf__sample_weight=sw3)
    ruta, h = guardar_y_hashear(pipe_b4, "B4_LR_termica")
    hashes_rows.append({"modelo": "B4_LR_termica", "archivo": ruta, "sha256": h})

    pipe_b4_sin_pesos = construir_pipeline(
        LogisticRegression(solver="lbfgs", max_iter=5000, random_state=RANDOM_STATE), True)
    pipe_b4_sin_pesos.fit(train3[THERMAL_COLS], y_tr3)
    ruta, h = guardar_y_hashear(pipe_b4_sin_pesos, "B4_sin_pesos")
    hashes_rows.append({"modelo": "B4_sin_pesos", "archivo": ruta, "sha256": h})

    # -- Detectores de una clase (ya ajustados/calibrados en v4_detectores.py,
    #    se reconstruyen aqui identicos -- misma semilla, mismo F0-train) --
    f0_train3 = train3[train3["FDD"] == "F0"]
    f0_val3 = val3[val3["FDD"] == "F0"]
    from sklearn.preprocessing import StandardScaler
    from sklearn.ensemble import IsolationForest
    from sklearn.svm import OneClassSVM
    from sklearn.decomposition import PCA

    scaler_f0 = StandardScaler().fit(f0_train3[PRED_COLS])
    X_f0_tr = scaler_f0.transform(f0_train3[PRED_COLS])
    X_f0_cal = scaler_f0.transform(f0_val3[PRED_COLS])

    iso = IsolationForest(n_estimators=300, max_samples="auto", contamination="auto", random_state=RANDOM_STATE)
    iso.fit(X_f0_tr)
    t_iso, *_ = umbral_empirico(-iso.decision_function(X_f0_cal))
    ruta, h = guardar_y_hashear({"scaler": scaler_f0, "model": iso, "threshold": t_iso}, "IsolationForest")
    hashes_rows.append({"modelo": "IsolationForest", "archivo": ruta, "sha256": h})

    ocsvm = OneClassSVM(kernel="rbf", gamma="scale", nu=0.05)
    ocsvm.fit(X_f0_tr)
    t_svm, *_ = umbral_empirico(-ocsvm.decision_function(X_f0_cal))
    ruta, h = guardar_y_hashear({"scaler": scaler_f0, "model": ocsvm, "threshold": t_svm}, "OneClassSVM")
    hashes_rows.append({"modelo": "OneClassSVM", "archivo": ruta, "sha256": h})

    pca_full = PCA(random_state=RANDOM_STATE).fit(X_f0_tr)
    var_acum = np.cumsum(pca_full.explained_variance_ratio_)
    n_comp = min(int(np.searchsorted(var_acum, 0.90) + 1), X_f0_tr.shape[1])
    pca = PCA(n_components=n_comp, random_state=RANDOM_STATE).fit(X_f0_tr)
    t2_tr = np.sum((pca.transform(X_f0_tr) ** 2) / pca.explained_variance_, axis=1)
    q_tr = np.sum((X_f0_tr - pca.inverse_transform(pca.transform(X_f0_tr))) ** 2, axis=1)
    t2_ref, q_ref = float(np.percentile(t2_tr, 95)), float(np.percentile(q_tr, 95))
    t2_cal = np.sum((pca.transform(X_f0_cal) ** 2) / pca.explained_variance_, axis=1)
    q_cal = np.sum((X_f0_cal - pca.inverse_transform(pca.transform(X_f0_cal))) ** 2, axis=1)
    score_cal = np.maximum(t2_cal / t2_ref, q_cal / q_ref)
    t_pca, *_ = umbral_empirico(score_cal)
    ruta, h = guardar_y_hashear({"scaler": scaler_f0, "model": pca, "t2_ref": t2_ref, "q_ref": q_ref,
                                   "threshold": t_pca}, "PCA_monitoring")
    hashes_rows.append({"modelo": "PCA_monitoring", "archivo": ruta, "sha256": h})

    hashes_df = pd.DataFrame(hashes_rows)
    hashes_df.to_csv(os.path.join(OUT_V3_TABLES, "v4_modelos_hashes.csv"), index=False)
    print("Guardado: v4_modelos_hashes.csv")
    print(hashes_df.to_string(index=False))

    # -- Manifiesto: hash tambien, para registrar junto con los modelos ----
    manifiesto_path = os.path.join(OUT_V3, "manifiesto_particiones.csv")
    with open(manifiesto_path, "rb") as f:
        hash_manifiesto = hashlib.sha256(f.read()).hexdigest()
    print(f"\nHash de manifiesto_particiones.csv (congelado junto con los modelos): {hash_manifiesto}")

    # -- Variabilidad algoritmica: 10 semillas, elegido y competidor, en pliegue 3 --
    semilla_rows = []
    for nombre_modelo, familia, params, estandarizar in [
        ("elegido", MODELO_ELEGIDO, PARAMS_ELEGIDOS, ESTANDARIZAR_ELEGIDO),
        ("competidor", MODELO_COMPETIDOR, PARAMS_COMPETIDOR, ESTANDARIZAR_COMPETIDOR),
    ]:
        for semilla in range(10):
            params_semilla = dict(params)
            factory = obtener_factory(familia, params_semilla)
            estim = factory()
            if hasattr(estim, "random_state"):
                estim.random_state = semilla
            pipe = construir_pipeline(estim, estandarizar)
            pipe.fit(X_tr3_mod, y_tr3_mod, clf__sample_weight=sw3_mod)
            y_pred = pipe.predict(X_va3_mod)
            mf1 = macro_f1(val3["FDD"][m_va3], y_pred, CLASS_ORDER)
            semilla_rows.append({"modelo": nombre_modelo, "familia": familia, "semilla": semilla, "macro_f1_T3": mf1})
    semillas_df = pd.DataFrame(semilla_rows)
    semillas_df.to_csv(os.path.join(OUT_V3_TABLES, "v4_semillas.csv"), index=False)
    print("\nGuardado: v4_semillas.csv")
    print(semillas_df.groupby("modelo")["macro_f1_T3"].agg(["mean", "min", "max"]).to_string())

    with open(os.path.join(OUT_V3_TABLES, "v4_hash_manifiesto_congelado.json"), "w") as f:
        json.dump({"hash_manifiesto_particiones": hash_manifiesto}, f, indent=2)


if __name__ == "__main__":
    main()
