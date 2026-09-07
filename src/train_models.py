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

Outputs generados (F5):
  outputs/tables/f5_baseline_rules.csv
  outputs/tables/validation_comparison.csv
  outputs/tables/f5_candidate_hyperparams.csv
  outputs/tables/f5_feature_importance.csv
  outputs/tables/f5_thermal_baseline_vs_candidate.csv
  outputs/figures/f5_validation_comparison.png
  outputs/models/{baseline_LR,RandomForest,HistGradientBoosting}.joblib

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

# D-F4-007: umbral minimo de N efectivo en test para confiabilidad de la metrica por clase.
N_EFFECTIVE_MIN = 80

PALETTE_SPLIT = {"train": "#4C72B0", "validation": "#DD8452", "test": "#C44E52"}


# ══════════════════════════════════════════════════════════════════════════
# 1. SPLIT TEMPORAL BLOQUEADO POR CLASE (D-F4-001, D-F4-002)
# ══════════════════════════════════════════════════════════════════════════
def temporal_split(df, train_frac=TRAIN_FRAC, val_frac=VAL_FRAC):
    """Asigna train/validation/test por clase respetando el orden cronologico
    original de cada corrida: primer segmento -> train, segmento intermedio
    -> validation, segmento final -> test. No se mezclan clases ni se
    solapan ventanas entre grupos."""
    assignments = []
    for cls in df["FDD"].unique():
        idx = df.index[df["FDD"] == cls]  # orden original preservado (sin mezcla)
        n = len(idx)
        n_train = int(np.floor(n * train_frac))
        n_val = int(np.floor(n * val_frac))
        labels = np.array(
            ["train"] * n_train + ["validation"] * n_val + ["test"] * (n - n_train - n_val)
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
    """y_true/y_pred: 0=Normal, 1=Falla. Retorna dict con las 5 metricas
    binarias fijadas en el Plan Maestro F4.4."""
    from sklearn.metrics import recall_score, precision_score, f1_score, confusion_matrix
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    recall_falla = recall_score(y_true, y_pred, pos_label=1, zero_division=0)
    specificity = tn / (tn + fp) if (tn + fp) > 0 else np.nan
    precision = precision_score(y_true, y_pred, pos_label=1, zero_division=0)
    f1 = f1_score(y_true, y_pred, pos_label=1, zero_division=0)
    false_alarm_rate = fp / (fp + tn) if (fp + tn) > 0 else np.nan
    return {
        "recall_falla": recall_falla,
        "specificity": specificity,
        "precision": precision,
        "f1": f1,
        "false_alarm_rate": false_alarm_rate,
    }


def multiclass_metrics(y_true, y_pred, labels=CLASS_ORDER):
    """Retorna dict con macro-F1, balanced accuracy, F1/recall por clase y
    matriz de confusion normalizada, fijadas en el Plan Maestro F4.4."""
    from sklearn.metrics import (
        f1_score, balanced_accuracy_score, recall_score, confusion_matrix,
    )
    macro_f1 = f1_score(y_true, y_pred, labels=labels, average="macro", zero_division=0)
    balanced_acc = balanced_accuracy_score(y_true, y_pred)
    f1_per_class = dict(zip(labels, f1_score(y_true, y_pred, labels=labels, average=None, zero_division=0)))
    recall_per_class = dict(zip(labels, recall_score(y_true, y_pred, labels=labels, average=None, zero_division=0)))
    cm = confusion_matrix(y_true, y_pred, labels=labels)
    cm_norm = cm.astype(float) / cm.sum(axis=1, keepdims=True)
    return {
        "macro_f1": macro_f1,
        "balanced_accuracy": balanced_acc,
        "f1_per_class": f1_per_class,
        "recall_per_class": recall_per_class,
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
    return pipe, mc, bm, fit_time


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


def main():
    print("Cargando dataset canonico...")
    df = pd.read_csv(CANONICAL_CSV)
    print(f"  Filas: {len(df)}")

    # -- Split temporal bloqueado ---------------------------------------
    df["split"] = temporal_split(df)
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

    # -- Recalculo antifuga de Temp_Diff_Max (D-F4-005) ------------------
    df["Temp_Diff_Max"], f0_median_train, t_ref_max = recompute_temp_diff_max(df)
    print(f"  Mediana F0 (train) por sensor: {f0_median_train}")

    df.to_csv(OUT_SPLIT_CSV, index=False)
    print(f"  Dataset con split guardado: {OUT_SPLIT_CSV}")

    # -- Tabla: tamano train/val/test por clase con N efectivo (Plan F4.8) --
    rows = []
    for cls in CLASS_ORDER:
        sub = df[df["FDD"] == cls]
        counts = sub["split"].value_counts().reindex(SPLIT_ORDER).fillna(0).astype(int)
        n_test = counts["test"]
        rows.append({
            "clase": cls,
            "n_train": counts["train"],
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
    for i, cls in enumerate(CLASS_ORDER):
        sub = df[df["FDD"] == cls]
        n = len(sub)
        counts = sub["split"].value_counts().reindex(SPLIT_ORDER).fillna(0).astype(int)
        left = 0
        for s in SPLIT_ORDER:
            width = counts[s] / n if n else 0
            ax.barh(i, width, left=left, color=PALETTE_SPLIT[s], edgecolor="white",
                    label=s if i == 0 else None)
            if width > 0:
                ax.text(left + width / 2, i, str(counts[s]), ha="center", va="center",
                        fontsize=7.5, color="white")
            left += width
    ax.set_yticks(range(len(CLASS_ORDER)))
    ax.set_yticklabels([f"{c} (n={ (df['FDD']==c).sum() })" for c in CLASS_ORDER])
    ax.set_xlabel("Proporcion de la corrida (segmento inicial -> final)", fontsize=10)
    ax.set_xlim(0, 1)
    ax.set_title(
        "Split temporal bloqueado por clase/corrida (train/validation/test)\n"
        "Antifuga: escalamiento, pesos de clase y Temp_Diff_Max se ajustan SOLO con train",
        fontsize=11,
    )
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=3, fontsize=9, frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    plt.tight_layout()
    fig.savefig(os.path.join(OUT_FIGS, "f4_split_diagram.png"), dpi=150, bbox_inches="tight")
    plt.close(fig)
    print("  Figura guardada: f4_split_diagram.png")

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
    for name, estimator in get_candidate_models().items():
        print(f"Entrenando {name}...")
        pipe, mc, bm, fit_time = fit_and_evaluate(
            name, estimator, X_train, y_train, sample_weight_train, X_val, y_val
        )
        fitted_pipes[name] = pipe
        results.append({
            "modelo": name, "macro_f1": mc["macro_f1"],
            "balanced_accuracy": mc["balanced_accuracy"],
            "recall_falla": bm["recall_falla"], "specificity": bm["specificity"],
            "precision": bm["precision"], "f1_binario": bm["f1"],
            "false_alarm_rate": bm["false_alarm_rate"], "fit_time_s": round(fit_time, 3),
        })
        import joblib
        joblib.dump(pipe, os.path.join(OUT_MODELS, f"{name}.joblib"))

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

    # -- Resumen de consola F5 ----------------------------------------------
    print("\n" + "=" * 60)
    print("RESUMEN F5 - train_models.py (baselines y candidato) completado")
    print("=" * 60)
    print(comparison_df.to_string(index=False))
    print(f"\n  Candidato final congelado: {champion_name}")
    print("  NOTA: el test final permanece sin abrir en esta fase (D-F5-006).")


if __name__ == "__main__":
    main()
