"""
V21 - Verificacion de sobreajuste en desarrollo (decision D-V3-055;
observacion de la codirectora sobre como se verifica que no haya
sobreajuste durante el entrenamiento). SOLO desarrollo (pliegues 1, 2 y 3);
el bloque final NUNCA se carga. No se modifica ningun script ni tabla
existente; ningun modelo congelado cambia.

Para cada una de las 58 configuraciones de outputs/v3/tables/
v4_busqueda_completa.csv (mismos parametros, misma estandarizacion por
familia -- LR y SVM con ella, RF y HGB sin ella -- y semilla 42, exactamente
como v4_comun.evaluar_configuracion) se ajusta un modelo por pliegue con el
entrenamiento del pliegue (y sus pesos de clase) y se calculan las metricas
T1/T2/T3 (politica P1) tanto en ESE entrenamiento como en la validacion del
mismo pliegue. La brecha train-val es la verificacion de sobreajuste.

Outputs:
  outputs/v3/tables/v21_sobreajuste_pliegues.csv
  outputs/v3/tables/v21_sobreajuste_resumen.csv
"""

import os
import ast

import pandas as pd

from config_v3 import OUT_V3_TABLES, CLASS_ORDER
from v4_comun import (
    filas_de, pesos_clase, macro_f1, familia_de, metricas_t1,
    obtener_factory, construir_pipeline, FAMILIA_ORDER, manifiesto,
)
from features_v3 import columnas_modelo_validas

RUTA_BUSQUEDA = os.path.join(OUT_V3_TABLES, "v4_busqueda_completa.csv")
RUTA_PLIEGUES = os.path.join(OUT_V3_TABLES, "v21_sobreajuste_pliegues.csv")
RUTA_RESUMEN = os.path.join(OUT_V3_TABLES, "v21_sobreajuste_resumen.csv")

ESTANDARIZAR_POR_FAMILIA = {"LR": True, "SVM": True, "RF": False, "HGB": False}
PLIEGUES = ["1", "2", "3"]


def assert_no_bloque_final(df_part):
    """El bloque final (pliegue == 'final' en manifiesto_particiones.csv)
    nunca se usa en este script."""
    final_ids = set(zip(
        manifiesto.loc[manifiesto["pliegue"] == "final", "clase"],
        manifiesto.loc[manifiesto["pliegue"] == "final", "row_id"],
    ))
    usados = set(zip(df_part["FDD"], df_part["row_id"]))
    interseccion = usados & final_ids
    assert not interseccion, f"Se uso el bloque final: {sorted(interseccion)[:5]}"


def _metricas_t1_t2_t3(y_true, y_pred):
    m1 = metricas_t1(y_true, y_pred)
    fam_true = familia_de(y_true)
    fam_pred = familia_de(pd.Series(y_pred, index=y_true.index))
    return {
        "macro_f1_T3": macro_f1(y_true, y_pred, CLASS_ORDER),
        "macro_f1_T2": macro_f1(fam_true, fam_pred, FAMILIA_ORDER),
        "FAR_T1": m1["FAR"],
        "recall_falla_T1": m1["recall_falla"],
    }


def evaluar_sobreajuste(configuraciones):
    """Para cada configuracion (fila de v4_busqueda_completa.csv) y cada
    pliegue, ajusta el modelo exactamente como evaluar_configuracion (mismos
    pesos por muestra del entrenamiento del pliegue, semilla 42 via
    obtener_factory) y calcula T1/T2/T3 en ESE entrenamiento y en la
    validacion del mismo pliegue. Devuelve (df_pliegues, df_resumen), en el
    mismo orden de configuraciones."""
    filas_pliegues, filas_resumen = [], []
    for _, fila in configuraciones.iterrows():
        modelo = fila["modelo"]
        parametros_str = fila["parametros"]
        params = ast.literal_eval(parametros_str)
        estandarizar = ESTANDARIZAR_POR_FAMILIA[modelo]
        factory = obtener_factory(modelo, params)

        filas_config = []
        for p in PLIEGUES:
            train = filas_de("train", p)
            val = filas_de("val", p)
            assert_no_bloque_final(train)
            assert_no_bloque_final(val)
            # D-V3-060 (OE3): entradas via columnas_modelo, MISMA logica de
            # mascara/reponderacion que v4_comun.evaluar_configuracion
            # (D-V3-059), para que macro_f1_T3_val_prom siga coincidiendo
            # con v4_busqueda_completa.csv (control_reproduce_busqueda).
            X_tr_full, m_tr = columnas_modelo_validas(train)
            X_va_full, m_va = columnas_modelo_validas(val)
            assert m_va.all(), (
                f"D-V3-060: {int((~m_va).sum())} fila(s) de validacion (pliegue {p}) sin valor de std46."
            )
            X_tr, y_tr = X_tr_full[m_tr], train["FDD"][m_tr]
            X_va, y_va = X_va_full, val["FDD"]
            w = pesos_clase(y_tr)
            sw = y_tr.map(w).to_numpy()

            pipe = construir_pipeline(factory(), estandarizar)
            pipe.fit(X_tr, y_tr, clf__sample_weight=sw)

            m_tr = _metricas_t1_t2_t3(y_tr, pipe.predict(X_tr))
            m_va = _metricas_t1_t2_t3(y_va, pipe.predict(X_va))

            fila_p = {
                "modelo": modelo, "parametros": parametros_str, "pliegue": p,
                "n_train": len(X_tr), "n_val": len(X_va),
                "macro_f1_T3_train": m_tr["macro_f1_T3"], "macro_f1_T3_val": m_va["macro_f1_T3"],
                "brecha_T3": m_tr["macro_f1_T3"] - m_va["macro_f1_T3"],
                "macro_f1_T2_train": m_tr["macro_f1_T2"], "macro_f1_T2_val": m_va["macro_f1_T2"],
                "FAR_T1_train": m_tr["FAR_T1"], "FAR_T1_val": m_va["FAR_T1"],
                "recall_falla_T1_train": m_tr["recall_falla_T1"], "recall_falla_T1_val": m_va["recall_falla_T1"],
            }
            filas_config.append(fila_p)
        filas_pliegues.extend(filas_config)

        dfc = pd.DataFrame(filas_config)
        fila_resumen = {
            "modelo": modelo, "parametros": parametros_str,
            "macro_f1_T3_train_prom": float(dfc["macro_f1_T3_train"].mean()),
            "macro_f1_T3_val_prom": float(dfc["macro_f1_T3_val"].mean()),
            "brecha_T3_prom": float(dfc["brecha_T3"].mean()),
            "brecha_T3_min": float(dfc["brecha_T3"].min()),
            "brecha_T3_max": float(dfc["brecha_T3"].max()),
        }
        for p in PLIEGUES:
            fila_resumen[f"macro_f1_T3_val_pliegue{p}"] = float(
                dfc.loc[dfc["pliegue"] == p, "macro_f1_T3_val"].iloc[0]
            )
        filas_resumen.append(fila_resumen)
        print(f"  {modelo} {parametros_str}: brecha_T3_prom={fila_resumen['brecha_T3_prom']:.4f}")

    return pd.DataFrame(filas_pliegues), pd.DataFrame(filas_resumen)


def control_reproduce_busqueda(df_resumen, df_busqueda):
    """Control de consistencia (no se guarda como tabla): macro_f1_T3_val_prom
    de cada configuracion debe coincidir con macro_f1_T3 de
    v4_busqueda_completa.csv (misma metrica: promedio de la validacion de
    los 3 pliegues) con tolerancia 1e-9."""
    merged = df_busqueda.merge(df_resumen, on=["modelo", "parametros"], suffixes=("_busqueda", "_resumen"))
    assert len(merged) == len(df_busqueda), (
        f"No se pudieron emparejar todas las configuraciones: {len(merged)} de {len(df_busqueda)}"
    )
    delta = (merged["macro_f1_T3"] - merged["macro_f1_T3_val_prom"]).abs()
    peor = float(delta.max())
    assert peor < 1e-9, f"Control: macro_f1_T3_val_prom no coincide con v4_busqueda_completa.csv (max |delta|={peor})"
    print(f"Control OK: macro_f1_T3_val_prom coincide con v4_busqueda_completa.csv en las {len(merged)} "
          f"configuraciones (maxima diferencia absoluta = {peor:.2e}).")


def main():
    configuraciones = pd.read_csv(RUTA_BUSQUEDA)
    print(f"Configuraciones leidas de v4_busqueda_completa.csv: {len(configuraciones)}")

    df_pliegues, df_resumen = evaluar_sobreajuste(configuraciones)

    control_reproduce_busqueda(df_resumen, configuraciones)

    df_pliegues.to_csv(RUTA_PLIEGUES, index=False)
    print(f"\nGuardado: v21_sobreajuste_pliegues.csv ({len(df_pliegues)} filas)")
    df_resumen.to_csv(RUTA_RESUMEN, index=False)
    print(f"Guardado: v21_sobreajuste_resumen.csv ({len(df_resumen)} filas)")


if __name__ == "__main__":
    main()
