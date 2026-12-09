# *Chromolaena odorata* habitat suitability across India

Statistical Ecology Assignment I, TISS. A national presence–background species distribution study using WorldClim climate, elevation and Sentinel-2 NDVI on a **30 arc-second** grid (approximately 1 km).

[Explore the results](notebooks/india_analysis.ipynb) · [Assignment checklist](assignment.md) · [Reproduce the study](docs/WORKFLOW.md) · [Report plan](docs/REPORT_PLAN.md) · [Report PDF](docs/report/latex/main.pdf)

## Start here

```bash
uv sync --locked --extra model --extra notebooks
```

Open [india_analysis.ipynb](notebooks/india_analysis.ipynb) in Cursor or VS Code, select the project's `.venv` Python kernel, and run its short cells. It reads the completed national tables and figures without refitting the model or rewriting outputs. Python and Jupyter extension recommendations are included in `.vscode/extensions.json`.

For pip, install [requirements.txt](requirements.txt) in a Python 3.11 virtual environment. Earth Engine access is optional and needed only to acquire NDVI again.

## Study and inputs

| Input | Location | Details |
| :--- | :--- | :--- |
| Occurrences | `data/raw/occurrences/` | Supplied workbook; 1,443 focal records, 1,303 distinct coordinate pairs. |
| National boundaries | `data/raw/boundaries/` | Survey of India outline and state boundaries. |
| BIO1–BIO19 and elevation | `data/raw/predictors_india/` | WorldClim 2.1 climate (1970–2000) and SRTM-derived elevation, 30 arc-seconds. |
| Sentinel-2 source exports | `data/raw/ndvi/` | India-wide annual 2025 NDVI and October–December sensitivity composite. |
| Aligned NDVI and provenance | `data/processed/predictors_india/` | Boundary-masked national rasters, clear-granule counts and processing records. |
| Grid and source inventories | `data/raw/national/` | EPSG:4326 reference grid, geographic review and environmental inventory. |

The national grid has **3,641 rows × 3,509 columns**. Angular cells are not equal-area squares. Climate is used at its published 30 arc-second resolution; NDVI is evaluated at that requested scale in Earth Engine. This NDVI processing does not explicitly average every native 10 m pixel. See [NDVI methods](docs/NDVI_METHOD.md).

After coordinate, boundary, coverage and cell-duplication checks, **1,232 presence cells** enter the model. The retained predictors are **NDVI, elevation, BIO12, BIO15, BIO4, BIO2 and BIO14**. Annual NDVI is the main input; October–December is a sensitivity analysis.

## Saved results

| Measure | National result |
| :--- | ---: |
| Training presences / random-test presences | 924 / 308 |
| Training AUC | 0.8985 |
| Random-test AUC | 0.9065 |
| Five-region spatial CV AUC vs India background, mean ± SD | 0.8357 ± 0.1015 |
| Spatial CV AUC within held-out regions, mean ± SD | 0.7634 ± 0.1943 |
| Spatial CV omission at the training T10 threshold, mean | 42.73% |

Sources: [MaxEnt results](outputs/india/maxent/maxentResults.csv) and [spatial CV summary](outputs/india/spatial_validation/spatial_cv_summary.json). These are saved run results, not new runs performed during repository cleanup.

Random-test AUC measures ranking near sampled environments; spatial validation exposes weaker transfer between regions. Background cells are not confirmed absences. Suitability does not establish occupancy or inevitable invasion.

The model is a **Python MaxEnt implementation using elapid feature/regularisation tools and a custom penalised MaxEnt objective**, with Java-style output files. It is not a Java MaxEnt run or a call to `elapid.MaxentModel`. The contribution percentages are approximations; report the implementation and interpretation accurately.

## Repository layout

```text
assignment.md                  required tasks and submission checklist
notebooks/india_analysis.ipynb  short cells for national results and figures
config/analysis.json           national variable-screening settings
scripts/                       existing national processing/modelling scripts
  earth_engine_ndvi_export.js  annual/seasonal NDVI export recipe
  prepare_india_ndvi.py        align and mask NDVI exports
  india_select_variables.py   correlation screening and variable inventory
  maxent_java_style.py        national model and Java-style diagnostics
  india_spatial_validation.py buffered five-region cross-validation
  india_report_figures.py     preparation figures and outcomes ZIP
  india_report_plots.py       national report figures and tables
  india_extra_analyses.py     survey priority and environmental novelty
  download_india_ndvi.py      optional authenticated seasonal download
data/raw/                     original national inputs
data/processed/               aligned national NDVI and provenance
outputs/india/                main results and sensitivity analysis
docs/                         assignment PDF, workflow, methods and report
```

The existing national analysis scripts are retained because they produced the completed results. The notebook provides a readable way to examine them. The modelling script defaults to India and the seven retained national predictors. `config/analysis.json` controls variable screening; model and spatial-validation settings are explicit in the [reproduction commands](docs/WORKFLOW.md).

National inputs, aligned layers, result tables, maps, coefficients, report source and PDF are tracked. Large `.asc` grids, generated ZIPs, download caches and `submission/` remain local. Regenerate grids and the outcomes ZIP with the documented workflow. Previous regional runs and intermediate setup artifacts are removed from the current repository; existing Git history is preserved.

## Report

The current [PDF](docs/report/latex/main.pdf) and [LaTeX source](docs/report/latex/main.tex) use the latest existing report revision, with one canonical filename each. The [Word document](docs/report/Shreyit_m2024bsass027_Chromolaena_odorata.docx) and [reference notes](docs/report/references.md) are retained. See [report notes](docs/report/README.md) for build details.

The supplied [assignment](docs/assignment_brief.pdf) requires a student-authored report of approximately 2,500–3,000 words, Times New Roman 12 pt, cited figures/tables/data, and a ZIP of model outcomes. Confirm those requirements before submission using [assignment.md](assignment.md).
