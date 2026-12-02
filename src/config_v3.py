"""
V1 - Configuracion v3 (revision Prof. Gabriel Mejia): rutas y lista explicita
de predictores permitidos (protocolo_v3.md Sec. 1 y 4.1).

Las columnas de METADATA_COLS NUNCA deben usarse como predictor en ningun
modelo de V2 en adelante (protocolo v3, prohibicion de la seccion 1).
"""

import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# V3_OUTPUT_ROOT (D-V3-033, run_all_v3.py --verificar): si se define, las
# SALIDAS (outputs/v3/, data/processed/) se escriben bajo esa raiz en vez de
# ROOT, para poder regenerar todo el pipeline en un directorio aislado y
# compararlo con lo ya guardado sin tocarlo. raw_data/ y metadata/ (solo
# lectura) siempre se leen de ROOT. Sin la variable, el comportamiento es
# exactamente el de antes (todo bajo ROOT).
_OUT_ROOT = os.environ.get("V3_OUTPUT_ROOT", ROOT)

RAW_DATA_DIR = os.path.join(ROOT, "raw_data")
DATASET_CSV_LEGACY = os.path.join(RAW_DATA_DIR, "dataset_CSV.csv")
FAULT_DEFINITIONS_CSV = os.path.join(ROOT, "metadata", "fault_definitions.csv")
SENSOR_SPECS_CSV = os.path.join(ROOT, "metadata", "sensor_specs.csv")

OUT_V3 = os.path.join(_OUT_ROOT, "outputs", "v3")
OUT_V3_TABLES = os.path.join(OUT_V3, "tables")
OUT_V3_FIGURES = os.path.join(OUT_V3, "figures")
OUT_V3_PROCESSED = os.path.join(_OUT_ROOT, "data", "processed")
DATASET_V3_CSV = os.path.join(OUT_V3_PROCESSED, "dataset_v3.csv")

# Carpeta legacy outputs/tables/ (protocolo anterior a v3, p. ej.
# f5_pca_limits.csv usado en V7 solo como referencia historica): es de SOLO
# LECTURA, nunca se regenera en v3, y por eso siempre se lee de ROOT (nunca
# de V3_OUTPUT_ROOT) incluso durante run_all_v3.py --verificar.
LEGACY_OUT_TABLES = os.path.join(ROOT, "outputs", "tables")

CLASS_ORDER = ["F0", "F1", "F2", "F3", "F4", "F5", "F6", "F7", "F8"]

# S_RAW (protocolo v3 Sec. 4.2): unicos predictores permitidos en el dataset
# canonico v3. Orden de columnas = orden de pines en code/dataAcq.cpp
# (Pin 0-7: Phase1, Phase2, DCBusVoltage, DCBusCurrent, Temp1, Temp2, Temp3,
# Driver_voltage), verificado identico al orden de raw_data/dataset_CSV.csv.
PRED_COLS = ["Ia", "Ib", "VDC", "IDC", "T1", "T2", "T3", "VD"]
THERMAL_COLS = ["T1", "T2", "T3"]
ELECTRICAL_COLS = ["Ia", "Ib"]

# Subcarpeta de origen por clase, segun metadata/fault_definitions.csv.
SOURCE_SUBDIR_F0 = "normal_operation"
SOURCE_SUBDIR_FAULT = "fault_scenarios"

# Metadatos de procedencia/calidad temporal (protocolo v3 Sec. 4.1): se
# guardan en dataset_v3.csv pero NUNCA se usan como predictor. t_s solo se
# permite como predictor dentro de S_CTRL (control negativo, protocolo 4.2),
# nunca en un modelo final.
METADATA_COLS = [
    "source_file", "run_id", "row_id", "timestamp_raw",
    "t_s", "dt_s", "dt_nulo", "dt_negativo", "discontinuidad",
]

DISCONTINUITY_THRESHOLD_S = 0.3

DOI_DATASET = "10.5281/zenodo.14482932"
