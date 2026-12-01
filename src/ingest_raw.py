"""
V1 PASO 1 - Ingesta de los 9 archivos originales por corrida, con procedencia
temporal real (protocolo_v3.md Sec. 1, 4.1 y 11).

Reemplaza, para V3 en adelante, la fuente usada por src/build_dataset.py
(raw_data/dataset_CSV.csv, ya consolidado y sin timestamp) por los 9 archivos
originales de raw_data/normal_operation/ y raw_data/fault_scenarios/, en su
formato propio: "HH:MM:SS.mmm -> v1 v2 v3 v4 v5 v6 v7 v8".

Lector verificado por el autor (D-V3-002, ops/decision_log.md) contra
raw_data/dataset_CSV.csv antes de esta ejecucion: 0 lineas no interpretables,
filas por clase identicas en orden y valores.

No se modifica raw_data/ ni ningun output de versiones anteriores.
No se entrena ni evalua ningun modelo.

Outputs:
  data/processed/dataset_v3.csv
  outputs/v3/tables/v1_filas_no_interpretables.csv
  outputs/v3/tables/v1_correspondencia_por_clase.csv
  outputs/v3/tables/v1_manifiesto_archivos.csv

Ejecucion: python src/ingest_raw.py
"""

import os
import re
import hashlib
import numpy as np
import pandas as pd

from config_v3 import (
    ROOT, RAW_DATA_DIR, DATASET_CSV_LEGACY, FAULT_DEFINITIONS_CSV,
    OUT_V3_TABLES, OUT_V3_PROCESSED, DATASET_V3_CSV,
    CLASS_ORDER, PRED_COLS, METADATA_COLS,
    SOURCE_SUBDIR_F0, SOURCE_SUBDIR_FAULT, DISCONTINUITY_THRESHOLD_S, DOI_DATASET,
)

os.makedirs(OUT_V3_TABLES, exist_ok=True)
os.makedirs(OUT_V3_PROCESSED, exist_ok=True)

PAT = re.compile(r'^\s*(\d{1,2}):(\d{2}):(\d{2})\.(\d{1,3})\s*->\s*(.*)$')


def leer_corrida(ruta):
    """Lector verificado (D-V3-002): parsea 'HH:MM:SS.mmm -> 8 valores'.
    row_id = numero de linea original (1-indexado). t_s contempla el paso
    por medianoche (si dt < -12h, se asume que cruzo medianoche y se suma
    un dia). Lineas que no matchean el patron o no tienen 8 valores se
    devuelven aparte, sin inventar nada."""
    recs, malas = [], []
    with open(ruta, encoding='utf-8', errors='replace') as f:
        for i, linea in enumerate(f, 1):
            m = PAT.match(linea)
            v = m.group(5).split() if m else []
            if not m or len(v) != 8:
                motivo = "no matchea formato HH:MM:SS.mmm -> 8 valores" if not m else f"se encontraron {len(v)} valores, se esperaban 8"
                malas.append({"linea": i, "contenido": linea.rstrip('\n'), "motivo": motivo})
                continue
            h, mi, s = map(int, m.group(1, 2, 3))
            ms = int(m.group(4).ljust(3, '0'))
            recs.append([i, linea.split('->')[0].strip(),
                         h * 3600 + mi * 60 + s + ms / 1000] + list(map(int, v)))
    d = pd.DataFrame(recs, columns=['row_id', 'timestamp_raw', 'tod_s'] + PRED_COLS)
    if len(d) > 0:
        dt = np.diff(d['tod_s'].to_numpy(), prepend=np.nan)
        dt = np.where(dt < -43200, dt + 86400, dt)  # paso por medianoche
        d['dt_s'] = dt
        d['t_s'] = np.nan_to_num(dt, nan=0.0).cumsum()
        d['dt_nulo'] = d['dt_s'] == 0
        d['dt_negativo'] = d['dt_s'] < 0
        d['discontinuidad'] = d['dt_s'] > DISCONTINUITY_THRESHOLD_S
    return d, malas


def main():
    print("Cargando metadata/fault_definitions.csv...")
    fault_def = pd.read_csv(FAULT_DEFINITIONS_CSV)
    print(fault_def[["class", "source_file", "fault_family"]].to_string(index=False))

    print("\nCargando raw_data/dataset_CSV.csv (referencia legacy, solo para comparar)...")
    legacy = pd.read_csv(DATASET_CSV_LEGACY)

    todas_malas = []
    manifiesto_rows = []
    correspondencia_rows = []
    bloques = []

    for cls in CLASS_ORDER:
        fila = fault_def[fault_def["class"] == cls].iloc[0]
        source_file = fila["source_file"]
        subdir = SOURCE_SUBDIR_F0 if cls == "F0" else SOURCE_SUBDIR_FAULT
        ruta_abs = os.path.join(RAW_DATA_DIR, subdir, source_file)
        ruta_rel = f"{subdir}/{source_file}"

        print(f"\nLeyendo {cls}: {ruta_rel}")
        d, malas = leer_corrida(ruta_abs)
        for m in malas:
            todas_malas.append({"archivo": ruta_rel, **m})

        d["FDD"] = cls
        d["source_file"] = source_file
        d["run_id"] = source_file  # protocolo v3 Sec.1: run_id = nombre del archivo
        bloques.append(d)

        # -- Manifiesto del archivo original ---------------------------------
        with open(ruta_abs, "rb") as fbin:
            contenido = fbin.read()
        sha256 = hashlib.sha256(contenido).hexdigest()
        n_lineas = contenido.count(b"\n") + (0 if contenido.endswith(b"\n") else 1)
        manifiesto_rows.append({
            "clase": cls, "archivo": ruta_rel, "sha256": sha256,
            "tamano_bytes": len(contenido), "n_lineas": n_lineas,
            "doi_dataset": DOI_DATASET,
            "version_verificable": "no intentado en esta ejecucion (sin consulta de red); no se asume coincidencia",
        })

        # -- Correspondencia con dataset_CSV.csv (orden y valores) ----------
        sub_legacy = legacy[legacy["FDD"] == cls][PRED_COLS].reset_index(drop=True)
        sub_nueva = d[PRED_COLS].reset_index(drop=True)
        mismo_n = len(sub_legacy) == len(sub_nueva)
        if mismo_n:
            diffs = (sub_legacy != sub_nueva).any(axis=1)
            idx_primera_diff = int(diffs.idxmax()) if diffs.any() else -1
            coincide_todo = not diffs.any()
        else:
            idx_primera_diff = -1
            coincide_todo = False
        correspondencia_rows.append({
            "clase": cls, "n_filas_v3": len(d), "n_filas_dataset_CSV": len(sub_legacy),
            "mismo_n_filas": mismo_n,
            "identico_en_orden_y_valores": coincide_todo,
            "primera_fila_distinta": idx_primera_diff if idx_primera_diff >= 0 else "",
        })
        print(f"  filas={len(d)} malas={len(malas)} identico_a_dataset_CSV={coincide_todo}")

    dataset_v3 = pd.concat(bloques, ignore_index=True)
    out_cols = PRED_COLS + ["FDD"] + METADATA_COLS
    dataset_v3 = dataset_v3[out_cols]
    dataset_v3.to_csv(DATASET_V3_CSV, index=False)
    print(f"\nGuardado: {DATASET_V3_CSV} ({len(dataset_v3)} filas, sin Temp_Diff_Max)")

    malas_df = pd.DataFrame(todas_malas, columns=["archivo", "linea", "contenido", "motivo"])
    malas_df.to_csv(os.path.join(OUT_V3_TABLES, "v1_filas_no_interpretables.csv"), index=False)
    print(f"Guardado: v1_filas_no_interpretables.csv ({len(malas_df)} filas)")

    pd.DataFrame(correspondencia_rows).to_csv(
        os.path.join(OUT_V3_TABLES, "v1_correspondencia_por_clase.csv"), index=False)
    print("Guardado: v1_correspondencia_por_clase.csv")

    pd.DataFrame(manifiesto_rows).to_csv(
        os.path.join(OUT_V3_TABLES, "v1_manifiesto_archivos.csv"), index=False)
    print("Guardado: v1_manifiesto_archivos.csv")

    print("\n" + "=" * 60)
    print(f"Total filas ingeridas: {len(dataset_v3)} (dataset_CSV.csv legacy: {len(legacy)})")
    print(f"Total lineas no interpretables: {len(malas_df)}")
    print(f"Clases con correspondencia exacta a dataset_CSV.csv: "
          f"{sum(r['identico_en_orden_y_valores'] for r in correspondencia_rows)}/9")
    print("=" * 60)


if __name__ == "__main__":
    main()
