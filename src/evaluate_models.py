"""
F6 - Evaluacion diagnostica y robustez (apertura UNICA del test final)

ADVERTENCIA: este script abre el conjunto de test EXACTAMENTE UNA VEZ, usando
el modelo ya congelado antes de esta apertura (ver ops/decision_log.md,
D-F6-001: HistGradientBoosting, hiperparametros/variables/pesos fijados en
F5). El resultado de test NUNCA debe usarse para modificar el modelo,
reseleccionar hiperparametros o reabrir F5. La ablacion termica y la prueba
de robustez reutilizan el mismo tipo de modelo con los MISMOS hiperparametros
congelados; no son una nueva busqueda de modelo.

Alcance de validacion (D-F4-REV-001/006): "validacion temporal intra-corrida".
Las metricas de este script caracterizan el desempeno sobre el segmento final
de la MISMA corrida usada en train/validation, no generalizacion a corridas
nuevas.

Outputs generados:
  outputs/tables/final_binary_metrics.csv
  outputs/tables/final_multiclass_metrics.csv
  outputs/tables/final_per_class_metrics.csv
  outputs/tables/confusion_matrix_final.csv   (insumo para make_figures.py)
  outputs/tables/thermal_ablation.csv
  outputs/tables/robustness_test.csv
  outputs/tables/top_confusions.csv

Fuente de datos: data/processed/dataset_split.csv (particion 'test')
Ejecucion: python src/evaluate_models.py
Requisito previo: python src/train_models.py (F4/F5) ya ejecutado, modelo
congelado en outputs/models/HistGradientBoosting.joblib
"""

import os
import numpy as np
import pandas as pd
import joblib

from train_models import (
    FEATURES, THERMAL_COLS, CLASS_ORDER, RANDOM_STATE,
    binary_metrics, multiclass_metrics, compute_class_weights,
)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPLIT_CSV = os.path.join(ROOT, "data", "processed", "dataset_split.csv")
OUT_TABLES = os.path.join(ROOT, "outputs", "tables")
OUT_MODELS = os.path.join(ROOT, "outputs", "models")
CHAMPION_NAME = "HistGradientBoosting"
N_EFFECTIVE_MIN = 80

FAMILY = {"F0": "Normal", "F1": "OC", "F2": "OC", "F3": "SC", "F4": "SC",
          "F5": "SC", "F6": "Thermal", "F7": "Thermal", "F8": "Thermal"}

PHYSICAL_EXPLANATIONS = {
    ("F0", "F1"): "F1 es OC en HB2 lado alto (fase B); F0 es el segmento final (test) de la corrida normal. Ib no se ve afectado de forma tan directa por un OC de fase B como Ia por Ia misma, por lo que el margen de separacion F0/F1 en Ia-Ib es mas estrecho que frente a otras fallas; una deriva de operacion hacia el final de la corrida de F0 puede acercarse a esa firma sutil. Se declara como limitacion de resolucion del sensor, no como mecanismo fisico confirmado.",
    ("F0", "F2"): "F2 es OC en HB3 lado bajo (fase C); la fase C no se mide directamente (solo Ia, Ib), por lo que su firma se infiere via balance de corrientes (KCL) y es mas sutil. El segmento final de F0 (test) puede solaparse con esa firma debil. Se declara como limitacion de resolucion del sensor (solo 2 de 3 fases medidas), no como mecanismo fisico confirmado.",
    ("F1", "F2"): "Ambas son fallas de circuito abierto (OC) en ramas distintas del inversor; con solo 2 sensores de corriente (Ia, Ib) la firma electrica de un OC en HB2 y en HB3 puede solaparse.",
    ("F2", "F1"): "Ambas son fallas de circuito abierto (OC) en ramas distintas del inversor; con solo 2 sensores de corriente (Ia, Ib) la firma electrica de un OC en HB2 y en HB3 puede solaparse.",
    ("F3", "F4"): "Ambas son cortocircuitos (SC) en ramas distintas (HB1 lado bajo y HB2 lado alto); un SC clampa la corriente de forma similar independientemente de la rama exacta, y con solo 2 sensores de corriente la firma resultante es dificil de asignar a la rama correcta. F3 y F4 tienen ademas los N de test mas pequenos del dataset (82 y 68), lo que amplifica el impacto de cada caso mal clasificado.",
    ("F4", "F3"): "Ambas son cortocircuitos (SC) en ramas distintas; ver F3->F4.",
    ("F6", "F7"): "F7 (HB1+HB2 sobretemperatura) incluye el mismo componente caliente que F6 (solo HB1); al inicio de la corrida F7 puede parecerse a F6 antes de que HB2 tambien se caliente.",
    ("F7", "F6"): "F7 (HB1+HB2 sobretemperatura) incluye el mismo componente caliente que F6 (solo HB1); al inicio de la corrida F7 puede parecerse a F6 antes de que HB2 tambien se caliente.",
    ("F3", "F5"): "Ambas son cortocircuitos (SC) en ramas distintas; la firma de corriente clamped es similar entre cortocircuitos de distinta rama con solo 2 sensores de corriente.",
    ("F5", "F3"): "Ambas son cortocircuitos (SC) en ramas distintas; la firma de corriente clamped es similar entre cortocircuitos de distinta rama con solo 2 sensores de corriente.",
}


def wilson_ci(successes, n, z=1.96):
    """Intervalo de confianza binomial (Wilson score), simple y robusto para
    proporciones con n pequeno (relevante para F4, n_test=68)."""
    if n == 0:
        return (np.nan, np.nan)
    phat = successes / n
    denom = 1 + z ** 2 / n
    center = (phat + z * z / (2 * n)) / denom
    margin = (z * np.sqrt((phat * (1 - phat) + z * z / (4 * n)) / n)) / denom
    return (max(0.0, center - margin), min(1.0, center + margin))


def main():
    print("Cargando modelo congelado (D-F6-001) y dataset con split...")
    pipe = joblib.load(os.path.join(OUT_MODELS, f"{CHAMPION_NAME}.joblib"))
    df = pd.read_csv(SPLIT_CSV)
    train_df = df[df["split"] == "train"]
    test_df = df[df["split"] == "test"]
    X_test, y_test = test_df[FEATURES], test_df["FDD"]
    print(f"  Modelo congelado: {CHAMPION_NAME} | Filas de test: {len(test_df)}")
    print("  *** APERTURA UNICA DEL TEST FINAL (D-F6-001) ***")

    y_pred = pipe.predict(X_test)

    # ── 1. Metricas binarias finales ────────────────────────────────────
    y_test_bin = (y_test != "F0").astype(int).to_numpy()
    y_pred_bin = (pd.Series(y_pred, index=y_test.index) != "F0").astype(int).to_numpy()
    bm = binary_metrics(y_test_bin, y_pred_bin)
    pd.DataFrame([bm]).to_csv(os.path.join(OUT_TABLES, "final_binary_metrics.csv"), index=False)
    print("  Tabla guardada: final_binary_metrics.csv")
    print(f"  Binaria (test): recall_falla={bm['recall_falla']:.4f} FAR={bm['false_alarm_rate']:.4f} "
          f"FNR={bm['fnr']:.4f} F1={bm['f1']:.4f}")

    # ── 2. Metricas multiclase finales + matriz de confusion ────────────
    mc = multiclass_metrics(y_test.to_numpy(), y_pred)
    pd.DataFrame([{"macro_f1": mc["macro_f1"], "balanced_accuracy": mc["balanced_accuracy"]}]) \
        .to_csv(os.path.join(OUT_TABLES, "final_multiclass_metrics.csv"), index=False)
    print("  Tabla guardada: final_multiclass_metrics.csv")
    print(f"  Multiclase (test): macro_f1={mc['macro_f1']:.4f} balanced_accuracy={mc['balanced_accuracy']:.4f}")

    cm = mc["confusion_matrix"]
    pd.DataFrame(cm, index=CLASS_ORDER, columns=CLASS_ORDER) \
        .to_csv(os.path.join(OUT_TABLES, "confusion_matrix_final.csv"))
    print("  Tabla guardada: confusion_matrix_final.csv")

    # ── 3. Metricas por clase + N test + IC95 + cautela F4 ──────────────
    per_class_rows = []
    for cls in CLASS_ORDER:
        n_cls = int((y_test == cls).sum())
        precision = mc["precision_per_class"][cls]
        recall = mc["recall_per_class"][cls]
        f1 = mc["f1_per_class"][cls]
        aciertos = int(round(recall * n_cls))
        ci_low, ci_high = wilson_ci(aciertos, n_cls)
        nota = ""
        if n_cls < N_EFFECTIVE_MIN:
            nota = (f"N test={n_cls} < 80 (umbral interno, D-F4-007): metrica de "
                    "baja confiabilidad, interpretar con cautela")
        per_class_rows.append({
            "clase": cls, "n_test": n_cls, "precision": round(precision, 4),
            "recall": round(recall, 4), "f1": round(f1, 4),
            "recall_ic95_low": round(ci_low, 4), "recall_ic95_high": round(ci_high, 4),
            "nota": nota,
        })
    per_class_df = pd.DataFrame(per_class_rows)
    per_class_df.to_csv(os.path.join(OUT_TABLES, "final_per_class_metrics.csv"), index=False)
    print("  Tabla guardada: final_per_class_metrics.csv")
    print(per_class_df.to_string(index=False))

    # ── 4. Ablacion termica: Full / Sin T / Solo T (mismos hiperparametros) ──
    print("Ejecutando ablacion termica (mismo modelo, mismos hiperparametros)...")
    hyperparams = pipe.named_steps["clf"].get_params()
    ModelClass = type(pipe.named_steps["clf"])
    weights = compute_class_weights(train_df["FDD"])
    sample_weight_train = train_df["FDD"].map(weights)

    configs = {
        "Full": FEATURES,
        "Sin_T": [c for c in FEATURES if c not in THERMAL_COLS and c != "Temp_Diff_Max"],
        "Solo_T": THERMAL_COLS + ["Temp_Diff_Max"],
    }
    from sklearn.pipeline import Pipeline
    from sklearn.preprocessing import StandardScaler
    ablation_rows = []
    for label, feats in configs.items():
        p = Pipeline([("scaler", StandardScaler()), ("clf", ModelClass(**hyperparams))])
        p.fit(train_df[feats], train_df["FDD"], clf__sample_weight=sample_weight_train)
        pred_test = p.predict(test_df[feats])
        mc_c = multiclass_metrics(y_test.to_numpy(), pred_test)
        ablation_rows.append({
            "configuracion": label, "n_features": len(feats),
            "macro_f1": mc_c["macro_f1"], "balanced_accuracy": mc_c["balanced_accuracy"],
            "recall_F6": mc_c["recall_per_class"]["F6"],
            "recall_F7": mc_c["recall_per_class"]["F7"],
            "recall_F8": mc_c["recall_per_class"]["F8"],
        })
    ablation_df = pd.DataFrame(ablation_rows)
    ablation_df.to_csv(os.path.join(OUT_TABLES, "thermal_ablation.csv"), index=False)
    print("  Tabla guardada: thermal_ablation.csv")
    print(ablation_df.to_string(index=False))
    solo_t_macro_f1 = ablation_df.loc[ablation_df["configuracion"] == "Solo_T", "macro_f1"].iloc[0]
    full_macro_f1 = ablation_df.loc[ablation_df["configuracion"] == "Full", "macro_f1"].iloc[0]
    if solo_t_macro_f1 >= full_macro_f1 - 0.02:
        print(f"  'Solo_T' ({solo_t_macro_f1:.4f}) preserva el desempeno de 'Full' ({full_macro_f1:.4f}) "
              "-> F6-F8 estan fuertemente determinadas por nivel termico absoluto (declarar explicitamente).")

    # ── 5. Prueba de robustez: ruido de medicion, una sola pasada ───────
    print("Ejecutando prueba de robustez (ruido de medicion, sin reentrenar)...")
    rng = np.random.default_rng(RANDOM_STATE)
    ranges = {c: (test_df[c].max() - test_df[c].min()) for c in FEATURES}
    robustness_rows = []
    for level in [0.0, 0.01, 0.05, 0.10]:
        X_noisy = X_test.copy()
        if level > 0:
            for c in FEATURES:
                noise = rng.normal(0, level * ranges[c], size=len(X_noisy))
                X_noisy[c] = X_noisy[c] + noise
        pred_noisy = pipe.predict(X_noisy)
        mc_n = multiclass_metrics(y_test.to_numpy(), pred_noisy)
        pred_noisy_bin = (pd.Series(pred_noisy, index=y_test.index) != "F0").astype(int).to_numpy()
        bm_n = binary_metrics(y_test_bin, pred_noisy_bin)
        robustness_rows.append({
            "nivel_ruido_pct_rango": level, "macro_f1": mc_n["macro_f1"],
            "balanced_accuracy": mc_n["balanced_accuracy"],
            "recall_falla": bm_n["recall_falla"], "false_alarm_rate": bm_n["false_alarm_rate"],
        })
    robustness_df = pd.DataFrame(robustness_rows)
    robustness_df.to_csv(os.path.join(OUT_TABLES, "robustness_test.csv"), index=False)
    print("  Tabla guardada: robustness_test.csv")
    print(robustness_df.to_string(index=False))

    # ── 6. Top 2-3 confusiones fuera de la diagonal ─────────────────────
    print("Analizando confusiones principales...")
    cm_norm = mc["confusion_matrix_normalized"]
    n_test_by_class = {c: int((y_test == c).sum()) for c in CLASS_ORDER}
    pairs = []
    for i, real in enumerate(CLASS_ORDER):
        for j, pred in enumerate(CLASS_ORDER):
            if i != j and cm[i, j] > 0:
                pairs.append((real, pred, int(cm[i, j]), float(cm_norm[i, j])))
    pairs.sort(key=lambda x: x[2], reverse=True)
    top_rows = []
    for real, pred, count, _pct_norm in pairs[:3]:
        expl = PHYSICAL_EXPLANATIONS.get((real, pred))
        if expl is None:
            if FAMILY[real] == FAMILY[pred]:
                expl = (f"Ambas clases pertenecen a la familia {FAMILY[real]}; firma similar en las "
                        "variables disponibles (solo 2 sensores de corriente / 3 de temperatura).")
            else:
                expl = ("Confusion entre familias distintas; posible solapamiento de rango en variables "
                        "compartidas (revisar sensores involucrados).")
        top_rows.append({
            "clase_real": real, "clase_predicha": pred, "casos": count,
            "pct_de_la_clase": round(100 * count / n_test_by_class[real], 2) if n_test_by_class[real] else 0.0,
            "posible_explicacion_fisica": expl,
        })
    top_confusions_df = pd.DataFrame(top_rows)
    top_confusions_df.to_csv(os.path.join(OUT_TABLES, "top_confusions.csv"), index=False)
    print("  Tabla guardada: top_confusions.csv")
    print(top_confusions_df.to_string(index=False) if len(top_confusions_df) else "  (sin confusiones fuera de la diagonal)")

    print("\n" + "=" * 60)
    print("F6 - Evaluacion de test COMPLETADA (apertura unica, D-F6-001).")
    print("El test NO debe reabrirse para tuning ni reseleccion de modelo.")
    print("=" * 60)


if __name__ == "__main__":
    main()
