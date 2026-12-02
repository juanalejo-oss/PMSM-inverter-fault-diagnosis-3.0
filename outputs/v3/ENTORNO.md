# Entorno de ejecución — protocolo v3 (V0–V10)

**Registro original (V0):** 2026-12-01 07:42:52 (hora local del equipo del autor), Windows 11 Home Single Language (build 10.0.26200), shell MINGW64/Git Bash sobre Win32.
**Commit de referencia de este cierre (V10):** `82e07f1c682469e60c091504be3573afb2188b0d` (rama `rev-gm2`, estado al cerrar V9).

## Software

| Componente | Versión |
|---|---|
| Python | 3.14.4 |
| Sistema operativo | Windows-11-10.0.26200-SP0 |
| scikit-learn | 1.9.0 |
| pandas | 3.0.3 |
| numpy | 2.4.4 |
| scipy | 1.18.0 |
| matplotlib | 3.11.0 |
| joblib | 1.5.3 |

Lista completa de paquetes instalados (pip freeze): `requirements-lock.txt` (raíz del repositorio, generado en el registro original de V0; sin cambios desde entonces — mismo contenido verificado al cierre de V10).

## Semillas

| Uso | Semilla(s) |
|---|---|
| `RANDOM_STATE` global (modelos, pipelines, V3-V9) | 42 (`src/v4_comun.py::RANDOM_STATE`) |
| Variabilidad algorítmica (10 semillas, V4/V5) | {0, 1, …, 9} |
| Bootstrap por bloques móviles (V5, B=1000) | `np.random.default_rng(42)`, un único generador consumido secuencialmente |
| Importancia por permutación (V6, 30 repeticiones) | {0, 1, …, 29} (una por repetición) |
| Perturbaciones sintéticas estocásticas (V9, 30 realizaciones en ruido gaussiano/relativo) | `SEMILLA_BASE=42`; realización `r` usa semilla `42+r` |

## Dataset y particiones

- Dataset canónico: `data/processed/dataset_v3.csv`.
- Manifiesto de particiones: `outputs/v3/manifiesto_particiones.csv` — hash SHA-256 (sin cambios desde V2, D-V3-009): `5c1ae4bd59af7de0ff4a8f122471fe573157d5d57ed95078a3b652770dfbda60`.
- Hashes de los modelos congelados (D-V3-023): `outputs/v3/tables/v4_modelos_hashes.csv`.
- Manifiesto de hashes de todos los archivos de `outputs/v3/` en el momento del cierre de V10: `outputs/v3/tables/v10_manifiesto_resultados.csv`.

## Reproducción de un script cualquiera

Desde la raíz del repositorio: `python src/v6_ablacion.py` (o el script correspondiente), con `PYTHONPATH` incluyendo `src/` (los scripts del proyecto insertan `src/` en `sys.path` si es necesario, o se ejecutan con working directory = raíz del repo). No existe un único comando `run_all_v3.py` que encadene V1–V9 en esta entrega; cada bloque Vx se ejecuta con sus scripts `src/vX_*.py` propios, documentados en `ops/INSTRUCCIONES_VSCODE.md`.
