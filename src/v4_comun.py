"""
V4 - Utilidades comunes (protocolo_v3.md Sec. 2, 5, 6): acceso a particiones
congeladas en V2, tareas T1/T2/T3, pesos de clase, evaluacion promediada
sobre los 3 pliegues de DESARROLLO (el bloque de prueba nunca se usa aqui).
"""

import os
import time
import numpy as np
import pandas as pd

from config_v3 import DATASET_V3_CSV, OUT_V3, CLASS_ORDER, PRED_COLS

RANDOM_STATE = 42
FAMILIA = {"F0": "Normal", "F1": "OC", "F2": "OC", "F3": "SC", "F4": "SC",
           "F5": "SC", "F6": "Thermal", "F7": "Thermal", "F8": "Thermal"}
FAMILIA_ORDER = ["Normal", "OC", "SC", "Thermal"]

df = pd.read_csv(DATASET_V3_CSV)
manifiesto = pd.read_csv(os.path.join(OUT_V3, "manifiesto_particiones.csv"))
manifiesto["pliegue"] = manifiesto["pliegue"].astype(str)
df_idx = df.set_index(["FDD", "row_id"])


def filas_de(particion, pliegue, clase=None):
    """Mismo helper de V3 (src/v3_variables.py), reusado aqui: indice
    (FDD,row_id), unico en todo el dataset (D-V3-015)."""
    sel = manifiesto[(manifiesto["particion"] == particion) & (manifiesto["pliegue"] == pliegue)]
    if clase is not None:
        sel = sel[sel["clase"] == clase]
    idx = list(zip(sel["clase"], sel["row_id"]))
    out = df_idx.loc[idx].reset_index()
    out.index = pd.MultiIndex.from_frame(out[["FDD", "row_id"]])
    return out


def pesos_clase(y_train):
    """w_c = N_train / (K * n_c). Verifica Sum(n_c*w_c) == N_train."""
    counts = y_train.value_counts()
    K = counts.shape[0]
    N = len(y_train)
    w = N / (K * counts)
    assert abs((counts * w).sum() - N) < 1e-6
    return w.to_dict()


def familia_de(y):
    return y.map(FAMILIA)


def metricas_t1(y_true, y_pred):
    """T1: F0 vs falla. TN=C00; FP=fila0,col>0; FN=col0,fila>0; TP=resto."""
    y_true_bin = (y_true != "F0").astype(int).to_numpy()
    y_pred_bin = (pd.Series(y_pred, index=y_true.index) != "F0").astype(int).to_numpy()
    tn = int(np.sum((y_true_bin == 0) & (y_pred_bin == 0)))
    fp = int(np.sum((y_true_bin == 0) & (y_pred_bin == 1)))
    fn = int(np.sum((y_true_bin == 1) & (y_pred_bin == 0)))
    tp = int(np.sum((y_true_bin == 1) & (y_pred_bin == 1)))
    recall = tp / (tp + fn) if (tp + fn) > 0 else np.nan
    far = fp / (fp + tn) if (fp + tn) > 0 else np.nan
    especificidad = tn / (tn + fp) if (tn + fp) > 0 else np.nan
    precision = tp / (tp + fp) if (tp + fp) > 0 else np.nan
    fnr = fn / (fn + tp) if (fn + tp) > 0 else np.nan
    # D-V3-042: si TP=0 pero precision y recall estan definidos (FP+TN>0 y
    # FN+TP>0), F1=0 (TP=0 nunca indefine F1); antes "precision and recall"
    # trataba precision=0.0 como falsy y daba NaN por error.
    if np.isnan(precision) or np.isnan(recall):
        f1 = np.nan
    elif (precision + recall) > 0:
        f1 = 2 * precision * recall / (precision + recall)
    else:
        f1 = 0.0
    return {"TP": tp, "FP": fp, "FN": fn, "TN": tn, "recall_falla": recall,
            "FAR": far, "especificidad": especificidad, "precision": precision,
            "FNR": fnr, "F1": f1}


def macro_f1(y_true, y_pred, labels):
    from sklearn.metrics import f1_score
    return float(f1_score(y_true, y_pred, labels=labels, average="macro", zero_division=np.nan))


def balanced_accuracy(y_true, y_pred):
    from sklearn.metrics import balanced_accuracy_score
    return float(balanced_accuracy_score(y_true, y_pred))


def tamano_modelo_bytes(modelo):
    import io
    import joblib
    buf = io.BytesIO()
    joblib.dump(modelo, buf)
    return buf.tell()


ESTANDARIZAR_POR_FAMILIA = {"LR": True, "RF": False, "HGB": False, "SVM": True, "B3": True, "B4": True}


def obtener_factory(familia, params):
    """Factory reutilizable (tabla 5.2) para reconstruir el estimador de
    cualquier configuracion ya evaluada en v4_busqueda_completa.csv, sin
    tener que importar src/v4_busqueda.py (que ejecuta la busqueda completa
    al importarse)."""
    from sklearn.linear_model import LogisticRegression
    from sklearn.ensemble import RandomForestClassifier, HistGradientBoostingClassifier
    from sklearn.svm import SVC
    if familia == "LR":
        return lambda: LogisticRegression(solver="lbfgs", max_iter=5000, random_state=RANDOM_STATE, **params)
    if familia == "RF":
        return lambda: RandomForestClassifier(n_estimators=300, bootstrap=True, random_state=RANDOM_STATE,
                                                n_jobs=-1, **params)
    if familia == "HGB":
        return lambda: HistGradientBoostingClassifier(early_stopping=False, random_state=RANDOM_STATE, **params)
    if familia == "SVM":
        return lambda: SVC(kernel="rbf", probability=True, random_state=RANDOM_STATE, **params)
    raise ValueError(familia)


def construir_pipeline(estimador, estandarizar):
    from sklearn.pipeline import Pipeline
    from sklearn.preprocessing import StandardScaler
    if estandarizar:
        return Pipeline([("scaler", StandardScaler()), ("clf", estimador)])
    return Pipeline([("clf", estimador)])


def evaluar_configuracion(estimador_factory, estandarizar, pliegues=("1", "2", "3"),
                           features=None, sample_weight_on=True):
    """Ajusta SOLO con el entrenamiento de cada pliegue (peso de clase
    calculado con ESE train); evalua en la validacion del MISMO pliegue.
    Promedia T3 (macro-F1 9 clases), T2 (macro-F1 por familia) y T1 (FAR,
    recall) sobre los pliegues dados. Tarea T3 con politica P1 (argmax).

    D-V3-059 (OE2): si `features` es None (por defecto), las entradas de
    los 4 clasificadores supervisados se construyen con
    features_v3.columnas_modelo (S_RAW, o S_RAW + std_Ia_46 + std_Ib_46 si
    config_v3.CONJUNTO_PRINCIPAL=='S_RAW_STD46'); las filas sin valor de std
    (las primeras 45 de cada sub-segmento) se excluyen de train y de val, y
    se verifica que NINGUNA fila de val quede excluida (si alguna lo
    necesitara, se detiene con AssertionError: la causal de D-V3-059 asume
    que esos huecos caen solo al inicio de cada corrida, dentro de train).
    Si `features` es una lista explicita de columnas, se usa tal cual (via
    de escape, comportamiento identico al de antes de D-V3-059)."""
    from features_v3 import columnas_modelo_validas
    filas = []
    for p in pliegues:
        train = filas_de("train", p)
        val = filas_de("val", p)
        if features is None:
            X_tr_full, m_tr = columnas_modelo_validas(train)
            X_va_full, m_va = columnas_modelo_validas(val)
            assert m_va.all(), (
                f"D-V3-059: {int((~m_va).sum())} fila(s) de validacion (pliegue {p}) sin "
                f"valor de std46; la causal se detiene (protocolo D-V3-059, paso 1)."
            )
            X_tr, y_tr = X_tr_full[m_tr], train["FDD"][m_tr]
            X_va, y_va = X_va_full, val["FDD"]
        else:
            X_tr, y_tr = train[features], train["FDD"]
            X_va, y_va = val[features], val["FDD"]
        w = pesos_clase(y_tr)
        sw = y_tr.map(w).to_numpy() if sample_weight_on else None

        estimador = estimador_factory()
        pipe = construir_pipeline(estimador, estandarizar)
        t0 = time.time()
        if sw is not None:
            pipe.fit(X_tr, y_tr, clf__sample_weight=sw)
        else:
            pipe.fit(X_tr, y_tr)
        fit_time = time.time() - t0

        y_pred = pipe.predict(X_va)
        mf1_t3 = macro_f1(y_va, y_pred, CLASS_ORDER)
        fam_true, fam_pred = familia_de(y_va), familia_de(pd.Series(y_pred, index=y_va.index))
        mf1_t2 = macro_f1(fam_true, fam_pred, FAMILIA_ORDER)
        m_t1 = metricas_t1(y_va, y_pred)

        filas.append({
            "pliegue": p, "macro_f1_T3": mf1_t3, "macro_f1_T2": mf1_t2,
            "FAR_T1": m_t1["FAR"], "recall_falla_T1": m_t1["recall_falla"],
            "fit_time_s": fit_time, "tamano_bytes": tamano_modelo_bytes(pipe),
            "n_train": len(X_tr), "n_val": len(X_va),
        })
    return pd.DataFrame(filas)


DEV_FRAC = 0.80


def construir_pliegues_desarrollo(G):
    """Reconstruye, SOLO en desarrollo (nunca toca el bloque de prueba),
    los 3 pliegues hacia adelante para un G distinto al congelado en V2
    (protocolo Sec. 3.2, misma logica que src/v2_particiones.py PASO 4).
    Devuelve {pliegue: {'train': df, 'val': df}} para p en {1,2,3}, y un
    resumen de tamanos/soporte por clase."""
    resumen_rows = []
    pliegues = {p: {"train": [], "val": []} for p in [1, 2, 3]}
    for cls in CLASS_ORDER:
        sub = df[df["FDD"] == cls].sort_values("row_id")
        n = len(sub)
        n_dev_total = int(np.floor(n * DEV_FRAC))
        dev_final = sub.iloc[:n_dev_total - G]
        D = len(dev_final)
        V = int(np.floor(D / 6)) if D > 0 else 0
        for p in [1, 2, 3]:
            ini_val = D - (4 - p) * V
            fin_val = D - (3 - p) * V if p < 3 else D
            fin_train = max(ini_val - G, 0)
            train_p = dev_final.iloc[0:fin_train]
            val_p = dev_final.iloc[ini_val:fin_val]
            pliegues[p]["train"].append(train_p)
            pliegues[p]["val"].append(val_p)
            resumen_rows.append({"G": G, "clase": cls, "pliegue": p,
                                  "n_train": len(train_p), "n_val": len(val_p)})
    for p in [1, 2, 3]:
        pliegues[p]["train"] = pd.concat(pliegues[p]["train"])
        pliegues[p]["val"] = pd.concat(pliegues[p]["val"])
    return pliegues, pd.DataFrame(resumen_rows)


def promedio_pliegues(df_metricas):
    cols = ["macro_f1_T3", "macro_f1_T2", "FAR_T1", "recall_falla_T1", "fit_time_s", "tamano_bytes"]
    out = {c: float(df_metricas[c].mean()) for c in cols}
    out["std_macro_f1_T3"] = float(df_metricas["macro_f1_T3"].std())
    return out
