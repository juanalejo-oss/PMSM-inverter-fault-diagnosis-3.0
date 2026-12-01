# Detectores de una clase — entradas, parámetros y ecuaciones (protocolo v3 §5.4, §6.2)

**Código:** `src/v4_detectores.py` (ajuste y umbral, V4), `src/v7_detectores.py` (evaluación, V7). Modelos congelados: `outputs/v3/models/{IsolationForest,OneClassSVM,PCA_monitoring}.joblib` (D-V3-020/023). Ningún detector usa ninguna etiqueta F1–F8 para fijar ningún parámetro — se ajustan y calibran **solo con F0**.

## Entradas y escalador (los 3 detectores)

- **Entradas:** S_RAW, las 8 señales (`Ia, Ib, VDC, IDC, T1, T2, T3, VD`), sin derivadas.
- **Escalador:** `StandardScaler`, ajustado **solo con F0 del entrenamiento del pliegue 3** (`f0_train`). Se aplica igual a F0 de calibración (validación-pliegue3) y a cualquier otro bloque evaluado.
- **Ajuste del modelo:** solo con F0 de `f0_train` (escalado). **Calibración del umbral:** solo con F0 de la validación del pliegue 3 (escalado con el mismo escalador), regla de umbral empírico única (§6.2, `v4_detectores.py::umbral_empirico`): con N0 = número de muestras F0 en calibración, m = ⌊0,05·N0⌋, t = el menor valor tal que #{s_F0 > t} ≤ m.

## Isolation Forest

- **Parámetros fijos (protocolo §5.4):** `n_estimators=300`, `max_samples="auto"`, `contamination="auto"`, `random_state=42`.
- **Score:** `score = -model.decision_function(X)`. Orientación de `decision_function` en scikit-learn: valores **más altos = más normal**; por eso se invierte el signo para que, como en los otros dos detectores, **score más alto = más anómalo**.
- **Umbral:** t=0,007897233374810853, N0=564, m=28, empates=1 (FAR en calibración=4,96%).

## One-Class SVM

- **Parámetros fijos (protocolo §5.4):** kernel RBF, `gamma="scale"`, `nu=0,05`.
- **Score:** `score = -model.decision_function(X)` (misma orientación que Isolation Forest: `decision_function` de OCSVM da signo positivo al lado "normal" del hiperplano; se invierte para score=más alto=más anómalo).
- **Aclaración (pedida explícitamente):** `nu=0,05` es un hiperparámetro de **entrenamiento** del SVM (cota superior de la fracción de vectores de soporte/errores de margen en el ajuste con F0-train) — **no impone ni garantiza la FAR de prueba**. La FAR real que se reporta en desarrollo y en prueba viene de aplicar el umbral empírico (calibrado por separado, en F0 de validación-pliegue3) a los scores de esos bloques, no del valor de `nu`. En calibración ambas cifras coinciden por construcción (FAR_calibración=4,96%, igual que Isolation Forest, porque ambos se calibran con la misma regla sobre la misma población F0), pero en prueba la FAR observada (`v7_comparacion_T1.csv`) difiere de 5% y de `nu`.
- **Umbral:** t=0,4772354382897328, N0=564, m=28, empates=1 (FAR en calibración=4,96%).

## PCA (T², Q)

- **Número de componentes:** mínimo de componentes tal que la varianza acumulada en F0-train ≥ 90% (protocolo §5.4) → **7 componentes**, que de hecho acumulan **97,02%** de varianza explicada en F0-train (el criterio de corte es "≥90%", no "lo más cercano a 90%"; con 7 componentes ya se superan ambos).
- **Ecuaciones:**
  - `t = PCA.transform(X)` (proyección en el espacio de componentes retenidos); `λᵢ` = `PCA.explained_variance_` (varianza de cada componente, en F0-train).
  - **T² (estadístico de Hotelling):** `T² = Σᵢ tᵢ² / λᵢ`.
  - **Q (SPE, error de reconstrucción):** `z = PCA.inverse_transform(t)`; `Q = ‖X_escalado − z‖²` (suma de cuadrados).
  - **Score conjunto (vigente en v3):** `score = max(T²/T²_ref, Q/Q_ref)`, con `T²_ref` y `Q_ref` = **percentil 95 de T²/Q en F0-train** (no en calibración): `T²_ref=21,95003450556369`, `Q_ref=1,00545441264758`.
- **Umbral (sobre el score conjunto, calibrado en F0 de validación-pliegue3):** t=1,4412430851644003, N0=564, m=28, empates=1 (FAR en calibración=4,96%).

### Versión anterior de PCA (dos límites con OR) — SOLO referencia histórica

La versión de F5/REV-GM (D-REVGM-002, `outputs/tables/f5_pca_limits.csv`) combinaba **dos límites fijos independientes** (cada uno al percentil 95 de T²/SPE en F0-train por separado) con una regla **OR**: `T² > T²_limit` **o** `Q > SPE_limit` → anomalía. `T²_limit=21,3915`, `SPE_limit=1,0898` (valores cercanos, pero no idénticos, a `T²_ref`/`Q_ref` de v3 — misma idea, distinta muestra de ajuste de PCA y distinto año de la ingesta).

**FAR conjunta real de esa regla, aplicada al modelo PCA ya congelado en v3 y evaluada en F0 de calibración (validación-pliegue3, N0=564, `v7_pca_referencia_historica.csv`):**

| Regla | FAR en calibración |
|---|---:|
| Solo T² > T²_limit | 4,96% |
| Solo Q > SPE_limit | 9,04% |
| **OR (T² > T²_limit o Q > SPE_limit)** — regla histórica | **13,48%** |
| **max(T²/T²_ref, Q/Q_ref) > t** — regla vigente en v3 (umbral único) | **4,96%** |

Cada límite por separado se calibró para ≈5% de FAR, pero al combinarlos con OR la FAR conjunta real es **13,48%**, muy por encima del objetivo de 5% del protocolo — la razón aritmética es que la unión de dos eventos de ~5% de probabilidad cada uno, sin ser mutuamente excluyentes, no vale 5%. Esto no implica que la versión anterior estuviera "mal" para su propio protocolo (F5/REV-GM no exigía una FAR conjunta de 5%); se reporta únicamente como referencia histórica y como motivación documentada de por qué v3 usa un score único con un solo umbral empírico, en vez de dos límites combinados con OR.

## Resultados — ver `outputs/v3/tables/v7_detectores.csv` (por clase/familia) y `v7_comparacion_T1.csv` (comparación con los modelos supervisados).
