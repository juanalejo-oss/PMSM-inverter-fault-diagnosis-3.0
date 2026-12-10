"""
V20 - Alternativas a la dependencia del nivel termico absoluto (decision
D-V3-052; observacion del director sobre sensibilidad termica y falsas
alarmas). SOLO desarrollo (pliegues 1, 2, 3); el bloque final/prueba NUNCA
se carga. Ningun modelo congelado se modifica: este analisis es informativo
y no cambia el modelo elegido, su configuracion ni la regla de seleccion.

Conjuntos comparados (los 5 con los canales electricos Ia, Ib, VDC, IDC, VD):
  S_RAW         : los 8 canales (referencia).
  S_ELEC        : solo los 5 electricos (sin temperaturas).
  S_ELEC_TREL   : electricos + T1-T2, T1-T3, T2-T3, rango_T (igual que V9).
  S_TBASE       : electricos + DeltaT_i = T_i - b_i (b_i = mediana de T_i en
                  las primeras B=50 filas de la misma corrida, row_id<=B).
  S_TBASE_TREL  : S_TBASE + las 4 variables termicas relativas de S_ELEC_TREL.

Las primeras B filas de cada corrida se excluyen del ENTRENAMIENTO en todos
los conjuntos (misma filas de entrenamiento para los 5); la validacion no
cambia. Esas B filas pertenecen siempre al entrenamiento de los 3 pliegues
(verificado con assert): b_i es una normalizacion causal, con una referencia
inicial fija por corrida.

Outputs:
  outputs/v3/tables/v20_alternativas_desarrollo.csv
  outputs/v3/tables/v20_alternativas_perturbaciones.csv
"""

import os
import ast
import json

import numpy as np
import pandas as pd
import joblib

from config_v3 import OUT_V3, OUT_V3_TABLES, CLASS_ORDER, PRED_COLS, THERMAL_COLS
from v4_comun import (
    filas_de, pesos_clase, metricas_t1, macro_f1, familia_de, FAMILIA_ORDER,
    construir_pipeline, obtener_factory, manifiesto,
)
from v9_perturbaciones import recortar, construir_x_elec_trel

OUT_MODELS = os.path.join(OUT_V3, "models")

with open(os.path.join(OUT_V3_TABLES, "v4_seleccion.json")) as f:
    SEL = json.load(f)
MODELO_ELEGIDO = SEL["modelo_elegido"]
PARAMS_ELEGIDOS = ast.literal_eval(SEL["parametros_elegidos"])
factory_elegido = obtener_factory(MODELO_ELEGIDO, PARAMS_ELEGIDOS)
ESTANDARIZAR_ELEGIDO = MODELO_ELEGIDO in ("LR", "SVM")

CANALES_ELEC = ["Ia", "Ib", "VDC", "IDC", "VD"]
B = 50
CONJUNTOS = ["S_RAW", "S_ELEC", "S_ELEC_TREL", "S_TBASE", "S_TBASE_TREL"]
N_FEATURES = {"S_RAW": 8, "S_ELEC": 5, "S_ELEC_TREL": 9, "S_TBASE": 8, "S_TBASE_TREL": 12}

THERMAL_COMUN_DELTAS = [-20, -10, -5, 5, 10, 20]
THERMAL_DIFERENCIAL = [(sensor, delta) for sensor in THERMAL_COLS for delta in [-10, 10]]


# ══════════════════════════════════════════════════════════════════════════
# Utilidades de particion / bloque final
# ══════════════════════════════════════════════════════════════════════════

def assert_no_bloque_final(df_part):
    """El bloque final (pliegue == 'final', particiones dev_gap/test) nunca
    se usa en este script. Verifica sobre la particion real de cada fila."""
    final_ids = set(zip(
        manifiesto.loc[manifiesto["pliegue"] == "final", "clase"],
        manifiesto.loc[manifiesto["pliegue"] == "final", "row_id"],
    ))
    usados = set(zip(df_part["FDD"], df_part["row_id"]))
    interseccion = usados & final_ids
    assert not interseccion, f"Se uso el bloque final: {sorted(interseccion)[:5]}"


def excluir_primeras_b(df_part, B):
    return df_part[df_part["row_id"] > B]


def verificar_primeras_b_en_entrenamiento(B):
    """Las primeras B filas de cada corrida (clase) deben estar siempre en
    el entrenamiento de los 3 pliegues (D-V3-052, punto 2: normalizacion
    causal con referencia inicial fija)."""
    necesarios = set(range(1, B + 1))
    for p in ["1", "2", "3"]:
        train_p = filas_de("train", p)
        assert_no_bloque_final(train_p)
        for cls in CLASS_ORDER:
            presentes = set(train_p.loc[train_p["FDD"] == cls, "row_id"])
            faltan = necesarios - presentes
            assert not faltan, (
                f"Las primeras {B} filas de {cls} no estan todas en el "
                f"entrenamiento del pliegue {p}: faltan row_id {sorted(faltan)[:5]}"
            )


# ══════════════════════════════════════════════════════════════════════════
# Construccion de conjuntos de variables
# ══════════════════════════════════════════════════════════════════════════

def calcular_b_por_clase(B):
    """b_i = mediana de T_i en las primeras B filas (row_id<=B) de la misma
    corrida, usando SOLO el entrenamiento del pliegue 1 (esas filas estan
    garantizadas en el entrenamiento de los 3 pliegues, verificado aparte)."""
    train1 = filas_de("train", "1")
    primeras = train1[train1["row_id"] <= B]
    clase = primeras["FDD"].to_numpy()
    return {canal: pd.Series(primeras[canal].to_numpy(), index=clase).groupby(level=0).median().to_dict()
            for canal in THERMAL_COLS}


def _construir_x_tbase(X_raw, b_por_clase):
    out = X_raw[CANALES_ELEC].copy()
    clase = X_raw["FDD"]
    for i, canal in enumerate(THERMAL_COLS, start=1):
        b = clase.map(b_por_clase[canal])
        out[f"DeltaT{i}"] = X_raw[canal] - b
    return out


def _construir_x_tbase_trel(X_raw, b_por_clase):
    out = _construir_x_tbase(X_raw, b_por_clase)
    trel = construir_x_elec_trel(X_raw)
    for col in ["T1_menos_T2", "T1_menos_T3", "T2_menos_T3", "rango_T"]:
        out[col] = trel[col].to_numpy()
    return out


def construir_features(conjunto, X_raw, b_por_clase=None):
    """X_raw debe tener las 8 columnas de PRED_COLS mas 'FDD' (para S_TBASE*)."""
    if conjunto == "S_RAW":
        return X_raw[PRED_COLS]
    if conjunto == "S_ELEC":
        return X_raw[CANALES_ELEC]
    if conjunto == "S_ELEC_TREL":
        return construir_x_elec_trel(X_raw)
    if conjunto == "S_TBASE":
        return _construir_x_tbase(X_raw, b_por_clase)
    if conjunto == "S_TBASE_TREL":
        return _construir_x_tbase_trel(X_raw, b_por_clase)
    raise ValueError(conjunto)


def _perturbar_comun(X, delta):
    Xp = X.copy()
    for c in THERMAL_COLS:
        Xp[c] = Xp[c] + delta
    return Xp


def _perturbar_diferencial(X, sensor, delta):
    Xp = X.copy()
    Xp[sensor] = Xp[sensor] + delta
    return Xp


def _escenarios_termicos():
    """Las dos familias de perturbacion termica de v9_perturbaciones.py
    (escenarios 3 y 4), reconstruidas aqui sin depender de generar_escenarios
    (que ademas genera otros 5 escenarios no termicos que V20 no necesita)."""
    escenarios = []
    for delta in THERMAL_COMUN_DELTAS:
        escenarios.append(("offset_termico_comun", f"delta={delta}", THERMAL_COLS,
                            lambda X, d=delta: _perturbar_comun(X, d)))
    for sensor, delta in THERMAL_DIFERENCIAL:
        escenarios.append(("offset_termico_diferencial", f"sensor={sensor},delta={delta}", [sensor],
                            lambda X, s=sensor, d=delta: _perturbar_diferencial(X, s, d)))
    return escenarios


# ══════════════════════════════════════════════════════════════════════════
# Seccion 3 - Desempeno en desarrollo (los 3 pliegues)
# ══════════════════════════════════════════════════════════════════════════

def evaluar_desarrollo(b_por_clase, B):
    filas = []
    for conjunto in CONJUNTOS:
        metr_pliegues = []
        for p in ["1", "2", "3"]:
            train = filas_de("train", p)
            val = filas_de("val", p)
            assert_no_bloque_final(train)
            assert_no_bloque_final(val)
            train_excl = excluir_primeras_b(train, B)

            X_tr = construir_features(conjunto, train_excl, b_por_clase)
            X_va = construir_features(conjunto, val, b_por_clase)
            y_tr, y_va = train_excl["FDD"], val["FDD"]
            w = pesos_clase(y_tr)
            sw = y_tr.map(w).to_numpy()

            pipe = construir_pipeline(factory_elegido(), ESTANDARIZAR_ELEGIDO)
            pipe.fit(X_tr, y_tr, clf__sample_weight=sw)
            y_pred = pipe.predict(X_va)

            m1 = metricas_t1(y_va, y_pred)
            fam_true = familia_de(y_va)
            fam_pred = familia_de(pd.Series(y_pred, index=y_va.index))
            metr_pliegues.append({
                "macro_f1_T3": macro_f1(y_va, y_pred, CLASS_ORDER),
                "FAR_T1": m1["FAR"],
                "recall_falla_T1": m1["recall_falla"],
                "macro_f1_T2": macro_f1(fam_true, fam_pred, FAMILIA_ORDER),
                "n_train": len(X_tr), "n_val": len(X_va),
            })
        dfp = pd.DataFrame(metr_pliegues)
        fila = {"conjunto": conjunto, "n_features": N_FEATURES[conjunto]}
        for col in ["macro_f1_T3", "FAR_T1", "recall_falla_T1", "macro_f1_T2"]:
            fila[f"{col}_prom"] = float(dfp[col].mean())
            fila[f"{col}_min"] = float(dfp[col].min())
            fila[f"{col}_max"] = float(dfp[col].max())
        fila["n_train_prom"] = float(dfp["n_train"].mean())
        fila["n_val_prom"] = float(dfp["n_val"].mean())
        filas.append(fila)
        print(f"  {conjunto}: macro_f1_T3_prom={fila['macro_f1_T3_prom']:.4f}  "
              f"FAR_T1_prom={fila['FAR_T1_prom']:.4f}")
    return pd.DataFrame(filas)


# ══════════════════════════════════════════════════════════════════════════
# Seccion 4 - Sensibilidad (validacion del pliegue 3)
# ══════════════════════════════════════════════════════════════════════════

def entrenar_modelos_pliegue3(b_por_clase, B):
    """Un modelo por conjunto, entrenado UNA sola vez con el entrenamiento
    completo del pliegue 3 sin las primeras B filas."""
    train3 = filas_de("train", "3")
    assert_no_bloque_final(train3)
    train3_excl = excluir_primeras_b(train3, B)
    y_tr3 = train3_excl["FDD"]
    w3 = pesos_clase(y_tr3)
    sw3 = y_tr3.map(w3).to_numpy()

    modelos = {}
    for conjunto in CONJUNTOS:
        X_tr3 = construir_features(conjunto, train3_excl, b_por_clase)
        pipe = construir_pipeline(factory_elegido(), ESTANDARIZAR_ELEGIDO)
        pipe.fit(X_tr3, y_tr3, clf__sample_weight=sw3)
        modelos[conjunto] = pipe
    return modelos, train3


def _recalcular_b_referencia(primeras_train3, canales_ref, perturbar_fn, b_original):
    """aplicacion='toda_la_corrida': la perturbacion tambien afecta las
    filas de referencia (b_i se recalcula con los valores perturbados)."""
    X_ref_pert = perturbar_fn(primeras_train3[PRED_COLS])
    X_ref_pert_c, _ = recortar(X_ref_pert, canales_ref)
    clase_ref = primeras_train3["FDD"].to_numpy()
    b_usado = {canal: dict(vals) for canal, vals in b_original.items()}
    for canal in canales_ref:
        nuevos = pd.Series(X_ref_pert_c[canal].to_numpy(), index=clase_ref).groupby(level=0).median()
        b_usado[canal] = nuevos.to_dict()
    return b_usado


def evaluar_perturbaciones(modelos, b_por_clase, primeras_train3, val3):
    y_true = val3["FDD"]
    filas = []
    for escenario, nivel, canales_tocados, perturbar_fn in _escenarios_termicos():
        X_val_pert = perturbar_fn(val3[PRED_COLS])
        X_val_pert_c, n_sat = recortar(X_val_pert, canales_tocados)
        X_val_pert_c = X_val_pert_c.copy()
        X_val_pert_c["FDD"] = val3["FDD"].to_numpy()
        X_val_pert_c["row_id"] = val3["row_id"].to_numpy()

        for conjunto, modelo in modelos.items():
            if conjunto in ("S_TBASE", "S_TBASE_TREL"):
                variantes = ["solo_evaluacion", "toda_la_corrida"]
            else:
                variantes = ["no_aplica"]
            for aplicacion in variantes:
                if aplicacion == "toda_la_corrida":
                    b_usado = _recalcular_b_referencia(primeras_train3, canales_tocados, perturbar_fn, b_por_clase)
                else:
                    b_usado = b_por_clase
                X_eval = construir_features(conjunto, X_val_pert_c, b_usado)
                y_pred = modelo.predict(X_eval)
                mf1 = macro_f1(y_true, y_pred, CLASS_ORDER)
                m1 = metricas_t1(y_true, y_pred)
                filas.append({
                    "conjunto": conjunto, "aplicacion": aplicacion,
                    "escenario": escenario, "nivel": nivel,
                    "macro_f1_T3": mf1, "FAR_T1": m1["FAR"],
                    "recall_falla_T1": m1["recall_falla"], "n_saturaciones": n_sat,
                })
    return pd.DataFrame(filas)


# ══════════════════════════════════════════════════════════════════════════
# Seccion 5 - Controles de consistencia (no se guardan como tablas)
# ══════════════════════════════════════════════════════════════════════════

def control_a_sin_exclusion():
    """S_RAW, SIN excluir las primeras B filas, debe reproducir
    v4_conjuntos_sin_filas_comunes.csv (macro_f1_T3=0.9811, FAR_T1=0.0177,
    4 decimales): mismo entrenamiento, mismo modelo, mismas metricas
    (v4_comun), solo cambia el nombre de la tabla destino."""
    metr = []
    for p in ["1", "2", "3"]:
        train = filas_de("train", p)
        val = filas_de("val", p)
        X_tr, y_tr = train[PRED_COLS], train["FDD"]
        X_va, y_va = val[PRED_COLS], val["FDD"]
        w = pesos_clase(y_tr)
        sw = y_tr.map(w).to_numpy()
        pipe = construir_pipeline(factory_elegido(), ESTANDARIZAR_ELEGIDO)
        pipe.fit(X_tr, y_tr, clf__sample_weight=sw)
        y_pred = pipe.predict(X_va)
        m1 = metricas_t1(y_va, y_pred)
        metr.append({"macro_f1_T3": macro_f1(y_va, y_pred, CLASS_ORDER), "FAR_T1": m1["FAR"]})
    dfp = pd.DataFrame(metr)
    mf1 = round(float(dfp["macro_f1_T3"].mean()), 4)
    far = round(float(dfp["FAR_T1"].mean()), 4)
    assert mf1 == 0.9811, f"Control 5a: macro_f1_T3={mf1}, esperado 0.9811"
    assert far == 0.0177, f"Control 5a: FAR_T1={far}, esperado 0.0177"
    print(f"Control 5a OK: macro_f1_T3={mf1}, FAR_T1={far} (reproduce v4_conjuntos_sin_filas_comunes.csv)")
    return mf1, far


def control_b_pliegue3_v9():
    """S_RAW (modelo congelado) y S_ELEC_TREL (reentrenado, igual que
    v9_perturbaciones.py), con el entrenamiento COMPLETO del pliegue 3 (sin
    excluir filas), deben reproducir v9_perturbaciones.csv para
    bloque=validacion_pliegue3, offset_termico_comun/diferencial, con 1e-9.
    IMPORTANTE: v9_perturbaciones.csv se calculo con v5_metricas
    (matriz_confusion / macro_f1_balanced_acc / metricas_t1_desde_matriz_
    binaria), que usa zero_division=0 -- NO con v4_comun.macro_f1/metricas_t1
    (zero_division=nan). Para una reproduccion exacta de esa tabla, este
    control usa las MISMAS funciones que v9 usa, no las de v4_comun (que
    Secciones 3 y 4 de este script si usan, como pide el punto 1)."""
    from v5_metricas import matriz_confusion, macro_f1_balanced_acc, metricas_t1_desde_matriz_binaria

    pipe_s_raw = joblib.load(os.path.join(OUT_MODELS, f"elegido_{MODELO_ELEGIDO}.joblib"))
    modelo_s_raw = pipe_s_raw.named_steps["clf"]

    train3 = filas_de("train", "3")
    val3 = filas_de("val", "3")
    assert_no_bloque_final(train3)
    assert_no_bloque_final(val3)
    y_tr3 = train3["FDD"]
    w3 = pesos_clase(y_tr3)
    sw3 = y_tr3.map(w3).to_numpy()
    modelo_s_elec_trel = factory_elegido()
    modelo_s_elec_trel.fit(construir_x_elec_trel(train3), y_tr3, sample_weight=sw3)

    v9_df = pd.read_csv(os.path.join(OUT_V3_TABLES, "v9_perturbaciones.csv"))
    y_true = val3["FDD"]

    for escenario, nivel, canales_tocados, perturbar_fn in _escenarios_termicos():
        X_pert = perturbar_fn(val3[PRED_COLS])
        X_pert_c, _ = recortar(X_pert, canales_tocados)
        for conjunto, modelo in [("S_RAW", modelo_s_raw), ("S_ELEC_TREL", modelo_s_elec_trel)]:
            X_eval = X_pert_c[PRED_COLS] if conjunto == "S_RAW" else construir_x_elec_trel(X_pert_c)
            y_pred = pd.Series(modelo.predict(X_eval), index=y_true.index)

            m3 = matriz_confusion(y_true, y_pred, CLASS_ORDER)
            mf1, _ = macro_f1_balanced_acc(m3, CLASS_ORDER)
            t1 = metricas_t1_desde_matriz_binaria(y_true, y_pred)

            fila_v9 = v9_df[(v9_df["escenario"] == escenario) & (v9_df["nivel"] == nivel) &
                            (v9_df["bloque"] == "validacion_pliegue3") & (v9_df["modelo"] == conjunto)]
            assert len(fila_v9) == 1, f"Control 5b: no se encontro fila v9 para {conjunto} {escenario} {nivel}"
            mf1_v9 = float(fila_v9["macro_f1_T3_mediana"].iloc[0])
            far_v9 = float(fila_v9["FAR_T1_mediana"].iloc[0])
            assert abs(mf1 - mf1_v9) < 1e-9, (
                f"Control 5b {conjunto} {escenario} {nivel}: macro_f1_T3={mf1} vs v9={mf1_v9}")
            assert abs(t1["FAR"] - far_v9) < 1e-9, (
                f"Control 5b {conjunto} {escenario} {nivel}: FAR_T1={t1['FAR']} vs v9={far_v9}")
    print("Control 5b OK: S_RAW y S_ELEC_TREL reproducen v9_perturbaciones.csv "
          "(offset_termico_comun/diferencial, bloque=validacion_pliegue3) con 1e-9.")


# ══════════════════════════════════════════════════════════════════════════

def main():
    print(f"Modelo elegido: {MODELO_ELEGIDO} {PARAMS_ELEGIDOS}  (sin reentrenar la configuracion congelada)")

    print("\nControl 5a (sin exclusion de B, reproduce v4_conjuntos_sin_filas_comunes.csv)...")
    control_a_sin_exclusion()

    print("\nControl 5b (entrenamiento completo pliegue 3, reproduce v9_perturbaciones.csv)...")
    control_b_pliegue3_v9()

    print(f"\nVerificando que las primeras {B} filas de cada corrida estan en el entrenamiento de los 3 pliegues...")
    verificar_primeras_b_en_entrenamiento(B)
    b_por_clase = calcular_b_por_clase(B)
    print("OK.")

    print("\nSeccion 3 - Desempeno en desarrollo (3 pliegues, B filas excluidas del entrenamiento)...")
    df_desarrollo = evaluar_desarrollo(b_por_clase, B)
    ruta_desarrollo = os.path.join(OUT_V3_TABLES, "v20_alternativas_desarrollo.csv")
    df_desarrollo.to_csv(ruta_desarrollo, index=False)
    print(f"Guardado: {ruta_desarrollo} ({len(df_desarrollo)} filas)")

    print("\nSeccion 4 - Sensibilidad (validacion pliegue 3, offset termico comun/diferencial)...")
    modelos, train3 = entrenar_modelos_pliegue3(b_por_clase, B)
    primeras_train3 = train3[train3["row_id"] <= B]
    val3 = filas_de("val", "3")
    assert_no_bloque_final(val3)
    df_pert = evaluar_perturbaciones(modelos, b_por_clase, primeras_train3, val3)
    ruta_pert = os.path.join(OUT_V3_TABLES, "v20_alternativas_perturbaciones.csv")
    df_pert.to_csv(ruta_pert, index=False)
    print(f"Guardado: {ruta_pert} ({len(df_pert)} filas)")


if __name__ == "__main__":
    main()
