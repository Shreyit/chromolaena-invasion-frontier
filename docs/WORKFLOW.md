# Reproduce the India analysis

Open [india_analysis.ipynb](../notebooks/india_analysis.ipynb) to inspect the saved
national results. It does not rerun the pipeline. The commands below are for
reproduction and **write to their output directories**; copy current outputs
elsewhere first if you want to compare runs. Run commands from the repository root.

## Environment

```bash
uv sync --locked --extra model --extra notebooks
```

Python 3.11 is recommended. Alternatively install `requirements.txt` with pip in
a Python 3.11 virtual environment. The saved datasets are already included.
Reacquiring NDVI requires Earth Engine authentication and the optional
`earthengine` dependency extra; normal result inspection needs no cloud access.

## Inputs and preprocessing

The source workbook, India boundaries, national climate and elevation are under
`data/raw/`. The annual and seasonal Sentinel-2 source exports are in
`data/raw/ndvi/`. Their export recipe is `scripts/earth_engine_ndvi_export.js`.
Use its January–December dates for the main composite and October–December dates
for sensitivity, changing the export filename as well. The separate optional
Python downloader obtains the seasonal composite only and requires
`--project YOUR_GEE_PROJECT`.

```bash
.venv/bin/python scripts/prepare_india_ndvi.py
.venv/bin/python scripts/india_select_variables.py
```

Preparation crops the source exports to the national reference grid, applies the
India boundary and minimum clear-granule requirement, and records provenance.
Selection uses ecological priority, |Pearson r| < 0.8 and a cap of seven predictors,
with seed/background-size/correlation/cap settings from `config/analysis.json`.
The selected-variable file records the resulting list.

## Main annual-NDVI model and spatial evaluation

```bash
.venv/bin/python scripts/maxent_java_style.py --extent india --variables ndvi elev bio12 bio15 bio04 bio02 bio14 --curves-csv outputs/india/report_figures/data/response_curves.csv
.venv/bin/python scripts/india_spatial_validation.py
```

The model uses 25% random test presences, seed 42, 10,000 background points,
auto features and regularisation multiplier 1. The spatial check holds out each
of five geographic regions with a 20 km buffer. These settings belong to this
national workflow, not the former regional configuration. Inspect random and
spatial results together.

The model uses elapid feature/regularisation utilities and a custom penalised
objective. Java-style filenames do not imply Java-software equivalence.
Approximate contributions, response curves and refit jackknife outputs should be
labelled according to the actual implementation.

## October–December NDVI sensitivity

```bash
.venv/bin/python scripts/maxent_java_style.py --extent india --ndvi data/processed/predictors_india/ndvi_octdec.tif --variables ndvi elev bio12 bio15 bio04 bio02 bio14 --outputdirectory outputs/india/sensitivity_ndvi_octdec/maxent
.venv/bin/python scripts/india_spatial_validation.py --ndvi data/processed/predictors_india/ndvi_octdec.tif --outputdirectory outputs/india/sensitivity_ndvi_octdec/spatial_validation
```

Annual NDVI is the main analysis; the seasonal run checks sensitivity. Keep their
results separate rather than selecting the period by the highest AUC.

## Figures, extra analyses and final outcomes ZIP

```bash
.venv/bin/python scripts/india_report_figures.py
.venv/bin/python scripts/india_report_plots.py
.venv/bin/python scripts/india_extra_analyses.py
```

After all figures and extra analyses are complete, refresh the ZIP so it includes
the full result directory (the first figures command creates an earlier bundle):

```bash
.venv/bin/python -c "import sys; sys.path.insert(0, 'scripts'); from india_report_figures import outcomes_zip; print(outcomes_zip())"
```

The ZIP is `outputs/india/Chromolaena_odorata_India_outcomes.zip`. Large ASCII grids
and ZIPs are ignored by Git; they stay local or can be regenerated. Saved tables,
plots and provenance remain available on GitHub for review without refitting.

See [assignment.md](../assignment.md) for required outputs and
[report notes](report/README.md) for the report files.
