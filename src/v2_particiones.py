"""
V2 PASO 1, 3, 4, 6 - Bloque de prueba, eleccion de G, manifiesto de
particiones y sensibilidad descriptiva al soporte (protocolo_v3.md Sec. 3).

REGLAS: NO se abre el bloque de prueba para nada que no sea contar filas;
no se elige nada por desempeno de clasificacion. No se modifica raw_data/
ni outputs/ anteriores. No se entrena ni evalua ningun modelo.

Outputs:
  outputs/v3/tables/v2_coincidencia_prueba_anterior.csv
  outputs/v3/tables/v2_eleccion_gap.csv
  outputs/v3/tables/v2_tamanos_particiones.csv
  outputs/v3/tables/v2_sensibilidad_gap_soporte.csv
  outputs/v3/manifiesto_particiones.csv (+ su SHA-256)
"""

import os
import sys
import hashlib
import numpy as np
import pandas as pd

from config_v3 import DATASET_V3_CSV, OUT_V3, OUT_V3_TABLES, CLASS_ORDER, PRED_COLS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from train_models import GAP as GAP_ANTERIOR, TRAIN_FRAC as TF_ANTERIOR, VAL_FRAC as VF_ANTERIOR  # noqa: E402

DEV_FRAC = 0.80  # "ultimo 20%" de cada corrida = bloque de prueba v3

df = pd.read_csv(DATASET_V3_CSV)

# ══════════════════════════════════════════════════════════════════════════
# PASO 1a - Bloque de prueba v3 (ultimo 20% de filas, por clase)
# ══════════════════════════════════════════════════════════════════════════
particion_v3 = pd.Series(index=df.index, dtype=object)
dev_prov_rows = {}  # clase -> indices (desarrollo PROVISIONAL, sin restar G todavia)
test_rows = {}
for cls in CLASS_ORDER:
    idx = df.index[df["FDD"] == cls]
    n = len(idx)
    n_dev = int(np.floor(n * DEV_FRAC))
    dev_idx, test_idx = idx[:n_dev], idx[n_dev:]
    particion_v3.loc[dev_idx] = "desarrollo_provisional"
    particion_v3.loc[test_idx] = "prueba"
    dev_prov_rows[cls] = dev_idx
    test_rows[cls] = test_idx
df["particion_v3_provisional"] = particion_v3

# ══════════════════════════════════════════════════════════════════════════
# PASO 1b - Reconstruccion del bloque de prueba de la VERSION ANTERIOR
# (REV-GM: src/train_models.py::temporal_split, gap=GAP, sobre el dataset
# deduplicado con la politica VIEJA, D-F2-004) y coincidencia por row_id.
# ══════════════════════════════════════════════════════════════════════════
dup_previos = pd.read_csv(os.path.join(OUT_V3_TABLES, "v1_duplicados_previos.csv"))
row_ids_dup_viejos = set(zip(dup_previos["clase"], dup_previos["row_id"].astype(int)))

coincidencia_rows = []
for cls in CLASS_ORDER:
    sub_v3 = df[df["FDD"] == cls].sort_values("row_id")
    # Reconstruccion EXACTA de dataset_canonical.csv (politica vieja D-F2-004):
    # mismo orden de dataset_v3, excluyendo los row_id ya identificados como
    # duplicados bajo la politica vieja (v1_duplicados_previos.csv, D-V3-004).
    mask_no_dup_viejo = ~sub_v3["row_id"].apply(lambda r: (cls, int(r)) in row_ids_dup_viejos)
    recon = sub_v3[mask_no_dup_viejo].reset_index(drop=True)
    n_recon = len(recon)
    n_train = int(np.floor(n_recon * TF_ANTERIOR))
    n_val = int(np.floor(n_recon * VF_ANTERIOR))
    # temporal_split (train_models.py) con gap=GAP_ANTERIOR: remaining=n-2*gap,
    # train=floor(remaining*tf), gap, val=floor(remaining*vf), gap, test=resto.
    remaining = n_recon - 2 * GAP_ANTERIOR
    n_train_g = int(np.floor(remaining * TF_ANTERIOR))
    n_val_g = int(np.floor(remaining * VF_ANTERIOR))
    n_test_g = remaining - n_train_g - n_val_g
    inicio_test_anterior = n_train_g + GAP_ANTERIOR + n_val_g + GAP_ANTERIOR
    test_anterior_row_ids = set(recon["row_id"].iloc[inicio_test_anterior:inicio_test_anterior + n_test_g].astype(int))

    test_v3_row_ids = set(df.loc[test_rows[cls], "row_id"].astype(int))
    coincidentes = test_anterior_row_ids & test_v3_row_ids
    coincidencia_rows.append({
        "clase": cls,
        "n_test_v3": len(test_v3_row_ids),
        "n_test_version_anterior_revgm": len(test_anterior_row_ids),
        "n_coincidentes_por_row_id": len(coincidentes),
        "pct_coincidencia_sobre_v3": round(100 * len(coincidentes) / len(test_v3_row_ids), 2) if test_v3_row_ids else 0.0,
    })

coincidencia_df = pd.DataFrame(coincidencia_rows)
coincidencia_df.to_csv(os.path.join(OUT_V3_TABLES, "v2_coincidencia_prueba_anterior.csv"), index=False)
print("Guardado: v2_coincidencia_prueba_anterior.csv")
print(coincidencia_df.to_string(index=False))
print(f"\n(verificacion: n_test_version_anterior_revgm debe coincidir con "
      f"data/processed/dataset_split.csv, split=='test', por clase)")


# ══════════════════════════════════════════════════════════════════════════
# PASO 3 - Eleccion de G (regla exacta del protocolo, Sec. 3.3)
# ══════════════════════════════════════════════════════════════════════════
def acf_sesgado(x, h):
    """D-V3-045: estimador sesgado estandar (numerador y denominador
    normalizados por n; ver v2_acf_neff.py::acf_curva). Antes dividia la
    suma cruzada entre (n - h) y dot(x, x) entre n, lo que podia dar
    |rho| > 1."""
    x = x - x.mean()
    n = len(x)
    if h >= n:
        return np.nan
    var0 = np.dot(x, x) / n
    if var0 == 0:
        return np.nan
    return float(np.dot(x[:-h], x[h:]) / (n * var0))


G_CANDIDATOS = [25, 50, 100]
eleccion_rows = []
decorrelacion_por_g = {}
soporte_pliegue1_por_g = {}
for g in G_CANDIDATOS:
    canales_sin_decorrelar = []
    soportes = {}
    for cls in CLASS_ORDER:
        dev = df.loc[dev_prov_rows[cls]].sort_values("row_id")
        n_dev = len(dev)
        d_tras_g = n_dev - g  # desarrollo menos la brecha final (antes del bloque de prueba)
        for var in PRED_COLS:
            x = dev[var].to_numpy(dtype=float)
            rho_g = acf_sesgado(x, g) if g < len(x) else np.nan
            if not (abs(rho_g) < 1 / np.e) if not np.isnan(rho_g) else True:
                canales_sin_decorrelar.append((cls, var, round(float(rho_g), 4) if not np.isnan(rho_g) else "nan"))
        # soporte del entrenamiento del pliegue 1 con este G (aprox.: D=desarrollo tras restar G; V=floor(D/6); pliegue1 train=[0, D-3V-G))
        D = d_tras_g
        V = int(np.floor(D / 6)) if D > 0 else 0
        inicio_val_pliegue1 = D - 3 * V
        n_train_pliegue1 = inicio_val_pliegue1 - g
        soportes[cls] = n_train_pliegue1
    decorrelacion_por_g[g] = canales_sin_decorrelar
    soporte_pliegue1_por_g[g] = soportes
    viable = all(v >= 50 for v in soportes.values())
    cumple_decorrelacion = len(canales_sin_decorrelar) == 0
    eleccion_rows.append({
        "G_candidato": g,
        "cumple_decorrelacion_en_todos_canales_y_clases": cumple_decorrelacion,
        "n_canales_clase_sin_decorrelar": len(canales_sin_decorrelar),
        "viable_por_soporte_pliegue1_min50": viable,
        "soporte_minimo_pliegue1": min(soportes.values()),
        "clase_con_soporte_minimo": min(soportes, key=soportes.get),
    })
eleccion_df = pd.DataFrame(eleccion_rows)
eleccion_df.to_csv(os.path.join(OUT_V3_TABLES, "v2_eleccion_gap.csv"), index=False)
print("\nGuardado: v2_eleccion_gap.csv")
print(eleccion_df.to_string(index=False))

candidatos_validos = eleccion_df[
    eleccion_df["cumple_decorrelacion_en_todos_canales_y_clases"] & eleccion_df["viable_por_soporte_pliegue1_min50"]
]
if len(candidatos_validos):
    G_ELEGIDO = int(candidatos_validos["G_candidato"].min())
    motivo_G = f"menor candidato que decorrelaciona en TODOS los canales/clases y es viable por soporte (>=50 en pliegue 1): G={G_ELEGIDO}"
else:
    G_ELEGIDO = 50
    motivo_G = ("NINGUN candidato de {25,50,100} decorrelaciona en todos los canales y clases dentro "
                "del horizonte evaluado (h hasta 200 en PASO 2) -> se usa G=50 por regla del protocolo "
                "y se declara 'decorrelacion no alcanzada dentro del horizonte evaluado'.")
print(f"\nG ELEGIDO: {G_ELEGIDO}")
print(f"Motivo: {motivo_G}")
if decorrelacion_por_g[G_ELEGIDO]:
    print(f"Canales/clase que NO decorrelacionan con G={G_ELEGIDO} (primeros 10): "
          f"{decorrelacion_por_g[G_ELEGIDO][:10]}")

# ══════════════════════════════════════════════════════════════════════════
# PASO 4 - Manifiesto de particiones (3 pliegues hacia adelante + prueba)
# ══════════════════════════════════════════════════════════════════════════
manifiesto_rows = []
tamanos_rows = []
for cls in CLASS_ORDER:
    sub = df[df["FDD"] == cls].sort_values("row_id")
    n = len(sub)
    n_dev_total = int(np.floor(n * DEV_FRAC))  # desarrollo PROVISIONAL (antes de restar G final)
    dev_final = sub.iloc[:n_dev_total - G_ELEGIDO]  # desarrollo definitivo: se resta el gap final antes de prueba
    test_final = sub.iloc[n_dev_total:]
    gap_final_rows = sub.iloc[n_dev_total - G_ELEGIDO:n_dev_total]

    D = len(dev_final)
    V = int(np.floor(D / 6))
    for p in [1, 2, 3]:
        ini_val = D - (4 - p) * V
        fin_val = D - (3 - p) * V if p < 3 else D
        ini_train = 0
        fin_train = ini_val - G_ELEGIDO
        train_p = dev_final.iloc[ini_train:max(fin_train, 0)]
        gap_p = dev_final.iloc[max(fin_train, 0):ini_val]
        val_p = dev_final.iloc[ini_val:fin_val]
        for _, fila in train_p.iterrows():
            manifiesto_rows.append({"run_id": fila["run_id"], "row_id": int(fila["row_id"]),
                                     "clase": cls, "particion": "train", "pliegue": p})
        for _, fila in gap_p.iterrows():
            manifiesto_rows.append({"run_id": fila["run_id"], "row_id": int(fila["row_id"]),
                                     "clase": cls, "particion": "gap", "pliegue": p})
        for _, fila in val_p.iterrows():
            manifiesto_rows.append({"run_id": fila["run_id"], "row_id": int(fila["row_id"]),
                                     "clase": cls, "particion": "val", "pliegue": p})
        tamanos_rows.append({"clase": cls, "pliegue": p, "n_train": len(train_p),
                              "n_gap": len(gap_p), "n_val": len(val_p)})
    for _, fila in gap_final_rows.iterrows():
        manifiesto_rows.append({"run_id": fila["run_id"], "row_id": int(fila["row_id"]),
                                 "clase": cls, "particion": "dev_gap", "pliegue": "final"})
    for _, fila in test_final.iterrows():
        manifiesto_rows.append({"run_id": fila["run_id"], "row_id": int(fila["row_id"]),
                                 "clase": cls, "particion": "test", "pliegue": "final"})
    tamanos_rows.append({"clase": cls, "pliegue": "final", "n_train": "",
                          "n_gap": len(gap_final_rows), "n_val": "", "n_test": len(test_final)})

manifiesto_df = pd.DataFrame(manifiesto_rows)
manifiesto_path = os.path.join(OUT_V3, "manifiesto_particiones.csv")
manifiesto_df.to_csv(manifiesto_path, index=False)
with open(manifiesto_path, "rb") as f:
    manifiesto_hash = hashlib.sha256(f.read()).hexdigest()
print(f"\nGuardado: manifiesto_particiones.csv ({len(manifiesto_df)} filas). SHA-256: {manifiesto_hash}")

tamanos_df = pd.DataFrame(tamanos_rows)
tamanos_df.to_csv(os.path.join(OUT_V3_TABLES, "v2_tamanos_particiones.csv"), index=False)
print("Guardado: v2_tamanos_particiones.csv")

# -- Verificaciones obligatorias (protocolo v3 Sec. 3.2) --------------------
# El manifiesto reutiliza filas de 'train' entre pliegues (forward-chaining:
# el train de un pliegue se expande hacia el siguiente), por lo que NO tiene
# sentido que la suma de TODAS las filas del manifiesto por clase sea igual
# al total (contaria el train varias veces). La suma que debe cuadrar es la
# del pliegue 3 (equivalente a un 60/20 completo): train_3+gap_3+val_3
# (=desarrollo completo) + dev_gap + test = total de la clase.
ok_suma = True
for cls in CLASS_ORDER:
    n_total_cls = int((df["FDD"] == cls).sum())
    m_cls = manifiesto_df[manifiesto_df["clase"] == cls]
    n_pliegue3 = int((m_cls["pliegue"] == 3).sum())
    n_final = int((m_cls["pliegue"] == "final").sum())
    suma = n_pliegue3 + n_final
    if suma != n_total_cls:
        ok_suma = False
        print(f"  !! {cls}: pliegue3({n_pliegue3}) + final({n_final}) = {suma} != total({n_total_cls})")
assert ok_suma, "La suma de filas (pliegue 3 + dev_gap + test) no cuadra con el total de alguna clase"
print("Verificacion 'suma de filas cuadra' (pliegue 3 + dev_gap + test = total por clase): PASS")

# Ningun row_id en dos particiones del MISMO pliegue (incluye 'final' como su propio pliegue)
ok_disjunto = True
for (cls, pliegue), g in manifiesto_df.groupby(["clase", "pliegue"]):
    if g["row_id"].duplicated().any():
        ok_disjunto = False
        print(f"  !! {cls} pliegue {pliegue}: row_id repetido dentro del mismo pliegue")
assert ok_disjunto, "Se encontro un row_id en dos particiones del mismo pliegue"
print("Verificacion 'ningun row_id en dos particiones del mismo pliegue': PASS")

# ══════════════════════════════════════════════════════════════════════════
# PASO 6 - Sensibilidad descriptiva al soporte, G in {25,50,100} (sin modelos)
# ══════════════════════════════════════════════════════════════════════════
sens_rows = []
for g in G_CANDIDATOS:
    for cls in CLASS_ORDER:
        n_total_cls = int((df["FDD"] == cls).sum())
        n_dev_cls = int(np.floor(n_total_cls * DEV_FRAC))
        filas_descartadas = 2 * g  # g final (desarrollo->prueba) + g interno aprox. (se reporta el total de gap)
        sens_rows.append({
            "G": g, "clase": cls, "n_total": n_total_cls,
            "filas_descartadas_aprox": filas_descartadas,
            "pct_descartado": round(100 * filas_descartadas / n_total_cls, 2),
            "viable_por_soporte_pliegue1_min50": soporte_pliegue1_por_g[g][cls] >= 50,
            "soporte_pliegue1": soporte_pliegue1_por_g[g][cls],
        })
sens_df = pd.DataFrame(sens_rows)
sens_df.to_csv(os.path.join(OUT_V3_TABLES, "v2_sensibilidad_gap_soporte.csv"), index=False)
print("\nGuardado: v2_sensibilidad_gap_soporte.csv")
print(sens_df.to_string(index=False))

with open(os.path.join(OUT_V3_TABLES, "v2_g_elegido.txt"), "w", encoding="utf-8") as f:
    f.write(f"{G_ELEGIDO}\n{motivo_G}\n")
print(f"\nG elegido y motivo guardados en v2_g_elegido.txt: G={G_ELEGIDO}")
