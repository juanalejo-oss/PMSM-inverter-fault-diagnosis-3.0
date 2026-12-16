"""V22 - Desviacion estandar movil de las corrientes (Ia, Ib) como
predictor (observacion del director, D-V3-057): el capitulo 3 (OE1) ya
identifica esta caracteristica como discriminativa (D-V3-048/056), pero no
se habia incorporado al aprendizaje. SOLO region de desarrollo (pliegues 1,
2 y 3; el bloque final NUNCA se carga); no reentrena ni cambia ningun
modelo congelado ni ninguna tabla existente de V0-V17 ni de V20-V21. El
modelo elegido y el protocolo no cambian: este resultado es informativo
para el capitulo 4.

Variable: desviacion estandar movil CAUSAL (ddof=1) de Ia y de Ib, ventana
de W filas, calculada POR CORRIDA (run_id) ANTES de partir en pliegues
(usa solo filas anteriores de la misma corrida: es causal, no hay fuga). El
sub-segmento se corta cuando salta row_id o cuando la fila esta marcada
"discontinuidad" (mismo criterio de D-V3-056/features_v3.CausalWindow); las
primeras W-1 filas de cada sub-segmento quedan sin valor.

Ventanas evaluadas: W en {10, 20, 28, 42, 46, 60, 92}. 28 y 42 son los
periodos aparentes predichos con cada fs (oe1_aliasing_fs.csv, D-V3-056);
46 es la ventana ya usada en el capitulo 3 (oe1_f7_firmas); 92 = 2*46.

Reutiliza de v4_comun: filas_de, pesos_clase, macro_f1, familia_de,
metricas_t1, obtener_factory, construir_pipeline, FAMILIA_ORDER,
RANDOM_STATE; y de config_v3: PRED_COLS, CLASS_ORDER. La configuracion de
Random Forest (semilla 42) se lee de outputs/v3/tables/v4_seleccion.json
(mismo patron de src/v4_comparaciones.py), no se reescribe a mano.

Uso (desde la raiz del repositorio):
    python src/v22_std_movil.py
Salida:
    outputs/v3/tables/{v22_std_auc,v22_std_desarrollo}.csv
"""
import ast
import json
import os
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

from config_v3 import CLASS_ORDER, OUT_V3_TABLES, PRED_COLS
from v4_comun import (
    FAMILIA_ORDER, construir_pipeline, df, familia_de, filas_de, macro_f1,
    manifiesto, metricas_t1, obtener_factory, pesos_clase,
)
# D-V3-060: import DIFERIDO (no a nivel de modulo) de v15_oe1_analisis, que
# en su propio import hace plt.rcParams.update({"font.size": 9, ...}) a
# nivel de modulo -- importarlo aqui arriba cambiaria el estilo global de
# matplotlib para CUALQUIER proceso que importe este modulo (p.ej. via
# features_v3._lookup_std46, usada por columnas_modelo bajo
# CONJUNTO_PRINCIPAL=S_RAW_STD46), aunque nunca dibuje ninguna figura de
# V15/OE1. region_desarrollo solo se usa en main(), se importa ahi.

TAB = Path(OUT_V3_TABLES)
VENTANAS = [10, 20, 28, 42, 46, 60, 92]
PARES_CLASES = list(combinations(CLASS_ORDER, 2))  # 36 pares
FS_LATENCIA_HZ = 9.78  # orden de fs_duracion_hz (D-V3-056, oe1_aliasing_fs.csv)

_RF_FACTORY = None


def _rf_factory():
    """Carga diferida (no a nivel de modulo) de la configuracion de Random
    Forest elegida en v4_seleccion.json: D-V3-059 (OE2) importa
    `std_movil_causal`/`construir_std_lookup` de este modulo desde
    features_v3.columnas_modelo durante PASOS tempranos del pipeline (p.ej.
    v4_busqueda.py), antes de que v4_seleccion.json exista bajo el OUT_V3
    vigente; cargarlo a nivel de modulo (como en D-V3-057) rompia ese caso.
    Sin cambio de comportamiento para V22 (solo se retrasa la lectura hasta
    el primer uso real, en evaluar_rf/control_reproduce_s_raw)."""
    global _RF_FACTORY
    if _RF_FACTORY is None:
        with open(os.path.join(OUT_V3_TABLES, "v4_seleccion.json")) as f:
            sel = json.load(f)
        assert sel["modelo_elegido"] == "RF", "D-V3-057 asume que el modelo elegido sigue siendo RF"
        params_rf = ast.literal_eval(sel["parametros_elegidos"])
        _RF_FACTORY = obtener_factory("RF", params_rf)
    return _RF_FACTORY


# ---------------------------------------------------------------------------
# Desviacion estandar movil causal, por corrida, con cortes en discontinuidad
# ---------------------------------------------------------------------------

def _segmento_id(g):
    row_id = g["row_id"].to_numpy()
    salto_row_id = np.r_[True, np.diff(row_id) != 1]
    if "discontinuidad" in g.columns:
        disc = g["discontinuidad"].astype(bool).to_numpy()
    else:
        disc = np.zeros(len(g), dtype=bool)
    return np.cumsum(salto_row_id | disc)


def std_movil_causal(d, canal, w):
    """Serie alineada con el indice de `d` (orden original): desviacion
    estandar movil causal (ddof=1) de `canal`, ventana w, calculada POR
    CORRIDA (run_id) y dentro de cada sub-segmento (salto de row_id o
    discontinuidad). Las primeras w-1 filas de cada sub-segmento quedan en
    NaN."""
    out = pd.Series(np.nan, index=d.index, dtype=float)
    for _, g in d.groupby("run_id", sort=False):
        g = g.sort_values("row_id")
        seg = _segmento_id(g)
        x = g[canal].to_numpy(dtype=float)
        amp = np.full(len(x), np.nan)
        for s in np.unique(seg):
            idx = np.where(seg == s)[0]
            if len(idx) < w:
                continue
            amp[idx] = pd.Series(x[idx]).rolling(window=w, min_periods=w).std(ddof=1).to_numpy()
        out.loc[g.index] = amp
    return out


def construir_std_lookup(d, ventanas):
    """DataFrame indexado por (FDD,row_id) con std_Ia_W/std_Ib_W para cada
    W en `ventanas`, calculado UNA sola vez sobre el dataset COMPLETO (por
    corrida), antes de cualquier particion en pliegues."""
    cols = {}
    for w in ventanas:
        for canal in ["Ia", "Ib"]:
            cols[f"std_{canal}_{w}"] = std_movil_causal(d, canal, w)
    extra = pd.DataFrame(cols, index=d.index)
    lookup = pd.concat([d[["FDD", "row_id"]], extra], axis=1)
    return lookup.set_index(["FDD", "row_id"])


def _agregar_std(filas_df, std_lookup):
    """Pega las columnas std_* de std_lookup a la salida de filas_de(),
    alineando por (FDD,row_id)."""
    extra = std_lookup.loc[filas_df.index]
    return pd.concat([filas_df, extra], axis=1)


# ---------------------------------------------------------------------------
# Capacidad discriminativa (AUC simetrizado), solo region de desarrollo
# ---------------------------------------------------------------------------

def construir_auc_std(dev_por_clase, std_lookup, ventanas):
    filas = []
    for w in ventanas:
        for canal_base in ["Ia", "Ib"]:
            col = f"std_{canal_base}_{w}"
            datos = {}
            for clase in CLASS_ORDER:
                idx = pd.MultiIndex.from_frame(dev_por_clase[clase][["FDD", "row_id"]])
                datos[clase] = std_lookup.loc[idx, col].dropna().to_numpy()

            aucs = {}
            for ci, cj in PARES_CLASES:
                xi, xj = datos[ci], datos[cj]
                y = np.concatenate([np.zeros(len(xi)), np.ones(len(xj))])
                x = np.concatenate([xi, xj])
                auc = float(roc_auc_score(y, x))
                aucs[(ci, cj)] = max(auc, 1 - auc)

            fila = {
                "W": w, "canal": f"std_{canal_base}",
                "mediana_auc_sim": round(float(np.median(list(aucs.values()))), 4),
                "n_pares_auc_sim_ge_0_9": int(sum(1 for v in aucs.values() if v >= 0.9)),
            }
            for cj in ["F1", "F2", "F3", "F4", "F5"]:
                par = ("F0", cj) if ("F0", cj) in aucs else (cj, "F0")
                fila[f"auc_sim_F0_vs_{cj}"] = round(aucs[par], 4)
            filas.append(fila)
    df_auc = pd.DataFrame(filas)
    assert len(df_auc) == len(ventanas) * 2, (
        f"v22_std_auc deberia tener {len(ventanas) * 2} filas (7 W x 2 canales), tiene {len(df_auc)}"
    )
    return df_auc


# ---------------------------------------------------------------------------
# Desempeno en desarrollo con Random Forest (S_RAW vs S_RAW + std_Ia/std_Ib)
# ---------------------------------------------------------------------------

def evaluar_rf(train, val, features):
    """Ajusta el RF elegido (V4, semilla 42) SOLO con el entrenamiento de
    un pliegue y evalua en su validacion; mismo procedimiento que
    v4_comun.evaluar_configuracion, reescrito aqui (D-V3-057 solo reutiliza
    el listado explicito de v4_comun) para controlar el subconjunto de
    filas y columnas usado por cada W."""
    X_tr, y_tr = train[features], train["FDD"]
    X_va, y_va = val[features], val["FDD"]
    w_clase = pesos_clase(y_tr)
    sw = y_tr.map(w_clase).to_numpy()

    pipe = construir_pipeline(_rf_factory()(), estandarizar=False)
    pipe.fit(X_tr, y_tr, clf__sample_weight=sw)
    y_pred = pipe.predict(X_va)

    mf1_t3 = macro_f1(y_va, y_pred, CLASS_ORDER)
    fam_true, fam_pred = familia_de(y_va), familia_de(pd.Series(y_pred, index=y_va.index))
    mf1_t2 = macro_f1(fam_true, fam_pred, FAMILIA_ORDER)
    m_t1 = metricas_t1(y_va, y_pred)
    return {
        "macro_f1_T3": mf1_t3, "macro_f1_T2": mf1_t2,
        "FAR_T1": m_t1["FAR"], "recall_falla_T1": m_t1["recall_falla"],
        "n_train": len(train), "n_val": len(val),
    }


def control_reproduce_s_raw():
    """Control (D-V3-057): S_RAW con TODAS las filas (sin restriccion de
    W) debe reproducir macro_f1_T3=0,9811 y FAR_T1=0,0177 de
    v4_conjuntos_sin_filas_comunes.csv, a 4 decimales. Si no, se detiene
    (AssertionError)."""
    filas = []
    for p in ("1", "2", "3"):
        train, val = filas_de("train", p), filas_de("val", p)
        filas.append(evaluar_rf(train, val, PRED_COLS))
    dfm = pd.DataFrame(filas)
    mf1_t3_prom = float(dfm["macro_f1_T3"].mean())
    far_t1_prom = float(dfm["FAR_T1"].mean())
    assert round(mf1_t3_prom, 4) == 0.9811, (
        f"Control 5 FALLIDO: macro_f1_T3={mf1_t3_prom:.4f}, se esperaba 0,9811"
    )
    assert round(far_t1_prom, 4) == 0.0177, (
        f"Control 5 FALLIDO: FAR_T1={far_t1_prom:.4f}, se esperaba 0,0177"
    )
    return mf1_t3_prom, far_t1_prom


def evaluar_comparacion(w, mascara_idx, conjunto, std_lookup):
    features = list(PRED_COLS)
    if conjunto == "S_RAW_STD_W":
        features = features + [f"std_Ia_{w}", f"std_Ib_{w}"]
    filas = []
    for p in ("1", "2", "3"):
        train = _agregar_std(filas_de("train", p), std_lookup)
        val = _agregar_std(filas_de("val", p), std_lookup)
        train = train[train.index.isin(mascara_idx)]
        val = val[val.index.isin(mascara_idx)]
        filas.append(evaluar_rf(train, val, features))
    dfm = pd.DataFrame(filas)
    out = {"n_train_prom": round(float(dfm["n_train"].mean()), 1),
           "n_val_prom": round(float(dfm["n_val"].mean()), 1)}
    for m in ["macro_f1_T3", "macro_f1_T2", "FAR_T1", "recall_falla_T1"]:
        out[f"{m}_prom"] = round(float(dfm[m].mean()), 4)
        out[f"{m}_min"] = round(float(dfm[m].min()), 4)
        out[f"{m}_max"] = round(float(dfm[m].max()), 4)
    return out


def construir_desarrollo(std_lookup, ventanas):
    idx_92 = std_lookup.dropna(subset=["std_Ia_92", "std_Ib_92"]).index
    filas_salida = []
    for w in ventanas:
        idx_propio = std_lookup.dropna(subset=[f"std_Ia_{w}", f"std_Ib_{w}"]).index
        latencia = round(w / FS_LATENCIA_HZ, 3)
        for filas_regimen, idx in [("comunes_W92", idx_92), ("propias", idx_propio)]:
            for conjunto in ["S_RAW", "S_RAW_STD_W"]:
                r = evaluar_comparacion(w, idx, conjunto, std_lookup)
                fila = {
                    "W": w, "conjunto": conjunto, "filas": filas_regimen,
                    "latencia_minima_s": latencia if conjunto == "S_RAW_STD_W" else np.nan,
                }
                fila.update(r)
                filas_salida.append(fila)
    df_dev = pd.DataFrame(filas_salida)
    assert len(df_dev) == len(ventanas) * 2 * 2, (
        f"v22_std_desarrollo deberia tener {len(ventanas) * 2 * 2} filas, tiene {len(df_dev)}"
    )
    return df_dev


def main():
    from v15_oe1_analisis import region_desarrollo  # import diferido, ver nota junto a las importaciones

    mf1_t3_control, far_t1_control = control_reproduce_s_raw()
    print(f"Control 5: macro_f1_T3={mf1_t3_control:.4f} (esperado 0,9811), "
          f"FAR_T1={far_t1_control:.4f} (esperado 0,0177) -- OK")

    std_lookup = construir_std_lookup(df, VENTANAS)

    dev_por_clase, _ = region_desarrollo(df, manifiesto)
    auc_df = construir_auc_std(dev_por_clase, std_lookup, VENTANAS)
    auc_df.to_csv(TAB / "v22_std_auc.csv", index=False)
    print(f"Guardado: outputs/v3/tables/v22_std_auc.csv ({len(auc_df)} filas)")

    dev_df = construir_desarrollo(std_lookup, VENTANAS)
    dev_df.to_csv(TAB / "v22_std_desarrollo.csv", index=False)
    print(f"Guardado: outputs/v3/tables/v22_std_desarrollo.csv ({len(dev_df)} filas)")

    print("V22 completo.")


if __name__ == "__main__":
    main()
