"""
V5 PASO 7 - Incertidumbre condicional intra-corrida (protocolo_v3.md Sec.
7.3): bootstrap por bloques moviles en el bloque de PRUEBA, B=1000,
longitud de bloque = primer h con |rho|<1/e de la ACF del indicador de
error por clase (acotada a [10,100], D-V3-008 ya establecio ese rango para
otras ACF); se omiten intervalos de clases con <10 bloques. Variabilidad
entre semillas (10) en el bloque de prueba, elegido y competidor.

NADA de lo congelado en V4 se modifica.

Outputs:
  outputs/v3/tables/v5_bootstrap.csv
  outputs/v3/tables/v5_semillas.csv
"""

import os
import json
import ast
import numpy as np
import pandas as pd

from config_v3 import OUT_V3, OUT_V3_TABLES, CLASS_ORDER
from v4_comun import filas_de, pesos_clase, obtener_factory, construir_pipeline, macro_f1
from features_v3 import columnas_modelo_validas

OUT_PRED = os.path.join(OUT_V3, "predicciones")
RNG_SEED = 42


def acf_h1(x):
    """D-V3-045: estimador sesgado estandar (numerador y denominador
    normalizados por n), igual que v2_acf_neff.py::acf_curva."""
    x = x - x.mean()
    n = len(x)
    var0 = np.dot(x, x) / n if n else 0.0
    if var0 == 0 or n < 3:
        return np.nan
    return float(np.dot(x[:-1], x[1:]) / (n * var0))


def longitud_bloque_por_clase(error_indicador, min_l=10, max_l=100):
    """D-V3-045: rho(h) corregido al estimador sesgado estandar."""
    x = error_indicador.astype(float).to_numpy()
    xc = x - x.mean()
    n = len(x)
    var0 = np.dot(xc, xc) / n if n else 0.0
    if var0 == 0 or n < min_l + 1:
        return min_l
    for h in range(1, min(max_l, n - 1) + 1):
        rho = np.dot(xc[:-h], xc[h:]) / (n * var0)
        if abs(rho) < 1 / np.e:
            return int(np.clip(h, min_l, max_l))
    return max_l


def bootstrap_bloques(serie_error, long_bloque, B=1000, rng=None):
    n = len(serie_error)
    n_bloques_disp = n - long_bloque + 1
    if n_bloques_disp < 1:
        return None
    n_bloques_usar = max(1, n // long_bloque)
    x = serie_error.to_numpy()
    medias = []
    for _ in range(B):
        idx_inicio = rng.integers(0, n_bloques_disp, size=n_bloques_usar)
        muestra = np.concatenate([x[i:i + long_bloque] for i in idx_inicio])
        medias.append(muestra.mean())
    return np.array(medias), n_bloques_usar


def main():
    rng = np.random.default_rng(RNG_SEED)
    pred_test = pd.read_csv(os.path.join(OUT_PRED, "elegido_P1_prueba.csv"))

    boot_rows = []
    for cls in CLASS_ORDER:
        sub = pred_test[pred_test["y_true"] == cls].sort_values("row_id")
        error = (sub["y_pred"] != cls).astype(int)
        long_bloque = longitud_bloque_por_clase(error)
        resultado = bootstrap_bloques(error, long_bloque, B=1000, rng=rng)
        if resultado is None:
            boot_rows.append({"clase": cls, "n": len(sub), "longitud_bloque": long_bloque,
                               "n_bloques": 0, "omitido_menos_de_10_bloques": True,
                               "error_medio": float(error.mean()), "IC95_low": np.nan, "IC95_high": np.nan})
            continue
        medias, n_bloques = resultado
        omitido = n_bloques < 10
        boot_rows.append({
            "clase": cls, "n": len(sub), "longitud_bloque": long_bloque, "n_bloques": n_bloques,
            "omitido_menos_de_10_bloques": omitido,
            "error_medio": float(error.mean()),
            "IC95_low": np.nan if omitido else float(np.percentile(medias, 2.5)),
            "IC95_high": np.nan if omitido else float(np.percentile(medias, 97.5)),
        })
    boot_df = pd.DataFrame(boot_rows)
    boot_df.to_csv(os.path.join(OUT_V3_TABLES, "v5_bootstrap.csv"), index=False)
    print("Guardado: v5_bootstrap.csv")
    print(boot_df.to_string(index=False))

    # -- Variabilidad entre semillas (10), bloque de PRUEBA, elegido y competidor --
    with open(os.path.join(OUT_V3_TABLES, "v4_seleccion.json")) as f:
        sel = json.load(f)
    train3 = filas_de("train", "3")
    test = filas_de("test", "final")

    # D-V3-060 (OE3): entradas via columnas_modelo (S_RAW, o S_RAW+std_Ia_46+
    # std_Ib_46 con CONJUNTO_PRINCIPAL=S_RAW_STD46); la std del bloque de
    # prueba se calcula causalmente con las filas ANTERIORES de la MISMA
    # corrida (incluidas train/brecha/val, ver v22_std_movil.construir_std_lookup
    # sobre el dataset completo) -- exactamente lo disponible en operacion.
    X_tr3_full, m_tr3 = columnas_modelo_validas(train3)
    X_te_full, m_te = columnas_modelo_validas(test)
    assert m_te.all(), (
        f"D-V3-060: {int((~m_te).sum())} fila(s) del bloque de prueba sin valor de "
        f"std46; la causal se detiene (protocolo D-V3-060, regla 1a)."
    )
    y_tr3 = train3["FDD"][m_tr3]
    X_tr3 = X_tr3_full[m_tr3]
    w3 = pesos_clase(y_tr3)
    sw3 = y_tr3.map(w3).to_numpy()

    semilla_rows = []
    for nombre_modelo, familia, params_str in [
        ("elegido", sel["modelo_elegido"], sel["parametros_elegidos"]),
        ("competidor", sel["modelo_competidor"], sel["parametros_competidor"]),
    ]:
        params = ast.literal_eval(params_str)
        estandarizar = familia in ("LR", "SVM")
        for semilla in range(10):
            p = dict(params)
            estim = obtener_factory(familia, p)()
            if hasattr(estim, "random_state"):
                estim.random_state = semilla
            pipe = construir_pipeline(estim, estandarizar)
            pipe.fit(X_tr3, y_tr3, clf__sample_weight=sw3)
            y_pred = pipe.predict(X_te_full)
            mf1 = macro_f1(test["FDD"], y_pred, CLASS_ORDER)
            semilla_rows.append({"modelo": nombre_modelo, "familia": familia, "semilla": semilla,
                                  "macro_f1_T3_prueba": mf1})
    semillas_df = pd.DataFrame(semilla_rows)
    semillas_df.to_csv(os.path.join(OUT_V3_TABLES, "v5_semillas.csv"), index=False)
    print("\nGuardado: v5_semillas.csv")
    print(semillas_df.groupby("modelo")["macro_f1_T3_prueba"].agg(["mean", "min", "max", "std"]).to_string())


if __name__ == "__main__":
    main()
