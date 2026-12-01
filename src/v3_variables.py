"""
V3 PASO 2, 3, 4 y 5 - Aplicacion de los transformadores de features_v3.py
sobre las particiones ya congeladas en V2 (protocolo_v3.md Sec. 4).

REGLAS: no se abre el bloque de prueba (solo se le aplican transformadores
ya ajustados con train, nunca se usa para ajustar nada); todo transformador
con parametros se ajusta SOLO con el entrenamiento del pliegue
correspondiente. No se modifica raw_data/ ni outputs/ anteriores. No se
entrena ni evalua ningun modelo de clasificacion.

Outputs:
  outputs/v3/tables/v3_temp_diff_max_constantes.csv
  outputs/v3/tables/v3_fase_constantes.csv
  outputs/v3/tables/v3_ventanas_filas_perdidas.csv
  outputs/v3/features/constantes_transformadores.json
"""

import os
import json
import numpy as np
import pandas as pd

from config_v3 import DATASET_V3_CSV, OUT_V3, OUT_V3_TABLES, CLASS_ORDER, PRED_COLS
from features_v3 import TempDiffMax, FaseClarke, CausalWindow, filas_validas, CONJUNTOS

OUT_V3_FEATURES = os.path.join(OUT_V3, "features")
os.makedirs(OUT_V3_FEATURES, exist_ok=True)

df = pd.read_csv(DATASET_V3_CSV)
manifiesto = pd.read_csv(os.path.join(OUT_V3, "manifiesto_particiones.csv"))
manifiesto["pliegue"] = manifiesto["pliegue"].astype(str)

df_idx = df.set_index(["FDD", "row_id"])


def filas_de(particion, pliegue):
    """Devuelve el sub-dataframe de dataset_v3 (todas las clases) para una
    particion/pliegue del manifiesto, en el orden del manifiesto (ya
    ordenado por clase y row_id al construirse en V2). Indice = (FDD,
    row_id): unico en todo el dataset, nunca colisiona al concatenar varias
    llamadas (D-V3-015) -- a diferencia de un RangeIndex fresco por llamada."""
    sel = manifiesto[(manifiesto["particion"] == particion) & (manifiesto["pliegue"] == pliegue)]
    idx = list(zip(sel["clase"], sel["row_id"]))
    out = df_idx.loc[idx].reset_index()
    out.index = pd.MultiIndex.from_frame(out[["FDD", "row_id"]])
    return out


# ══════════════════════════════════════════════════════════════════════════
# PASO 2 y 4 - Ajuste de TempDiffMax (S_HIST) y FaseClarke (S_FASE) SOLO con
# el entrenamiento de cada pliegue; aplicacion a su propia validacion.
# El pliegue 3 (equivalente al 60/20 completo) se reutiliza para el bloque
# de prueba final, igual que el resto del proyecto (D-F5-004/REV-GM).
# ══════════════════════════════════════════════════════════════════════════
constantes_rows_tdm = []
constantes_rows_fase = []
ajustes = {}
for p in ["1", "2", "3"]:
    train_p = filas_de("train", p)
    tdm = TempDiffMax().fit(train_p)
    fase = FaseClarke().fit(train_p)
    ajustes[p] = {"tdm": tdm, "fase": fase, "n_train": len(train_p)}
    constantes_rows_tdm.append({
        "pliegue": p, "n_train": len(train_p),
        "mediana_F0_train_T1": tdm.medianas_f0_train_["T1"],
        "mediana_F0_train_T2": tdm.medianas_f0_train_["T2"],
        "mediana_F0_train_T3": tdm.medianas_f0_train_["T3"],
        "T_ref": tdm.t_ref_,
    })
    constantes_rows_fase.append({
        "pliegue": p, "n_train": len(train_p),
        "offset_Ia_mediana_F0_train": fase.offset_ia_,
        "offset_Ib_mediana_F0_train": fase.offset_ib_,
    })

pd.DataFrame(constantes_rows_tdm).to_csv(
    os.path.join(OUT_V3_TABLES, "v3_temp_diff_max_constantes.csv"), index=False)
print("Guardado: v3_temp_diff_max_constantes.csv")
print(pd.DataFrame(constantes_rows_tdm).to_string(index=False))

pd.DataFrame(constantes_rows_fase).to_csv(
    os.path.join(OUT_V3_TABLES, "v3_fase_constantes.csv"), index=False)
print("\nGuardado: v3_fase_constantes.csv")
print(pd.DataFrame(constantes_rows_fase).to_string(index=False))

# -- Verificacion de signo de Temp_Diff_Max (NTC inverso) -------------------
ejemplo = filas_de("val", "3")
ejemplo_f8 = ejemplo[ejemplo["FDD"] == "F8"]
if len(ejemplo_f8):
    td = ajustes["3"]["tdm"].transform(ejemplo_f8)
    print(f"\nVerificacion de signo (F8, sobretemperatura en T3, pliegue 3 val): "
          f"T3 medio={ejemplo_f8['T3'].mean():.1f} (bajo=caliente, NTC inverso), "
          f"Temp_Diff_Max medio={td['Temp_Diff_Max'].mean():.1f} "
          f"(debe ser ALTO si T3 esta mas caliente que la referencia F0) "
          f"-> {'OK, signo consistente' if td['Temp_Diff_Max'].mean() > 0 else 'REVISAR SIGNO'}")

# -- Aplicacion a prueba (con el ajuste del pliegue 3) -----------------------
test_final = filas_de("test", "final")
tdm_test = ajustes["3"]["tdm"].transform(test_final)
fase_test = ajustes["3"]["fase"].transform(test_final)
print(f"\nS_HIST aplicado a prueba (ajuste de pliegue 3): {tdm_test.shape}")
print(f"S_FASE aplicado a prueba (ajuste de pliegue 3): {fase_test.shape}")

# ══════════════════════════════════════════════════════════════════════════
# PASO 3 - Ventanas causales S_WIN_L (L=5,10,20): filas perdidas por clase,
# pliegue y particion. Se aplican POR CLASE Y POR PARTICION por separado
# (nunca se mezclan corridas distintas ni particiones distintas en una
# misma ventana).
# ══════════════════════════════════════════════════════════════════════════
perdidas_rows = []
for L in [5, 10, 20]:
    cw = CausalWindow(L=L).fit(df)  # fit no ajusta nada (sin parametros); se reutiliza
    for pliegue in ["1", "2", "3", "final"]:
        particiones_de_pliegue = ["train", "val"] if pliegue != "final" else ["test"]
        for particion in particiones_de_pliegue:
            for cls in CLASS_ORDER:
                sel = manifiesto[(manifiesto["particion"] == particion) & (manifiesto["pliegue"] == pliegue)
                                  & (manifiesto["clase"] == cls)]
                if len(sel) == 0:
                    continue
                idx = list(zip(sel["clase"], sel["row_id"]))
                seg = df_idx.loc[idx].reset_index()
                out = cw.transform(seg)
                n_total = len(out)
                n_validas = int(filas_validas(out).sum())
                perdidas_rows.append({
                    "L": L, "pliegue": pliegue, "particion": particion, "clase": cls,
                    "n_total": n_total, "n_validas": n_validas, "n_perdidas": n_total - n_validas,
                })
perdidas_df = pd.DataFrame(perdidas_rows)
perdidas_df.to_csv(os.path.join(OUT_V3_TABLES, "v3_ventanas_filas_perdidas.csv"), index=False)
print(f"\nGuardado: v3_ventanas_filas_perdidas.csv ({len(perdidas_df)} filas)")
resumen_perdidas = perdidas_df.groupby("L")["n_perdidas"].sum()
print("Filas totales perdidas por L (suma sobre clases, pliegues y particiones):")
print(resumen_perdidas.to_string())
# Sanity: cuantos sub-segmentos hay por discontinuidad en todo el dataset,
# para interpretar por que n_perdidas puede superar L-1 en alguna fila (F6).
n_discontinuidades = int(df["discontinuidad"].sum())
print(f"Discontinuidades (dt>0,3s) en todo dataset_v3: {n_discontinuidades} "
      "(cada una agrega otras L-1 filas perdidas en su sub-segmento, ademas del inicio de la particion)")

# ══════════════════════════════════════════════════════════════════════════
# PASO 5 - Serializacion de constantes, columnas y unidades de CADA
# transformador configurado (los 14 conjuntos de la tabla 4.2).
# ══════════════════════════════════════════════════════════════════════════
serializado = {}
for nombre, factory in CONJUNTOS.items():
    t = factory()
    if nombre in ("S_HIST", "S_FASE"):
        # Estos SI tienen parametros ajustados con train: se guardan los 3
        # ajustes por pliegue (1,2,3) ya calculados arriba.
        entradas = {
            "S_HIST": {p: ajustes[p]["tdm"] for p in ["1", "2", "3"]},
            "S_FASE": {p: ajustes[p]["fase"] for p in ["1", "2", "3"]},
        }[nombre]
        serializado[nombre] = {}
        for p, obj in entradas.items():
            serializado[nombre][f"pliegue_{p}"] = {
                "columnas_entrada": PRED_COLS + ([CLASE_COL] if False else []),
                "columnas_salida": obj.columnas_salida_,
                "unidades": getattr(obj, "unidades_", {}),
                "constantes": (
                    {"T_ref": obj.t_ref_, "medianas_F0_train": obj.medianas_f0_train_}
                    if nombre == "S_HIST" else
                    {"offset_Ia": obj.offset_ia_, "offset_Ib": obj.offset_ib_}
                ),
            }
    else:
        t.fit(df)
        serializado[nombre] = {
            "columnas_salida": t.columnas_salida_,
            "unidades": getattr(t, "unidades_", {}),
            "constantes": "ninguna (transformador sin parametros ajustados con train)",
        }

with open(os.path.join(OUT_V3_FEATURES, "constantes_transformadores.json"), "w", encoding="utf-8") as f:
    json.dump(serializado, f, indent=2, ensure_ascii=False, default=str)
print(f"\nGuardado: outputs/v3/features/constantes_transformadores.json "
      f"({len(serializado)} conjuntos documentados)")
