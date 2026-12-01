"""
V3 PASO 6 - Pruebas de los transformadores de features_v3.py (protocolo_v3.md
Sec. 4).

Ejecucion: python -m pytest tests/test_features_v3.py -v
"""

import os
import sys

import numpy as np
import pandas as pd
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from config_v3 import DATASET_V3_CSV, OUT_V3, METADATA_COLS  # noqa: E402
from features_v3 import (  # noqa: E402
    TempDiffMax, FaseClarke, CausalWindow, filas_validas, CONJUNTOS,
)


@pytest.fixture(scope="module")
def dataset_v3():
    return pd.read_csv(DATASET_V3_CSV)


@pytest.fixture(scope="module")
def manifiesto():
    m = pd.read_csv(os.path.join(OUT_V3, "manifiesto_particiones.csv"))
    m["pliegue"] = m["pliegue"].astype(str)
    return m


def _filas_de(dataset_v3, manifiesto, particion, pliegue, clase=None):
    sel = manifiesto[(manifiesto["particion"] == particion) & (manifiesto["pliegue"] == pliegue)]
    if clase is not None:
        sel = sel[sel["clase"] == clase]
    idx = list(zip(sel["clase"], sel["row_id"]))
    out = dataset_v3.set_index(["FDD", "row_id"]).loc[idx].reset_index()
    # Indice = (FDD, row_id): unico en TODO el dataset (nunca colisiona al
    # concatenar varias clases/particiones), a diferencia de un RangeIndex
    # fresco por llamada (D-V3-015).
    out.index = pd.MultiIndex.from_frame(out[["FDD", "row_id"]])
    return out


def test_alterar_validacion_no_cambia_parametros_ajustados(dataset_v3, manifiesto):
    train_p3 = _filas_de(dataset_v3, manifiesto, "train", "3")
    val_p3 = _filas_de(dataset_v3, manifiesto, "val", "3")

    tdm_antes = TempDiffMax().fit(train_p3)
    t_ref_antes = tdm_antes.t_ref_

    # "Alterar" val artificialmente (copia aparte; nunca se pasa a fit()).
    val_corrupta = val_p3.copy()
    val_corrupta[["T1", "T2", "T3"]] = 999999

    tdm_despues = TempDiffMax().fit(train_p3)  # se ajusta de nuevo SOLO con train, intacto
    assert tdm_despues.t_ref_ == t_ref_antes, (
        "T_ref cambio aunque train no cambio; el ajuste no deberia depender de val/prueba"
    )
    assert tdm_despues.medianas_f0_train_ == tdm_antes.medianas_f0_train_


def test_alterar_filas_futuras_no_cambia_ventana_de_fila_anterior(dataset_v3, manifiesto):
    seg = _filas_de(dataset_v3, manifiesto, "train", "3", clase="F7")
    cw = CausalWindow(L=10).fit(seg)
    out_original = cw.transform(seg)
    fila_temprana_antes = out_original.iloc[50].copy()

    seg_alterado = seg.copy()
    seg_alterado.loc[seg_alterado.index[-1], "Ia"] = 999999  # altera la ULTIMA fila (futura respecto a la 50)
    out_alterado = cw.transform(seg_alterado)
    fila_temprana_despues = out_alterado.iloc[50]

    pd.testing.assert_series_equal(fila_temprana_antes, fila_temprana_despues, check_names=False)


def test_transform_es_identico_en_entrenamiento_e_inferencia(dataset_v3, manifiesto):
    train_p3 = _filas_de(dataset_v3, manifiesto, "train", "3")
    tdm = TempDiffMax().fit(train_p3)

    fila = train_p3.iloc[10]
    esperado = tdm.t_ref_ - min(fila["T1"], fila["T2"], fila["T3"])

    out_insample = tdm.transform(train_p3.iloc[[10]])["Temp_Diff_Max"].iloc[0]
    out_nuevo = tdm.transform(pd.DataFrame([fila]))["Temp_Diff_Max"].iloc[0]

    assert out_insample == pytest.approx(esperado)
    assert out_nuevo == pytest.approx(esperado)
    assert out_insample == pytest.approx(out_nuevo)


def test_ningun_metadato_es_predictor_salvo_t_s_en_s_ctrl(dataset_v3):
    metadatos_sin_t_s = [c for c in METADATA_COLS if c != "t_s"]
    for nombre, factory in CONJUNTOS.items():
        t = factory().fit(dataset_v3)
        if nombre == "S_CTRL":
            assert t.columnas_salida_ == ["t_s"], "S_CTRL debe exponer solo t_s, marcado control negativo"
            continue
        interseccion = set(t.columnas_salida_) & set(metadatos_sin_t_s + ["t_s"])
        assert not interseccion, f"{nombre}: metadato(s) {interseccion} aparecen como predictor"


def test_ventana_no_cruza_discontinuidad_marcada_en_v1(dataset_v3, manifiesto):
    # F6 tiene una discontinuidad conocida en row_id=148 (V1, dt=3.921s).
    seg = _filas_de(dataset_v3, manifiesto, "train", "1", clase="F6")
    assert (seg["row_id"] == 148).any(), "El row_id de la discontinuidad conocida no esta en este segmento"
    cw = CausalWindow(L=10).fit(seg)
    out = cw.transform(seg)
    pos_disc = seg.index[seg["row_id"] == 148][0]
    pos_en_out = seg.index.get_loc(pos_disc)
    # Las primeras L-1 filas DESPUES de la discontinuidad (nuevo sub-segmento)
    # deben quedar invalidas (NaN), igual que al inicio de cualquier segmento.
    validas = filas_validas(out)
    for k in range(0, 9):  # filas pos_en_out .. pos_en_out+8 (9 de las primeras L-1=9)
        assert not validas.iloc[pos_en_out + k], (
            f"La fila {k} tras la discontinuidad no deberia tener ventana valida todavia (L=10)"
        )


def test_ventana_no_cruza_limite_de_particion(dataset_v3, manifiesto):
    train_p1 = _filas_de(dataset_v3, manifiesto, "train", "1", clase="F0")
    val_p1 = _filas_de(dataset_v3, manifiesto, "val", "1", clase="F0")
    cw = CausalWindow(L=10).fit(train_p1)

    out_val_solo = cw.transform(val_p1)
    primera_fila_val_valida = filas_validas(out_val_solo).iloc[9]  # fila L-1=9 ya deberia ser valida
    assert bool(primera_fila_val_valida), (
        "La fila 9 de validation deberia tener ventana valida usando solo filas de validation"
    )
    # Si la ventana pudiera cruzar el limite train->val, los valores de la
    # primera fila valida dependerian de datos de train; al transformar
    # SOLO val (sin pasarle train), igual se completa en la fila L-1 porque
    # la ventana se calcula EXCLUSIVAMENTE dentro del segmento recibido.
    assert out_val_solo.iloc[:9].isna().any(axis=1).all(), (
        "Las primeras L-1 filas de validation deben quedar invalidas: "
        "la ventana no debe completarse con filas de train"
    )


# ══════════════════════════════════════════════════════════════════════════
# D-V3-015 - CausalWindow.transform() seguro con varias corridas y/o
# particiones no contiguas en una misma llamada (riesgo corregido a
# solicitud del autor antes de V4, donde se entrena con todas las clases).
# ══════════════════════════════════════════════════════════════════════════

def test_transform_exige_run_id(dataset_v3, manifiesto):
    seg = _filas_de(dataset_v3, manifiesto, "train", "1", clase="F0")
    cw = CausalWindow(L=10).fit(seg)
    with pytest.raises(ValueError):
        cw.transform(seg.drop(columns=["run_id"]))


def test_ventana_no_mezcla_corridas_distintas(dataset_v3, manifiesto):
    tramos = {cls: _filas_de(dataset_v3, manifiesto, "train", "1", clase=cls) for cls in ["F0", "F1", "F2"]}
    combinado = pd.concat(tramos.values()).sample(frac=1.0, random_state=0)  # mezclado deliberadamente

    cw = CausalWindow(L=10).fit(combinado)
    out_combinado = cw.transform(combinado)

    for cls, seg in tramos.items():
        out_cls_desde_combinado = out_combinado.loc[seg.index]
        out_cls_solo = cw.transform(seg)
        pd.testing.assert_frame_equal(
            out_cls_desde_combinado.sort_index(), out_cls_solo.sort_index(),
            check_like=False,
        )


def test_ventana_no_cruza_brecha_train_val_misma_corrida(dataset_v3, manifiesto):
    train_p1 = _filas_de(dataset_v3, manifiesto, "train", "1", clase="F0")
    val_p1 = _filas_de(dataset_v3, manifiesto, "val", "1", clase="F0")
    combinado = pd.concat([train_p1, val_p1])  # misma corrida, NO contiguos (falta la brecha G)

    cw = CausalWindow(L=10).fit(combinado)
    out = cw.transform(combinado)
    out_val = out.loc[val_p1.index]

    # Las primeras L-1 filas de val deben seguir invalidas AUNQUE train venga
    # justo antes en la misma llamada: el salto de row_id debe detectarse.
    assert out_val.iloc[:9].isna().any(axis=1).all(), (
        "La ventana cruzo la brecha train->val de la misma corrida (deberian "
        "quedar invalidas las primeras L-1 filas de val)"
    )
    assert bool(filas_validas(out_val).iloc[9]), (
        "La fila L-1=9 de val deberia volverse valida usando solo filas de val"
    )


def test_ventana_combinada_igual_a_corrida_por_corrida_y_particion(dataset_v3, manifiesto):
    piezas = []
    for cls in ["F0", "F1", "F2"]:
        for particion in ["train", "val"]:
            piezas.append(_filas_de(dataset_v3, manifiesto, particion, "1", clase=cls))
    combinado = pd.concat(piezas).sample(frac=1.0, random_state=1)  # orden arbitrario

    cw = CausalWindow(L=5).fit(combinado)
    out_combinado = cw.transform(combinado)

    for seg in piezas:
        out_seg_individual = cw.transform(seg)
        out_seg_desde_combinado = out_combinado.loc[seg.index]
        pd.testing.assert_frame_equal(
            out_seg_desde_combinado.sort_index(), out_seg_individual.sort_index(),
        )
