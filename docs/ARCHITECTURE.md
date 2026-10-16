# Architecture

The project models a single species using presence records and environmental
predictors. The observation workbook is not a community abundance matrix;
`No of Indi` is preserved as provenance, not used as a MaxEnt response or weight.

```mermaid
flowchart TD
    C[Versioned YAML configuration] --> A[Occurrence audit]
    W[Immutable supplied workbook] --> A
    A --> O[Flagged rows and candidate occurrences]
    B[Study boundary and accessible region] --> G[Reference grid and shared mask]
    P[WorldClim native 30 arc-second BIO1–BIO19] --> G
    E[Elevation and Earth Engine NDVI export] --> G
    G --> V[Raster validation]
    O --> S[Cell filtering and predictor extraction]
    V --> S
    S --> F[Spatial folds and background samples]
    F --> M[elapid tuning inside training folds]
    M --> H[Held-out evaluation]
    H --> R[Suitability maps, curves and refit importance]
    R --> Q[QGIS inspection and student interpretation]
```

## Implemented now

| Component | Responsibility |
| :--- | :--- |
| `occurrence.py` | Read CSV/XLSX, filter species, flag invalid coordinates and duplicates, preserve original rows and identifiers. |
| `cli.py` | Run the audit, save input hashes, configuration, versions, and outputs in a new run directory; invoke raster checks. |
| `raster_validation.py` | Check single-band EPSG:4326 rasters at 30 arc-seconds, matching shape, affine transform, valid-cell masks, and finite values using windows. |
| `config/` | Record proposed spatial and modelling decisions; `null` means unresolved. |
| `notebooks/01_occurrence_audit.ipynb` | Inspect the actual workbook using reusable code, with unexecuted analysis cells. |

## Subsequent modules

Add these modules with their implementations rather than empty functions:

| Module | Required contract |
| :--- | :--- |
| `predictors.py` | Clip to an explicit reference grid, resample according to data type, build shared masks, inventory sources and transformations. |
| `sampling.py` | Extract complete predictor rows; consolidate presences by grid cell; sample reproducible background from an explicit accessible-region mask; save spatial fold IDs. |
| `modelling.py` | Verify installed `elapid.MaxentModel` API; explicitly choose solver, features, regularisation, clamping, output transform, and seed. |
| `evaluation.py` | Tune within training partitions; evaluate independent spatial folds; save AUC, training-derived omission thresholds and fold variability. |
| `mapping.py` | Predict in raster windows, preserve reference transform and mask, export maps, response curves, refit importance, and uncertainty notes. |

## Data contracts

- `data/raw/`: immutable downloaded inputs. The supplied workbook and assignment
  remain at their original root paths; do not move or rewrite them.
- `data/interim/`: occurrence audit runs and intermediate rasters. Candidate
  coordinates are not validated presences, even after duplicate removal.
- `data/processed/`: inputs that passed CRS, boundary, grid, mask and completeness
  checks. Use one record per presence cell unless a documented design says otherwise.
- `outputs/`: run-specific maps, metrics, curves and models, named by run ID.
- `logs/`: processing and GIS activity records. Each model run must copy its
  resolved configuration, package versions, source hashes, seeds and Git revision.
- `references/`: citation and input-provenance inventories. Track metadata in Git;
  keep large rasters and generated artifacts outside normal Git history.

## Tools and environment

The base environment contains NumPy, pandas, openpyxl and PyYAML for the audit.
Install rasterio, geopandas, shapely and pyproj through the `geo` extra when
preparing predictors. The `model` extra adds elapid and scikit-learn. Optional
notebook tools (ipykernel and matplotlib) are separate. Use Cursor or VS Code
with the Python and Jupyter extensions to open `.ipynb` files, selecting the
project's `.venv` interpreter as the kernel. statsmodels and alternative
algorithms can be added when an analysis needs them; scikit-bio, PyMC and
community-ecology packages are outside the initial scope.

QGIS is a separate desktop application. QGIS MCP is an optional integration,
not a pip dependency or a working connection supplied by this repository. Its
future role is layer inspection, GIS operations and review exports. Record the
plugin/server version and each material operation; scientific choices stay in
reviewable configuration. Earth Engine similarly requires a separately
authenticated project and an explicit composite recipe; no account setup or
download is performed by the audit.

`elapid` is a Python MaxEnt implementation. Its solver and regularisation can
produce different results from Java MaxEnt or R maxnet. The first model will
explicitly use the scikit-learn solver (`use_sklearn=True`, after inspecting the
installed API). glmnet is optional and is not installed by this setup.
See the [elapid installation guide](https://earth-chris.github.io/elapid/install/).
Java-specific percentage contributions are not automatically available: implement
and label held-out permutation importance and refit jackknife comparisons.
