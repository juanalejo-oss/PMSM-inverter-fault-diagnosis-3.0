"""
V4 PASO 2, 3 y 4 - Pesos de clase, busqueda en rejilla completa (tabla 5.2)
y regla de seleccion (protocolo_v3.md Sec. 5.2, 5.3).

REGLAS: el bloque de prueba NO se usa; toda eleccion usa el promedio de los
3 pliegues de desarrollo; semilla 42; S_RAW (PRED_COLS) para la tarea T3.

Outputs:
  outputs/v3/tables/v4_pesos_clase.csv
  outputs/v3/tables/v4_busqueda_completa.csv
  outputs/v3/tables/v4_hgb_n_iter.csv
"""

import os
import time
import numpy as np
import pandas as pd

from config_v3 import OUT_V3_TABLES, PRED_COLS, CLASS_ORDER
from v4_comun import (
    filas_de, pesos_clase, evaluar_configuracion, promedio_pliegues, RANDOM_STATE, obtener_factory,
)

t_inicio_total = time.time()

# ══════════════════════════════════════════════════════════════════════════
# PASO 2 - Pesos de clase por pliegue
# ══════════════════════════════════════════════════════════════════════════
pesos_rows = []
for p in ["1", "2", "3"]:
    train = filas_de("train", p)
    y_tr = train["FDD"]
    w = pesos_clase(y_tr)
    for cls in CLASS_ORDER:
        pesos_rows.append({"pliegue": p, "clase": cls, "n_train": int((y_tr == cls).sum()), "peso": round(w[cls], 4)})
pesos_df = pd.DataFrame(pesos_rows)
pesos_df.to_csv(os.path.join(OUT_V3_TABLES, "v4_pesos_clase.csv"), index=False)
print(f"Guardado: v4_pesos_clase.csv ({len(pesos_df)} filas)")

# ══════════════════════════════════════════════════════════════════════════
# PASO 3 - Busqueda en rejilla completa (tabla 5.2), S_RAW, tarea T3
# ══════════════════════════════════════════════════════════════════════════
GRID = {
    "LR": {"estandarizar": True, "grid": [{"C": c} for c in [0.01, 0.1, 1, 10]]},
    "RF": {"estandarizar": False, "grid": [
        {"max_depth": d, "min_samples_leaf": m, "max_features": f}
        for d in [None, 10, 5] for m in [1, 5, 20] for f in ["sqrt", 0.5]
    ]},
    "HGB": {"estandarizar": False, "grid": [
        {"learning_rate": lr, "max_leaf_nodes": mln, "min_samples_leaf": msl,
         "l2_regularization": l2, "max_iter": mi}
        for lr in [0.05, 0.1] for mln in [15, 31] for msl in [20, 50] for l2 in [0, 1] for mi in [100, 300]
    ]},
    "SVM": {"estandarizar": True, "grid": [
        {"C": c, "gamma": g} for c in [1, 10] for g in ["scale", 0.1]
    ]},
}


_factory = obtener_factory


resultados = []
hgb_n_iter_rows = []
n_total_configs = sum(len(v["grid"]) for v in GRID.values())
contador = 0
for familia, cfg in GRID.items():
    for params in cfg["grid"]:
        contador += 1
        t0 = time.time()
        factory = _factory(familia, params)
        df_m = evaluar_configuracion(factory, cfg["estandarizar"], features=PRED_COLS)
        prom = promedio_pliegues(df_m)
        resultados.append({"modelo": familia, "parametros": str(params), **prom})
        if familia == "HGB":
            # Confirma n_iter_ (sin parada temprana, no debe haber particion interna)
            train3 = filas_de("train", "3")
            pipe3 = factory()
            w3 = pesos_clase(train3["FDD"])
            sw3 = train3["FDD"].map(w3).to_numpy()
            pipe3.fit(train3[PRED_COLS], train3["FDD"], sample_weight=sw3)
            hgb_n_iter_rows.append({
                "parametros": str(params), "max_iter_config": params["max_iter"],
                "n_iter_real": int(pipe3.n_iter_),
                "sin_particion_interna": bool(pipe3.n_iter_ == params["max_iter"]),
            })
        print(f"  [{contador}/{n_total_configs}] {familia} {params} -> "
              f"macro_f1_T3={prom['macro_f1_T3']:.4f} ({time.time()-t0:.1f}s)")

busqueda_df = pd.DataFrame(resultados)
busqueda_df.to_csv(os.path.join(OUT_V3_TABLES, "v4_busqueda_completa.csv"), index=False)
print(f"\nGuardado: v4_busqueda_completa.csv ({len(busqueda_df)} configuraciones)")

hgb_n_iter_df = pd.DataFrame(hgb_n_iter_rows)
hgb_n_iter_df.to_csv(os.path.join(OUT_V3_TABLES, "v4_hgb_n_iter.csv"), index=False)
print(f"Guardado: v4_hgb_n_iter.csv -- sin particion interna en todas: "
      f"{bool(hgb_n_iter_df['sin_particion_interna'].all())}")

print(f"\nTiempo total de la busqueda en rejilla: {(time.time()-t_inicio_total)/60:.1f} minutos")

print("\nTop 5 por familia (macro_f1_T3 promedio):")
for familia in GRID:
    top5 = busqueda_df[busqueda_df["modelo"] == familia].sort_values("macro_f1_T3", ascending=False).head(5)
    print(f"\n{familia}:")
    print(top5[["parametros", "macro_f1_T3", "macro_f1_T2", "FAR_T1", "recall_falla_T1", "fit_time_s"]].to_string(index=False))
