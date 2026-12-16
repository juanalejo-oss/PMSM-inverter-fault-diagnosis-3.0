"""
V4 PASO 5 - Comparaciones en desarrollo con la configuracion elegida
(protocolo_v3.md Sec. 5.3-5.5): ponderacion, conjuntos de variables,
sensibilidad a G, persistencia. El bloque de prueba NO se usa.

Outputs:
  outputs/v3/tables/v4_ponderacion.csv
  outputs/v3/tables/v4_conjuntos_variables.csv
  outputs/v3/tables/v4_sensibilidad_gap.csv
  outputs/v3/tables/v4_persistencia.csv
"""

import os
import ast
import json
import numpy as np
import pandas as pd

from config_v3 import OUT_V3_TABLES, PRED_COLS, CLASS_ORDER, CONJUNTO_PRINCIPAL
from v4_comun import (
    filas_de, pesos_clase, evaluar_configuracion, promedio_pliegues, obtener_factory,
    construir_pliegues_desarrollo, construir_pipeline, macro_f1, familia_de, FAMILIA_ORDER,
    metricas_t1, RANDOM_STATE,
)
from features_v3 import CausalWindow, FaseClarke, ElecTRel, filas_validas, columnas_modelo_validas

with open(os.path.join(OUT_V3_TABLES, "v4_seleccion.json")) as f:
    SEL = json.load(f)
MODELO_ELEGIDO = SEL["modelo_elegido"]
PARAMS_ELEGIDOS = ast.literal_eval(SEL["parametros_elegidos"])
MODELO_COMPETIDOR = SEL["modelo_competidor"]
PARAMS_COMPETIDOR = ast.literal_eval(SEL["parametros_competidor"])

factory_elegido = obtener_factory(MODELO_ELEGIDO, PARAMS_ELEGIDOS)
factory_competidor = obtener_factory(MODELO_COMPETIDOR, PARAMS_COMPETIDOR)
ESTANDARIZAR_ELEGIDO = MODELO_ELEGIDO in ("LR", "SVM")

print(f"Modelo elegido: {MODELO_ELEGIDO} {PARAMS_ELEGIDOS}")
print(f"Competidor principal: {MODELO_COMPETIDOR} {PARAMS_COMPETIDOR}")

# ══════════════════════════════════════════════════════════════════════════
# 5a - Con y sin ponderacion de clases
# ══════════════════════════════════════════════════════════════════════════
pond_rows = []
for etiqueta, usar_peso in [("con_ponderacion", True), ("sin_ponderacion", False)]:
    dfm = evaluar_configuracion(factory_elegido, ESTANDARIZAR_ELEGIDO, sample_weight_on=usar_peso)
    prom = promedio_pliegues(dfm)
    pond_rows.append({"configuracion": etiqueta, **prom})
pond_df = pd.DataFrame(pond_rows)
pond_df.to_csv(os.path.join(OUT_V3_TABLES, "v4_ponderacion.csv"), index=False)
print("\nGuardado: v4_ponderacion.csv")
print(pond_df.to_string(index=False))

# ══════════════════════════════════════════════════════════════════════════
# 5b - Conjuntos de variables (informativo; el principal sigue siendo S_RAW)
# ══════════════════════════════════════════════════════════════════════════
# D-V3-050: todo transformador se ajusta SOLO con el entrenamiento del pliegue
# y se aplica sin reajustar a la validacion (antes S_FASE se ajustaba con la
# validacion: la mediana de F0 usaba sus etiquetas). Ademas, todos los
# conjuntos se comparan sobre las MISMAS filas: las validas para la ventana
# mas larga (L = 20) en entrenamiento y en validacion.
CONJ_NOMBRES = ["S_RAW", "S_WIN_5", "S_WIN_10", "S_WIN_20", "S_FASE", "S_ELEC_TREL"]


def _features(nombre_conj, train, val):
    """Devuelve (X_tr, X_va) con el transformador ajustado solo en train."""
    if nombre_conj == "S_RAW":
        return train[PRED_COLS], val[PRED_COLS]
    if nombre_conj.startswith("S_WIN"):
        L = int(nombre_conj.split("_")[-1])
        cw = CausalWindow(L=L).fit(train)
        return (pd.concat([train[PRED_COLS], cw.transform(train)], axis=1),
                pd.concat([val[PRED_COLS], cw.transform(val)], axis=1))
    if nombre_conj == "S_FASE":
        fc = FaseClarke().fit(train)
        return fc.transform(train), fc.transform(val)
    if nombre_conj == "S_ELEC_TREL":
        et = ElecTRel().fit(train)
        return et.transform(train), et.transform(val)
    raise ValueError(nombre_conj)


def _evaluar_conjuntos(filas_comunes):
    filas = []
    for nombre_conj in CONJ_NOMBRES:
        metr_pliegues = []
        for p in ["1", "2", "3"]:
            train = filas_de("train", p)
            val = filas_de("val", p)
            X_tr, X_va = _features(nombre_conj, train, val)
            if filas_comunes:
                cw20 = CausalWindow(L=20).fit(train)
                m_tr = filas_validas(cw20.transform(train))
                m_va = filas_validas(cw20.transform(val))
            else:
                m_tr = filas_validas(X_tr)
                m_va = filas_validas(X_va)
            X_tr, X_va = X_tr[m_tr], X_va[m_va]
            assert not X_tr.isna().any().any() and not X_va.isna().any().any()
            y_tr, y_va = train["FDD"][m_tr], val["FDD"][m_va]
            w = pesos_clase(y_tr)
            sw = y_tr.map(w).to_numpy()
            pipe = construir_pipeline(factory_elegido(), ESTANDARIZAR_ELEGIDO)
            pipe.fit(X_tr, y_tr, clf__sample_weight=sw)
            y_pred = pipe.predict(X_va)
            m1 = metricas_t1(y_va, y_pred)
            metr_pliegues.append({"macro_f1_T3": macro_f1(y_va, y_pred, CLASS_ORDER), "FAR_T1": m1["FAR"],
                                  "recall_falla_T1": m1["recall_falla"],
                                  "n_train": len(X_tr), "n_val": len(X_va)})
        dfp = pd.DataFrame(metr_pliegues)
        filas.append({"conjunto": nombre_conj, "n_features": X_tr.shape[1],
                      "macro_f1_T3": dfp["macro_f1_T3"].mean(), "FAR_T1": dfp["FAR_T1"].mean(),
                      "recall_falla_T1": dfp["recall_falla_T1"].mean(),
                      "n_train_prom": dfp["n_train"].mean(), "n_val_prom": dfp["n_val"].mean(),
                      "filas_comunes": filas_comunes})
        print(f"  {nombre_conj} (filas_comunes={filas_comunes}): macro_f1_T3={filas[-1]['macro_f1_T3']:.4f}")
    return pd.DataFrame(filas)


conjuntos_sin_comunes = _evaluar_conjuntos(filas_comunes=False)
conjuntos_sin_comunes.to_csv(os.path.join(OUT_V3_TABLES, "v4_conjuntos_sin_filas_comunes.csv"), index=False)
conjunto_rows = _evaluar_conjuntos(filas_comunes=True).to_dict("records")
conjuntos_df = pd.DataFrame(conjunto_rows)
conjuntos_df.to_csv(os.path.join(OUT_V3_TABLES, "v4_conjuntos_variables.csv"), index=False)
print("\nGuardado: v4_conjuntos_variables.csv (informativo; el conjunto principal sigue siendo S_RAW, protocolo 4.2)")

# ══════════════════════════════════════════════════════════════════════════
# 5c - Sensibilidad a G in {25,50,100}: elegido, competidor y B3
# ══════════════════════════════════════════════════════════════════════════
from sklearn.neighbors import NearestCentroid

sens_rows = []
for G in [25, 50, 100]:
    pliegues, resumen_tam = construir_pliegues_desarrollo(G)
    for p in [1, 2, 3]:
        train, val = pliegues[p]["train"], pliegues[p]["val"]
        X_tr, y_tr = train[PRED_COLS], train["FDD"]
        X_va, y_va = val[PRED_COLS], val["FDD"]
        if len(X_tr) == 0 or len(X_va) == 0:
            continue
        w = pesos_clase(y_tr)
        sw = y_tr.map(w).to_numpy()
        # D-V3-061: con CONJUNTO_PRINCIPAL=S_RAW_STD46, elegido/competidor usan
        # columnas_modelo (incluye std_Ia_46/std_Ib_46, D-V3-059/060); la
        # referencia B3_centroide sigue con PRED_COLS, sin cambios. En modo
        # S_RAW (por defecto) este bloque no se ejecuta y el resto del codigo
        # queda identico a antes de D-V3-061.
        if CONJUNTO_PRINCIPAL == "S_RAW_STD46":
            X_tr_m_full, m_tr_m = columnas_modelo_validas(train)
            X_va_m_full, m_va_m = columnas_modelo_validas(val)
            assert m_va_m.all(), (
                f"D-V3-061: {int((~m_va_m).sum())} fila(s) de validacion (G={G}, pliegue {p}) "
                "sin valor de std46."
            )
            X_tr_m, y_tr_m = X_tr_m_full[m_tr_m], y_tr[m_tr_m]
            w_m = pesos_clase(y_tr_m)
            sw_m = y_tr_m.map(w_m).to_numpy()
            X_va_m = X_va_m_full
        for nombre, factory, estandarizar, con_peso, usa_modelo in [
            ("elegido", factory_elegido, ESTANDARIZAR_ELEGIDO, True, True),
            ("competidor", factory_competidor, MODELO_COMPETIDOR in ("LR", "SVM"), True, True),
            ("B3_centroide", lambda: NearestCentroid(), True, False, False),
        ]:
            if usa_modelo and CONJUNTO_PRINCIPAL == "S_RAW_STD46":
                X_tr_i, y_tr_i, sw_i, X_va_i, y_va_i = X_tr_m, y_tr_m, sw_m, X_va_m, y_va
            else:
                X_tr_i, y_tr_i, sw_i, X_va_i, y_va_i = X_tr, y_tr, sw, X_va, y_va
            pipe = construir_pipeline(factory(), estandarizar)
            if con_peso:
                pipe.fit(X_tr_i, y_tr_i, clf__sample_weight=sw_i)
            else:
                pipe.fit(X_tr_i, y_tr_i)
            y_pred = pipe.predict(X_va_i)
            mf1_t3 = macro_f1(y_va_i, y_pred, CLASS_ORDER)
            m1 = metricas_t1(y_va_i, y_pred)
            sens_rows.append({"G": G, "pliegue": p, "modelo": nombre, "macro_f1_T3": mf1_t3,
                               "FAR_T1": m1["FAR"], "n_train": len(X_tr_i), "n_val": len(X_va_i)})
    soporte_min = resumen_tam[resumen_tam["pliegue"] == 1]["n_train"].min()
    print(f"  G={G}: soporte minimo pliegue1={soporte_min}")
sens_df = pd.DataFrame(sens_rows)
sens_df.to_csv(os.path.join(OUT_V3_TABLES, "v4_sensibilidad_gap.csv"), index=False)
print("\nGuardado: v4_sensibilidad_gap.csv")
print(sens_df.groupby(["G", "modelo"])[["macro_f1_T3", "FAR_T1"]].mean().to_string())

# ══════════════════════════════════════════════════════════════════════════
# 5d - Persistencia k in {1,3,5}: FAR, recall, latencia (k-1)/f_s
# ══════════════════════════════════════════════════════════════════════════
F_S = 9.901  # Hz, confirmado en V1 (mediana dt=0,101s)


def aplicar_persistencia(es_falla_bin, run_ids, row_ids, k):
    """Alarma solo tras k predicciones de falla seguidas DENTRO de la misma
    corrida (ordenadas por row_id)."""
    out = np.zeros(len(es_falla_bin), dtype=int)
    # df_tmp usa un RangeIndex 0..n-1 propio: g.index (tras sort_values)
    # sigue siendo esas mismas posiciones originales, reordenadas.
    df_tmp = pd.DataFrame({"falla": es_falla_bin, "run_id": run_ids, "row_id": row_ids})
    for _, g in df_tmp.groupby("run_id", sort=False):
        g = g.sort_values("row_id")
        racha = g["falla"].to_numpy()
        alarma = np.zeros(len(racha), dtype=int)
        cuenta = 0
        for i, v in enumerate(racha):
            cuenta = cuenta + 1 if v else 0
            alarma[i] = 1 if cuenta >= k else 0
        out[g.index.to_numpy()] = alarma
    return out


persist_rows = []
for k in [1, 3, 5]:
    metr = []
    for p in ["1", "2", "3"]:
        train = filas_de("train", p)
        val = filas_de("val", p)
        # D-V3-061: igual criterio que en 5c (elegido con columnas_modelo bajo
        # S_RAW_STD46; esta seccion solo evalua el modelo elegido, nunca tuvo
        # fila de competidor).
        if CONJUNTO_PRINCIPAL == "S_RAW_STD46":
            X_tr_full, m_tr = columnas_modelo_validas(train)
            X_va_full, m_va = columnas_modelo_validas(val)
            assert m_va.all(), (
                f"D-V3-061: {int((~m_va).sum())} fila(s) de validacion (pliegue {p}, k={k}) "
                "sin valor de std46."
            )
            X_tr, y_tr = X_tr_full[m_tr], train["FDD"][m_tr]
            X_va = X_va_full
        else:
            X_tr, y_tr = train[PRED_COLS], train["FDD"]
            X_va = val[PRED_COLS]
        w = pesos_clase(y_tr)
        sw = y_tr.map(w).to_numpy()
        pipe = construir_pipeline(factory_elegido(), ESTANDARIZAR_ELEGIDO)
        pipe.fit(X_tr, y_tr, clf__sample_weight=sw)
        y_pred = pipe.predict(X_va)
        es_falla_bin = (y_pred != "F0").astype(int)
        alarma = aplicar_persistencia(es_falla_bin, val["run_id"].to_numpy(), val["row_id"].to_numpy(), k)
        y_true_bin = (val["FDD"] != "F0").astype(int).to_numpy()
        tn = int(np.sum((y_true_bin == 0) & (alarma == 0)))
        fp = int(np.sum((y_true_bin == 0) & (alarma == 1)))
        fn = int(np.sum((y_true_bin == 1) & (alarma == 0)))
        tp = int(np.sum((y_true_bin == 1) & (alarma == 1)))
        far = fp / (fp + tn) if (fp + tn) else np.nan
        recall = tp / (tp + fn) if (tp + fn) else np.nan
        metr.append({"FAR": far, "recall": recall})
    dfp = pd.DataFrame(metr)
    persist_rows.append({"k": k, "FAR_promedio": dfp["FAR"].mean(), "recall_promedio": dfp["recall"].mean(),
                          "latencia_s": (k - 1) / F_S})
persist_df = pd.DataFrame(persist_rows)
candidatos_ok = persist_df[persist_df["FAR_promedio"] <= 0.05]
if len(candidatos_ok):
    k_elegido = int(candidatos_ok["k"].min())
    motivo_k = "menor k con FAR<=5% en el promedio de pliegues"
else:
    k_elegido = 5
    motivo_k = "ningun k<=5 alcanza FAR<=5% en el promedio de pliegues; se usa k=5 y se declara"
persist_df.to_csv(os.path.join(OUT_V3_TABLES, "v4_persistencia.csv"), index=False)
print("\nGuardado: v4_persistencia.csv")
print(persist_df.to_string(index=False))
print(f"k elegido: {k_elegido} ({motivo_k})")

with open(os.path.join(OUT_V3_TABLES, "v4_k_elegido.json"), "w", encoding="utf-8") as f:
    json.dump({"k_elegido": k_elegido, "motivo": motivo_k}, f, indent=2, ensure_ascii=False)
