"""
V9 - Sensibilidad a perturbaciones sinteticas (protocolo_v3.md Sec. 10).

Modelo elegido YA CONGELADO (RandomForest, S_RAW, D-V3-023) -- nunca se
reentrena. Ademas se entrenan (mismo criterio que V6: mismos
hiperparametros y semilla=42, solo cambia el conjunto de variables, sobre
el entrenamiento COMPLETO del pliegue 3) dos modelos adicionales, S_ELEC
y S_ELEC_TREL, para comparar sensibilidad entre conjuntos (protocolo
Sec. 10 pide exactamente estos 3). NINGUN modelo se reentrena como
consecuencia de una perturbacion: las perturbaciones se aplican SOLO a
las 8 entradas (S_RAW), antes de construir cualquier conjunto de
variables; las derivadas de S_ELEC_TREL (diferencias de T) se recalculan
DESPUES de perturbar y recortar. Valores recortados a [0,1023] (rango
ADC de los 8 canales, metadata/sensor_specs.csv); se cuenta cuantos
valores se recortaron (saturaciones).

7 escenarios de la tabla de la Sec. 10, evaluados en validacion-pliegue3
y en el bloque de prueba (reevaluacion exploratoria, registrada en el
historial de aperturas). Sin atribuir causas a las diferencias
observadas entre escenarios/niveles/conjuntos.

Outputs:
  outputs/v3/tables/v9_perturbaciones.csv (resumen: mediana, p5, p95, peor caso)
  outputs/v3/tables/v9_realizaciones.csv (una fila por realizacion)
  outputs/v3/figures/v9_{escenario}.{pdf,png}
"""

import os
import re
import json
import ast
import numpy as np
import pandas as pd
import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from config_v3 import OUT_V3, OUT_V3_TABLES, OUT_V3_FIGURES, CLASS_ORDER, PRED_COLS, THERMAL_COLS, CONJUNTO_PRINCIPAL
from v4_comun import filas_de, pesos_clase, obtener_factory, FAMILIA, FAMILIA_ORDER, df as DATASET_COMPLETO
from v5_metricas import matriz_confusion, macro_f1_balanced_acc, metricas_t1_desde_matriz_binaria
from features_v3 import W_STD46
# D-V3-060: import DIFERIDO (no a nivel de modulo) de v22_std_movil.
# v22_std_movil importa v15_oe1_analisis, que en su propio import hace
# plt.rcParams.update({"font.size": 9, ...}) a nivel de modulo -- importarlo
# aqui arriba cambiaria el estilo global de matplotlib para el RESTO de
# este proceso (incluidas las figuras v9_*.png/pdf de mas abajo, aunque
# CONJUNTO_PRINCIPAL sea "S_RAW" y _std_recalculada nunca se llame).
# Se importa solo donde realmente se usa, en _std_recalculada.

OUT_MODELS = os.path.join(OUT_V3, "models")
ADC_MIN, ADC_MAX = 0, 1023
CANALES_CORRIENTE = ["Ia", "Ib"]
CANALES_BUS = ["VDC", "IDC", "VD"]
SEMILLA_BASE = 42


def recortar(X, cols):
    """Recorta a [0,1023] las columnas dadas; devuelve (X recortado, n_saturaciones)."""
    Xc = X.copy()
    sat = 0
    for c in cols:
        bajo = Xc[c] < ADC_MIN
        alto = Xc[c] > ADC_MAX
        sat += int(bajo.sum() + alto.sum())
        Xc.loc[bajo, c] = ADC_MIN
        Xc.loc[alto, c] = ADC_MAX
    return Xc, sat


def construir_x_elec_trel(X_raw):
    """S_ELEC_TREL: Ia,Ib,VDC,IDC,VD + diferencias de T, recalculadas a
    partir de las T1-T3 YA perturbadas y recortadas (derivadas tras
    perturbar, protocolo Sec. 10)."""
    out = X_raw[["Ia", "Ib", "VDC", "IDC", "VD"]].copy()
    out["T1_menos_T2"] = X_raw["T1"] - X_raw["T2"]
    out["T1_menos_T3"] = X_raw["T1"] - X_raw["T3"]
    out["T2_menos_T3"] = X_raw["T2"] - X_raw["T3"]
    out["rango_T"] = X_raw[THERMAL_COLS].max(axis=1) - X_raw[THERMAL_COLS].min(axis=1)
    return out


def generar_escenarios(train_std):
    """Devuelve lista de dicts {escenario, nivel, n_realizaciones,
    determinista, funcion(X,rng)->(X_perturbado, canales_tocados)}."""
    escenarios = []

    # 1. Ruido gaussiano por canal (mismo sigma en cuentas para los 8 canales)
    for sigma in [1, 2, 5, 10]:
        def f(X, rng, sigma=sigma):
            Xp = X.copy()
            for c in PRED_COLS:
                Xp[c] = Xp[c] + rng.normal(0, sigma, size=len(Xp))
            return Xp, PRED_COLS
        escenarios.append({"escenario": "ruido_gaussiano", "nivel": f"sigma={sigma}",
                            "n_realizaciones": 30, "determinista": False, "funcion": f})

    # 2. Ruido relativo historico: sigma_j = alpha * std(canal j, train)
    for alpha in [0.01, 0.05, 0.10]:
        def f(X, rng, alpha=alpha):
            Xp = X.copy()
            for c in PRED_COLS:
                Xp[c] = Xp[c] + rng.normal(0, alpha * train_std[c], size=len(Xp))
            return Xp, PRED_COLS
        escenarios.append({"escenario": "ruido_relativo_historico", "nivel": f"alpha={alpha}",
                            "n_realizaciones": 30, "determinista": False, "funcion": f})

    # 3. Offset termico comun (T1,T2,T3 a la vez)
    for delta in [-20, -10, -5, 5, 10, 20]:
        def f(X, rng, delta=delta):
            Xp = X.copy()
            for c in THERMAL_COLS:
                Xp[c] = Xp[c] + delta
            return Xp, THERMAL_COLS
        escenarios.append({"escenario": "offset_termico_comun", "nivel": f"delta={delta}",
                            "n_realizaciones": 1, "determinista": True, "funcion": f})

    # 4. Offset termico diferencial (un solo sensor a la vez)
    for sensor in THERMAL_COLS:
        for delta in [-10, 10]:
            def f(X, rng, sensor=sensor, delta=delta):
                Xp = X.copy()
                Xp[sensor] = Xp[sensor] + delta
                return Xp, [sensor]
            escenarios.append({"escenario": "offset_termico_diferencial",
                                "nivel": f"sensor={sensor},delta={delta}",
                                "n_realizaciones": 1, "determinista": True, "funcion": f})

    # 5. Offset de corriente (Ia e Ib a la vez -- implementacion documentada:
    #    el protocolo no precisa si es conjunto o por canal; se adopta
    #    conjunto, como un desplazamiento compartido de la etapa de
    #    medicion de corriente)
    for delta in [-10, -5, 5, 10]:
        def f(X, rng, delta=delta):
            Xp = X.copy()
            for c in CANALES_CORRIENTE:
                Xp[c] = Xp[c] + delta
            return Xp, CANALES_CORRIENTE
        escenarios.append({"escenario": "offset_corriente", "nivel": f"delta={delta}",
                            "n_realizaciones": 1, "determinista": True, "funcion": f})

    # 6. Ganancia de corriente alrededor de 512 (0A, metadata/sensor_specs.csv)
    for pct in [-5, -2, 2, 5]:
        def f(X, rng, pct=pct):
            Xp = X.copy()
            ganancia = 1 + pct / 100
            for c in CANALES_CORRIENTE:
                Xp[c] = (Xp[c] - 512) * ganancia + 512
            return Xp, CANALES_CORRIENTE
        escenarios.append({"escenario": "ganancia_corriente", "nivel": f"pct={pct}%",
                            "n_realizaciones": 1, "determinista": True, "funcion": f})

    # 7. Offset del bus (VDC, IDC, VD a la vez)
    for delta in [-5, -2, 2, 5]:
        def f(X, rng, delta=delta):
            Xp = X.copy()
            for c in CANALES_BUS:
                Xp[c] = Xp[c] + delta
            return Xp, CANALES_BUS
        escenarios.append({"escenario": "offset_bus", "nivel": f"delta={delta}",
                            "n_realizaciones": 1, "determinista": True, "funcion": f})

    return escenarios


def _std_recalculada(df_bloque, X_raw_perturbado):
    """D-V3-060 (OE3, regla 1b): recalcula std_Ia_46/std_Ib_46 a partir de
    Ia/Ib YA perturbados y recortados (la std NUNCA se perturba
    directamente: un desplazamiento/offset no la cambia, un ruido o una
    ganancia si). Usa el mismo algoritmo causal de v22_std_movil.std_movil_causal,
    sobre el dataset COMPLETO (para que las primeras filas de cada
    sub-segmento del bloque conserven la historia REAL -- no perturbada --
    de filas anteriores de la misma corrida, train/brecha/val incluidos,
    igual criterio que la regla 1a), sustituyendo SOLO las filas de
    `df_bloque` por sus valores Ia/Ib perturbados."""
    from v22_std_movil import std_movil_causal  # import diferido, ver nota junto a las importaciones

    # contexto conserva su indice posicional (0..n-1) -- std_movil_causal usa
    # sort_values("row_id")/groupby("run_id") como COLUMNAS; convertir el
    # indice a (FDD,row_id) seria ambiguo ahi (mismo nombre en indice y
    # columna). Las posiciones del bloque se resuelven aparte, con un mapeo
    # (FDD,row_id)->posicion.
    contexto = DATASET_COMPLETO[["FDD", "row_id", "run_id", "discontinuidad", "Ia", "Ib"]].copy()
    # Ia/Ib son enteros (cuentas ADC) en el dataset original; las versiones
    # perturbadas (ruido/ganancia) son float, asi que la columna debe serlo
    # tambien antes de sustituir filas (pandas 3.0 ya no permite una
    # asignacion float->int64 que pierda precision, LossySetitemError).
    contexto["Ia"] = contexto["Ia"].astype(float)
    contexto["Ib"] = contexto["Ib"].astype(float)
    clave = pd.MultiIndex.from_frame(contexto[["FDD", "row_id"]])
    posicion_por_clave = pd.Series(np.arange(len(contexto)), index=clave)
    idx_bloque = pd.MultiIndex.from_frame(df_bloque[["FDD", "row_id"]])
    posiciones = posicion_por_clave.loc[idx_bloque].to_numpy()
    contexto.iloc[posiciones, contexto.columns.get_loc("Ia")] = X_raw_perturbado["Ia"].to_numpy()
    contexto.iloc[posiciones, contexto.columns.get_loc("Ib")] = X_raw_perturbado["Ib"].to_numpy()
    std_ia = std_movil_causal(contexto, "Ia", W_STD46)
    std_ib = std_movil_causal(contexto, "Ib", W_STD46)
    return pd.DataFrame({f"std_Ia_{W_STD46}": std_ia.iloc[posiciones].to_numpy(),
                          f"std_Ib_{W_STD46}": std_ib.iloc[posiciones].to_numpy()},
                         index=X_raw_perturbado.index)


def evaluar(X_raw_perturbado, y_true, modelos, df_bloque=None):
    """Aplica cada modelo (S_RAW, S_ELEC, S_ELEC_TREL) sobre X_raw_perturbado
    (ya recortado) y devuelve sus metricas. "S_RAW" es el modelo elegido YA
    CONGELADO (D-V3-023): con CONJUNTO_PRINCIPAL=S_RAW_STD46 esto incluye
    std_Ia_46/std_Ib_46 RECALCULADOS (regla 1b, D-V3-060); el nombre "S_RAW"
    se conserva (identifica "el modelo elegido", no literalmente el conjunto
    de 8 columnas) para no romper el resto del script (figuras, impresiones)."""
    filas = {}
    for nombre, estim in modelos.items():
        if nombre == "S_RAW":
            if CONJUNTO_PRINCIPAL == "S_RAW_STD46":
                extra = _std_recalculada(df_bloque, X_raw_perturbado)
                X = pd.concat([X_raw_perturbado[PRED_COLS], extra], axis=1)
                assert not X.isna().any().any(), (
                    "D-V3-060: alguna fila quedo sin valor de std46 recalculada tras perturbar "
                    "(regla 1a/1b); la causal se detiene."
                )
            else:
                X = X_raw_perturbado[PRED_COLS]
        elif nombre == "S_ELEC":
            X = X_raw_perturbado[["Ia", "Ib", "VDC", "IDC", "VD"]]
        else:
            X = construir_x_elec_trel(X_raw_perturbado)
        y_pred = estim.predict(X)
        m3 = matriz_confusion(y_true, pd.Series(y_pred, index=y_true.index), CLASS_ORDER)
        mf1_3, _ = macro_f1_balanced_acc(m3, CLASS_ORDER)
        t1 = metricas_t1_desde_matriz_binaria(y_true, pd.Series(y_pred, index=y_true.index))
        fam_true = y_true.map(FAMILIA)
        fam_pred = pd.Series(y_pred, index=y_true.index).map(FAMILIA)
        recall_fam = {}
        for fam in FAMILIA_ORDER:
            mask = fam_true == fam
            if mask.any():
                recall_fam[fam] = float((fam_pred[mask] == fam).mean())
            else:
                recall_fam[fam] = np.nan
        filas[nombre] = {"macro_f1_T3": mf1_3, "FAR_T1": t1["FAR"], **{f"recall_{f}": recall_fam[f]
                                                                        for f in FAMILIA_ORDER}}
    return filas


def main():
    train3 = filas_de("train", "3")
    val3 = filas_de("val", "3")
    test = filas_de("test", "final")
    train_std = train3[PRED_COLS].std().to_dict()

    with open(os.path.join(OUT_V3_TABLES, "v4_seleccion.json")) as f:
        sel = json.load(f)
    params_elegido = ast.literal_eval(sel["parametros_elegidos"])

    pipe_s_raw = joblib.load(os.path.join(OUT_MODELS, f"elegido_{sel['modelo_elegido']}.joblib"))
    modelo_s_raw = pipe_s_raw.named_steps["clf"]

    y_tr3 = train3["FDD"]
    w3 = pesos_clase(y_tr3)
    sw3 = y_tr3.map(w3).to_numpy()

    modelo_s_elec = obtener_factory("RF", params_elegido)()
    modelo_s_elec.fit(train3[["Ia", "Ib", "VDC", "IDC", "VD"]], y_tr3, sample_weight=sw3)

    modelo_s_elec_trel = obtener_factory("RF", params_elegido)()
    modelo_s_elec_trel.fit(construir_x_elec_trel(train3), y_tr3, sample_weight=sw3)

    modelos = {"S_RAW": modelo_s_raw, "S_ELEC": modelo_s_elec, "S_ELEC_TREL": modelo_s_elec_trel}

    escenarios = generar_escenarios(train_std)
    bloques = {"validacion_pliegue3": val3, "prueba": test}

    filas_real, filas_sat = [], []
    for esc in escenarios:
        for bloque_etq, df_bloque in bloques.items():
            y_true = df_bloque["FDD"]
            for rep in range(esc["n_realizaciones"]):
                semilla = SEMILLA_BASE + rep
                rng = np.random.default_rng(semilla)
                X_pert, canales_tocados = esc["funcion"](df_bloque[PRED_COLS], rng)
                X_pert_recortado, n_sat = recortar(X_pert, canales_tocados)
                resultados = evaluar(X_pert_recortado, y_true, modelos, df_bloque)
                for modelo_nombre, metricas in resultados.items():
                    filas_real.append({
                        "escenario": esc["escenario"], "nivel": esc["nivel"], "bloque": bloque_etq,
                        "modelo": modelo_nombre, "realizacion": rep, "semilla": semilla,
                        "n_saturaciones": n_sat, "n_filas": len(df_bloque), **metricas,
                    })

    realizaciones_df = pd.DataFrame(filas_real)
    realizaciones_df.to_csv(os.path.join(OUT_V3_TABLES, "v9_realizaciones.csv"), index=False)
    print(f"Guardado: v9_realizaciones.csv ({len(realizaciones_df)} filas)")

    # -- Resumen: mediana, p5, p95, peor caso por escenario/nivel/bloque/modelo --
    cols_metrica = ["macro_f1_T3", "FAR_T1", "recall_Normal", "recall_OC", "recall_SC", "recall_Thermal"]
    resumen_rows = []
    for (esc, nivel, bloque, modelo), g in realizaciones_df.groupby(["escenario", "nivel", "bloque", "modelo"]):
        fila = {"escenario": esc, "nivel": nivel, "bloque": bloque, "modelo": modelo,
                "n_realizaciones": len(g), "n_saturaciones_total": int(g["n_saturaciones"].sum())}
        for col in cols_metrica:
            fila[f"{col}_mediana"] = float(g[col].median())
            fila[f"{col}_p5"] = float(g[col].quantile(0.05))
            fila[f"{col}_p95"] = float(g[col].quantile(0.95))
        fila["macro_f1_T3_peor_caso"] = float(g["macro_f1_T3"].min())
        fila["FAR_T1_peor_caso"] = float(g["FAR_T1"].max())
        resumen_rows.append(fila)
    resumen_df = pd.DataFrame(resumen_rows)
    resumen_df.to_csv(os.path.join(OUT_V3_TABLES, "v9_perturbaciones.csv"), index=False)
    print(f"Guardado: v9_perturbaciones.csv ({len(resumen_df)} filas)")

    # -- Figuras: una por escenario, macro-F1 y FAR vs. nivel, banda p5-p95 --
    def _clave_orden_nivel(s):
        """Ordena 'nivel' por sus valores numericos (p.ej. delta=-10 antes que
        delta=-5), no alfabeticamente (que pondria 'sigma=10' antes que
        'sigma=2'). Usa el ULTIMO numero del texto (tras 'delta=' o 'pct=';
        para offset_termico_diferencial, el sensor ordena primero)."""
        numeros = re.findall(r"-?\d+\.?\d*", s)
        sensor = re.search(r"sensor=(\w+)", s)
        return (sensor.group(1) if sensor else "", float(numeros[-1]) if numeros else 0.0)

    for esc_nombre in resumen_df["escenario"].unique():
        sub = resumen_df[resumen_df.escenario == esc_nombre].copy()
        niveles = sorted(sub["nivel"].unique(), key=_clave_orden_nivel)
        fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
        for modelo, color in zip(["S_RAW", "S_ELEC", "S_ELEC_TREL"], ["#4C72B0", "#DD8452", "#55A868"]):
            for bloque, estilo in [("validacion_pliegue3", "-"), ("prueba", "--")]:
                s = sub[(sub.modelo == modelo) & (sub.bloque == bloque)].set_index("nivel").reindex(niveles)
                if s["macro_f1_T3_mediana"].isna().all():
                    continue
                x = np.arange(len(niveles))
                axes[0].plot(x, s["macro_f1_T3_mediana"], estilo, color=color, marker="o", ms=3,
                              label=f"{modelo} ({bloque})")
                axes[0].fill_between(x, s["macro_f1_T3_p5"], s["macro_f1_T3_p95"], color=color, alpha=0.15)
                axes[1].plot(x, s["FAR_T1_mediana"], estilo, color=color, marker="o", ms=3)
                axes[1].fill_between(x, s["FAR_T1_p5"], s["FAR_T1_p95"], color=color, alpha=0.15)
        axes[0].set_xticks(range(len(niveles))); axes[0].set_xticklabels(niveles, rotation=45, ha="right", fontsize=7)
        axes[1].set_xticks(range(len(niveles))); axes[1].set_xticklabels(niveles, rotation=45, ha="right", fontsize=7)
        axes[0].set_ylabel("macro-F1 (T3)"); axes[1].set_ylabel("FAR (T1)")
        axes[0].set_title("macro-F1 vs. nivel (mediana, banda p5-p95)", fontsize=10)
        axes[1].set_title("FAR vs. nivel (mediana, banda p5-p95)", fontsize=10)
        axes[0].legend(fontsize=6)
        fig.suptitle(f"Sensibilidad a perturbaciones sintéticas — {esc_nombre}", fontsize=11)
        plt.tight_layout()
        fig.savefig(os.path.join(OUT_V3_FIGURES, f"v9_{esc_nombre}.pdf"), bbox_inches="tight")
        fig.savefig(os.path.join(OUT_V3_FIGURES, f"v9_{esc_nombre}.png"), dpi=150, bbox_inches="tight")
        plt.close(fig)
    print(f"\nGuardadas {resumen_df['escenario'].nunique()} figuras v9_*.pdf/.png")

    print("\n--- Resumen (S_RAW, prueba) ---")
    print(resumen_df[(resumen_df.modelo == "S_RAW") & (resumen_df.bloque == "prueba")][
        ["escenario", "nivel", "macro_f1_T3_mediana", "FAR_T1_mediana", "n_saturaciones_total"]
    ].to_string(index=False))


if __name__ == "__main__":
    main()
