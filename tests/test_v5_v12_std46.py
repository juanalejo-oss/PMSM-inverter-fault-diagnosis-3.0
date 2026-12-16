"""
D-V3-060 (OE3): la std causal del bloque final usa solo filas ANTERIORES
de la misma corrida (regla 1a); V9 recalcula std_Ia_46/std_Ib_46 a partir
de las senales YA perturbadas, nunca perturbando la std directamente
(regla 1b); el modo por defecto (S_RAW) deja intactas las listas/columnas
de V6 (control a).
"""
import os
import sys

import numpy as np
import pandas as pd
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from v22_std_movil import std_movil_causal  # noqa: E402


def _serie(run_id, row_id, valores):
    return pd.DataFrame({"run_id": run_id, "row_id": row_id, "Ia": valores})


def test_std_causal_solo_usa_filas_anteriores_de_la_misma_corrida():
    """Cambiar una fila POSTERIOR a la evaluada (o de otra corrida) no debe
    afectar su std; cambiar una fila DENTRO de su ventana causal (anterior)
    si debe afectarla."""
    rng = np.random.default_rng(0)
    n = 60
    base = rng.normal(0, 1, n)
    df = _serie(run_id=np.ones(n, dtype=int), row_id=np.arange(1, n + 1), valores=base)
    w = 46
    std_base = std_movil_causal(df, "Ia", w)
    fila_eval = 49  # ventana = filas [4..49] (46 filas)

    df_fut = df.copy()
    df_fut.loc[fila_eval + 1, "Ia"] += 1000.0
    std_fut = std_movil_causal(df_fut, "Ia", w)
    assert std_fut.iloc[fila_eval] == pytest.approx(std_base.iloc[fila_eval])

    df_pasado = df.copy()
    df_pasado.loc[fila_eval - 1, "Ia"] += 1000.0
    std_pasado = std_movil_causal(df_pasado, "Ia", w)
    assert std_pasado.iloc[fila_eval] != pytest.approx(std_base.iloc[fila_eval])

    df2 = pd.concat([df, _serie(run_id=np.full(n, 2), row_id=np.arange(1, n + 1), valores=base.copy())],
                     ignore_index=True)
    std_df2 = std_movil_causal(df2, "Ia", w)
    df2_otra = df2.copy()
    df2_otra.loc[n + fila_eval, "Ia"] += 1000.0  # misma posicion, corrida 2
    std_df2_otra = std_movil_causal(df2_otra, "Ia", w)
    assert std_df2_otra.iloc[fila_eval] == pytest.approx(std_df2.iloc[fila_eval])


def test_v9_recalcula_std_tras_perturbar_pero_no_tras_desplazar(monkeypatch):
    """D-V3-060 (regla 1b): un ruido cambia std_Ia_46; un desplazamiento
    (offset) constante NO la cambia (misma ventana, mismo desvio)."""
    import v9_perturbaciones as v9

    n = 100
    sintetico = pd.DataFrame({
        "FDD": ["F0"] * n, "row_id": np.arange(1, n + 1), "run_id": np.ones(n, dtype=int),
        "discontinuidad": np.zeros(n, dtype=bool),
        "Ia": np.random.default_rng(1).normal(0, 1, n), "Ib": np.random.default_rng(2).normal(0, 1, n),
    })
    monkeypatch.setattr(v9, "DATASET_COMPLETO", sintetico)

    bloque = sintetico.iloc[54:].reset_index(drop=True)  # 46 filas; ventana de la ultima fila = todo el bloque
    X = bloque[["Ia", "Ib"]].copy()

    extra_base = v9._std_recalculada(bloque, X)
    assert not extra_base["std_Ia_46"].isna().any()

    X_ruido = X.copy()
    X_ruido["Ia"] = X_ruido["Ia"] + np.random.default_rng(3).normal(0, 50, len(X_ruido))
    extra_ruido = v9._std_recalculada(bloque, X_ruido)
    assert extra_ruido["std_Ia_46"].iloc[-1] != pytest.approx(extra_base["std_Ia_46"].iloc[-1])

    X_offset = X.copy()
    X_offset["Ia"] = X_offset["Ia"] + 7.0
    extra_offset = v9._std_recalculada(bloque, X_offset)
    assert extra_offset["std_Ia_46"].iloc[-1] == pytest.approx(extra_base["std_Ia_46"].iloc[-1])


def test_modo_por_defecto_conjuntos_v6_y_grupos_v6_sin_cambios():
    """D-V3-060: con CONJUNTO_PRINCIPAL=S_RAW (por defecto), V6 produce
    EXACTAMENTE las mismas columnas/listas que antes de este cambio
    (control a)."""
    import config_v3
    assert config_v3.CONJUNTO_PRINCIPAL == "S_RAW", "Esta prueba asume el modo por defecto"
    import v6_ablacion
    assert v6_ablacion.CONJUNTOS_V6 == [
        "S_RAW", "S_ELEC", "S_CORR", "S_BUS", "S_TABS", "S_T1", "S_T2", "S_T3",
        "S_TREL", "S_ELEC_TREL", "S_HIST", "S_CTRL",
    ]
    import v6_importancia
    assert v6_importancia.GRUPOS == {
        "corrientes": ["Ia", "Ib"], "bus": ["VDC", "IDC", "VD"], "termicas": ["T1", "T2", "T3"],
    }


def test_perturbaciones_nivel_cero_usa_metricas_del_modelo_elegido_std46():
    """D-V3-061: en el arbol S_RAW_STD46, el nivel 0 (sin perturbar) de la
    figura de perturbaciones debe ser el desempeño del modelo ELEGIDO sin
    perturbar en el bloque final (v5_resumen_global.csv), no la fila 'S_RAW'
    de v6_ablacion.csv (que ahi es el RF reentrenado SIN amplitud -- el valor
    incorrecto que se usaba antes de D-V3-061, y que producia un falso pico
    en el escenario offset_termico_comun, nivel +5)."""
    from pathlib import Path

    import v11_figuras_tesis as v11

    out_std46 = Path(ROOT) / "outputs" / "v3_std46"
    if not (out_std46 / "tables" / "v5_resumen_global.csv").exists():
        pytest.skip("outputs/v3_std46 no esta generado en este entorno")

    f1_0, far_0 = v11._base_sin_perturbar(out_std46)
    assert f1_0 == pytest.approx(0.9946, abs=5e-4)
    assert far_0 == pytest.approx(0.0186, abs=5e-4)

    ablacion = pd.read_csv(out_std46 / "tables" / "v6_ablacion.csv")
    fila_sin_amplitud = ablacion[(ablacion.bloque == "prueba") & (ablacion.conjunto == "S_RAW")].iloc[0]
    assert f1_0 != pytest.approx(float(fila_sin_amplitud.macro_f1_T3), abs=1e-3)
