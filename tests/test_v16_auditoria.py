"""
D-V3-042/043/044 - Pruebas de la auditoria del director: calibracion de B2
sin fuga, el umbral de B2 ya no se bypasea con la rama termica, cobertura
completa de B2 (filas sin ventana electrica), B4 con pesos de clase, y la
columna "otra" en la vista filtrada T4/T5 (matriz_confusion_con_otra).

Ejecucion: python -m pytest tests/test_v16_auditoria.py -v
"""

import os
import sys

import numpy as np
import pandas as pd
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from v4_comun import metricas_t1, pesos_clase, construir_pipeline, RANDOM_STATE  # noqa: E402
from v4_referencias import b2_fit, b2_score, b2_calibrar_umbral, b2_predict  # noqa: E402
from v5_metricas import (  # noqa: E402
    matriz_confusion, matriz_confusion_con_otra, metricas_por_clase_con_otra,
    macro_f1_balanced_acc_con_otra,
)


# ══════════════════════════════════════════════════════════════════════════
# D-V3-044 - F1 de metricas_t1: TP=0 con denominador definido -> F1=0, no NaN
# ══════════════════════════════════════════════════════════════════════════
def test_metricas_t1_f1_cero_cuando_tp_es_cero_y_hay_denominador():
    # TP=0, FP=2 (FDD=0, pred=falla), FN=1 (FDD=falla, pred=F0) -> precision=0,
    # recall=0, ambos DEFINIDOS (no NaN) -> F1 debe ser 0.0, no NaN.
    y_true = pd.Series(["F0", "F0", "F1"])
    y_pred = np.array(["F1", "F2", "F0"])
    m = metricas_t1(y_true, y_pred)
    assert m["TP"] == 0
    assert not np.isnan(m["precision"]) and m["precision"] == 0.0
    assert not np.isnan(m["recall_falla"]) and m["recall_falla"] == 0.0
    assert m["F1"] == 0.0, f"F1 deberia ser 0.0 (TP=0, denominador definido), no {m['F1']}"


def test_metricas_t1_f1_nan_cuando_precision_indefinida():
    # TP=0, FP=0 (nunca se predice falla) -> precision indefinida (0/0) -> F1 debe quedar NaN.
    y_true = pd.Series(["F0", "F1"])
    y_pred = np.array(["F0", "F0"])
    m = metricas_t1(y_true, y_pred)
    assert np.isnan(m["precision"])
    assert m["TP"] == 0 and m["FP"] == 0
    assert np.isnan(m["F1"]), "Si precision es indefinida, F1 debe seguir siendo NaN"


# ══════════════════════════════════════════════════════════════════════════
# D-V3-044 - matriz_confusion_con_otra: predicciones fuera del subconjunto
# cuentan como FN de la clase real (no se descartan en silencio)
# ══════════════════════════════════════════════════════════════════════════
def test_matriz_confusion_con_otra_cuenta_prediccion_fuera_de_subconjunto_como_fn():
    labels = ["F0", "F1"]
    y_true = pd.Series(["F0", "F1", "F1"])
    y_pred = pd.Series(["F0", "F6", "F1"])  # F6 esta fuera de 'labels'

    m_vieja = matriz_confusion(y_true, y_pred, labels)
    assert m_vieja.sum() == 2, "matriz_confusion (sin 'otra') descarta en silencio la fila con F6"

    m_nueva = matriz_confusion_con_otra(y_true, y_pred, labels)
    assert m_nueva.shape == (2, 3)
    assert m_nueva.sum() == 3, "matriz_confusion_con_otra debe contar las 3 filas (incluida la de F6)"

    pc, n_otra = metricas_por_clase_con_otra(m_nueva, labels)
    assert n_otra == 1
    fila_f1 = pc[pc["clase"] == "F1"].iloc[0]
    assert fila_f1["soporte"] == 2
    assert fila_f1["TP"] == 1
    assert fila_f1["FN"] == 1, "La prediccion F6 (fuera de 'labels') debe contar como FN de F1"


def test_macro_f1_con_otra_penaliza_frente_al_descarte_silencioso():
    labels = ["F0", "F1"]
    y_true = pd.Series(["F0", "F1", "F1"])
    y_pred = pd.Series(["F0", "F6", "F1"])

    m_vieja = matriz_confusion(y_true, y_pred, labels)
    mf1_vieja = float(pd.Series([1.0, 1.0]).mean())  # con descarte silencioso, F1 solo ve la fila que acierta
    m_nueva = matriz_confusion_con_otra(y_true, y_pred, labels)
    mf1_nueva, bacc_nueva, n_otra = macro_f1_balanced_acc_con_otra(m_nueva, labels)

    assert n_otra == 1
    assert mf1_nueva < mf1_vieja, (
        "El macro-F1 que cuenta 'otra' como error debe ser menor que el que la descarta en silencio"
    )


# ══════════════════════════════════════════════════════════════════════════
# D-V3-042 - B2: datos sinteticos (2 corridas F0+F1, L=10)
# ══════════════════════════════════════════════════════════════════════════
def _df_sintetico_b2(n_f0_train=60, n_f0_val=40, n_f1=20, semilla=0):
    rng = np.random.default_rng(semilla)

    def bloque(run_id, clase, n, ia_std=1.0, t1_mediana=500.0):
        return pd.DataFrame({
            "FDD": clase, "run_id": run_id, "row_id": np.arange(1, n + 1),
            "Ia": rng.normal(0, ia_std, n), "Ib": rng.normal(0, ia_std, n),
            "VDC": rng.normal(1000, 1, n), "IDC": rng.normal(5, 0.1, n), "VD": rng.normal(10, 0.1, n),
            "T1": rng.normal(t1_mediana, 2, n), "T2": rng.normal(t1_mediana, 2, n),
            "T3": rng.normal(t1_mediana, 2, n),
        })

    f0_train = bloque("r_f0_train", "F0", n_f0_train)
    f0_val = bloque("r_f0_val", "F0", n_f0_val)
    # F1 (electrica): Ia mas ruidosa, para que el exceso electrico la distinga de F0.
    f1 = bloque("r_f1", "F1", n_f1, ia_std=8.0)
    train = pd.concat([f0_train, f1[: n_f1 // 2]], ignore_index=True)
    val = pd.concat([f0_val, f1[n_f1 // 2:]], ignore_index=True)
    return train, val


def test_b2_calibracion_usa_f0_de_calib_df_no_de_otra_particion():
    train, val = _df_sintetico_b2()
    params = b2_fit(train)

    t_train, n0_train, _, _ = b2_calibrar_umbral(params, train)
    t_val, n0_val, _, _ = b2_calibrar_umbral(params, val)

    n_f0_train = int((train["FDD"] == "F0").sum())
    n_f0_val = int((val["FDD"] == "F0").sum())
    assert n0_train == n_f0_train, "N0 de la calibracion debe ser el soporte F0 de calib_df, no de otra particion"
    assert n0_val == n_f0_val
    assert n0_train != n0_val, "train y val tienen distinto soporte F0 en este sintetico (confirma que no se mezclan)"


def test_b2_falla_solo_si_score_mayor_que_umbral_rama_termica_no_bypasea():
    train, val = _df_sintetico_b2()
    params = b2_fit(train)

    # Umbral absurdamente alto: NINGUNA fila (ni siquiera las que cumplen
    # el patron termico T1 bajo) debe declararse falla.
    pred_alto, _ = b2_predict(val, params, umbral=1e9)
    assert (pred_alto == "F0").all(), (
        "Con un umbral inalcanzable, ninguna fila debe ser 'falla' aunque cumpla el patron termico "
        "(antes la rama termica bypaseaba el umbral)"
    )

    # Umbral absurdamente bajo: TODAS las filas deben declararse falla (alguna rama).
    pred_bajo, _ = b2_predict(val, params, umbral=-1e9)
    assert (pred_bajo != "F0").all()


def test_b2_filas_sin_ventana_completa_no_quedan_no_disponible():
    train, val = _df_sintetico_b2()
    params = b2_fit(train)
    t, *_ = b2_calibrar_umbral(params, train)

    # Las primeras L-1=9 filas de la corrida 'r_f1' (run_id propio) no tienen
    # ventana L=10 completa.
    sub = val[val["run_id"] == "r_f1"].reset_index(drop=True)
    pred, sin_ventana = b2_predict(sub, params, t)
    assert sin_ventana[:9].all(), "Las primeras 9 filas de la corrida deben quedar marcadas sin ventana electrica"
    assert "no_disponible" not in pred, "Ninguna fila debe quedar 'no_disponible' (D-V3-042c)"
    assert len(pred) == len(sub), "B2 debe evaluar TODAS las filas, incluidas las sin ventana completa"


def test_b2_score_filas_sin_ventana_usa_solo_exceso_termico():
    train, val = _df_sintetico_b2()
    params = b2_fit(train)
    score, con_ventana, exc_t, exc_e = b2_score(val, params)
    sin_ventana = ~con_ventana
    assert sin_ventana.any(), "El sintetico debe tener al menos una fila sin ventana completa"
    # Para esas filas, el exceso electrico efectivo es 0 y el score = exceso termico.
    np.testing.assert_allclose(score[sin_ventana].to_numpy(), exc_t[sin_ventana].to_numpy())


# ══════════════════════════════════════════════════════════════════════════
# D-V3-043 - B4 con pesos de clase cambia el ajuste frente a sin pesos
# ══════════════════════════════════════════════════════════════════════════
def test_b4_con_pesos_de_clase_difiere_de_sin_pesos():
    from sklearn.linear_model import LogisticRegression

    rng = np.random.default_rng(0)
    # Dataset termico desbalanceado: F0 domina 10:1 sobre F1.
    n0, n1 = 300, 30
    T0 = rng.normal(500, 5, (n0, 3))
    T1_ = rng.normal(470, 5, (n1, 3))
    X = pd.DataFrame(np.vstack([T0, T1_]), columns=["T1", "T2", "T3"])
    y = pd.Series(["F0"] * n0 + ["F1"] * n1)

    w = pesos_clase(y)
    sw = y.map(w).to_numpy()

    pipe_con = construir_pipeline(LogisticRegression(solver="lbfgs", max_iter=5000, random_state=RANDOM_STATE), True)
    pipe_con.fit(X, y, clf__sample_weight=sw)

    pipe_sin = construir_pipeline(LogisticRegression(solver="lbfgs", max_iter=5000, random_state=RANDOM_STATE), True)
    pipe_sin.fit(X, y)

    coef_con = pipe_con.named_steps["clf"].coef_
    coef_sin = pipe_sin.named_steps["clf"].coef_
    assert not np.allclose(coef_con, coef_sin), (
        "Entrenar B4 con sample_weight=w_c debe dar coeficientes distintos a entrenar sin pesos "
        "(en un dataset desbalanceado); si son iguales, el peso no se esta aplicando"
    )


if __name__ == "__main__":
    import pytest as _pytest
    _pytest.main([__file__, "-v"])
