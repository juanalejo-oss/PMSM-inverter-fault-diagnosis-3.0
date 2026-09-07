"""
F3 - Construcción del dataset canónico
Genera data/processed/dataset_canonical.csv reproduciblemente desde raw_data/.

Reglas aplicadas (ver Plan_Maestro_Ejecutar.md F3 y ops/decision_log.md):
  - D-F2-001: mapeo clase F0-F8 -> archivo raw de origen (source_file).
  - D-F2-002/D-F2-003: variables se mantienen en cuentas ADC (Nivel 1, sin calibracion fisica).
  - D-F2-004: se eliminan 17 duplicados exactos sobre Ia,Ib,VDC,IDC,T1,T2,T3,VD,FDD.
  - D-F2-005: Timestamp, indice de fila, source_file, run_id y FDD nunca son predictores.
  - D-F2-006: se agrega Temp_Diff_Max como feature diferencial para el confound F6-F8.
    ADVERTENCIA DE FUGA: la mediana de F0 usada aqui es GLOBAL (fines descriptivos/EDA de F3).
    Si Temp_Diff_Max se usa como predictor en F5, debe recalcularse en F4 usando solo la
    mediana de F0 del train de cada split (misma regla que *_MovingAvg/*_RateOfChange, plan F3.8).

Outputs generados:
  data/processed/dataset_canonical.csv
  outputs/tables/data_summary.csv

Fuente de datos: raw_data/dataset_CSV.csv
Ejecucion: python src/build_dataset.py
"""

import os
import numpy as np
import pandas as pd

# -- Rutas --------------------------------------------------------------------
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_CSV = os.path.join(ROOT, "raw_data", "dataset_CSV.csv")
OUT_DATA_DIR = os.path.join(ROOT, "data", "processed")
OUT_TABLES = os.path.join(ROOT, "outputs", "tables")
OUT_CANONICAL = os.path.join(OUT_DATA_DIR, "dataset_canonical.csv")
OUT_SUMMARY = os.path.join(OUT_TABLES, "data_summary.csv")

os.makedirs(OUT_DATA_DIR, exist_ok=True)
os.makedirs(OUT_TABLES, exist_ok=True)

# -- Mapeo clase -> archivo raw de origen (D-F2-001) ---------------------------
SOURCE_MAP = {
    "F0": "normal_operation/NORMAL_OP.csv",
    "F1": "fault_scenarios/HB2_HIGH_SIDE_OC.csv",
    "F2": "fault_scenarios/HB3_LOW_SIDE_OC.csv",
    "F3": "fault_scenarios/HB1_LOW_SIDE_SC.csv",
    "F4": "fault_scenarios/HB2_HIGH_SIDE_SC.csv",
    "F5": "fault_scenarios/HB3_HIGH_SIDE_SC.csv",
    "F6": "fault_scenarios/HB1_OVER_TEMP.csv",
    "F7": "fault_scenarios/HB1&2_OVER_TEMP.csv",
    "F8": "fault_scenarios/HB3_OVER_TEMP.csv",
}
# run_id: una corrida unica por clase (D-F1-007) -> orden alfabetico de clase
RUN_MAP = {cls: i for i, cls in enumerate(sorted(SOURCE_MAP))}

PRED_COLS = ["Ia", "Ib", "VDC", "IDC", "T1", "T2", "T3", "VD"]
THERMAL_COLS = ["T1", "T2", "T3"]
CLASS_ORDER = ["F0", "F1", "F2", "F3", "F4", "F5", "F6", "F7", "F8"]


def main():
    print("Cargando dataset raw...")
    df = pd.read_csv(RAW_CSV)
    n_raw = len(df)
    print(f"  Filas crudas: {n_raw}")

    # -- Procedencia trazable (T2) --------------------------------------------
    df["source_file"] = df["FDD"].map(SOURCE_MAP)
    df["run_id"] = df["FDD"].map(RUN_MAP)
    assert df["source_file"].isnull().sum() == 0, "Clase FDD sin mapeo a source_file"

    # -- Duplicados exactos (D-F2-004) ----------------------------------------
    dup_mask = df.duplicated(subset=PRED_COLS + ["FDD"])
    n_dup = int(dup_mask.sum())
    df = df.loc[~dup_mask].reset_index(drop=True)
    print(f"  Duplicados exactos eliminados: {n_dup}")
    print(f"  Filas tras deduplicacion: {len(df)}")

    # -- Feature diferencial Temp_Diff_Max (D-F2-006) -------------------------
    f0_median = {c: df.loc[df["FDD"] == "F0", c].median() for c in THERMAL_COLS}
    t_ref_max = max(f0_median.values())
    df["Temp_Diff_Max"] = t_ref_max - df[THERMAL_COLS].min(axis=1)

    # -- Etiqueta binaria (F0=0 Normal, F1-F8=1 Falla) ------------------------
    df["label_binary"] = (df["FDD"] != "F0").astype(int)

    # -- Orden final de columnas -----------------------------------------------
    final_cols = PRED_COLS + ["Temp_Diff_Max", "label_binary", "FDD", "source_file", "run_id"]
    df = df[final_cols]

    # -- Verificaciones T1 (integridad) sobre el dataset canonico -------------
    n_null = int(df.isnull().sum().sum())
    n_inf = int(np.isinf(df[PRED_COLS + ["Temp_Diff_Max"]].values).sum())
    n_const = int((df[PRED_COLS].var() == 0).sum())
    assert n_null == 0, f"Nulos encontrados en dataset canonico: {n_null}"
    assert n_inf == 0, f"Infinitos encontrados en dataset canonico: {n_inf}"
    assert n_const == 0, f"Columnas constantes encontradas: {n_const}"
    assert df.duplicated(subset=PRED_COLS + ["FDD"]).sum() == 0, "Quedan duplicados exactos"

    df.to_csv(OUT_CANONICAL, index=False)
    print(f"  Dataset canonico guardado: {OUT_CANONICAL} ({len(df)} filas x {df.shape[1]} columnas)")

    # -- Tabla de variables incluidas/excluidas (data_summary.csv) ------------
    summary_rows = [
        {"variable": v, "tipo": "predictor_nivel1", "incluido": "Si",
         "justificacion": "Variable medida original en cuentas ADC (D-F2-002/D-F2-003); Nivel 1 sin transformacion fisica ni ventana."}
        for v in PRED_COLS
    ]
    summary_rows.append({
        "variable": "Temp_Diff_Max", "tipo": "feature_derivada", "incluido": "Si (uso condicionado)",
        "justificacion": ("Feature diferencial contra confound de temperatura absoluta F6-F8 (D-F2-006). "
                           "Calculada aqui con mediana GLOBAL de F0 (fines descriptivos F3). Si se usa como "
                           "predictor en F5, debe recalcularse en F4 con la mediana de F0 solo del train "
                           "(misma regla antifuga que *_MovingAvg/*_RateOfChange).")
    })
    summary_rows.append({
        "variable": "label_binary", "tipo": "etiqueta_binaria", "incluido": "Si (target)",
        "justificacion": "F0=0 (Normal) vs F1-F8=1 (Falla). Nunca debe usarse como predictor."
    })
    summary_rows.append({
        "variable": "FDD", "tipo": "etiqueta_multiclase", "incluido": "Si (target)",
        "justificacion": "Etiqueta multiclase F0-F8. Nunca debe usarse como predictor (D-F1-005)."
    })
    summary_rows.append({
        "variable": "source_file", "tipo": "metadato_no_predictivo", "incluido": "Si (trazabilidad T2)",
        "justificacion": "Procedencia trazable al archivo raw en raw_data/ (D-F2-001). Prohibido como predictor."
    })
    summary_rows.append({
        "variable": "run_id", "tipo": "metadato_no_predictivo", "incluido": "Si (trazabilidad T2)",
        "justificacion": "Identificador de corrida unica por clase (D-F1-007). Prohibido como predictor."
    })
    summary_rows.append({
        "variable": "Timestamp", "tipo": "excluida", "incluido": "No",
        "justificacion": "No se transfiere al dataset consolidado raw_data/dataset_CSV.csv (D-F2-005)."
    })
    summary_rows.append({
        "variable": "indice_de_fila / nombre_de_archivo", "tipo": "excluida", "incluido": "No",
        "justificacion": "Prohibido como predictor por fuga directa de informacion temporal/de clase (D-F1-005, QA-F2-02)."
    })
    pd.DataFrame(summary_rows).to_csv(OUT_SUMMARY, index=False)
    print(f"  Tabla de variables guardada: {OUT_SUMMARY}")

    # -- Resumen de consola -----------------------------------------------------
    print("\n" + "=" * 60)
    print("RESUMEN F3 - build_dataset.py completado")
    print("=" * 60)
    print(f"  Filas crudas:              {n_raw:>6}")
    print(f"  Duplicados eliminados:     {n_dup:>6}")
    print(f"  Filas dataset canonico:    {len(df):>6}")
    print(f"  Nulos:                     {n_null:>6}")
    print(f"  Infinitos:                 {n_inf:>6}")
    print(f"  Columnas constantes:       {n_const:>6}")
    print(f"  Mediana F0 por sensor:     T1={f0_median['T1']:.1f} T2={f0_median['T2']:.1f} T3={f0_median['T3']:.1f}")
    print("  Distribucion por clase:")
    for cls in CLASS_ORDER:
        print(f"    {cls}: {int((df['FDD'] == cls).sum())}")


if __name__ == "__main__":
    main()
