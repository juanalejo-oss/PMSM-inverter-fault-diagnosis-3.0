"""
V1 PASO 2 y PASO 3 - Calidad temporal y reconciliacion de duplicados
(protocolo_v3.md Sec. 4.1, R6, R7, D8).

No modifica raw_data/ ni outputs/ anteriores. No entrena ni evalua modelos.

Outputs:
  outputs/v3/tables/v1_calidad_temporal.csv
  outputs/v3/tables/v1_duplicados_previos.csv
  outputs/v3/tables/v1_duplicados_politica_nueva.csv
"""

import os
import pandas as pd

from config_v3 import (
    DATASET_V3_CSV, OUT_V3_TABLES, CLASS_ORDER, PRED_COLS,
)

df = pd.read_csv(DATASET_V3_CSV)

# ══════════════════════════════════════════════════════════════════════════
# PASO 2 - Calidad temporal por corrida
# ══════════════════════════════════════════════════════════════════════════
rows = []
for cls in CLASS_ORDER:
    sub = df[df["FDD"] == cls]
    dt = sub["dt_s"].dropna()
    rows.append({
        "clase": cls, "run_id": sub["run_id"].iloc[0], "n": len(sub),
        "duracion_s": round(float(sub["t_s"].max()), 3),
        "dt_mediana_s": round(float(dt.median()), 4),
        "dt_p5_s": round(float(dt.quantile(0.05)), 4),
        "dt_p95_s": round(float(dt.quantile(0.95)), 4),
        "dt_min_s": round(float(dt.min()), 4),
        "dt_max_s": round(float(dt.max()), 4),
        "n_dt_nulo": int(sub["dt_nulo"].sum()),
        "n_dt_negativo": int(sub["dt_negativo"].sum()),
        "n_discontinuidad": int(sub["discontinuidad"].sum()),
        "n_timestamps_distintos": int(sub["timestamp_raw"].nunique()),
        "frecuencia_efectiva_hz": round(1.0 / float(dt.median()), 3),
    })
calidad_df = pd.DataFrame(rows)
calidad_df.to_csv(os.path.join(OUT_V3_TABLES, "v1_calidad_temporal.csv"), index=False)
print("Guardado: v1_calidad_temporal.csv")
print(calidad_df.to_string(index=False))

# -- Confirmacion puntual de F6 (HB1_OVER_TEMP.csv), cifra que dio el profesor --
f6 = calidad_df[calidad_df["clase"] == "F6"].iloc[0]
esperado = {"n": 854, "n_timestamps_distintos": 817, "n_dt_nulo": 37, "dt_max_s": 3.921}
print("\nConfirmacion F6 (HB1_OVER_TEMP.csv) frente a lo que reporto el profesor:")
coincide_f6 = True
for k, v_esp in esperado.items():
    v_obt = f6[k]
    ok = (round(float(v_obt), 3) == v_esp) if isinstance(v_esp, float) else (v_obt == v_esp)
    coincide_f6 = coincide_f6 and ok
    print(f"  {k}: esperado={v_esp} obtenido={v_obt} {'OK' if ok else 'DISTINTO -> AVISAR'}")
print(f"CONFIRMADO explícitamente: {coincide_f6}")

# ══════════════════════════════════════════════════════════════════════════
# PASO 3 - Duplicados: reconciliar la politica vieja con la nueva
# ══════════════════════════════════════════════════════════════════════════
# -- Politica vieja (D-F2-004, build_dataset.py): duplicated(PRED_COLS+FDD) --
# dataset_v3.csv tiene el MISMO orden global de filas que raw_data/dataset_CSV.csv
# (verificado en ingest_raw.py: 9 bloques contiguos F0..F8, identicos en
# orden y valores), por lo que duplicated() aqui marca EXACTAMENTE las
# mismas 17 filas que marcaba build_dataset.py.
dup_mask_vieja = df.duplicated(subset=PRED_COLS + ["FDD"], keep="first")
n_dup_vieja = int(dup_mask_vieja.sum())
print(f"\nPolitica VIEJA (duplicated sobre {PRED_COLS}+FDD, keep='first'): "
      f"{n_dup_vieja} filas marcadas como duplicado")

dup_rows = []
dup_idx = df.index[dup_mask_vieja]
for idx in dup_idx:
    fila = df.loc[idx]
    # buscar la(s) fila(s) anteriores con las mismas 8 variables + FDD
    candidatas = df.loc[:idx - 1]
    mask_match = (candidatas[PRED_COLS + ["FDD"]] == fila[PRED_COLS + ["FDD"]].values).all(axis=1)
    idx_match = candidatas.index[mask_match]
    fila_coincide = df.loc[idx_match[-1]] if len(idx_match) else None
    mismo_timestamp = (
        fila_coincide is not None
        and fila["run_id"] == fila_coincide["run_id"]
        and fila["timestamp_raw"] == fila_coincide["timestamp_raw"]
    )
    dup_rows.append({
        "clase": fila["FDD"], "archivo": fila["source_file"], "row_id": int(fila["row_id"]),
        "timestamp_raw": fila["timestamp_raw"],
        **{c: int(fila[c]) for c in PRED_COLS},
        "coincide_con_row_id": int(fila_coincide["row_id"]) if fila_coincide is not None else "",
        "coincide_con_timestamp": fila_coincide["timestamp_raw"] if fila_coincide is not None else "",
        "tambien_duplicado_bajo_politica_nueva": bool(mismo_timestamp),
    })
dup_previos_df = pd.DataFrame(dup_rows)
dup_previos_df.to_csv(os.path.join(OUT_V3_TABLES, "v1_duplicados_previos.csv"), index=False)
print(f"Guardado: v1_duplicados_previos.csv ({len(dup_previos_df)} filas)")
print(dup_previos_df[["clase", "archivo", "row_id", "timestamp_raw",
                       "coincide_con_row_id", "coincide_con_timestamp",
                       "tambien_duplicado_bajo_politica_nueva"]].to_string(index=False))

# -- Politica NUEVA (protocolo v3): duplicado de registro = mismo run_id +
#    mismo timestamp_raw + mismos 8 valores --------------------------------
dup_mask_nueva = df.duplicated(subset=["run_id", "timestamp_raw"] + PRED_COLS, keep="first")
n_dup_nueva = int(dup_mask_nueva.sum())
print(f"\nPolitica NUEVA (run_id + timestamp_raw + {PRED_COLS}): "
      f"{n_dup_nueva} filas marcadas como duplicado")

nueva_rows = []
for cls in CLASS_ORDER:
    sub_mask = df["FDD"] == cls
    nueva_rows.append({
        "clase": cls,
        "n_total": int(sub_mask.sum()),
        "n_duplicados_politica_vieja": int((dup_mask_vieja & sub_mask).sum()),
        "n_duplicados_politica_nueva": int((dup_mask_nueva & sub_mask).sum()),
    })
nueva_df = pd.DataFrame(nueva_rows)
nueva_df.to_csv(os.path.join(OUT_V3_TABLES, "v1_duplicados_politica_nueva.csv"), index=False)
print("Guardado: v1_duplicados_politica_nueva.csv")
print(nueva_df.to_string(index=False))

n_total = len(df)
n_tras_politica_nueva = n_total - n_dup_nueva
print(f"\nTotal filas (ingesta v3, sin dedup): {n_total}")
print(f"Total bajo politica NUEVA (si se aplicara): {n_tras_politica_nueva}")
print("Comparacion con cifras historicas: original (sin dedup) = 10892; "
      f"politica VIEJA (build_dataset.py) = {n_total - n_dup_vieja}")

# -- Nueva aserción: no hay row_id repetidos dentro de un run_id -----------
rep = df.groupby("run_id")["row_id"].apply(lambda s: s.duplicated().sum()).sum()
print(f"\nAsercion nueva 'no hay row_id repetidos dentro de un run_id': "
      f"{'PASS' if rep == 0 else 'FAIL'} (repetidos={int(rep)})")
assert rep == 0, "Se encontraron row_id repetidos dentro de un run_id"
