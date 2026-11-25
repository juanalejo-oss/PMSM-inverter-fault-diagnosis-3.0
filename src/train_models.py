"""
F4 - Protocolo de validacion y antifuga
F5 - Baselines y entrenamiento secuencial

Este script fija, ANTES de entrenar cualquier modelo, el protocolo completo de
particion, metricas y antifuga exigido por Plan_Maestro_Ejecutar.md F4, y luego
entrena y selecciona el modelo candidato de F5 reutilizando exactamente esas
funciones (no se redefine el split ni las metricas en F5).

Decisiones F4 aplicadas (ver ops/decision_log.md, seccion F4):
  - D-F4-001: unidad experimental = corrida unica por clase (D-F1-007).
  - D-F4-002: split temporal bloqueado por clase 60/20/20 (train/val/test),
    segmento inicial/intermedio/final, sin mezclar clases ni solapar.
  - D-F4-003: metricas binarias y multiclase fijadas antes de entrenar.
  - D-F4-004: pesos de clase obligatorios, calculados SOLO con train.
  - D-F4-005: Temp_Diff_Max recalculado usando SOLO la mediana de F0 del
    train (cumple la advertencia de fuga registrada en D-F3-002).
  - D-F4-006: confirmacion de confound termico F6-F8 en el split.
  - D-F4-007: N efectivo de test por clase, limitacion si N < 80.
  - D-REVGM-001 (revision del director, 2026-11): GAP=50 muestras descartadas
    entre train/validation y entre validation/test, por clase, para evitar
    que muestras casi-identicas por autocorrelacion (rho_lag1 > 0.92 en
    clases de falla, ver f4_temporal_dependence.csv) queden repartidas entre
    particiones distintas.

Decisiones F5 aplicadas (ver ops/decision_log.md, seccion F5):
  - D-F5-001: baseline fisico de dos reglas (termica obligatoria F6-F8 +
    desequilibrio de corriente), umbrales calibrados SOLO con train.
  - D-F5-002: baseline supervisado simple (Logistic Regression) y dos
    candidatos (Random Forest, HistGradientBoosting), sin XGBoost (evita
    dependencia externa; HistGradientBoosting ya es nativo de scikit-learn).
  - D-F5-003: pesos de clase de F4 aplicados via sample_weight en el fit.
  - D-F5-004: seleccion de candidato final por macro-F1 en validation con
    desempates (recall de falla, tasa de falsas alarmas, tiempo de ajuste).
  - D-F5-005: analisis de importancia T1/T2/T3 vs Temp_Diff_Max (D-F2-006).
  - D-F5-006: test final permanece sin abrir (blindado) durante toda la fase.

Outputs generados (F4):
  data/processed/dataset_split.csv
  outputs/tables/split_sizes.csv
  outputs/tables/f4_leakage_risks.csv
  outputs/tables/f4_thermal_confound_split.csv
  outputs/tables/f4_class_weights.csv
  outputs/figures/f4_split_diagram.png

Outputs generados (F5 Rama A — supervisada):
  outputs/tables/f5_baseline_rules.csv
  outputs/tables/validation_comparison.csv
  outputs/tables/f5_candidate_hyperparams.csv
  outputs/tables/f5_feature_importance.csv
  outputs/tables/f5_thermal_baseline_vs_candidate.csv
  outputs/figures/f5_validation_comparison.png
  outputs/models/{baseline_LR,RandomForest,HistGradientBoosting}.joblib

Outputs generados (F5 Rama B — one-class, revision del tutor 2026-09-07):
  outputs/tables/f5_unsupervised_hyperparams.csv
  outputs/tables/f5_pca_limits.csv
  outputs/tables/f5_unsupervised_recall_by_fault.csv
  outputs/tables/f5_unsupervised_validation_comparison.csv
  outputs/figures/f5_supervised_vs_unsupervised_binary.png
  outputs/models/{IsolationForest,OneClassSVM,PCA_monitoring}.joblib

Outputs generados (F4-REV — revision del tutor 2026-09-07):
  outputs/tables/f4_experimental_unit.csv
  outputs/tables/f4_temporal_dependence.csv
  outputs/tables/f4_split_sensitivity.csv

Fuente de datos: data/processed/dataset_canonical.csv
Ejecucion: python src/train_models.py
Requisito previo: python src/build_dataset.py (F3)
"""

import os
import time
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# -- Rutas ----------------------------------------------------------------
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CANONICAL_CSV = os.path.join(ROOT, "data", "processed", "dataset_canonical.csv")
OUT_SPLIT_CSV = os.path.join(ROOT, "data", "processed", "dataset_split.csv")
OUT_TABLES = os.path.join(ROOT, "outputs", "tables")
OUT_FIGS = os.path.join(ROOT, "outputs", "figures")
OUT_MODELS = os.path.join(ROOT, "outputs", "models")

os.makedirs(OUT_TABLES, exist_ok=True)
os.makedirs(OUT_FIGS, exist_ok=True)
os.makedirs(OUT_MODELS, exist_ok=True)

PRED_COLS = ["Ia", "Ib", "VDC", "IDC", "T1", "T2", "T3", "VD"]
THERMAL_COLS = ["T1", "T2", "T3"]
OT_CLASSES = ["F6", "F7", "F8"]
ELECTRICAL_CLASSES = ["F1", "F2", "F3", "F4", "F5"]
CLASS_ORDER = ["F0", "F1", "F2", "F3", "F4", "F5", "F6", "F7", "F8"]
SPLIT_ORDER = ["train", "validation", "test"]

# D-F5: semilla unica para todo el pipeline de entrenamiento.
RANDOM_STATE = 42
# D-F5-005: Nivel 1 (variables originales) + Temp_Diff_Max, feature diferencial
# ya mandatada en F2/F3/F4 para mitigar el confound F6-F8 (no es una ventana
# ni una caracteristica ad-hoc: es el mismo feature que D-F2-006 exige analizar).
FEATURES = PRED_COLS + ["Temp_Diff_Max"]
# Diferencia de macro-F1 en validation considerada "empate" (Plan Maestro F5.5).
MACRO_F1_TIE_MARGIN = 0.01

# D-F4-002: proporciones de split temporal bloqueado por clase/corrida.
TRAIN_FRAC = 0.60
VAL_FRAC = 0.20
# test = resto (~0.20)

# D-REVGM-001: brecha antifuga entre particiones (muestras descartadas, no
# usadas), igual al desfase de decorrelacion termica observado en
# f4_temporal_dependence.csv (T1/T2/T3: lag_decorrelacion entre 47 y 50).
GAP = 50

# D-F4-007: umbral minimo de N efectivo en test para confiabilidad de la metrica por clase.
N_EFFECTIVE_MIN = 80

PALETTE_SPLIT = {"train": "#4C72B0", "validation": "#DD8452", "test": "#C44E52", "gap": "#BFBFBF"}


# ══════════════════════════════════════════════════════════════════════════
# 1. SPLIT TEMPORAL BLOQUEADO POR CLASE (D-F4-001, D-F4-002)
# ══════════════════════════════════════════════════════════════════════════
def temporal_split(df, train_frac=TRAIN_FRAC, val_frac=VAL_FRAC, gap=0):
    """Asigna train/validation/test por clase respetando el orden cronologico
    original de cada corrida: primer segmento -> train, segmento intermedio
    -> validation, segmento final -> test. No se mezclan clases ni se
    solapan ventanas entre grupos.

    D-REVGM-001: si gap > 0, se descartan `gap` muestras contiguas entre
    train y validation, y otras `gap` entre validation y test (marcadas como
    split='gap', excluidas de entrenamiento y evaluacion en todo el resto
    del pipeline). train_frac/val_frac se aplican sobre el resto
    (n - 2*gap), no sobre n, para mantener las proporciones 60/20/20 del
    protocolo original sobre las muestras efectivamente usadas."""
    assignments = []
    for cls in df["FDD"].unique():
        idx = df.index[df["FDD"] == cls]  # orden original preservado (sin mezcla)
        n = len(idx)
        remaining = n - 2 * gap
        assert remaining > 0, f"Clase {cls}: GAP={gap} no deja muestras utilizables (n={n})"
        n_train = int(np.floor(remaining * train_frac))
        n_val = int(np.floor(remaining * val_frac))
        n_test = remaining - n_train - n_val
        labels = np.array(
            ["train"] * n_train + ["gap"] * gap +
            ["validation"] * n_val + ["gap"] * gap +
            ["test"] * n_test
        )
        assignments.append(pd.Series(labels, index=idx))
    split_col = pd.concat(assignments).reindex(df.index)
    return split_col


# ══════════════════════════════════════════════════════════════════════════
# 2. RECALCULO DE Temp_Diff_Max SOLO CON TRAIN (D-F4-005, cumple D-F3-002)
# ══════════════════════════════════════════════════════════════════════════
def recompute_temp_diff_max(df):
    """Recalcula Temp_Diff_Max usando UNICAMENTE la mediana de F0 dentro de
    train, y aplica esa constante fija a train/validation/test. Evita la
    fuga senalada en D-F3-002 (donde F3 uso la mediana global de F0)."""
    train_f0 = df[(df["split"] == "train") & (df["FDD"] == "F0")]
    f0_median_train = {c: train_f0[c].median() for c in THERMAL_COLS}
    t_ref_max = max(f0_median_train.values())
    temp_diff = t_ref_max - df[THERMAL_COLS].min(axis=1)
    return temp_diff, f0_median_train, t_ref_max


# ══════════════════════════════════════════════════════════════════════════
# 3. PESOS DE CLASE — SOLO CON TRAIN (D-F4-004, obligatorio por Plan F4.7)
# ══════════════════════════════════════════════════════════════════════════
def compute_class_weights(y_train):
    """Pesos inversamente proporcionales a la frecuencia en train
    (formula tipo 'balanced': n_samples / (n_classes * count_clase))."""
    counts = y_train.value_counts()
    n_samples = len(y_train)
    n_classes = counts.shape[0]
    weights = n_samples / (n_classes * counts)
    return weights.to_dict()


# ══════════════════════════════════════════════════════════════════════════
# 4. METRICAS FIJADAS ANTES DE ENTRENAR (D-F4-003)
#    Se definen aqui como funciones fijas; F5/F6 las importan sin redefinirlas.
# ══════════════════════════════════════════════════════════════════════════
def binary_metrics(y_true, y_pred):
    """y_true/y_pred: 0=Normal, 1=Falla. Retorna dict con las metricas
    binarias fijadas en el Plan Maestro F4.4, mas FNR (revision del tutor,
    2026-09-07: "anadir FNR y precision por clase")."""
    from sklearn.metrics import recall_score, precision_score, f1_score, confusion_matrix
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    recall_falla = recall_score(y_true, y_pred, pos_label=1, zero_division=0)
    specificity = tn / (tn + fp) if (tn + fp) > 0 else np.nan
    precision = precision_score(y_true, y_pred, pos_label=1, zero_division=0)
    f1 = f1_score(y_true, y_pred, pos_label=1, zero_division=0)
    false_alarm_rate = fp / (fp + tn) if (fp + tn) > 0 else np.nan
    fnr = fn / (fn + tp) if (fn + tp) > 0 else np.nan
    return {
        "recall_falla": recall_falla,
        "specificity": specificity,
        "precision": precision,
        "f1": f1,
        "false_alarm_rate": false_alarm_rate,
        "fnr": fnr,
        "balanced_accuracy_bin": (recall_falla + specificity) / 2,
    }


def multiclass_metrics(y_true, y_pred, labels=CLASS_ORDER):
    """Retorna dict con macro-F1, balanced accuracy, F1/recall/precision por
    clase y matriz de confusion normalizada, fijadas en el Plan Maestro F4.4
    (precision por clase anadida por revision del tutor, 2026-09-07)."""
    from sklearn.metrics import (
        f1_score, balanced_accuracy_score, recall_score, precision_score, confusion_matrix,
    )
    macro_f1 = f1_score(y_true, y_pred, labels=labels, average="macro", zero_division=0)
    balanced_acc = balanced_accuracy_score(y_true, y_pred)
    f1_per_class = dict(zip(labels, f1_score(y_true, y_pred, labels=labels, average=None, zero_division=0)))
    recall_per_class = dict(zip(labels, recall_score(y_true, y_pred, labels=labels, average=None, zero_division=0)))
    precision_per_class = dict(zip(labels, precision_score(y_true, y_pred, labels=labels, average=None, zero_division=0)))
    cm = confusion_matrix(y_true, y_pred, labels=labels)
    cm_norm = cm.astype(float) / cm.sum(axis=1, keepdims=True)
    return {
        "macro_f1": macro_f1,
        "balanced_accuracy": balanced_acc,
        "f1_per_class": f1_per_class,
        "recall_per_class": recall_per_class,
        "precision_per_class": precision_per_class,
        "confusion_matrix": cm,
        "confusion_matrix_normalized": cm_norm,
    }


# ══════════════════════════════════════════════════════════════════════════
# 5. PIPELINE ANTIFUGA — ESCALAMIENTO SOLO CON TRAIN (Plan F4.5, T5)
# ══════════════════════════════════════════════════════════════════════════
def build_preprocessing_pipeline():
    """Pipeline de preprocesamiento que F5 debe ajustar (.fit) UNICAMENTE
    sobre train y aplicar (.transform) sobre validation/test. No incluye
    seleccion de variables ni tuning: esos pasos se agregan en F5 dentro del
    mismo Pipeline para garantizar que tambien se ajusten solo con train."""
    from sklearn.pipeline import Pipeline
    from sklearn.preprocessing import StandardScaler
    return Pipeline([("scaler", StandardScaler())])


# ══════════════════════════════════════════════════════════════════════════
# 6. BASELINE FISICO (Nivel A, D-F5-001) — umbrales calibrados SOLO con train
# ══════════════════════════════════════════════════════════════════════════
def fit_baseline_fisico(df_train):
    """Calibra los umbrales del baseline fisico usando UNICAMENTE train:
      - Regla termica (obligatoria F6-F8): percentil 1 de F0 en train por
        sensor T1/T2/T3. Por debajo del umbral = rama caliente (ADC inverso).
        El patron de ramas calientes reproduce la taxonomia fisica exacta:
        F6=solo T1 (HB1), F7=T1 y T2 (HB1+HB2), F8=solo T3 (HB3).
      - Regla de desequilibrio de corriente (familia OC/SC): percentil 10 de
        |Ia-Ib| en F0 train. Los cortocircuitos/circuitos abiertos reducen la
        amplitud de oscilacion de fase observada instante a instante.
    """
    f0 = df_train[df_train["FDD"] == "F0"]
    thermal_thr = {c: float(np.percentile(f0[c], 1)) for c in THERMAL_COLS}
    imbalance = (f0["Ia"] - f0["Ib"]).abs()
    imbalance_thr = float(np.percentile(imbalance, 10))
    # Mejor estimacion puntual para la familia electrica: clase mas frecuente
    # en train (el baseline no tiene, con solo 2 sensores de corriente, base
    # fisica suficiente para resolver el subtipo OC/SC o la rama exacta).
    electrical_mode = df_train[df_train["FDD"].isin(ELECTRICAL_CLASSES)]["FDD"].mode().iloc[0]
    return {
        "thermal_thr": thermal_thr,
        "imbalance_thr": imbalance_thr,
        "electrical_mode": electrical_mode,
    }


def predict_baseline_fisico(df, params):
    t1_low = df["T1"] < params["thermal_thr"]["T1"]
    t2_low = df["T2"] < params["thermal_thr"]["T2"]
    t3_low = df["T3"] < params["thermal_thr"]["T3"]
    imbalance = (df["Ia"] - df["Ib"]).abs()
    electrical = imbalance < params["imbalance_thr"]

    pred = np.full(len(df), "F0", dtype=object)
    pred[electrical.to_numpy()] = params["electrical_mode"]
    # La regla termica tiene prioridad (AUC >= 0.998, QA-F2-01): sobreescribe
    # cualquier disparo simultaneo de la regla electrica.
    pred[(t1_low & ~t2_low).to_numpy()] = "F6"
    pred[(t1_low & t2_low).to_numpy()] = "F7"
    pred[(~t1_low & t3_low).to_numpy()] = "F8"
    return pred


def predict_baseline_termico_absoluto(df, params):
    """Baseline de temperatura absoluta OBLIGATORIO para F6-F8 (Plan F5,
    Nivel A): resuelve unicamente entre {F6, F7, F8} usando T1/T2/T3 en
    cuentas ADC crudas, para cuantificar cuanto del desempeno se explica por
    nivel termico absoluto y no por una firma dinamica de falla."""
    t1_low = df["T1"] < params["thermal_thr"]["T1"]
    t2_low = df["T2"] < params["thermal_thr"]["T2"]
    t3_low = df["T3"] < params["thermal_thr"]["T3"]
    pred = np.full(len(df), "F8", dtype=object)  # default si no encaja T1/T2
    pred[(t1_low & t2_low).to_numpy()] = "F7"
    pred[(t1_low & ~t2_low).to_numpy()] = "F6"
    return pred


# ══════════════════════════════════════════════════════════════════════════
# 7. MODELOS SUPERVISADOS (Nivel B y C, D-F5-002)
# ══════════════════════════════════════════════════════════════════════════
def get_candidate_models():
    from sklearn.linear_model import LogisticRegression
    from sklearn.ensemble import RandomForestClassifier, HistGradientBoostingClassifier
    return {
        "baseline_LR": LogisticRegression(max_iter=2000, random_state=RANDOM_STATE),
        "RandomForest": RandomForestClassifier(n_estimators=300, max_depth=None,
                                                random_state=RANDOM_STATE, n_jobs=-1),
        "HistGradientBoosting": HistGradientBoostingClassifier(random_state=RANDOM_STATE),
    }


def predict_with_threshold(pipe, X, threshold):
    """D-REVGM-004: decision binaria 'falla' si 1-P(F0) > threshold (elegido
    SOLO en validation, ver select_threshold_far_target); si es falla, la
    clase predicha es la de mayor probabilidad entre F1-F8; si no, F0."""
    proba = pipe.predict_proba(X)
    classes = np.array(pipe.named_steps["clf"].classes_)
    f0_idx = int(np.where(classes == "F0")[0][0])
    fault_col_idx = np.where(classes != "F0")[0]
    fault_classes = classes[fault_col_idx]
    score_fault = 1 - proba[:, f0_idx]
    is_fault = score_fault > threshold
    pred = np.full(len(score_fault), "F0", dtype=object)
    if is_fault.any():
        rows = np.where(is_fault)[0]
        best = np.argmax(proba[np.ix_(rows, fault_col_idx)], axis=1)
        pred[rows] = fault_classes[best]
    return pred


def fit_and_evaluate(name, estimator, X_train, y_train, sample_weight, X_val, y_val):
    from sklearn.pipeline import Pipeline
    from sklearn.preprocessing import StandardScaler
    pipe = Pipeline([("scaler", StandardScaler()), ("clf", estimator)])
    t0 = time.time()
    pipe.fit(X_train, y_train, clf__sample_weight=sample_weight)
    fit_time = time.time() - t0

    y_pred = pipe.predict(X_val)
    mc = multiclass_metrics(y_val, y_pred)
    y_val_bin = (y_val != "F0").astype(int)
    y_pred_bin = pd.Series(y_pred, index=y_val.index) if not isinstance(y_pred, pd.Series) else y_pred
    y_pred_bin = (y_pred_bin != "F0").astype(int)
    bm = binary_metrics(y_val_bin.to_numpy(), y_pred_bin.to_numpy())
    # Score continuo P(no F0) para ROC-AUC/PR-AUC, comparable con Rama B (one-class).
    proba = pipe.predict_proba(X_val)
    f0_idx = list(pipe.named_steps["clf"].classes_).index("F0")
    score_fault = 1 - proba[:, f0_idx]
    sm = score_metrics(y_val_bin.to_numpy(), score_fault)

    # D-REVGM-004: umbral de decision ajustado — menor t con FAR en
    # validation <= 5%, elegido SOLO con las muestras F0 de validation
    # (mismo criterio que D-REVGM-002 para los detectores one-class).
    threshold_t = select_threshold_far_target(score_fault[y_val_bin.to_numpy() == 0])
    y_pred_adj = predict_with_threshold(pipe, X_val, threshold_t)
    mc_adj = multiclass_metrics(y_val, y_pred_adj)
    y_pred_adj_bin = (pd.Series(y_pred_adj, index=y_val.index) != "F0").astype(int)
    bm_adj = binary_metrics(y_val_bin.to_numpy(), y_pred_adj_bin.to_numpy())

    return pipe, mc, bm, fit_time, sm, threshold_t, mc_adj, bm_adj


def select_candidate(results, margin=MACRO_F1_TIE_MARGIN):
    """Regla de decision D-F1-006/Plan F5.5: (1) macro-F1 en validation;
    (2) recall de falla; (3) tasa de falsas alarmas; (4) tiempo de ajuste
    (proxy de complejidad computacional). Una diferencia de macro-F1 < margin
    no basta para preferir el modelo mas complejo."""
    champion = results[0]
    for candidate in results[1:]:
        diff = candidate["macro_f1"] - champion["macro_f1"]
        if diff > margin:
            champion = candidate
        elif diff >= -margin:  # empate segun D-F5-004
            if candidate["recall_falla"] > champion["recall_falla"]:
                champion = candidate
            elif candidate["recall_falla"] == champion["recall_falla"]:
                if candidate["false_alarm_rate"] < champion["false_alarm_rate"]:
                    champion = candidate
                elif candidate["false_alarm_rate"] == champion["false_alarm_rate"]:
                    if candidate["fit_time_s"] < champion["fit_time_s"]:
                        champion = candidate
    return champion


# ══════════════════════════════════════════════════════════════════════════
# F4-REV — UNIDAD EXPERIMENTAL, DEPENDENCIA TEMPORAL, SENSIBILIDAD DE SPLIT
# (Observaciones del tutor, 2026-09-07 — ver ops/decision_log.md seccion F4-REV)
#
# Terminologia obligatoria desde aqui en adelante: "validacion temporal
# intra-corrida" / "validacion interna temporal" / "evaluacion sobre
# segmentos temporales no solapados de la misma corrida". Se evita
# "validacion independiente" o "generalizacion experimental" salvo que
# existan corridas realmente independientes (modulo VEX).
# ══════════════════════════════════════════════════════════════════════════
def build_experimental_unit_table(df):
    """clase | source_file | run_id | n_corridas_independientes | n_muestras |
    train | validation | test. Deja inequivocamente indicado que, al existir
    una sola corrida por clase, train/validation/test son segmentos de la
    MISMA realizacion experimental (no corridas independientes)."""
    rows = []
    for cls in CLASS_ORDER:
        sub = df[df["FDD"] == cls]
        counts = sub["split"].value_counts().reindex(SPLIT_ORDER).fillna(0).astype(int)
        rows.append({
            "clase": cls,
            "source_file": sub["source_file"].iloc[0],
            "run_id": int(sub["run_id"].iloc[0]),
            "n_corridas_independientes": 1,
            "n_muestras": len(sub),
            "n_train": counts["train"], "n_validation": counts["validation"], "n_test": counts["test"],
            "misma_realizacion_experimental": "Si: train/validation/test son segmentos temporales de UNA sola corrida",
        })
    return pd.DataFrame(rows)


def estimate_autocorrelation_and_neff(df_train, variable, max_lag=50):
    """Autocorrelacion muestral hasta max_lag, lag de decorrelacion (primer
    lag con |rho|<1/e) y N_efectivo aproximado (formula AR(1):
    N_eff = N*(1-rho1)/(1+rho1)). Soporte metodologico: demuestra que
    muestras consecutivas no son independientes; no es un objetivo nuevo."""
    x = df_train[variable].to_numpy(dtype=float)
    x = x - x.mean()
    n = len(x)
    var0 = np.dot(x, x) / n if n > 0 else 0.0
    if n < 5 or var0 == 0:
        return {"rho_lag1": np.nan, "lag_decorrelacion": np.nan, "n": n, "n_efectivo": n}
    lag_decorr = None
    rho1 = None
    for lag in range(1, min(max_lag, n - 1) + 1):
        rho = np.dot(x[:-lag], x[lag:]) / ((n - lag) * var0)
        if lag == 1:
            rho1 = rho
        if lag_decorr is None and abs(rho) < (1 / np.e):
            lag_decorr = lag
    if lag_decorr is None:
        lag_decorr = min(max_lag, n - 1)
    if rho1 is not None and -1 < rho1 < 1:
        n_eff = max(1, int(n * (1 - rho1) / (1 + rho1)))
    else:
        n_eff = n
    return {"rho_lag1": round(float(rho1), 4) if rho1 is not None else np.nan,
            "lag_decorrelacion": int(lag_decorr), "n": n, "n_efectivo": n_eff}


def build_temporal_dependence_table(df):
    """Para Ia (comun a todas las clases) y, en clases OT, el sensor termico
    primario, calcula autocorrelacion/N_efectivo SOLO sobre el segmento
    train de cada clase (una sola corrida por clase; la conclusion
    cualitativa -muestras consecutivas correlacionadas- aplica igual a
    validation/test de la misma corrida)."""
    primary_thermal = {"F6": "T1", "F7": "T2", "F8": "T3"}
    rows = []
    for cls in CLASS_ORDER:
        train_sub = df[(df["FDD"] == cls) & (df["split"] == "train")]
        r = estimate_autocorrelation_and_neff(train_sub, "Ia")
        rows.append({"clase": cls, "variable": "Ia", "familia": "electrica/comun", **r})
        if cls in primary_thermal:
            sensor = primary_thermal[cls]
            r2 = estimate_autocorrelation_and_neff(train_sub, sensor)
            rows.append({"clase": cls, "variable": sensor, "familia": "termica", **r2})
    return pd.DataFrame(rows)


def split_sensitivity_check(df_full, champion_pipe, alt_splits, gap=GAP):
    """Reentrana UNICAMENTE el modelo ya seleccionado (mismos hiperparametros
    fijos, sin nueva busqueda) bajo cortes alternativos de train/validation,
    para verificar si las conclusiones (macro-F1, recall, FAR) cambian de
    forma importante al mover el punto de corte. No se usa para reseleccionar
    el candidato.

    D-REVGM-003 (revision del director, 2026-11): la version anterior
    recalculaba el split sobre TODO el dataset con fracciones distintas
    (p.ej. 70/15/15), lo que podia meter en la 'validation' alternativa
    muestras que pertenecian al TEST oficial (fuga del test hacia esta
    prueba de sensibilidad). Ahora el corte se mueve SOLO dentro del bloque
    train+validation del split OFICIAL ya congelado (`df_full['split']`
    igual a 'train' o 'validation'; el test oficial y los 'gap' oficiales
    quedan completamente intocados). `alt_splits` da fracciones del BLOQUE,
    no del dataset completo (deben sumar 1.0), y se respeta un GAP interno
    entre el nuevo train y la nueva validation."""
    ModelClass = type(champion_pipe.named_steps["clf"])
    hyperparams = champion_pipe.named_steps["clf"].get_params()
    block = df_full[df_full["split"].isin(["train", "validation"])].copy()
    rows = []
    for label, (tf, vf) in alt_splits.items():
        assignments = []
        for cls in block["FDD"].unique():
            idx = block.index[block["FDD"] == cls]  # orden cronologico preservado dentro del bloque
            n = len(idx)
            remaining = n - gap
            assert remaining > 0, f"Clase {cls}: bloque train+validation insuficiente para gap={gap}"
            n_tr = int(np.floor(remaining * tf))
            n_va = remaining - n_tr
            labels = np.array(["train"] * n_tr + ["gap"] * gap + ["validation"] * n_va)
            assignments.append(pd.Series(labels, index=idx))
        new_split = pd.concat(assignments).reindex(block.index)

        d = block.copy()
        d["split"] = new_split
        d["Temp_Diff_Max"], _, _ = recompute_temp_diff_max(d)
        tr = d[d["split"] == "train"]
        va = d[d["split"] == "validation"]
        X_tr, y_tr = tr[FEATURES], tr["FDD"]
        X_va, y_va = va[FEATURES], va["FDD"]
        w = compute_class_weights(y_tr)
        sw = y_tr.map(w)
        from sklearn.pipeline import Pipeline
        from sklearn.preprocessing import StandardScaler
        pipe = Pipeline([("scaler", StandardScaler()), ("clf", ModelClass(**hyperparams))])
        pipe.fit(X_tr, y_tr, clf__sample_weight=sw)
        pred = pipe.predict(X_va)
        mc = multiclass_metrics(y_va.to_numpy(), pred)
        y_va_bin = (y_va != "F0").astype(int).to_numpy()
        pred_bin = (pd.Series(pred, index=y_va.index) != "F0").astype(int).to_numpy()
        bm = binary_metrics(y_va_bin, pred_bin)
        rows.append({
            "split_label": label,
            "train_frac_del_bloque": tf, "val_frac_del_bloque": vf, "gap": gap,
            "n_train": len(tr), "n_validation": len(va),
            "macro_f1": mc["macro_f1"], "balanced_accuracy": mc["balanced_accuracy"],
            "recall_falla": bm["recall_falla"], "false_alarm_rate": bm["false_alarm_rate"],
        })
    return pd.DataFrame(rows)


# ══════════════════════════════════════════════════════════════════════════
# F5 RAMA B — DETECCION ONE-CLASS / NO SUPERVISADA (revision del tutor, 2026-09-07)
#
# Pregunta distinta a la Rama A (clasificacion supervisada F0-F8): dado un
# detector ajustado SOLO con F0-train, ¿distingue Normal de Falla sin haber
# visto ninguna etiqueta de falla durante el ajuste? Prohibido usar F1-F8,
# validation, test o estadisticas globales para ajustar estos 3 modelos.
#
# D-REVGM-002 (revision del director, 2026-11): hasta esta revision, el
# umbral de los 3 detectores (y el nu de One-Class SVM) se elegian
# maximizando F1 binario en validation, lo cual usa las etiquetas F1-F8
# (fuga de supervision en un metodo que se presenta como no supervisado).
# Desde aqui: el umbral es el percentil 95 del score SOLO sobre las muestras
# F0 de validation (tasa de falsas alarmas objetivo = 5%); nunca se mira el
# score de una muestra F1-F8 para fijar ningun hiperparametro.
# ══════════════════════════════════════════════════════════════════════════
FAR_TARGET_PERCENTILE = 95  # D-REVGM-002
OCSVM_NU = 0.05  # D-REVGM-002: nu fijo, sin rejilla


def select_threshold_far_target(scores_val_f0, percentile=FAR_TARGET_PERCENTILE):
    """Umbral = percentil `percentile` del score sobre las muestras F0 de
    validation UNICAMENTE. No recibe ni usa ninguna etiqueta de falla
    (D-REVGM-002): el umbral queda fijado por la tasa de falsas alarmas
    objetivo (100-percentile)% sobre operacion normal, no por el recall de
    falla que se obtendria con el."""
    return float(np.percentile(scores_val_f0, percentile))


def score_metrics(y_true_bin, scores):
    """ROC-AUC y PR-AUC a partir del score continuo (mayor = mas anomalo)."""
    from sklearn.metrics import roc_auc_score, average_precision_score
    try:
        roc_auc = roc_auc_score(y_true_bin, scores)
        pr_auc = average_precision_score(y_true_bin, scores)
    except ValueError:
        roc_auc, pr_auc = np.nan, np.nan
    return {"roc_auc": roc_auc, "pr_auc": pr_auc}


def fit_isolation_forest(X_f0_train_scaled):
    from sklearn.ensemble import IsolationForest
    model = IsolationForest(n_estimators=200, max_samples="auto", contamination="auto",
                             random_state=RANDOM_STATE, n_jobs=-1)
    model.fit(X_f0_train_scaled)
    return model


def fit_one_class_svm(X_f0_train_scaled, nu=OCSVM_NU):
    """D-REVGM-002: nu fijo (sin rejilla ni seleccion por validation), para
    no introducir ninguna dependencia de las etiquetas de falla en el
    ajuste de este detector."""
    from sklearn.svm import OneClassSVM
    model = OneClassSVM(kernel="rbf", gamma="scale", nu=nu)
    model.fit(X_f0_train_scaled)
    return model


def fit_pca_monitoring(X_f0_train_scaled, variance_target=0.90):
    """PCA ajustado solo con F0-train. Numero de componentes: minimo que
    explica >= variance_target de la varianza (criterio fijado a priori,
    documentado; no se usa test para decidirlo)."""
    from sklearn.decomposition import PCA
    pca_full = PCA(random_state=RANDOM_STATE).fit(X_f0_train_scaled)
    cum_var = np.cumsum(pca_full.explained_variance_ratio_)
    n_components = int(np.searchsorted(cum_var, variance_target) + 1)
    n_components = min(n_components, X_f0_train_scaled.shape[1])
    pca = PCA(n_components=n_components, random_state=RANDOM_STATE).fit(X_f0_train_scaled)
    return pca, n_components, cum_var[n_components - 1]


def pca_hotelling_spe(pca, X_scaled):
    """T^2 de Hotelling (dentro del subespacio) y SPE/Q (error de
    reconstruccion, fuera del subespacio)."""
    scores = pca.transform(X_scaled)
    eigenvalues = pca.explained_variance_
    t2 = np.sum((scores ** 2) / eigenvalues, axis=1)
    reconstructed = pca.inverse_transform(scores)
    spe = np.sum((X_scaled - reconstructed) ** 2, axis=1)
    return t2, spe


def main():
    print("Cargando dataset canonico...")
    df = pd.read_csv(CANONICAL_CSV)
    print(f"  Filas: {len(df)}")

    # -- Split temporal bloqueado (D-REVGM-001: gap antifuga = GAP muestras) --
    df["split"] = temporal_split(df, gap=GAP)
    assert df["split"].isnull().sum() == 0

    # -- T4: verificar ausencia de solapamiento --------------------------
    overlap_ok = True
    for cls in CLASS_ORDER:
        sub = df[df["FDD"] == cls]
        idx_by_split = {s: set(sub[sub["split"] == s].index) for s in SPLIT_ORDER}
        if idx_by_split["train"] & idx_by_split["validation"] or \
           idx_by_split["validation"] & idx_by_split["test"] or \
           idx_by_split["train"] & idx_by_split["test"]:
            overlap_ok = False
        # orden cronologico: max(train) < min(validation) < min(test)
        if len(idx_by_split["train"]) and len(idx_by_split["validation"]):
            assert max(idx_by_split["train"]) < min(idx_by_split["validation"])
        if len(idx_by_split["validation"]) and len(idx_by_split["test"]):
            assert max(idx_by_split["validation"]) < min(idx_by_split["test"])
    assert overlap_ok, "Se detecto solapamiento entre particiones (T4 FAIL)"
    print(f"  T4 (sin solapamiento, orden cronologico por clase): {'PASS' if overlap_ok else 'FAIL'}")

    # -- Verificacion del GAP antifuga entre particiones (D-REVGM-001) ----
    gap_ok = True
    for cls in CLASS_ORDER:
        sub = df[df["FDD"] == cls]
        idx_by_split = {s: sub[sub["split"] == s].index for s in SPLIT_ORDER}
        if len(idx_by_split["train"]) and len(idx_by_split["validation"]):
            if min(idx_by_split["validation"]) - max(idx_by_split["train"]) - 1 < GAP:
                gap_ok = False
        if len(idx_by_split["validation"]) and len(idx_by_split["test"]):
            if min(idx_by_split["test"]) - max(idx_by_split["validation"]) - 1 < GAP:
                gap_ok = False
    assert gap_ok, f"GAP={GAP} no respetado entre particiones (D-REVGM-001 FAIL)"
    print(f"  Verificacion GAP={GAP} muestras entre particiones (D-REVGM-001): {'PASS' if gap_ok else 'FAIL'}")

    # -- Recalculo antifuga de Temp_Diff_Max (D-F4-005) ------------------
    df["Temp_Diff_Max"], f0_median_train, t_ref_max = recompute_temp_diff_max(df)
    print(f"  Mediana F0 (train) por sensor: {f0_median_train}")

    df.to_csv(OUT_SPLIT_CSV, index=False)
    print(f"  Dataset con split guardado: {OUT_SPLIT_CSV}")

    # -- Tabla: tamano train/val/test por clase con N efectivo (Plan F4.8) --
    rows = []
    for cls in CLASS_ORDER:
        sub = df[df["FDD"] == cls]
        counts = sub["split"].value_counts().reindex(SPLIT_ORDER + ["gap"]).fillna(0).astype(int)
        n_test = counts["test"]
        rows.append({
            "clase": cls,
            "n_train": counts["train"],
            "n_gap": counts["gap"],  # D-REVGM-001: 2*GAP muestras descartadas, no usadas
            "n_validation": counts["validation"],
            "n_test": n_test,
            "n_total": len(sub),
            "n_efectivo_test_suficiente": "Si" if n_test >= N_EFFECTIVE_MIN else "No (<80)",
        })
    split_sizes = pd.DataFrame(rows)
    split_sizes.to_csv(os.path.join(OUT_TABLES, "split_sizes.csv"), index=False)
    print("  Tabla guardada: split_sizes.csv")
    clases_bajo_n = split_sizes.loc[split_sizes["n_test"] < N_EFFECTIVE_MIN, "clase"].tolist()

    # -- Pesos de clase, calculados solo con train (D-F4-004) ------------
    y_train = df.loc[df["split"] == "train", "FDD"]
    weights = compute_class_weights(y_train)
    weights_df = pd.DataFrame(
        [{"clase": c, "n_train": int((y_train == c).sum()), "peso": round(w, 4)}
         for c, w in weights.items()]
    ).sort_values("clase").reset_index(drop=True)
    weights_df.to_csv(os.path.join(OUT_TABLES, "f4_class_weights.csv"), index=False)
    print("  Tabla guardada: f4_class_weights.csv")

    # -- Tabla: riesgos de fuga y control aplicado ------------------------
    leakage_rows = [
        {"riesgo": "Uso de Timestamp/indice de fila como predictor",
         "control_aplicado": "Excluidos explicitamente del dataset canonico (D-F2-005; outputs/tables/data_summary.csv)"},
        {"riesgo": "Fuga por metadatos de procedencia (source_file, run_id)",
         "control_aplicado": "Marcados como metadato_no_predictivo, nunca incluidos en la lista de features (data_summary.csv)"},
        {"riesgo": "Ajuste de scaler/imputer/seleccion de variables con datos de validation o test",
         "control_aplicado": "build_preprocessing_pipeline() se ajusta (.fit) solo con train; F5 debe reutilizar este pipeline (T5)"},
        {"riesgo": "Recalculo de Temp_Diff_Max con estadisticas de validation/test",
         "control_aplicado": "Mediana de F0 calculada UNICAMENTE con train (D-F4-005), aplicada como constante fija a validation/test"},
        {"riesgo": "Confound de temperatura absoluta en F6-F8 (D-F2-006)",
         "control_aplicado": "Split temporal por corrida + diagnostico cuantitativo train/test (D-F4-006); limitacion estructural declarada, no eliminable por completo"},
        {"riesgo": "Mezcla de clases o solapamiento de indices entre particiones",
         "control_aplicado": "Split bloqueado por clase/corrida, contiguo y cronologico; verificado automaticamente (T4, ver arriba)"},
        {"riesgo": "Pesos de clase o umbral de decision ajustados viendo el test",
         "control_aplicado": "Pesos de clase calculados solo con la distribucion de train (D-F4-004); umbral se fija en F5 antes de abrir el test"},
        {"riesgo": "N efectivo insuficiente en test para clases minoritarias",
         "control_aplicado": f"Reportado en split_sizes.csv; clases con N<{N_EFFECTIVE_MIN} en test: {clases_bajo_n or 'ninguna'} (D-F4-007)"},
    ]
    pd.DataFrame(leakage_rows).to_csv(os.path.join(OUT_TABLES, "f4_leakage_risks.csv"), index=False)
    print("  Tabla guardada: f4_leakage_risks.csv")

    # -- Tabla: confound F6-F8 en el split (D-F4-006) ---------------------
    confound_rows = []
    for cls in OT_CLASSES:
        for sensor in THERMAL_COLS:
            train_vals = df[(df["FDD"] == cls) & (df["split"] == "train")][sensor]
            test_vals = df[(df["FDD"] == cls) & (df["split"] == "test")][sensor]
            # ADC inverso: valor MENOR = temperatura real MAYOR
            test_mas_caliente = bool(test_vals.mean() < train_vals.mean())
            confound_rows.append({
                "clase": cls,
                "sensor": sensor,
                "train_mean_adc": round(train_vals.mean(), 1),
                "train_min_adc": round(train_vals.min(), 1),
                "train_max_adc": round(train_vals.max(), 1),
                "test_mean_adc": round(test_vals.mean(), 1),
                "test_min_adc": round(test_vals.min(), 1),
                "test_max_adc": round(test_vals.max(), 1),
                "test_sistematicamente_mas_caliente": "Si" if test_mas_caliente else "No",
            })
    confound_df = pd.DataFrame(confound_rows)
    confound_df.to_csv(os.path.join(OUT_TABLES, "f4_thermal_confound_split.csv"), index=False)
    print("  Tabla guardada: f4_thermal_confound_split.csv")
    sesgo_confirmado = confound_df["test_sistematicamente_mas_caliente"].eq("Si").any()

    # -- Figura: diagrama temporal de split + nota de pipeline antifuga ---
    fig, ax = plt.subplots(figsize=(11, 5))
    gap_labeled = False
    for i, cls in enumerate(CLASS_ORDER):
        sub = df[df["FDD"] == cls]
        n = len(sub)
        counts = sub["split"].value_counts()
        gap_total = int(counts.get("gap", 0))
        gap_lo, gap_hi = gap_total // 2, gap_total - gap_total // 2  # D-REVGM-001
        # Orden real de los segmentos dentro de la corrida, incluyendo el GAP
        # descartado entre train/validation y entre validation/test.
        segments = [
            ("train", int(counts.get("train", 0))),
            ("gap", gap_lo),
            ("validation", int(counts.get("validation", 0))),
            ("gap", gap_hi),
            ("test", int(counts.get("test", 0))),
        ]
        left = 0
        for s, count in segments:
            width = count / n if n else 0
            label = None
            if i == 0 and s != "gap":
                label = s
            elif s == "gap" and not gap_labeled:
                label = "gap (descartado, D-REVGM-001)"
                gap_labeled = True
            ax.barh(i, width, left=left, color=PALETTE_SPLIT[s], edgecolor="white", label=label)
            if width > 0 and s != "gap":
                ax.text(left + width / 2, i, str(count), ha="center", va="center",
                        fontsize=7.5, color="white")
            left += width
    ax.set_yticks(range(len(CLASS_ORDER)))
    ax.set_yticklabels([f"{c} (n={ (df['FDD']==c).sum() })" for c in CLASS_ORDER])
    ax.set_xlabel("Proporcion de la corrida (segmento inicial -> final)", fontsize=10)
    ax.set_xlim(0, 1)
    ax.set_title(
        "Split temporal bloqueado por clase/corrida (train/validation/test)\n"
        f"Antifuga: escalamiento, pesos de clase y Temp_Diff_Max se ajustan SOLO con train; "
        f"GAP={GAP} muestras descartadas entre particiones (D-REVGM-001)",
        fontsize=11,
    )
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=3, fontsize=9, frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    plt.tight_layout()
    fig.savefig(os.path.join(OUT_FIGS, "f4_split_diagram.png"), dpi=150, bbox_inches="tight")
    plt.close(fig)
    print("  Figura guardada: f4_split_diagram.png")

    # -- Tabla: unidad experimental real (revision del tutor, D-F4-REV-001) --
    experimental_unit_df = build_experimental_unit_table(df)
    experimental_unit_df.to_csv(os.path.join(OUT_TABLES, "f4_experimental_unit.csv"), index=False)
    print("  Tabla guardada: f4_experimental_unit.csv "
          "(train/validation/test = misma corrida en las 9 clases)")

    # -- Tabla: dependencia temporal / N efectivo (revision del tutor, D-F4-REV-002) --
    temporal_dep_df = build_temporal_dependence_table(df)
    temporal_dep_df.to_csv(os.path.join(OUT_TABLES, "f4_temporal_dependence.csv"), index=False)
    print("  Tabla guardada: f4_temporal_dependence.csv")
    print(temporal_dep_df.to_string(index=False))

    # -- Resumen de consola -------------------------------------------------
    print("\n" + "=" * 60)
    print("RESUMEN F4 - train_models.py (protocolo y antifuga) completado")
    print("=" * 60)
    print(split_sizes.to_string(index=False))
    print(f"\n  Clases con N efectivo de test < {N_EFFECTIVE_MIN}: {clases_bajo_n or 'ninguna'}")
    print(f"  Confound termico F6-F8 -> test sistematicamente mas caliente que train: {sesgo_confirmado}")
    print("  Pesos de clase (train):")
    for c, w in sorted(weights.items()):
        print(f"    {c}: {w:.3f}")
    print("\n  NOTA METODOLOGICA (revision del tutor, 2026-09-07): cada clase F0-F8 "
          "proviene de una unica corrida; train/validation/test son segmentos "
          "temporales de esa MISMA corrida. Las metricas de este trabajo "
          "constituyen validacion temporal intra-corrida, no evidencia de "
          "generalizacion a nuevas realizaciones experimentales.")

    # ════════════════════════════════════════════════════════════════════
    # F5 — BASELINES Y ENTRENAMIENTO SECUENCIAL
    # ════════════════════════════════════════════════════════════════════
    print("\n" + "=" * 60)
    print("F5 - Baselines y entrenamiento secuencial")
    print("=" * 60)

    train_df = df[df["split"] == "train"]
    val_df = df[df["split"] == "validation"]
    X_train, y_train = train_df[FEATURES], train_df["FDD"]
    X_val, y_val = val_df[FEATURES], val_df["FDD"]
    sample_weight_train = y_train.map(weights)

    # -- Nivel A: baseline fisico (D-F5-001) ------------------------------
    print("Entrenando baseline fisico (Nivel A)...")
    baseline_params = fit_baseline_fisico(train_df)
    pred_baseline_val = predict_baseline_fisico(val_df, baseline_params)
    mc_baseline = multiclass_metrics(y_val.to_numpy(), pred_baseline_val)
    y_val_bin = (y_val != "F0").astype(int).to_numpy()
    pred_baseline_bin = (pred_baseline_val != "F0").astype(int)
    bm_baseline = binary_metrics(y_val_bin, pred_baseline_bin)

    rules_rows = [
        {"regla": "Termica (obligatoria F6-F8)", "variables": "T1, T2, T3",
         "umbral": json.dumps({k: round(v, 1) for k, v in baseline_params["thermal_thr"].items()}),
         "logica": "Percentil 1 de F0 (train) por sensor; por debajo = rama caliente. T1&~T2->F6, T1&T2->F7, ~T1&T3->F8",
         "justificacion_fisica": "NTC inverso (D-F2-002); patron de ramas calientes replica la taxonomia HB1/HB1+HB2/HB3 (D-F2-001)"},
        {"regla": "Desequilibrio de corriente (familia OC/SC)", "variables": "Ia, Ib",
         "umbral": f"{baseline_params['imbalance_thr']:.1f} (ADC)",
         "logica": f"Percentil 10 de |Ia-Ib| en F0 (train); por debajo = falla electrica; se asigna la clase mas frecuente ({baseline_params['electrical_mode']}) por falta de base fisica para resolver el subtipo con solo 2 sensores de corriente",
         "justificacion_fisica": "OC/SC reducen la amplitud instantanea de oscilacion entre fases medidas (ver exploracion F5)"},
    ]
    pd.DataFrame(rules_rows).to_csv(os.path.join(OUT_TABLES, "f5_baseline_rules.csv"), index=False)
    print("  Tabla guardada: f5_baseline_rules.csv")

    # -- Nivel B y C: modelos supervisados (D-F5-002/003) ------------------
    results = []
    fitted_pipes = {}
    threshold_rows = []  # D-REVGM-004: comparacion umbral por defecto vs ajustado
    decision_thresholds = {}  # D-REVGM-004: t por modelo, a guardar junto al modelo congelado
    for name, estimator in get_candidate_models().items():
        print(f"Entrenando {name}...")
        pipe, mc, bm, fit_time, sm, threshold_t, mc_adj, bm_adj = fit_and_evaluate(
            name, estimator, X_train, y_train, sample_weight_train, X_val, y_val
        )
        fitted_pipes[name] = pipe
        results.append({
            "modelo": name, "macro_f1": mc["macro_f1"],
            "balanced_accuracy": mc["balanced_accuracy"],
            "recall_falla": bm["recall_falla"], "specificity": bm["specificity"],
            "precision": bm["precision"], "f1_binario": bm["f1"], "fnr": bm["fnr"],
            "balanced_accuracy_bin": bm["balanced_accuracy_bin"],
            "false_alarm_rate": bm["false_alarm_rate"], "fit_time_s": round(fit_time, 3),
            "roc_auc": sm["roc_auc"], "pr_auc": sm["pr_auc"],
        })
        decision_thresholds[name] = threshold_t
        for etiqueta, mc_x, bm_x in [("por_defecto (argmax)", mc, bm),
                                      ("ajustado (FAR<=5% en validation, D-REVGM-004)", mc_adj, bm_adj)]:
            threshold_rows.append({
                "modelo": name, "umbral_t": round(threshold_t, 4) if etiqueta.startswith("ajustado") else np.nan,
                "criterio": etiqueta, "macro_f1": mc_x["macro_f1"],
                "balanced_accuracy": mc_x["balanced_accuracy"], "recall_falla": bm_x["recall_falla"],
                "specificity": bm_x["specificity"], "false_alarm_rate": bm_x["false_alarm_rate"],
                "f1_binario": bm_x["f1"],
            })
        import joblib
        joblib.dump(pipe, os.path.join(OUT_MODELS, f"{name}.joblib"))
        with open(os.path.join(OUT_MODELS, f"{name}_decision_config.json"), "w") as f:
            json.dump({
                "umbral_t": threshold_t, "far_objetivo": 1 - (FAR_TARGET_PERCENTILE / 100),
                "regla": "falla si 1-P(F0) > umbral_t; clase = argmax P(F1..F8) si falla, sino F0",
                "elegido_con": "percentil 95 del score 1-P(F0) SOLO sobre muestras F0 de validation (D-REVGM-004)",
            }, f, indent=2)

    threshold_comparison_df = pd.DataFrame(threshold_rows)
    threshold_comparison_df.to_csv(os.path.join(OUT_TABLES, "f5_threshold_adjusted_comparison.csv"), index=False)
    print("  Tabla guardada: f5_threshold_adjusted_comparison.csv")
    print(threshold_comparison_df.to_string(index=False))

    comparison_rows = [
        {"modelo": "baseline_fisico", "tipo": "baseline_fisico",
         "macro_f1": mc_baseline["macro_f1"], "balanced_accuracy": mc_baseline["balanced_accuracy"],
         "recall_falla": bm_baseline["recall_falla"], "specificity": bm_baseline["specificity"],
         "precision": bm_baseline["precision"], "f1_binario": bm_baseline["f1"],
         "false_alarm_rate": bm_baseline["false_alarm_rate"], "fit_time_s": 0.0},
    ]
    for r in results:
        tipo = "baseline_supervisado" if r["modelo"] == "baseline_LR" else "candidato"
        comparison_rows.append({**r, "tipo": tipo})
    comparison_df = pd.DataFrame(comparison_rows)[
        ["modelo", "tipo", "macro_f1", "balanced_accuracy", "recall_falla",
         "specificity", "precision", "f1_binario", "false_alarm_rate", "fit_time_s"]
    ]
    comparison_df.to_csv(os.path.join(OUT_TABLES, "validation_comparison.csv"), index=False)
    print("  Tabla guardada: validation_comparison.csv")

    # -- Seleccion del candidato final (D-F5-004) --------------------------
    champion = select_candidate(results)
    champion_name = champion["modelo"]
    champion_pipe = fitted_pipes[champion_name]
    print(f"\n  Candidato seleccionado: {champion_name} "
          f"(macro-F1 validation = {champion['macro_f1']:.4f})")

    hyperparams = champion_pipe.named_steps["clf"].get_params()
    hp_rows = [{"hiperparametro": k, "valor": str(v)} for k, v in sorted(hyperparams.items())]
    pd.DataFrame(hp_rows).to_csv(os.path.join(OUT_TABLES, "f5_candidate_hyperparams.csv"), index=False)
    print("  Tabla guardada: f5_candidate_hyperparams.csv")

    # D-REVGM-005 (requisito tecnico): se persiste el nombre del campeon, ya
    # que ahora puede no ser siempre HistGradientBoosting (ver D-REVGM-001);
    # evaluate_models.py lo lee en vez de asumirlo fijo en el codigo.
    with open(os.path.join(OUT_MODELS, "champion.json"), "w") as f:
        json.dump({"modelo_congelado": champion_name,
                    "macro_f1_validation": champion["macro_f1"],
                    "regla_seleccion": "D-F5-004 (macro-F1 -> recall de falla -> FAR -> tiempo de ajuste)"},
                   f, indent=2)
    print("  Guardado: outputs/models/champion.json")

    # -- Sensibilidad al punto de corte del split (revision del tutor, D-F4-REV-003;
    # corregido en D-REVGM-003: el corte se mueve SOLO dentro del bloque
    # train+validation oficial, nunca toca el test) --------------------------
    # Repite SOLO el modelo ya seleccionado (mismos hiperparametros) bajo
    # cortes alternativos DEL BLOQUE train+validation. No reabre test, no
    # reselecciona candidato.
    print("Ejecutando prueba de sensibilidad al punto de corte temporal...")
    block_train_frac_original = TRAIN_FRAC / (TRAIN_FRAC + VAL_FRAC)  # 0.75
    block_val_frac_original = VAL_FRAC / (TRAIN_FRAC + VAL_FRAC)  # 0.25
    alt_splits = {
        "50_50": (0.50, 0.50),
        "70_30": (0.70, 0.30),
        "80_20": (0.80, 0.20),
        "75_25_original": (block_train_frac_original, block_val_frac_original),
    }
    sensitivity_df = split_sensitivity_check(df, champion_pipe, alt_splits)
    sensitivity_df.to_csv(os.path.join(OUT_TABLES, "f4_split_sensitivity.csv"), index=False)
    print("  Tabla guardada: f4_split_sensitivity.csv")
    print(sensitivity_df.to_string(index=False))
    macro_f1_range = sensitivity_df["macro_f1"].max() - sensitivity_df["macro_f1"].min()
    print(f"  Rango de macro-F1 entre cortes alternativos: {macro_f1_range:.4f} "
          f"({'conclusiones estables' if macro_f1_range < 0.03 else 'conclusiones sensibles al corte -> declarar limitacion'})")

    # -- Analisis de importancia T1/T2/T3 vs Temp_Diff_Max (D-F2-006, D-F5-005) --
    # Se usa permutation_importance sobre validation (no train) para que la
    # metrica sea comparable entre LR/RF/HGB sin depender de atributos
    # especificos del estimador (HistGradientBoosting no expone
    # feature_importances_ nativamente).
    from sklearn.inspection import permutation_importance
    perm = permutation_importance(
        champion_pipe, X_val, y_val, n_repeats=10, random_state=RANDOM_STATE, scoring="f1_macro"
    )
    importances = dict(zip(FEATURES, perm.importances_mean))
    imp_df = pd.DataFrame(
        [{"feature": f, "importancia": round(v, 4)} for f, v in importances.items()]
    ).sort_values("importancia", ascending=False).reset_index(drop=True)
    imp_df.to_csv(os.path.join(OUT_TABLES, "f5_feature_importance.csv"), index=False)
    print("  Tabla guardada: f5_feature_importance.csv")

    imp_abs_temp = sum(importances[c] for c in THERMAL_COLS)
    imp_temp_diff = importances.get("Temp_Diff_Max", 0.0)
    usa_temp_absoluta = imp_abs_temp > imp_temp_diff
    print(f"  Importancia T1+T2+T3 (absoluta) = {imp_abs_temp:.4f} vs Temp_Diff_Max = {imp_temp_diff:.4f}")
    print(f"  Modelo depende mas de temperatura absoluta que de Temp_Diff_Max: {usa_temp_absoluta}")

    # -- Baseline termico obligatorio vs candidato, SOLO en F6-F8 (Plan F5 Nivel A) --
    val_ot = val_df[val_df["FDD"].isin(OT_CLASSES)]
    pred_thermal_ot = predict_baseline_termico_absoluto(val_ot, baseline_params)
    mc_thermal_ot = multiclass_metrics(val_ot["FDD"].to_numpy(), pred_thermal_ot, labels=OT_CLASSES)
    pred_champion_ot = champion_pipe.predict(val_ot[FEATURES])
    mc_champion_ot = multiclass_metrics(val_ot["FDD"].to_numpy(), pred_champion_ot, labels=OT_CLASSES)
    thermal_vs_candidate = pd.DataFrame([
        {"modelo": "baseline_temperatura_absoluta", "macro_f1_F6_F8": mc_thermal_ot["macro_f1"],
         "balanced_accuracy_F6_F8": mc_thermal_ot["balanced_accuracy"]},
        {"modelo": champion_name, "macro_f1_F6_F8": mc_champion_ot["macro_f1"],
         "balanced_accuracy_F6_F8": mc_champion_ot["balanced_accuracy"]},
    ])
    thermal_vs_candidate.to_csv(os.path.join(OUT_TABLES, "f5_thermal_baseline_vs_candidate.csv"), index=False)
    print("  Tabla guardada: f5_thermal_baseline_vs_candidate.csv")
    print(thermal_vs_candidate.to_string(index=False))

    # -- Figura: comparacion en validation ----------------------------------
    fig, axes = plt.subplots(1, 3, figsize=(14, 5))
    metrics_to_plot = [("macro_f1", "Macro-F1 (multiclase)"),
                        ("recall_falla", "Recall de falla (binaria)"),
                        ("false_alarm_rate", "Tasa de falsas alarmas (binaria)")]
    colors = {"baseline_fisico": "#8C8C8C", "baseline_LR": "#DD8452",
              "RandomForest": "#4C72B0", "HistGradientBoosting": "#55A868"}
    for ax, (metric, title) in zip(axes, metrics_to_plot):
        names = comparison_df["modelo"].tolist()
        values = comparison_df[metric].tolist()
        bars = ax.bar(names, values, color=[colors.get(n, "#999999") for n in names])
        for bar, name in zip(bars, names):
            if name == champion_name:
                bar.set_edgecolor("black")
                bar.set_linewidth(2.0)
        ax.set_title(title, fontsize=10)
        ax.set_xticks(range(len(names)))
        ax.set_xticklabels(names, rotation=30, ha="right", fontsize=8)
        ax.spines[["top", "right"]].set_visible(False)
    fig.suptitle(
        f"Comparacion en validation — candidato seleccionado: {champion_name} (borde negro)",
        fontsize=12,
    )
    plt.tight_layout()
    fig.savefig(os.path.join(OUT_FIGS, "f5_validation_comparison.png"), dpi=150, bbox_inches="tight")
    plt.close(fig)
    print("  Figura guardada: f5_validation_comparison.png")

    # ════════════════════════════════════════════════════════════════════
    # F5 RAMA B — DETECCION ONE-CLASS (revision del tutor, 2026-09-07)
    # Pregunta distinta: un detector ajustado SOLO con F0-train, ¿distingue
    # Normal de Falla sin haber visto ninguna etiqueta de falla?
    # ════════════════════════════════════════════════════════════════════
    print("\n" + "=" * 60)
    print("F5 Rama B - Deteccion one-class (Isolation Forest, OC-SVM, PCA-)")
    print("=" * 60)
    import joblib
    from sklearn.preprocessing import StandardScaler as _StandardScaler

    f0_train_df = train_df[train_df["FDD"] == "F0"]
    X_f0_train = f0_train_df[FEATURES]
    scaler_f0 = _StandardScaler().fit(X_f0_train)  # AJUSTADO SOLO CON F0-TRAIN
    X_f0_train_scaled = scaler_f0.transform(X_f0_train)
    X_val_scaled = scaler_f0.transform(X_val)

    unsup_hp_rows = []

    # -- Isolation Forest --------------------------------------------------
    print("Entrenando Isolation Forest (solo F0-train)...")
    if_model = fit_isolation_forest(X_f0_train_scaled)
    if_scores_val = -if_model.decision_function(X_val_scaled)
    # D-REVGM-002: umbral = percentil 95 del score SOLO sobre F0 de validation
    # (FAR objetivo 5%); no se mira el score de ninguna muestra F1-F8.
    f0_mask_val = (y_val_bin == 0)
    if_thr = select_threshold_far_target(if_scores_val[f0_mask_val])
    if_pred_val = (if_scores_val > if_thr).astype(int)
    if_bm = binary_metrics(y_val_bin, if_pred_val)
    if_sm = score_metrics(y_val_bin, if_scores_val)
    joblib.dump({"scaler": scaler_f0, "model": if_model, "threshold": if_thr},
                os.path.join(OUT_MODELS, "IsolationForest.joblib"))
    unsup_hp_rows += [
        {"modelo": "IsolationForest", "hiperparametro": "n_estimators", "valor": 200},
        {"modelo": "IsolationForest", "hiperparametro": "max_samples", "valor": "auto"},
        {"modelo": "IsolationForest", "hiperparametro": "contamination", "valor": "auto"},
        {"modelo": "IsolationForest",
         "hiperparametro": f"umbral_score (percentil {FAR_TARGET_PERCENTILE} de F0-validation, FAR objetivo 5%, D-REVGM-002)",
         "valor": round(if_thr, 4)},
    ]

    # -- One-Class SVM -------------------------------------------------------
    print("Entrenando One-Class SVM (solo F0-train)...")
    ocsvm_model = fit_one_class_svm(X_f0_train_scaled, nu=OCSVM_NU)
    ocsvm_scores_val = -ocsvm_model.decision_function(X_val_scaled)
    ocsvm_thr = select_threshold_far_target(ocsvm_scores_val[f0_mask_val])
    ocsvm_pred_val = (ocsvm_scores_val > ocsvm_thr).astype(int)
    ocsvm_bm = binary_metrics(y_val_bin, ocsvm_pred_val)
    ocsvm_sm = score_metrics(y_val_bin, ocsvm_scores_val)
    joblib.dump({"scaler": scaler_f0, "model": ocsvm_model, "threshold": ocsvm_thr},
                os.path.join(OUT_MODELS, "OneClassSVM.joblib"))
    unsup_hp_rows += [
        {"modelo": "OneClassSVM", "hiperparametro": "kernel", "valor": "rbf"},
        {"modelo": "OneClassSVM", "hiperparametro": "gamma", "valor": "scale"},
        {"modelo": "OneClassSVM", "hiperparametro": "nu (fijo, sin rejilla, D-REVGM-002)", "valor": OCSVM_NU},
        {"modelo": "OneClassSVM",
         "hiperparametro": f"umbral_score (percentil {FAR_TARGET_PERCENTILE} de F0-validation, FAR objetivo 5%, D-REVGM-002)",
         "valor": round(ocsvm_thr, 4)},
    ]

    # -- PCA + Hotelling T^2 + SPE/Q -----------------------------------------
    print("Ajustando PCA de monitoreo (solo F0-train)...")
    pca_model, n_components, var_explained = fit_pca_monitoring(X_f0_train_scaled, variance_target=0.90)
    t2_train, spe_train = pca_hotelling_spe(pca_model, X_f0_train_scaled)
    t2_val, spe_val = pca_hotelling_spe(pca_model, X_val_scaled)
    # D-REVGM-002: percentil fijo = 95 (sin rejilla), calculado SOLO con
    # F0-train (t2_train/spe_train ya son exclusivamente F0-train); no se usa
    # ninguna etiqueta de falla para fijar este limite.
    t2_limit = float(np.percentile(t2_train, FAR_TARGET_PERCENTILE))
    spe_limit = float(np.percentile(spe_train, FAR_TARGET_PERCENTILE))
    pca_pred_val = ((t2_val > t2_limit) | (spe_val > spe_limit)).astype(int)
    pca_score_val = np.maximum(t2_val / t2_limit, spe_val / spe_limit)  # >1 = anomalo
    pca_bm = binary_metrics(y_val_bin, pca_pred_val)
    pca_sm = score_metrics(y_val_bin, pca_score_val)
    joblib.dump({"scaler": scaler_f0, "model": pca_model, "t2_limit": t2_limit, "spe_limit": spe_limit},
                os.path.join(OUT_MODELS, "PCA_monitoring.joblib"))
    unsup_hp_rows += [
        {"modelo": "PCA_monitoring", "hiperparametro": "n_components", "valor": n_components},
        {"modelo": "PCA_monitoring", "hiperparametro": "varianza_explicada_objetivo", "valor": 0.90},
        {"modelo": "PCA_monitoring", "hiperparametro": "varianza_explicada_real", "valor": round(float(var_explained), 4)},
        {"modelo": "PCA_monitoring", "hiperparametro": "percentil_limite (fijo, sin rejilla, D-REVGM-002)",
         "valor": FAR_TARGET_PERCENTILE},
    ]
    pd.DataFrame(unsup_hp_rows).to_csv(os.path.join(OUT_TABLES, "f5_unsupervised_hyperparams.csv"), index=False)
    print("  Tabla guardada: f5_unsupervised_hyperparams.csv")

    pca_limits_df = pd.DataFrame([{
        "modelo": "PCA_monitoring", "n_components": n_components,
        "criterio_n_components": "minimo de componentes con varianza acumulada >= 90% (F0-train)",
        "varianza_explicada": round(float(var_explained), 4),
        "criterio_limite": f"percentil {FAR_TARGET_PERCENTILE} fijo de T2/SPE en F0-train (D-REVGM-002, sin usar etiquetas de falla)",
        "T2_limit": round(float(t2_limit), 4), "SPE_limit": round(float(spe_limit), 4),
        "regla_anomalia": "T2 > T2_limit OR SPE > SPE_limit",
    }])
    pca_limits_df.to_csv(os.path.join(OUT_TABLES, "f5_pca_limits.csv"), index=False)
    print("  Tabla guardada: f5_pca_limits.csv")

    # -- Recall de anomalia por clase de falla (F1-F8) -----------------------
    unsup_models_val = {
        "IsolationForest": if_pred_val, "OneClassSVM": ocsvm_pred_val, "PCA_monitoring": pca_pred_val,
    }
    recall_by_fault_rows = []
    for name, pred_val in unsup_models_val.items():
        row = {"modelo": name}
        for cls in CLASS_ORDER[1:]:  # F1..F8
            mask = (val_df["FDD"] == cls).to_numpy()
            row[cls] = round(float(pred_val[mask].mean()), 4) if mask.sum() > 0 else np.nan
        recall_by_fault_rows.append(row)
    recall_by_fault_df = pd.DataFrame(recall_by_fault_rows)
    recall_by_fault_df.to_csv(os.path.join(OUT_TABLES, "f5_unsupervised_recall_by_fault.csv"), index=False)
    print("  Tabla guardada: f5_unsupervised_recall_by_fault.csv")
    print(recall_by_fault_df.to_string(index=False))

    # -- Tabla principal: supervisados vs no supervisados en la tarea binaria comun --
    combined_rows = [
        {"modelo": "baseline_fisico", "tipo": "fisico", "recall_falla": bm_baseline["recall_falla"],
         "specificity": bm_baseline["specificity"], "precision": bm_baseline["precision"],
         "f1": bm_baseline["f1"], "false_alarm_rate": bm_baseline["false_alarm_rate"],
         "fnr": bm_baseline["fnr"], "balanced_accuracy_bin": bm_baseline["balanced_accuracy_bin"],
         "roc_auc": np.nan, "pr_auc": np.nan},
    ]
    tipo_map = {"baseline_LR": "supervisado", "RandomForest": "supervisado", "HistGradientBoosting": "supervisado"}
    for r in results:
        combined_rows.append({
            "modelo": r["modelo"], "tipo": tipo_map[r["modelo"]],
            "recall_falla": r["recall_falla"], "specificity": r["specificity"],
            "precision": r["precision"], "f1": r["f1_binario"],
            "false_alarm_rate": r["false_alarm_rate"], "fnr": r["fnr"],
            "balanced_accuracy_bin": r["balanced_accuracy_bin"],
            "roc_auc": r["roc_auc"], "pr_auc": r["pr_auc"],
        })
    for name, bm_u, sm_u in [("IsolationForest", if_bm, if_sm), ("OneClassSVM", ocsvm_bm, ocsvm_sm),
                              ("PCA_monitoring", pca_bm, pca_sm)]:
        combined_rows.append({
            "modelo": name, "tipo": "one-class",
            "recall_falla": bm_u["recall_falla"], "specificity": bm_u["specificity"],
            "precision": bm_u["precision"], "f1": bm_u["f1"],
            "false_alarm_rate": bm_u["false_alarm_rate"], "fnr": bm_u["fnr"],
            "balanced_accuracy_bin": bm_u["balanced_accuracy_bin"],
            "roc_auc": sm_u["roc_auc"], "pr_auc": sm_u["pr_auc"],
        })
    combined_df = pd.DataFrame(combined_rows)[
        ["modelo", "tipo", "recall_falla", "specificity", "precision", "f1",
         "false_alarm_rate", "fnr", "balanced_accuracy_bin", "roc_auc", "pr_auc"]
    ]
    combined_df.to_csv(os.path.join(OUT_TABLES, "f5_unsupervised_validation_comparison.csv"), index=False)
    print("  Tabla guardada: f5_unsupervised_validation_comparison.csv (tarea binaria comun, 7 modelos)")
    print(combined_df.to_string(index=False))

    # -- Figura unica: supervisados vs no supervisados (tarea binaria) -------
    fig, axes = plt.subplots(1, 3, figsize=(15, 5))
    metrics_to_plot2 = [("f1", "F1 binario"), ("recall_falla", "Recall de falla"),
                         ("false_alarm_rate", "Tasa de falsas alarmas")]
    colors2 = {"fisico": "#8C8C8C", "supervisado": "#4C72B0", "one-class": "#DA8BC3"}
    for ax, (metric, title) in zip(axes, metrics_to_plot2):
        names = combined_df["modelo"].tolist()
        values = combined_df[metric].tolist()
        bar_colors = [colors2[t] for t in combined_df["tipo"]]
        ax.bar(names, values, color=bar_colors)
        ax.set_title(title, fontsize=10)
        ax.set_xticks(range(len(names)))
        ax.set_xticklabels(names, rotation=35, ha="right", fontsize=8)
        ax.spines[["top", "right"]].set_visible(False)
    handles = [plt.Rectangle((0, 0), 1, 1, color=c, label=t) for t, c in colors2.items()]
    fig.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, 0.02), ncol=3, frameon=False, fontsize=9)
    fig.suptitle("Clasificacion supervisada vs. deteccion one-class — tarea binaria comun (Normal vs. Falla)",
                 fontsize=12)
    plt.tight_layout()
    fig.savefig(os.path.join(OUT_FIGS, "f5_supervised_vs_unsupervised_binary.png"), dpi=150, bbox_inches="tight")
    plt.close(fig)
    print("  Figura guardada: f5_supervised_vs_unsupervised_binary.png")

    # -- Resumen de consola F5 ----------------------------------------------
    print("\n" + "=" * 60)
    print("RESUMEN F5 - train_models.py (baselines y candidato) completado")
    print("=" * 60)
    print(comparison_df.to_string(index=False))
    print(f"\n  Candidato final congelado: {champion_name}")
    print("  NOTA: el test final permanece sin abrir en esta fase (D-F5-006).")


if __name__ == "__main__":
    main()
