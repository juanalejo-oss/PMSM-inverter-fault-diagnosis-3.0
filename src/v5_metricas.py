"""
V5 PASO 3 y 4 - Metricas completas (protocolo_v3.md Sec. 8), desde las
predicciones guardadas en outputs/v3/predicciones/, para validacion
(pliegue 3) y PRUEBA (reevaluacion exploratoria v3, Sec. 3.1), lado a lado.
T1 (deteccion), T2 (familia), T3 (localizacion 9 clases); T4/T5 como vista
filtrada del mismo modelo congelado (no hay modelo T4/T5 separado
congelado en V4). El redondeo se hace en UN SOLO lugar (al formatear para
CSV/Markdown), nunca sobre los valores usados para recalcular.

D-V3-044: en la vista filtrada T4/T5, una prediccion fuera del subconjunto
de clases ya no se descarta en silencio -- se cuenta como error (columna
"otra" de matriz_confusion_con_otra, FN de la clase real). D-V3-043:
modelos_p1 incluye B4_sin_pesos (comparacion con/sin pesos de clase).

Outputs:
  outputs/v3/tables/v5_matrices_confusion.csv (formato largo: real,pred,conteo)
  outputs/v3/tables/v5_metricas_por_clase.csv
  outputs/v3/tables/v5_metricas_t1.csv
  outputs/v3/tables/v5_resumen_global.csv (macro-F1, balanced accuracy, T2, T4, T5)
  outputs/v3/tables/v5_verificacion_consistencia.csv
"""

import os
import numpy as np
import pandas as pd

from config_v3 import OUT_V3, OUT_V3_TABLES, CLASS_ORDER
from v4_comun import FAMILIA, FAMILIA_ORDER

OUT_PRED = os.path.join(OUT_V3, "predicciones")
T4_CLASES = ["F0", "F1", "F2", "F3", "F4", "F5"]
T5_CLASES = ["F6", "F7", "F8"]


def cargar(modelo, politica, particion):
    ruta = os.path.join(OUT_PRED, f"{modelo}_{politica}_{particion}.csv")
    if not os.path.exists(ruta):
        return None
    return pd.read_csv(ruta, dtype={"y_true": str, "y_pred": str})


def matriz_confusion(y_true, y_pred, labels):
    idx = {c: i for i, c in enumerate(labels)}
    m = np.zeros((len(labels), len(labels)), dtype=int)
    for yt, yp in zip(y_true, y_pred):
        if yt in idx and yp in idx:
            m[idx[yt], idx[yp]] += 1
    return m


def metricas_por_clase_desde_matriz(m, labels):
    filas = []
    N = m.sum()
    for i, c in enumerate(labels):
        tp = int(m[i, i])
        fn = int(m[i, :].sum() - tp)
        fp = int(m[:, i].sum() - tp)
        tn = int(N - tp - fn - fp)
        soporte = int(m[i, :].sum())
        precision = tp / (tp + fp) if (tp + fp) > 0 else np.nan
        recall = tp / (tp + fn) if (tp + fn) > 0 else np.nan
        especificidad = tn / (tn + fp) if (tn + fp) > 0 else np.nan
        f1 = (2 * precision * recall / (precision + recall)
              if (not np.isnan(precision) and not np.isnan(recall) and (precision + recall) > 0) else np.nan)
        filas.append({"clase": c, "soporte": soporte, "TP": tp, "FP": fp, "FN": fn, "TN": tn,
                      "precision": precision, "recall": recall, "especificidad": especificidad, "f1": f1,
                      "denominador_nulo": bool(np.isnan(precision) or np.isnan(recall))})
    return pd.DataFrame(filas)


def metricas_t1_desde_matriz_binaria(y_true, y_pred):
    y_true_bin = (y_true != "F0").astype(int).to_numpy()
    y_pred_bin = (y_pred != "F0").astype(int).to_numpy()
    tn = int(np.sum((y_true_bin == 0) & (y_pred_bin == 0)))
    fp = int(np.sum((y_true_bin == 0) & (y_pred_bin == 1)))
    fn = int(np.sum((y_true_bin == 1) & (y_pred_bin == 0)))
    tp = int(np.sum((y_true_bin == 1) & (y_pred_bin == 1)))
    precision = tp / (tp + fp) if (tp + fp) > 0 else np.nan
    recall = tp / (tp + fn) if (tp + fn) > 0 else np.nan
    especificidad = tn / (tn + fp) if (tn + fp) > 0 else np.nan
    far = fp / (fp + tn) if (fp + tn) > 0 else np.nan
    fnr = fn / (fn + tp) if (fn + tp) > 0 else np.nan
    f1 = (2 * precision * recall / (precision + recall)
          if (not np.isnan(precision) and not np.isnan(recall) and (precision + recall) > 0) else np.nan)
    return {"TP": tp, "FP": fp, "FN": fn, "TN": tn, "precision": precision, "recall": recall,
            "especificidad": especificidad, "FAR": far, "FNR": fnr, "F1": f1}


def macro_f1_balanced_acc(m, labels):
    """IMPORTANTE: el reporte POR CLASE deja NaN+bandera en denominador nulo
    (Sec. 8, tal cual pide el protocolo). Pero para el AGREGADO macro-F1 se
    usa la convencion estandar zero_division=0 (una clase nunca predicha
    aporta f1=0, no se excluye del promedio) -- la MISMA convencion que usa
    el resto del proyecto (multiclass_metrics de train_models.py, V4) y que
    usa sklearn.metrics.f1_score(average='macro'). Excluirla (como una
    version anterior de esta funcion hacia por error) infla artificialmente
    el macro-F1 al promediar sobre menos clases de las que realmente hay."""
    por_clase = metricas_por_clase_desde_matriz(m, labels)
    macro_f1 = float(por_clase["f1"].fillna(0.0).mean())
    balanced_acc = float(por_clase["recall"].fillna(0.0).mean())
    return macro_f1, balanced_acc


def matriz_confusion_con_otra(y_true, y_pred, labels):
    """D-V3-044: como matriz_confusion, pero para la VISTA FILTRADA T4/T5
    (el modelo congelado de 9 clases, evaluado solo sobre un subconjunto de
    clases reales). Antes, una prediccion fuera de 'labels' (p. ej. F6
    cuando y_true esta en T4=F0-F5) se descartaba en silencio (ni contaba
    como error ni entraba en ningun denominador); ahora se cuenta en una
    columna adicional 'otra' (ultima columna), que contribuye a FN de la
    clase real -- igual que cualquier otro error de esa fila."""
    idx = {c: i for i, c in enumerate(labels)}
    m = np.zeros((len(labels), len(labels) + 1), dtype=int)
    for yt, yp in zip(y_true, y_pred):
        if yt not in idx:
            continue
        j = idx.get(yp, len(labels))
        m[idx[yt], j] += 1
    return m


def metricas_por_clase_con_otra(m, labels):
    """m es K x (K+1): la ultima columna ('otra') son las predicciones
    fuera de 'labels'. TP/FP se calculan solo entre las K columnas reales;
    FN incluye la columna 'otra' (D-V3-044)."""
    filas = []
    K = len(labels)
    N = m.sum()
    for i, c in enumerate(labels):
        tp = int(m[i, i])
        fn = int(m[i, :].sum() - tp)
        fp = int(m[:, i].sum() - tp)
        tn = int(N - tp - fn - fp)
        soporte = int(m[i, :].sum())
        precision = tp / (tp + fp) if (tp + fp) > 0 else np.nan
        recall = tp / (tp + fn) if (tp + fn) > 0 else np.nan
        especificidad = tn / (tn + fp) if (tn + fp) > 0 else np.nan
        f1 = (2 * precision * recall / (precision + recall)
              if (not np.isnan(precision) and not np.isnan(recall) and (precision + recall) > 0) else np.nan)
        filas.append({"clase": c, "soporte": soporte, "TP": tp, "FP": fp, "FN": fn, "TN": tn,
                      "precision": precision, "recall": recall, "especificidad": especificidad, "f1": f1,
                      "denominador_nulo": bool(np.isnan(precision) or np.isnan(recall))})
    n_otra = int(m[:, K].sum())
    return pd.DataFrame(filas), n_otra


def macro_f1_balanced_acc_con_otra(m, labels):
    """macro-F1/balanced-accuracy sobre las K clases del subconjunto,
    contando las predicciones 'otra' como error (D-V3-044)."""
    por_clase, n_otra = metricas_por_clase_con_otra(m, labels)
    macro_f1 = float(por_clase["f1"].fillna(0.0).mean())
    balanced_acc = float(por_clase["recall"].fillna(0.0).mean())
    return macro_f1, balanced_acc, n_otra


def main():
    matrices_rows, por_clase_rows, t1_rows, resumen_rows, verif_rows = [], [], [], [], []

    modelos_p1 = ["elegido", "competidor", "B0", "B1", "B2", "B3_centroide", "B4_LR_termica", "B4_sin_pesos"]
    for particion_etq, particion_archivo in [("validation_pliegue3", "val_pliegue3"), ("prueba", "prueba")]:
        for modelo in modelos_p1:
            df = cargar(modelo, "P1", particion_archivo)
            if df is None:
                continue
            valido = df["y_pred"] != "no_disponible"
            df_v = df[valido]
            y_true, y_pred = df_v["y_true"], df_v["y_pred"]

            # T3 (9 clases)
            m3 = matriz_confusion(y_true, y_pred, CLASS_ORDER)
            for i, real in enumerate(CLASS_ORDER):
                for j, pred in enumerate(CLASS_ORDER):
                    if m3[i, j] > 0:
                        matrices_rows.append({"tarea": "T3", "particion": particion_etq, "modelo": modelo,
                                               "real": real, "predicha": pred, "conteo": int(m3[i, j]),
                                               "normalizada": round(float(m3[i, j] / m3[i, :].sum()), 6)})
            pc3 = metricas_por_clase_desde_matriz(m3, CLASS_ORDER)
            pc3["tarea"], pc3["particion"], pc3["modelo"] = "T3", particion_etq, modelo
            por_clase_rows.append(pc3)
            mf1_3, bacc_3 = macro_f1_balanced_acc(m3, CLASS_ORDER)

            # Verificacion de consistencia: recalcular recall de F0 desde la matriz
            # y compararlo con el valor de la tabla (ejemplo del profesor).
            tp_f0 = m3[0, 0]
            soporte_f0 = m3[0, :].sum()
            recall_f0_recalculado = tp_f0 / soporte_f0 if soporte_f0 else np.nan
            recall_f0_tabla = pc3.loc[pc3["clase"] == "F0", "recall"].iloc[0]
            verif_rows.append({
                "particion": particion_etq, "modelo": modelo, "clase": "F0",
                "recall_recalculado_desde_matriz": recall_f0_recalculado,
                "recall_en_tabla": recall_f0_tabla,
                "coincide_a_precision_completa": bool(abs(recall_f0_recalculado - recall_f0_tabla) < 1e-12),
                "soporte_total_coincide_con_filas_matriz": bool(m3.sum() == len(df_v)),
            })

            # T2 (familia)
            fam_true = y_true.map(FAMILIA)
            fam_pred = y_pred.map(FAMILIA)
            m2 = matriz_confusion(fam_true, fam_pred, FAMILIA_ORDER)
            mf1_2, bacc_2 = macro_f1_balanced_acc(m2, FAMILIA_ORDER)

            # T1 (deteccion)
            t1 = metricas_t1_desde_matriz_binaria(y_true, y_pred)
            t1_rows.append({"particion": particion_etq, "modelo": modelo, **t1})

            # T4 (F0-F5) y T5 (F6-F8): vista filtrada del MISMO modelo
            # congelado. D-V3-044: una prediccion fuera del subconjunto
            # (p. ej. F6-F8 cuando y_true esta en T4) ya NO se descarta en
            # silencio -- cuenta como error (FN de la clase real) via la
            # columna 'otra' de matriz_confusion_con_otra.
            resumen_t4 = resumen_t5 = np.nan
            n_otra_t4 = n_otra_t5 = 0
            if modelo in ("elegido", "competidor"):
                sub4 = df_v[df_v["y_true"].isin(T4_CLASES)]
                if len(sub4):
                    m4 = matriz_confusion_con_otra(sub4["y_true"], sub4["y_pred"], T4_CLASES)
                    resumen_t4, _, n_otra_t4 = macro_f1_balanced_acc_con_otra(m4, T4_CLASES)
                sub5 = df_v[df_v["y_true"].isin(T5_CLASES)]
                if len(sub5):
                    m5 = matriz_confusion_con_otra(sub5["y_true"], sub5["y_pred"], T5_CLASES)
                    resumen_t5, _, n_otra_t5 = macro_f1_balanced_acc_con_otra(m5, T5_CLASES)

            resumen_rows.append({
                "particion": particion_etq, "modelo": modelo,
                "macro_f1_T3": mf1_3, "balanced_accuracy_T3": bacc_3,
                "macro_f1_T2": mf1_2, "balanced_accuracy_T2": bacc_2,
                "FAR_T1": t1["FAR"], "recall_falla_T1": t1["recall"],
                "macro_f1_T4_vista_filtrada": resumen_t4, "macro_f1_T5_vista_filtrada": resumen_t5,
                "n_filas_fuera_del_subconjunto_T4": n_otra_t4, "n_filas_fuera_del_subconjunto_T5": n_otra_t5,
                "n_filas_validas": len(df_v), "n_filas_no_disponible": int((~valido).sum()),
            })

    pd.DataFrame(matrices_rows).to_csv(os.path.join(OUT_V3_TABLES, "v5_matrices_confusion.csv"), index=False)
    pd.concat(por_clase_rows, ignore_index=True).to_csv(
        os.path.join(OUT_V3_TABLES, "v5_metricas_por_clase.csv"), index=False)
    pd.DataFrame(t1_rows).to_csv(os.path.join(OUT_V3_TABLES, "v5_metricas_t1.csv"), index=False)
    resumen_df = pd.DataFrame(resumen_rows)
    resumen_df.to_csv(os.path.join(OUT_V3_TABLES, "v5_resumen_global.csv"), index=False)
    verif_df = pd.DataFrame(verif_rows)
    verif_df.to_csv(os.path.join(OUT_V3_TABLES, "v5_verificacion_consistencia.csv"), index=False)

    print("Guardado: v5_matrices_confusion.csv, v5_metricas_por_clase.csv, v5_metricas_t1.csv, "
          "v5_resumen_global.csv, v5_verificacion_consistencia.csv")
    print("\nResumen global (validation vs prueba, T1/T3):")
    print(resumen_df[["particion", "modelo", "macro_f1_T3", "FAR_T1", "recall_falla_T1"]].to_string(index=False))
    print(f"\nVerificacion de consistencia (recall F0 recalculado == en tabla): "
          f"{'PASS' if verif_df['coincide_a_precision_completa'].all() else 'FAIL'}")
    print(f"Verificacion de consistencia (suma de matriz == filas usadas): "
          f"{'PASS' if verif_df['soporte_total_coincide_con_filas_matriz'].all() else 'FAIL'}")


if __name__ == "__main__":
    main()
