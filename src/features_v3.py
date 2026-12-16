"""
V3 - Transformadores de variables, compatibles con scikit-learn (fit/
transform), para los 14 conjuntos de la tabla 4.2 del protocolo_v3.md.

Regla general (protocolo Sec. 4, 4.2): todo transformador con parametros se
ajusta (.fit) SOLO con el entrenamiento del pliegue correspondiente, y se
aplica (.transform) igual a validation/prueba. Los transformadores sin
parametros (derivadas fila a fila, o estadisticos de ventana causal, que no
usan ninguna referencia externa) no dependen de que particion se les pase;
aun asi exponen fit/transform por uniformidad de interfaz.

IMPORTANTE (hallazgo D-V3-008, V2): Ia e Ib muestran una ACF periodica con
periodo ~46 muestras, compatible con aliasing de la frecuencia electrica
real del motor (muestreo efectivo ~9,9 Hz, ver V1). Esto no cambia ninguna
formula de este archivo, pero sí como deben LEERSE sus salidas:
  - S_WIN_L (CausalWindow): sus 4 estadisticos por canal son una ENVOLVENTE
    LENTA muestreada de la senal, NO un valor eficaz (RMS) ni una
    reconstruccion de la forma de onda real de Ia/Ib. Con L<=20 y una
    periodicidad real mucho mas rapida que la frecuencia de muestreo, la
    ventana no puede resolver un ciclo completo de esa periodicidad.
  - S_FASE (FaseClarke): Ic_est, i_alpha e i_beta se calculan sobre muestras
    SECUENCIALES Y SUBMUESTREADAS de Ia/Ib (no simultaneas: un solo ADC
    multiplexado, ver code/dataAcq.cpp). No representan la corriente
    instantanea real de la fase C ni una forma de onda trifasica fiel.
Ver docs/variables_v3.md y ops/decision_log.md (D-V3-01x) para el detalle.
"""

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin

PRED_COLS = ["Ia", "Ib", "VDC", "IDC", "T1", "T2", "T3", "VD"]
THERMAL_COLS = ["T1", "T2", "T3"]
ELECTRICAL_COLS = ["Ia", "Ib"]
BUS_COLS = ["VDC", "IDC", "VD"]
CLASE_COL = "FDD"
DISCONT_COL = "discontinuidad"


class SelectColumns(BaseEstimator, TransformerMixin):
    """Sin parametros: selecciona columnas ya existentes (S_RAW, S_ELEC,
    S_CORR, S_BUS, S_TABS, S_T1/S_T2/S_T3). fit() no ajusta nada con train,
    solo registra metadatos (lista/orden de columnas, unidades)."""

    def __init__(self, columnas):
        self.columnas = list(columnas)

    def fit(self, X, y=None):
        self.columnas_entrada_ = list(X.columns)
        self.columnas_salida_ = list(self.columnas)
        self.unidades_ = {c: "cuentas ADC" for c in self.columnas}
        return self

    def transform(self, X):
        return X[self.columnas].copy()


class TRel(BaseEstimator, TransformerMixin):
    """S_TREL: T1-T2, T1-T3, T2-T3, max(T)-min(T). Sin nivel absoluto. Son
    diferencias fila a fila; no requieren ningun ajuste con train."""

    def fit(self, X, y=None):
        self.columnas_salida_ = ["T1_menos_T2", "T1_menos_T3", "T2_menos_T3", "rango_T"]
        self.unidades_ = {c: "cuentas ADC (diferencia)" for c in self.columnas_salida_}
        return self

    def transform(self, X):
        out = pd.DataFrame(index=X.index)
        out["T1_menos_T2"] = X["T1"] - X["T2"]
        out["T1_menos_T3"] = X["T1"] - X["T3"]
        out["T2_menos_T3"] = X["T2"] - X["T3"]
        out["rango_T"] = X[THERMAL_COLS].max(axis=1) - X[THERMAL_COLS].min(axis=1)
        return out


class ElecTRel(BaseEstimator, TransformerMixin):
    """S_ELEC_TREL = S_ELEC + S_TREL."""

    def fit(self, X, y=None):
        self._sel = SelectColumns(["Ia", "Ib", "VDC", "IDC", "VD"]).fit(X)
        self._trel = TRel().fit(X)
        self.columnas_salida_ = self._sel.columnas_salida_ + self._trel.columnas_salida_
        return self

    def transform(self, X):
        return pd.concat([self._sel.transform(X), self._trel.transform(X)], axis=1)


class TempDiffMax(BaseEstimator, TransformerMixin):
    """S_HIST (solo referencia historica) = S_RAW + Temp_Diff_Max.

    Ecuacion (protocolo v3 Sec. 4): T_ref = maximo de las medianas de
    T1, T2 y T3 en F0 del ENTRENAMIENTO (del pliegue correspondiente);
    Temp_Diff_Max = T_ref - min(T1, T2, T3), en cuentas ADC.

    Verificacion de signo: el sensor NTC es INVERSO (D-F2-002/docs/
    diccionario_datos.md): a mayor temperatura real, MENOR cuenta ADC. Por
    tanto min(T1,T2,T3) selecciona el sensor MAS CALIENTE en cada fila, y
    T_ref - min(...) CRECE cuanto mas caliente esta ese sensor respecto a
    la referencia fria de F0-train -- signo consistente con D-F4-005
    (pipeline REV-GM) y con D-F2-006 (confound termico F6-F8)."""

    def fit(self, X, y=None):
        f0 = X[X[CLASE_COL] == "F0"]
        self.medianas_f0_train_ = {c: float(f0[c].median()) for c in THERMAL_COLS}
        self.t_ref_ = max(self.medianas_f0_train_.values())
        self.columnas_salida_ = PRED_COLS + ["Temp_Diff_Max"]
        self.unidades_ = {"Temp_Diff_Max": "cuentas ADC (diferencia respecto a referencia fria de F0-train)"}
        return self

    def transform(self, X):
        out = X[PRED_COLS].copy()
        out["Temp_Diff_Max"] = self.t_ref_ - X[THERMAL_COLS].min(axis=1)
        return out


class ControlNegativo(BaseEstimator, TransformerMixin):
    """S_CTRL: t_s solo. CONTROL NEGATIVO (protocolo v3 Sec. 4.2): nunca
    debe usarse como predictor de un modelo final; si alcanza desempeno
    alto en V6, es evidencia de confusion de sesion, no una senal valida."""

    def fit(self, X, y=None):
        self.columnas_salida_ = ["t_s"]
        self.unidades_ = {"t_s": "segundos desde la primera lectura de la corrida (CONTROL NEGATIVO)"}
        return self

    def transform(self, X):
        return X[["t_s"]].copy()


class FaseClarke(BaseEstimator, TransformerMixin):
    """S_FASE (protocolo v3 Sec. 4.4) = Ia, Ib, VDC, IDC, VD + Ic_est,
    i_alpha, i_beta.

    Ecuaciones: offset_Ia, offset_Ib = mediana de F0 en el ENTRENAMIENTO
    (del pliegue correspondiente); Ia_c = Ia - offset_Ia; Ib_c = Ib -
    offset_Ib; Ic_est = -(Ia_c + Ib_c); i_alpha = Ia_c;
    i_beta = (Ia_c + 2*Ib_c) / sqrt(3).

    SUPUESTOS DECLARADOS (protocolo v3 Sec. 4.4, no verificables con este
    dataset):
      - sistema trifasico de 3 hilos SIN componente de secuencia cero;
      - las 8 lecturas de una misma fila son SECUENCIALES, no simultaneas
        (un solo ADC multiplexado en 8 pines, ver code/dataAcq.cpp).

    ADVERTENCIA ADICIONAL (hallazgo D-V3-008, V2): Ia e Ib muestran una ACF
    periodica (periodo ~46 muestras), compatible con aliasing de la
    frecuencia electrica real del motor (muestreo efectivo ~9,9 Hz). Por
    eso Ic_est, i_alpha e i_beta se calculan sobre muestras secuenciales Y
    SUBMUESTREADAS: NO representan la corriente instantanea real de la
    fase C ni una forma de onda trifasica fiel -- son una reconstruccion
    algebraica a partir de lecturas ya aliasadas de Ia/Ib."""

    def fit(self, X, y=None):
        f0 = X[X[CLASE_COL] == "F0"]
        self.offset_ia_ = float(f0["Ia"].median())
        self.offset_ib_ = float(f0["Ib"].median())
        self.columnas_salida_ = ["Ia", "Ib", "VDC", "IDC", "VD", "Ic_est", "i_alpha", "i_beta"]
        self.unidades_ = {"Ic_est": "cuentas ADC (estimado, no medido)",
                           "i_alpha": "cuentas ADC (Clarke, no medido)",
                           "i_beta": "cuentas ADC (Clarke, no medido)"}
        return self

    def transform(self, X):
        ia_c = X["Ia"] - self.offset_ia_
        ib_c = X["Ib"] - self.offset_ib_
        out = X[["Ia", "Ib", "VDC", "IDC", "VD"]].copy()
        out["Ic_est"] = -(ia_c + ib_c)
        out["i_alpha"] = ia_c
        out["i_beta"] = (ia_c + 2 * ib_c) / np.sqrt(3)
        return out


class CausalWindow(BaseEstimator, TransformerMixin):
    """S_WIN_L (protocolo v3 Sec. 4.3) = S_RAW + por canal: media, desviacion
    estandar, rango (max-min) y diferencia con la lectura anterior, de una
    ventana CAUSAL de longitud L terminando en la fila actual (solo pasado).

    Sin parametros que ajustar con train (no hay referencia externa): fit()
    solo registra nombres/unidades.

    D-V3-015 (correccion de riesgo, 2026-12-01): transform() es seguro para
    CUALQUIER entrada, incluida una que mezcle varias corridas (run_id) o
    varias particiones no contiguas de una misma corrida (p.ej. train+val
    con la brecha G quitada en medio). Exige la columna 'run_id' (lanza
    ValueError si falta: antes, con filas de varias clases a la vez -- el
    caso real de V4 al entrenar con todas las clases juntas -- las ventanas
    podian mezclar corridas distintas, porque row_id reinicia en 1 para
    cada una). Dentro de cada run_id, se abre un sub-segmento nuevo cuando:
      (a) hay un salto en row_id (row_id actual - anterior != 1): indica un
          limite de particion o una brecha (filas intermedias ausentes);
      (b) la fila esta marcada 'discontinuidad' (V1, dt>0,3s dentro de
          row_id contiguos).
    Ninguna ventana cruza ninguno de los dos casos. Las primeras L-1 filas
    de cada sub-segmento quedan en NaN (se descartan aguas abajo, ver
    filas_validas()). El resultado se devuelve reindexado al indice
    ORIGINAL de X, sin importar el orden de entrada.

    ADVERTENCIA (hallazgo D-V3-008, V2): estos estadisticos son una
    ENVOLVENTE LENTA muestreada de Ia/Ib, NO un valor eficaz (RMS) ni una
    reconstruccion de la forma de onda real: con L<=20 y una periodicidad
    real (~46 muestras, aliasada) mas rapida que la ventana, esta no puede
    resolver un ciclo completo de esa periodicidad."""

    def __init__(self, L):
        self.L = L

    def fit(self, X, y=None):
        self.columnas_salida_ = []
        for c in PRED_COLS:
            self.columnas_salida_ += [f"{c}_media_L{self.L}", f"{c}_std_L{self.L}",
                                       f"{c}_rango_L{self.L}", f"{c}_diff_L{self.L}"]
        self.unidades_ = {col: "cuentas ADC (estadistico de ventana causal)" for col in self.columnas_salida_}
        return self

    def transform(self, X):
        if "run_id" not in X.columns:
            raise ValueError(
                "CausalWindow.transform requiere la columna 'run_id' (identifica la "
                "corrida de cada fila); sin ella no se puede garantizar que la ventana "
                "no mezcle corridas distintas (D-V3-015)."
            )
        # Se trabaja sobre un indice posicional propio (0..n-1), sin asumir
        # que X.index sea unico: X puede venir de concatenar varias
        # llamadas anteriores (p.ej. train+val de varias clases en V4), lo
        # que puede producir etiquetas de indice repetidas. Al final se
        # reasignan las etiquetas ORIGINALES de X, en el mismo orden de
        # filas (asignacion posicional, no una busqueda por etiqueta), por
        # lo que duplicados en X.index nunca rompen el resultado.
        Xw = X.reset_index(drop=True)
        piezas = []
        for _, grupo in Xw.groupby("run_id", sort=False):
            g = grupo.sort_values("row_id")
            salto_row_id = g["row_id"].diff().fillna(1) != 1  # limite de particion o brecha
            if DISCONT_COL in g.columns:
                disc = g[DISCONT_COL].astype(bool)
            else:
                disc = pd.Series(False, index=g.index)
            subseg = (salto_row_id | disc).cumsum()

            out_g = pd.DataFrame(index=g.index)
            for c in PRED_COLS:
                gg = g.groupby(subseg)[c]
                out_g[f"{c}_media_L{self.L}"] = gg.transform(lambda s: s.rolling(self.L, min_periods=self.L).mean())
                out_g[f"{c}_std_L{self.L}"] = gg.transform(lambda s: s.rolling(self.L, min_periods=self.L).std())
                out_g[f"{c}_rango_L{self.L}"] = gg.transform(
                    lambda s: s.rolling(self.L, min_periods=self.L).apply(lambda w: w.max() - w.min(), raw=True))
                out_g[f"{c}_diff_L{self.L}"] = gg.transform(lambda s: s.diff())
            # La diferencia con la lectura anterior solo tiene sentido como
            # parte del vector de ventana una vez que el resto de
            # estadisticos ya es valido (misma regla L-1 para las 4
            # columnas del canal).
            for c in PRED_COLS:
                mask_invalido = out_g[f"{c}_media_L{self.L}"].isna()
                out_g.loc[mask_invalido, f"{c}_diff_L{self.L}"] = np.nan
            piezas.append(out_g)
        out = pd.concat(piezas) if piezas else pd.DataFrame(columns=self.columnas_salida_)
        out = out.reindex(Xw.index)  # Xw.index (0..n-1) es siempre unico
        out.index = X.index  # reetiquetado posicional a los indices originales de X
        return out


def filas_validas(df_transformado):
    """True donde NINGUNA columna quedo en NaN (filas con ventana completa)."""
    return ~df_transformado.isna().any(axis=1)


class ConAmplitudStd46(BaseEstimator, TransformerMixin):
    """D-V3-060 (OE3, ablacion V6): columnas base (como SelectColumns) +
    std_Ia_46/std_Ib_46 -- la MISMA desviacion estandar movil causal
    (ddof=1, W=46, por corrida, cortada en saltos de row_id/discontinuidad)
    de columnas_modelo/_lookup_std46 (D-V3-057/059), pegada por
    (FDD,row_id). Sin parametros que ajustar con train (misma logica que
    columnas_modelo): fit() solo registra nombres/unidades. transform()
    exige 'FDD' y 'row_id' en X. Las primeras W_STD46-1 filas de cada
    sub-segmento quedan en NaN en std_Ia_46/std_Ib_46 (ver filas_validas)."""

    def __init__(self, columnas_base):
        self.columnas_base = list(columnas_base)

    def fit(self, X, y=None):
        self.columnas_salida_ = list(self.columnas_base) + [f"std_Ia_{W_STD46}", f"std_Ib_{W_STD46}"]
        self.unidades_ = {c: "cuentas ADC" for c in self.columnas_base}
        self.unidades_[f"std_Ia_{W_STD46}"] = "cuentas ADC (desviacion estandar movil causal, W=46)"
        self.unidades_[f"std_Ib_{W_STD46}"] = "cuentas ADC (desviacion estandar movil causal, W=46)"
        return self

    def transform(self, X):
        lookup = _lookup_std46()
        cols_std = [f"std_Ia_{W_STD46}", f"std_Ib_{W_STD46}"]
        idx = pd.MultiIndex.from_frame(X[["FDD", "row_id"]])
        extra = lookup.loc[idx, cols_std]
        extra.index = X.index
        return pd.concat([X[self.columnas_base].copy(), extra], axis=1)


# ---------------------------------------------------------------------------
# D-V3-059 (OE2): conjunto principal del modelo (config_v3.CONJUNTO_PRINCIPAL)
# ---------------------------------------------------------------------------
W_STD46 = 46
_STD46_LOOKUP = None


def _lookup_std46():
    """DataFrame indexado por (FDD,row_id) con std_Ia_46/std_Ib_46, calculado
    UNA sola vez sobre el dataset COMPLETO (todas las particiones, incluido
    el bloque final: aqui solo se construye la tabla, no se usa para ajustar
    ni evaluar nada) por v22_std_movil.construir_std_lookup (D-V3-057),
    reutilizada sin copiar su logica: desviacion estandar movil CAUSAL
    (ddof=1), ventana W=46, por corrida (run_id), con el sub-segmento
    cortado en saltos de row_id o filas 'discontinuidad'. Import diferido
    (no a nivel de modulo) porque v22_std_movil importa v4_comun, que a su
    vez necesita que manifiesto_particiones.csv ya exista bajo el OUT_V3
    vigente (D-V3-059 PASO 1 primero ejecuta v2_particiones.py)."""
    global _STD46_LOOKUP
    if _STD46_LOOKUP is None:
        import v22_std_movil as _v22
        _STD46_LOOKUP = _v22.construir_std_lookup(_v22.df, [W_STD46])
    return _STD46_LOOKUP


def columnas_modelo(d):
    """Predictores de ENTRADA de los 4 clasificadores supervisados (LR, RF,
    HGB, SVM) del conjunto PRINCIPAL vigente (config_v3.CONJUNTO_PRINCIPAL),
    para un `d` con columnas FDD y row_id (p.ej. la salida de
    v4_comun.filas_de):
      - "S_RAW" (por defecto): d[PRED_COLS], sin cambios.
      - "S_RAW_STD46" (D-V3-059): PRED_COLS + std_Ia_46 + std_Ib_46, pegadas
        por (FDD,row_id) desde `_lookup_std46()`. Las primeras W_STD46-1
        filas de cada sub-segmento (D-V3-057) quedan en NaN; ver
        `columnas_modelo_validas` para la mascara de filas utilizables.
    NO se usa en los metodos de referencia B0-B4 ni en los detectores de una
    clase (IsolationForest, OneClassSVM, PCA): esos siguen con sus propias
    variables, sin cambios, para que sigan siendo identicos entre
    outputs/v3/ y outputs/v3_std46/ (control D-V3-059)."""
    from config_v3 import CONJUNTO_PRINCIPAL
    if CONJUNTO_PRINCIPAL == "S_RAW":
        return d[PRED_COLS]
    assert CONJUNTO_PRINCIPAL == "S_RAW_STD46"
    lookup = _lookup_std46()
    cols_std = [f"std_Ia_{W_STD46}", f"std_Ib_{W_STD46}"]
    idx = pd.MultiIndex.from_frame(d[["FDD", "row_id"]])
    extra = lookup.loc[idx, cols_std]
    extra.index = d.index
    return pd.concat([d[PRED_COLS], extra], axis=1)


def columnas_modelo_validas(d):
    """(columnas_modelo(d), mascara booleana alineada con d.index de filas
    SIN NaN en esas columnas). Con "S_RAW" la mascara es siempre True (los
    predictores base no tienen NaN en el dataset canonico). Con
    "S_RAW_STD46" excluye las filas sin std_Ia_46/std_Ib_46 (D-V3-059)."""
    X = columnas_modelo(d)
    return X, ~X.isna().any(axis=1)


# Conjuntos de variables pre-registrados (protocolo v3 Sec. 4.2), con un
# factory por conjunto (callable sin argumentos que devuelve un transformador
# ya configurado, sin ajustar).
CONJUNTOS = {
    "S_RAW": lambda: SelectColumns(PRED_COLS),
    "S_ELEC": lambda: SelectColumns(["Ia", "Ib", "VDC", "IDC", "VD"]),
    "S_CORR": lambda: SelectColumns(["Ia", "Ib"]),
    "S_BUS": lambda: SelectColumns(["VDC", "IDC", "VD"]),
    "S_TABS": lambda: SelectColumns(THERMAL_COLS),
    "S_T1": lambda: SelectColumns(["T1"]),
    "S_T2": lambda: SelectColumns(["T2"]),
    "S_T3": lambda: SelectColumns(["T3"]),
    "S_TREL": lambda: TRel(),
    "S_ELEC_TREL": lambda: ElecTRel(),
    "S_HIST": lambda: TempDiffMax(),
    "S_CTRL": lambda: ControlNegativo(),
    "S_WIN_5": lambda: CausalWindow(L=5),
    "S_WIN_10": lambda: CausalWindow(L=10),
    "S_WIN_20": lambda: CausalWindow(L=20),
    "S_FASE": lambda: FaseClarke(),
    # D-V3-060 (OE3, ablacion V6, solo con CONJUNTO_PRINCIPAL=S_RAW_STD46):
    # "S_RAW_STD46" es el conjunto completo del modelo principal nuevo
    # (PRED_COLS + std_Ia_46 + std_Ib_46); "S_ELEC_AMPLITUD" es "solo
    # electricas + amplitud" (Ia, Ib, IDC, VDC, VD, std_Ia_46, std_Ib_46).
    "S_RAW_STD46": lambda: ConAmplitudStd46(PRED_COLS),
    "S_ELEC_AMPLITUD": lambda: ConAmplitudStd46(["Ia", "Ib", "IDC", "VDC", "VD"]),
}
