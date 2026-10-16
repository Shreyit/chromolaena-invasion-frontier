# Research workflow

Run commands from the repository root. Only the occurrence audit and raster
validation are implemented now; the remaining stages are research milestones.

| Stage | Action | Reviewable artifact / gate |
| :--- | :--- | :--- |
| 1. Audit occurrences | Filter the focal label, retain source rows, flag missing, malformed, infinite, out-of-range and (0,0) coordinates; flag exact coordinate duplicates. | `occurrence_audit.csv`, `candidate_occurrences.csv`, `audit.json`, configuration snapshot. |
| 2. Resolve geography | Confirm source CRS and coordinate uncertainty, select India boundary and ecologically justified accessible background; inspect points in QGIS. | Cited boundaries, exclusions with reasons, occurrence map, completed spatial config. |
| 3. Prepare predictors | Acquire native WorldClim 2.1 BIO1–BIO19 at 30 arc-seconds; select elevation; make a cloud/shadow-masked Sentinel-2 mean NDVI composite. | Source inventory, dates, checksums, clipped-layer maps and NDVI coverage counts. |
| 4. Validate grid | Inherit WorldClim alignment; aggregate elevation/NDVI; build common valid mask; inspect coverage and correlation. | Passing raster checks, documented units and retained variables, selection rationale. |
| 5. Build samples | Keep valid presences per model cell; sample background only within accessible region and shared mask; assess observation bias. | Predictor matrix, source IDs, background seed and cell IDs, spatial fold map. |
| 6. Fit and evaluate | Verify installed elapid API, tune features and regularisation within training folds, evaluate held-out spatial folds. | Versioned models, fold-level AUC and omission rates, selected settings and overfitting review. |
| 7. Interpret | Export suitability, response curves, permutation and refit jackknife importance; inspect in QGIS. | Cited maps, diagnostics, limitations and ecological interpretation. |
| 8. Reproduce and submit | Recreate environment, rerun checks, package outcomes; write the assessed report in the student's own language. | Report and ZIP required by the assignment; provenance and reproducibility record. |

## First commands

```bash
uv sync --locked --extra dev --extra notebooks
uv run --locked chromolaena-sdm audit-occurrences --output-dir data/interim/audit-001
uv run --locked pytest
```

Open the project folder in Cursor or VS Code and install the Python
(`ms-python.python`) and Jupyter (`ms-toolsai.jupyter`) extensions. Open
`notebooks/01_occurrence_audit.ipynb` and select the project's `.venv` Python
interpreter using **Select Kernel → Python Environments**. ipykernel in the
`notebooks` extra executes the cells inside the editor.

The notebook performs its audit in memory; it writes nothing until the
explicitly labelled optional export cell.
The CLI audit refuses to overwrite an existing output directory; use a new run
name for subsequent audits. Audit flags can overlap and their counts need not
sum to the exclusion total. Original columns and source-row links are retained.

For prepared raster layers, after installing `geo`:

```bash
uv sync --locked --extra dev --extra geo
uv run --locked chromolaena-sdm validate-rasters data/processed/bio1.tif data/processed/elevation.tif data/processed/ndvi.tif
uv run --locked pytest
```

The validator checks all supplied rasters against the first raster. It checks
alignment and effective masks, not native data provenance, ecological quality,
study-boundary correctness, or completeness of the predictor inventory. Include
every selected predictor and review its manifest as well.

## Spatial evaluation design

Five spatial folds and 10,000 background cells are proposed starting values,
not settled scientific decisions. Define block size in metres using an appropriate
projected CRS, examine spatial dependence, and verify adequate presences and
background in each fold. Separate training and evaluation geographically for
both presences and background. Do not place observations from one raster cell
in different folds.

Tune and learn data-dependent preprocessing and predictor selection inside
training folds. Derive omission thresholds from training presences only. Report
presence-versus-background AUC, omission and variability; background points are
not confirmed absences, so do not interpret these as occupancy accuracy.
Avoid choosing the best candidate on the same held-out data used for the final
performance claim. Save folds so comparisons use the same partitions.

The assignment requests jackknife importance. Refit on each variable alone and
with each variable removed, alongside the complete model, using consistent
partitions and a documented comparison metric. Label this as an elapid refit
jackknife; do not imply it reproduces the Java GUI's gain or contribution output.

Suitability describes environmental association under the fitted model. It does
not establish occupancy, dispersal, invasion timing or inevitable future spread.
The 1970–2000 climate baseline and later NDVI represent different periods;
record the mismatch and observation-date limitations in the final interpretation.
