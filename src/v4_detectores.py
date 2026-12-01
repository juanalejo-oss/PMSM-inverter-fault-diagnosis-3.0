"""
V4 PASO 7 - Detectores de una clase y umbral empirico (protocolo_v3.md Sec.
5.4, 6.2). Ajuste SOLO con F0 del entrenamiento del pliegue 3; calibracion
SOLO con F0 de la validacion del pliegue 3. Ninguna etiqueta F1-F8 se usa
para fijar ningun parametro. El bloque de prueba NO se usa.

Outputs:
  outputs/v3/tables/v4_umbrales.csv
"""

import os
import numpy as np
import pandas as pd

from config_v3 import OUT_V3_TABLES, PRED_COLS
from v4_comun import filas_de, RANDOM_STATE


def umbral_empirico(scores_f0_calibracion):
    """Protocolo Sec. 6.2: m = floor(0.05*N0); t = menor valor tal que
    #{s_F0 > t} <= m (estadistico de orden, desigualdad estricta).
    Devuelve t, N0, m, numero de empates en el valor t."""
    s = np.sort(np.asarray(scores_f0_calibracion))
    N0 = len(s)
    m = int(np.floor(0.05 * N0))
    t = s[N0 - m - 1] if m < N0 else s[0]
    far_resultante = float(np.sum(s > t) / N0) if N0 else np.nan
    n_empates = int(np.sum(s == t))
    return float(t), N0, m, n_empates, far_resultante


def main():
    train3 = filas_de("train", "3")
    val3 = filas_de("val", "3")
    f0_train = train3[train3["FDD"] == "F0"]
    f0_cal = val3[val3["FDD"] == "F0"]

    from sklearn.preprocessing import StandardScaler
    from sklearn.ensemble import IsolationForest
    from sklearn.svm import OneClassSVM
    from sklearn.decomposition import PCA

    scaler = StandardScaler().fit(f0_train[PRED_COLS])
    X_f0_train = scaler.transform(f0_train[PRED_COLS])
    X_f0_cal = scaler.transform(f0_cal[PRED_COLS])

    filas = []

    # -- Isolation Forest (protocolo 5.4: n_estimators=300, max_samples=auto) --
    iso = IsolationForest(n_estimators=300, max_samples="auto", contamination="auto", random_state=RANDOM_STATE)
    iso.fit(X_f0_train)
    scores_cal = -iso.decision_function(X_f0_cal)  # mayor = mas anomalo
    t, N0, m, emp, far = umbral_empirico(scores_cal)
    filas.append({"detector": "IsolationForest", "t": t, "N0": N0, "m": m, "empates": emp, "FAR_calibracion": far})

    # -- One-Class SVM (protocolo 5.4: RBF, gamma=scale, nu=0.05 fijo) ------
    ocsvm = OneClassSVM(kernel="rbf", gamma="scale", nu=0.05)
    ocsvm.fit(X_f0_train)
    scores_cal = -ocsvm.decision_function(X_f0_cal)
    t, N0, m, emp, far = umbral_empirico(scores_cal)
    filas.append({"detector": "OneClassSVM", "t": t, "N0": N0, "m": m, "empates": emp, "FAR_calibracion": far})

    # -- PCA: T2/T2_ref, Q/Q_ref; T2_ref,Q_ref = percentil 95 en F0-train ---
    pca_full = PCA(random_state=RANDOM_STATE).fit(X_f0_train)
    var_acum = np.cumsum(pca_full.explained_variance_ratio_)
    n_comp = int(np.searchsorted(var_acum, 0.90) + 1)
    n_comp = min(n_comp, X_f0_train.shape[1])
    pca = PCA(n_components=n_comp, random_state=RANDOM_STATE).fit(X_f0_train)

    def t2_q(X):
        scores = pca.transform(X)
        eigv = pca.explained_variance_
        t2 = np.sum((scores ** 2) / eigv, axis=1)
        recon = pca.inverse_transform(scores)
        q = np.sum((X - recon) ** 2, axis=1)
        return t2, q

    t2_train, q_train = t2_q(X_f0_train)
    t2_ref = float(np.percentile(t2_train, 95))
    q_ref = float(np.percentile(q_train, 95))
    t2_cal, q_cal = t2_q(X_f0_cal)
    score_pca_cal = np.maximum(t2_cal / t2_ref, q_cal / q_ref)
    t, N0, m, emp, far = umbral_empirico(score_pca_cal)
    filas.append({"detector": "PCA_monitoring", "t": t, "N0": N0, "m": m, "empates": emp, "FAR_calibracion": far,
                   "n_componentes": n_comp, "varianza_explicada": float(var_acum[n_comp - 1]),
                   "T2_ref": t2_ref, "Q_ref": q_ref})

    umbrales_df = pd.DataFrame(filas)
    umbrales_df.to_csv(os.path.join(OUT_V3_TABLES, "v4_umbrales.csv"), index=False)
    print("Guardado: v4_umbrales.csv")
    print(umbrales_df.to_string(index=False))

    assert (umbrales_df["FAR_calibracion"] <= 0.05 + 1e-9).all(), "FAR en calibracion > 5% en algun detector"
    print("\nAsercion FAR en calibracion <= 5% (los 3 detectores): PASS")


if __name__ == "__main__":
    main()
