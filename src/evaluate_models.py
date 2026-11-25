"""
F6 - Evaluacion diagnostica y robustez (apertura del test final)

ADVERTENCIA: este script abre el conjunto de test. El resultado de test
NUNCA debe usarse para modificar el modelo, reseleccionar hiperparametros o
reabrir F5. La ablacion termica y la prueba de robustez reutilizan el mismo
tipo de modelo con los MISMOS hiperparametros congelados; no son una nueva
busqueda de modelo.

D-REVGM-005 (revision del director, 2026-11): el test se reabre una segunda
vez frente a D-F6-002, exclusivamente porque el protocolo de split (GAP,
D-REVGM-001), de umbral de decision (D-REVGM-004) y de robustez/CI (este
mismo cambio) fue corregido por instruccion del director; el candidato sigue
siendo el que indique `outputs/models/champion.json`, elegido por la MISMA
regla de D-F5-004 aplicada al split corregido, nunca ajustado a mano
despues de ver el resultado de test. Ademas, ahora se evaluan en test TODOS
los modelos ya congelados en validation (fisico, los 3 supervisados con
umbral por defecto y con el umbral ajustado de D-REVGM-004, y los 3
one-class de D-REVGM-002), no solo el campeon, para poder compararlos
explicitamente (`final_test_comparison.csv`).

Alcance de validacion (D-F4-REV-001/006): "validacion temporal intra-corrida".
Las metricas de este script caracterizan el desempeno sobre el segmento final
de la MISMA corrida usada en train/validation, no generalizacion a corridas
nuevas.

Outputs generados:
  outputs/tables/final_test_comparison.csv       (D-REVGM-005a: todos los modelos)
  outputs/tables/validation_vs_test_by_model.csv (D-REVGM-005a)
  outputs/tables/final_binary_metrics.csv        (solo el campeon, igual que antes)
  outputs/tables/final_multiclass_metrics.csv    (solo el campeon)
  outputs/tables/final_per_class_metrics.csv     (solo el campeon; sin Wilson CI, D-REVGM-005c)
  outputs/tables/confusion_matrix_final.csv      (insumo para make_figures.py)
  outputs/tables/thermal_ablation.csv            (incluye recall F1-F5, D-REVGM-005d)
  outputs/tables/robustness_test.csv             (ruido corregido, D-REVGM-005b)
  outputs/tables/top_confusions.csv

Fuente de datos: data/processed/dataset_split.csv (particiones 'validation' y 'test')
Ejecucion: python src/evaluate_models.py
Requisito previo: python src/train_models.py ya ejecutado (modelos congelados
en outputs/models/, champion.json y *_decision_config.json presentes)
"""

import os
import json
import numpy as np
import pandas as pd
import joblib

from train_models import (
    FEATURES, THERMAL_COLS, PRED_COLS, CLASS_ORDER, RANDOM_STATE,
    binary_metrics, multiclass_metrics, compute_class_weights,
    fit_baseline_fisico, predict_baseline_fisico, predict_with_threshold,
    recompute_temp_diff_max, pca_hotelling_spe,
)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPLIT_CSV = os.path.join(ROOT, "data", "processed", "dataset_split.csv")
OUT_TABLES = os.path.join(ROOT, "outputs", "tables")
OUT_MODELS = os.path.join(ROOT, "outputs", "models")
N_EFFECTIVE_MIN = 80

SUPERVISED_NAMES = ["baseline_LR", "RandomForest", "HistGradientBoosting"]
ONE_CLASS_NAMES = ["IsolationForest", "OneClassSVM", "PCA_monitoring"]

FAMILY = {"F0": "Normal", "F1": "OC", "F2": "OC", "F3": "SC", "F4": "SC",
          "F5": "SC", "F6": "Thermal", "F7": "Thermal", "F8": "Thermal"}

PHYSICAL_EXPLANATIONS = {
    ("F0", "F1"): "F1 es OC en HB2 lado alto (fase B); F0 es el segmento final (test) de la corrida normal. Ib no se ve afectado de forma tan directa por un OC de fase B como Ia por Ia misma, por lo que el margen de separacion F0/F1 en Ia-Ib es mas estrecho que frente a otras fallas; una deriva de operacion hacia el final de la corrida de F0 puede acercarse a esa firma sutil. Se declara como limitacion de resolucion del sensor, no como mecanismo fisico confirmado.",
    ("F0", "F2"): "F2 es OC en HB3 lado bajo (fase C); la fase C no se mide directamente (solo Ia, Ib), por lo que su firma se infiere via balance de corrientes (KCL) y es mas sutil. El segmento final de F0 (test) puede solaparse con esa firma debil. Se declara como limitacion de resolucion del sensor (solo 2 de 3 fases medidas), no como mecanismo fisico confirmado.",
    ("F1", "F2"): "Ambas son fallas de circuito abierto (OC) en ramas distintas del inversor; con solo 2 sensores de corriente (Ia, Ib) la firma electrica de un OC en HB2 y en HB3 puede solaparse.",
    ("F2", "F1"): "Ambas son fallas de circuito abierto (OC) en ramas distintas del inversor; con solo 2 sensores de corriente (Ia, Ib) la firma electrica de un OC en HB2 y en HB3 puede solaparse.",
    ("F3", "F4"): "Ambas son cortocircuitos (SC) en ramas distintas (HB1 lado bajo y HB2 lado alto); un SC clampa la corriente de forma similar independientemente de la rama exacta, y con solo 2 sensores de corriente la firma resultante es dificil de asignar a la rama correcta. F3 y F4 tienen ademas los N de test mas pequenos del dataset, lo que amplifica el impacto de cada caso mal clasificado.",
    ("F4", "F3"): "Ambas son cortocircuitos (SC) en ramas distintas; ver F3->F4.",
    ("F6", "F7"): "F7 (HB1+HB2 sobretemperatura) incluye el mismo componente caliente que F6 (solo HB1); al inicio de la corrida F7 puede parecerse a F6 antes de que HB2 tambien se caliente.",
    ("F7", "F6"): "F7 (HB1+HB2 sobretemperatura) incluye el mismo componente caliente que F6 (solo HB1); al inicio de la corrida F7 puede parecerse a F6 antes de que HB2 tambien se caliente.",
    ("F3", "F5"): "Ambas son cortocircuitos (SC) en ramas distintas; la firma de corriente clamped es similar entre cortocircuitos de distinta rama con solo 2 sensores de corriente.",
    ("F5", "F3"): "Ambas son cortocircuitos (SC) en ramas distintas; la firma de corriente clamped es similar entre cortocircuitos de distinta rama con solo 2 sensores de corriente.",
}


def _row_metrics(mc, bm):
    return {"macro_f1": mc["macro_f1"], "balanced_accuracy": mc["balanced_accuracy"],
            "recall_falla": bm["recall_falla"], "specificity": bm["specificity"],
            "f1_binario": bm["f1"], "false_alarm_rate": bm["false_alarm_rate"]}


def evaluate_binary_multiclass(y_true, y_pred):
    y_true_bin = (y_true != "F0").astype(int).to_numpy()
    y_pred_bin = (pd.Series(y_pred, index=y_true.index) != "F0").astype(int).to_numpy()
    bm = binary_metrics(y_true_bin, y_pred_bin)
    mc = multiclass_metrics(y_true.to_numpy(), y_pred)
    return bm, mc


def evaluate_all_models(part_df, baseline_params, oc_bundles):
    """D-REVGM-005a: evalua, sobre la particion `part_df` (validation o test),
    el baseline fisico, los 3 supervisados (umbral por defecto y ajustado,
    D-REVGM-004) y los 3 one-class (umbral congelado en validation,
    D-REVGM-002). Devuelve una tabla unica y, por separado, las predicciones
    (criterio por defecto) de cada modelo para reuso posterior."""
    X_part, y_part = part_df[FEATURES], part_df["FDD"]
    y_part_bin = (y_part != "F0").astype(int).to_numpy()
    rows, preds = [], {}

    pred_b = predict_baseline_fisico(part_df, baseline_params)
    bm, mc = evaluate_binary_multiclass(y_part, pred_b)
    rows.append({"modelo": "baseline_fisico", "tipo": "fisico", "umbral": "n/a", **_row_metrics(mc, bm)})
    preds["baseline_fisico"] = pred_b

    for name in SUPERVISED_NAMES:
        pipe = joblib.load(os.path.join(OUT_MODELS, f"{name}.joblib"))
        with open(os.path.join(OUT_MODELS, f"{name}_decision_config.json")) as f:
            cfg = json.load(f)
        pred_def = pipe.predict(X_part)
        bm_d, mc_d = evaluate_binary_multiclass(y_part, pred_def)
        rows.append({"modelo": name, "tipo": "supervisado", "umbral": "por_defecto (argmax)",
                     **_row_metrics(mc_d, bm_d)})
        pred_adj = predict_with_threshold(pipe, X_part, cfg["umbral_t"])
        bm_a, mc_a = evaluate_binary_multiclass(y_part, pred_adj)
        rows.append({"modelo": name, "tipo": "supervisado",
                     "umbral": f"ajustado (t={cfg['umbral_t']:.4f}, D-REVGM-004)",
                     **_row_metrics(mc_a, bm_a)})
        preds[name] = pred_def

    for name, bundle in oc_bundles.items():
        X_scaled = bundle["scaler"].transform(X_part)
        if name == "PCA_monitoring":
            t2, spe = pca_hotelling_spe(bundle["model"], X_scaled)
            pred_bin = ((t2 > bundle["t2_limit"]) | (spe > bundle["spe_limit"])).astype(int)
        else:
            scores = -bundle["model"].decision_function(X_scaled)
            pred_bin = (scores > bundle["threshold"]).astype(int)
        bm_u = binary_metrics(y_part_bin, pred_bin)
        rows.append({
            "modelo": name, "tipo": "one-class", "umbral": "congelado en validation (D-REVGM-002)",
            "macro_f1": np.nan, "balanced_accuracy": np.nan,
            "recall_falla": bm_u["recall_falla"], "specificity": bm_u["specificity"],
            "f1_binario": bm_u["f1"], "false_alarm_rate": bm_u["false_alarm_rate"],
        })
    return pd.DataFrame(rows), preds


def main():
    print("Cargando dataset con split y modelos congelados...")
    df = pd.read_csv(SPLIT_CSV)
    train_df = df[df["split"] == "train"]
    val_df = df[df["split"] == "validation"]
    test_df = df[df["split"] == "test"]
    X_test, y_test = test_df[FEATURES], test_df["FDD"]
    y_test_bin = (y_test != "F0").astype(int).to_numpy()
    print(f"  Filas: train={len(train_df)} validation={len(val_df)} test={len(test_df)}")

    with open(os.path.join(OUT_MODELS, "champion.json")) as f:
        champion_name = json.load(f)["modelo_congelado"]
    print(f"  Modelo congelado (campeon segun D-F5-004 con el split corregido, D-REVGM-001): {champion_name}")
    print("  *** APERTURA DEL TEST FINAL (D-REVGM-005: reevaluacion por correccion de protocolo) ***")

    baseline_params = fit_baseline_fisico(train_df)  # recalibrado deterministicamente, SOLO con train
    oc_bundles = {name: joblib.load(os.path.join(OUT_MODELS, f"{name}.joblib")) for name in ONE_CLASS_NAMES}

    # ── 1. Tabla unica de todos los modelos (validation y test) ────────────
    print("Evaluando todos los modelos congelados en validation y en test...")
    validation_comp, _ = evaluate_all_models(val_df, baseline_params, oc_bundles)
    test_comp, preds_test = evaluate_all_models(test_df, baseline_params, oc_bundles)

    test_comp.to_csv(os.path.join(OUT_TABLES, "final_test_comparison.csv"), index=False)
    print("  Tabla guardada: final_test_comparison.csv")
    print(test_comp.to_string(index=False))

    val_vs_test = pd.concat(
        [validation_comp.assign(particion="validation"), test_comp.assign(particion="test")],
        ignore_index=True,
    )
    val_vs_test.to_csv(os.path.join(OUT_TABLES, "validation_vs_test_by_model.csv"), index=False)
    print("  Tabla guardada: validation_vs_test_by_model.csv")

    # ── Resto del script: detalle del modelo congelado (criterio por defecto,
    # igual que antes de esta revision), para mantener confusion_matrix_final,
    # per-class, ablacion y robustez trazables a UN modelo concreto ─────────
    champion_pipe = joblib.load(os.path.join(OUT_MODELS, f"{champion_name}.joblib"))
    y_pred = preds_test[champion_name]

    # ── 2. Metricas binarias y multiclase finales del campeon ──────────────
    bm, mc = evaluate_binary_multiclass(y_test, y_pred)
    pd.DataFrame([bm]).to_csv(os.path.join(OUT_TABLES, "final_binary_metrics.csv"), index=False)
    print("  Tabla guardada: final_binary_metrics.csv")
    pd.DataFrame([{"macro_f1": mc["macro_f1"], "balanced_accuracy": mc["balanced_accuracy"]}]) \
        .to_csv(os.path.join(OUT_TABLES, "final_multiclass_metrics.csv"), index=False)
    print("  Tabla guardada: final_multiclass_metrics.csv")
    print(f"  {champion_name} (test, umbral por defecto): macro_f1={mc['macro_f1']:.4f} "
          f"recall_falla={bm['recall_falla']:.4f} FAR={bm['false_alarm_rate']:.4f}")

    cm = mc["confusion_matrix"]
    pd.DataFrame(cm, index=CLASS_ORDER, columns=CLASS_ORDER) \
        .to_csv(os.path.join(OUT_TABLES, "confusion_matrix_final.csv"))
    print("  Tabla guardada: confusion_matrix_final.csv")

    # ── 3. Metricas por clase + N efectivo (D-REVGM-005c: sin Wilson CI) ───
    print("Calculando metricas por clase (sin Wilson CI, D-REVGM-005c)...")
    temporal_dep = pd.read_csv(os.path.join(OUT_TABLES, "f4_temporal_dependence.csv"))
    n_efectivo_ia = temporal_dep[temporal_dep["variable"] == "Ia"].set_index("clase")["n_efectivo"].to_dict()

    per_class_rows = []
    for cls in CLASS_ORDER:
        n_cls = int((y_test == cls).sum())
        precision = mc["precision_per_class"][cls]
        recall = mc["recall_per_class"][cls]
        f1 = mc["f1_per_class"][cls]
        nota = ""
        if n_cls < N_EFFECTIVE_MIN:
            nota = (f"N test={n_cls} < 80 (umbral interno, D-F4-007): metrica de "
                    "baja confiabilidad, interpretar con cautela")
        per_class_rows.append({
            "clase": cls, "n_test": n_cls, "precision": round(precision, 4),
            "recall": round(recall, 4), "f1": round(f1, 4),
            "n_efectivo_train_ia": n_efectivo_ia.get(cls, np.nan),
            "nota": nota,
        })
    per_class_df = pd.DataFrame(per_class_rows)
    per_class_df.to_csv(os.path.join(OUT_TABLES, "final_per_class_metrics.csv"), index=False)
    print("  Tabla guardada: final_per_class_metrics.csv "
          "(sin intervalos de Wilson -- supone independencia que no se cumple; "
          "se agrega N efectivo de train, D-REVGM-005c)")
    print(per_class_df.to_string(index=False))

    # ── 4. Ablacion termica: Full / Sin T / Solo T, incluye F1-F5 (D-REVGM-005d) ──
    print("Ejecutando ablacion termica (mismo modelo, mismos hiperparametros)...")
    hyperparams = champion_pipe.named_steps["clf"].get_params()
    ModelClass = type(champion_pipe.named_steps["clf"])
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
        row = {"configuracion": label, "n_features": len(feats),
               "macro_f1": mc_c["macro_f1"], "balanced_accuracy": mc_c["balanced_accuracy"]}
        for cls in ["F1", "F2", "F3", "F4", "F5", "F6", "F7", "F8"]:
            row[f"recall_{cls}"] = mc_c["recall_per_class"][cls]
        ablation_rows.append(row)
    ablation_df = pd.DataFrame(ablation_rows)
    ablation_df.to_csv(os.path.join(OUT_TABLES, "thermal_ablation.csv"), index=False)
    print("  Tabla guardada: thermal_ablation.csv (incluye recall F1-F5, D-REVGM-005d)")
    print(ablation_df.to_string(index=False))
    solo_t_macro_f1 = ablation_df.loc[ablation_df["configuracion"] == "Solo_T", "macro_f1"].iloc[0]
    full_macro_f1 = ablation_df.loc[ablation_df["configuracion"] == "Full", "macro_f1"].iloc[0]
    if solo_t_macro_f1 >= full_macro_f1 - 0.02:
        print(f"  'Solo_T' ({solo_t_macro_f1:.4f}) preserva el desempeno de 'Full' ({full_macro_f1:.4f}) "
              "-> F6-F8 estan fuertemente determinadas por nivel termico absoluto (declarar explicitamente).")

    # ── 5. Prueba de robustez corregida (D-REVGM-005b) ──────────────────────
    print("Ejecutando prueba de robustez (ruido de medicion, sin reentrenar; D-REVGM-005b)...")
    rng = np.random.default_rng(RANDOM_STATE)
    train_std = {c: float(train_df[c].std()) for c in PRED_COLS}
    _, _, t_ref_max = recompute_temp_diff_max(df)  # mismo valor congelado en F4 (D-F4-005)
    robustness_rows = []
    for level in [0.0, 0.01, 0.05, 0.10]:
        X_noisy = test_df[FEATURES].copy()
        if level > 0:
            # D-REVGM-005b: ruido SOLO sobre las 8 variables medidas, desviacion
            # = nivel * desviacion estandar de TRAIN (no del propio test).
            for c in PRED_COLS:
                noise = rng.normal(0, level * train_std[c], size=len(X_noisy))
                X_noisy[c] = X_noisy[c] + noise
            # Temp_Diff_Max se recalcula con las T1-T3 YA ruidosas y la
            # referencia congelada de train (misma formula de D-F4-005).
            X_noisy["Temp_Diff_Max"] = t_ref_max - X_noisy[THERMAL_COLS].min(axis=1)
            assert np.allclose(
                X_noisy["Temp_Diff_Max"], t_ref_max - X_noisy[THERMAL_COLS].min(axis=1)
            ), "Temp_Diff_Max ruidoso inconsistente con T1-T3 ruidosos (D-REVGM-005b FAIL)"
        pred_noisy = champion_pipe.predict(X_noisy)
        mc_n = multiclass_metrics(y_test.to_numpy(), pred_noisy)
        pred_noisy_bin = (pd.Series(pred_noisy, index=y_test.index) != "F0").astype(int).to_numpy()
        bm_n = binary_metrics(y_test_bin, pred_noisy_bin)
        robustness_rows.append({
            "nivel_ruido_x_desviacion_train": level, "macro_f1": mc_n["macro_f1"],
            "balanced_accuracy": mc_n["balanced_accuracy"],
            "recall_falla": bm_n["recall_falla"], "false_alarm_rate": bm_n["false_alarm_rate"],
        })
    robustness_df = pd.DataFrame(robustness_rows)
    robustness_df.to_csv(os.path.join(OUT_TABLES, "robustness_test.csv"), index=False)
    print("  Tabla guardada: robustness_test.csv "
          "(ruido solo en variables medidas, escala de train, Temp_Diff_Max recalculado)")
    print(robustness_df.to_string(index=False))

    # ── 6. Top 2-3 confusiones fuera de la diagonal (campeon) ───────────────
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
    print(f"F6 - Evaluacion de test COMPLETADA (D-REVGM-005). Campeon: {champion_name}.")
    print("El test NO debe reabrirse para tuning ni reseleccion de modelo.")
    print("=" * 60)


if __name__ == "__main__":
    main()
