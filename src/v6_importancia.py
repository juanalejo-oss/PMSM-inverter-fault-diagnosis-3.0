"""
V6 PASO 3 - Importancia por permutacion agrupada por familia de variables
(protocolo_v3.md Sec. 9), con el modelo YA CONGELADO en V4 (elegido_RF.joblib,
D-V3-023) -- no se reentrena nada, solo se evalua repetidamente con columnas
permutadas. Metrica: macro-F1(T3). Solo en la VALIDACION del pliegue 3
(nunca en el bloque de prueba, protocolo Sec. 9).

Grupos (protocolo): corrientes={Ia,Ib}, bus={VDC,IDC,VD}, termicas={T1,T2,T3}.
30 repeticiones, semillas fijas {0..29}.

Variante simple: se permuta la fila (orden) de las columnas del grupo de
forma independiente entre si -- la asociacion fila-a-fila con las demas
variables y con la etiqueta se rompe por completo.

Variante por bloques: se construyen bloques CONTIGUOS de longitud L=10
(misma longitud de bloque que se obtuvo para TODAS las clases en el
bootstrap de la seccion 7.3, V5, `v5_bootstrap.csv`), DENTRO de cada
clase (no se mezclan bloques entre clases), y se permuta el ORDEN de esos
bloques (el contenido interno de cada bloque no se reordena).
IMPORTANTE (corregido en D-V3-029): como los bloques se permutan DENTRO
de cada clase, los valores de la variable en cada fila nunca cambian de
clase -- por construccion, esta variante no puede romper la relacion
variable-etiqueta, y una caida ~0 no mide la importancia de la variable.
Se reporta solo como verificacion metodologica (contraste con la
variante simple); la importancia real se lee con la variante simple,
con la advertencia de que la fuerte autocorrelacion intra-clase (D-V3-008)
puede hacer que la permutacion simple tambien subestime la importancia
de forma distinta. Implementacion documentada: el protocolo no precisa
como tratar el limite entre clases dentro de val_pliegue3, que es la
union de 9 corridas distintas.

No suman 1 entre grupos y NO se interpretan como causalidad (protocolo
Sec. 9).

Output: outputs/v3/tables/v6_importancia.csv
"""

import os
import json
import ast
import numpy as np
import pandas as pd
import joblib

from config_v3 import OUT_V3, OUT_V3_TABLES, CLASS_ORDER, PRED_COLS, CONJUNTO_PRINCIPAL
from v4_comun import filas_de, macro_f1
from features_v3 import columnas_modelo_validas

OUT_MODELS = os.path.join(OUT_V3, "models")

# D-V3-060 (OE3, regla 1c): con CONJUNTO_PRINCIPAL=S_RAW_STD46 se permutan
# las 10 columnas del modelo POR SEPARADO (grupos de 1), incluidas
# std_Ia_46 y std_Ib_46, en vez de los 3 grupos tematicos de siempre. Con
# "S_RAW" (por defecto) GRUPOS queda EXACTAMENTE igual que antes (control a).
if CONJUNTO_PRINCIPAL == "S_RAW_STD46":
    GRUPOS = {c: [c] for c in PRED_COLS + ["std_Ia_46", "std_Ib_46"]}
else:
    GRUPOS = {"corrientes": ["Ia", "Ib"], "bus": ["VDC", "IDC", "VD"], "termicas": ["T1", "T2", "T3"]}
L_BLOQUE = 10
N_REP = 30


def permutar_simple(X, cols, rng):
    Xp = X.copy()
    idx_perm = rng.permutation(len(Xp))
    Xp.loc[:, cols] = X[cols].to_numpy()[idx_perm]
    return Xp


def permutar_por_bloques(X, cols, y, rng, L=L_BLOQUE):
    """Permuta el ORDEN de bloques contiguos de longitud L, por separado
    dentro de cada clase (no se mezclan corridas distintas)."""
    Xp = X.copy()
    for cls in y.unique():
        pos = np.where((y == cls).to_numpy())[0]
        n = len(pos)
        n_bloques = int(np.ceil(n / L))
        bloques = [pos[i * L:(i + 1) * L] for i in range(n_bloques)]
        orden = rng.permutation(n_bloques)
        pos_permutada = np.concatenate([bloques[i] for i in orden])
        Xp.loc[Xp.index[pos], cols] = X.loc[X.index[pos_permutada], cols].to_numpy()
    return Xp


def main():
    val3 = filas_de("val", "3")
    # D-V3-060 (OE3): entradas via columnas_modelo (S_RAW, o S_RAW+std_Ia_46+
    # std_Ib_46 con CONJUNTO_PRINCIPAL=S_RAW_STD46); val_pliegue3 nunca abre
    # el bloque de prueba, pero igual se verifica que ninguna fila quede sin
    # valor de std46 (la misma regla 1a de V4/V5).
    X_va, m_va = columnas_modelo_validas(val3)
    assert m_va.all(), f"D-V3-060: {int((~m_va).sum())} fila(s) de val_pliegue3 sin valor de std46."
    y_va = val3["FDD"]

    with open(os.path.join(OUT_V3_TABLES, "v4_seleccion.json")) as f:
        sel = json.load(f)
    pipe = joblib.load(os.path.join(OUT_MODELS, f"elegido_{sel['modelo_elegido']}.joblib"))

    baseline = macro_f1(y_va, pipe.predict(X_va), CLASS_ORDER)
    print(f"Baseline macro-F1(T3) en validacion-pliegue3 (sin permutar): {baseline:.6f}")

    filas = []
    for grupo, cols in GRUPOS.items():
        for variante, funcion in [("simple", permutar_simple), ("bloques", permutar_por_bloques)]:
            valores = []
            for seed in range(N_REP):
                rng = np.random.default_rng(seed)
                if variante == "simple":
                    Xp = funcion(X_va, cols, rng)
                else:
                    Xp = funcion(X_va, cols, y_va, rng)
                mf1_p = macro_f1(y_va, pipe.predict(Xp), CLASS_ORDER)
                valores.append(mf1_p)
            valores = np.array(valores)
            caidas = baseline - valores
            filas.append({
                "grupo": grupo, "variante": variante, "columnas": ",".join(cols),
                "n_repeticiones": N_REP, "longitud_bloque": L_BLOQUE if variante == "bloques" else np.nan,
                "macro_f1_baseline": baseline,
                "macro_f1_permutado_media": float(valores.mean()), "macro_f1_permutado_std": float(valores.std()),
                "caida_media": float(caidas.mean()), "caida_std": float(caidas.std()),
            })
            print(f"{grupo} ({variante}): macro-F1 permutado media={valores.mean():.4f} "
                  f"std={valores.std():.4f} | caida media={caidas.mean():.4f}")

    out = pd.DataFrame(filas)
    out.to_csv(os.path.join(OUT_V3_TABLES, "v6_importancia.csv"), index=False)
    print(f"\nGuardado: v6_importancia.csv ({len(out)} filas)")


if __name__ == "__main__":
    main()
