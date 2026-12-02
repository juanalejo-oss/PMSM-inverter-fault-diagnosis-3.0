# RESUMEN V10 — Reproducibilidad y cierre (protocolo v3, alcance acordado)

**Rama:** `rev-gm2` · **Fecha:** 2026-12-02 · **Sigue:** `ops/protocolo_v3.md` §11-12 (alcance acotado por el autor, ver D-V3-032).

**Alcance de esta entrega:** entorno, hashes de modelos y datos, `close_f7` dinámico, exportación de tablas a LaTeX (coma decimal), y el tag `entrega-v3`. **No incluye** (por no haber sido pedido en esta instrucción, ver D-V3-032): reescritura de `run_all_v3.py`, reinstalación en entorno limpio con comparación de tolerancia 1e-9, actualización de README/Plan_Maestro/traceability/test_results, reapertura formal de G2-G4, ni **merge a `master`** — el tag se crea sobre `rev-gm2`.

## 1. Entorno

`outputs/v3/ENTORNO.md` + `requirements-lock.txt` (raíz del repositorio, pip freeze completo, generado en el registro original de V0 y verificado sin cambios al cierre de V10):

| Componente | Versión |
|---|---|
| Python | 3.14.4 |
| SO | Windows-11-10.0.26200-SP0 |
| scikit-learn | 1.9.0 |
| pandas | 3.0.3 |
| numpy | 2.4.4 |
| scipy | 1.18.0 |

Semillas documentadas: `RANDOM_STATE=42` (modelos/pipelines, V3-V9); 10 semillas {0..9} (variabilidad algorítmica, V4/V5); semillas 0-29 (permutación V6, perturbaciones estocásticas V9); `np.random.default_rng(42)` (bootstrap por bloques, V5).

## 2. Hashes de modelos y datos

`outputs/v3/tables/v10_manifiesto_resultados.csv`: SHA-256 de los **177 archivos** existentes en `outputs/v3/` al cierre (tablas, figuras, modelos, predicciones, LaTeX, entorno). Los hashes de los 10 modelos congelados (`v4_modelos_hashes.csv`, D-V3-023) y del manifiesto de particiones (D-V3-009) se verificaron sin cambios en cada reevaluación exploratoria de V5 a V9.

## 3. `close_f7` dinámico

`src/close_f7_v3.py` (nuevo; no reemplaza `src/close_f7.py`, que documenta el cierre F7 del protocolo original) genera, leyendo **todos los números de los CSV/JSON vigentes de `outputs/v3/`** (sin ninguna cifra ni nombre de modelo escrito a mano):

- `outputs/v3/tables/v10_limitations.csv` — 10 limitaciones (unidad experimental única, autocorrelación, no-estacionariedad de F0, fallo de P2 fuera de calibración, recall de detectores, sensibilidad a perturbaciones térmicas, retención sin variables térmicas, confusión clase=sesión, ausencia de transiciones etiquetadas, submuestreo de S_FASE), cada una con su evidencia y efecto sobre las conclusiones.
- `outputs/v3/tables/v10_objective_evidence_map.csv` — mapa OE1-OE3, con el modelo elegido, su hash y sus métricas principales insertados dinámicamente (no copiados a mano).

## 4. Exportación LaTeX

`src/v10_cierre.py` → `outputs/v3/latex/*.tex` (booktabs, **coma decimal**, 3 decimales, generado sin `pandas.to_latex()` por falta de `jinja2` en este entorno, mismo criterio que `src/export_latex.py`):

| Tabla | Filas |
|---|---:|
| `v4_modelos_hashes` | 10 |
| `v5_resumen_global` | 14 |
| `v5_metricas_t1` | 14 |
| `v6_ablacion` | 36 |
| `v7_comparacion_T1` | 20 |
| `v8_politicas` | 8 |
| `v9_perturbaciones` | 186 |

## 5. Pruebas y registro

```
55 passed
```

Sin pruebas nuevas (consolidación de resultados ya calculados; ningún script de V10 introduce una métrica nueva). `ops/decision_log.md`: **D-V3-032** (alcance de V10 acotado, sin merge a master). Ningún modelo ni dato congelado se modificó.

## 6. Tag de entrega

`entrega-v3`, creado sobre el commit de este cierre en `rev-gm2`. SHA del commit y del tag: ver salida de `git tag -v entrega-v3` / `git log -1`.
