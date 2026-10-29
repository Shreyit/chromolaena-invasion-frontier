# *Chromolaena odorata* habitat suitability in Odisha — MaxEnt

Statistical Ecology Assignment I (TISS, BS Analytics and Sustainability Studies).
Species distribution model for the invasive shrub *Chromolaena odorata* in
Odisha, India, using WorldClim climate, SRTM-derived elevation and Sentinel-2
NDVI with a Python MaxEnt implementation (`elapid`).

## Run it

```bash
uv sync --all-extras          # once: creates .venv from uv.lock
.venv/bin/python scripts/run_notebook.py
```

Or open `notebooks/odisha_assignment.ipynb`, select the `.venv` kernel and
**Run All**. The run writes a folder under `outputs/runs/<run_id>/` with maps,
metrics, tables, saved models, an offline HTML report and the outcomes ZIP.
`data/interim/latest_model_run.json` points to the latest run.

## Layout

```
config/analysis.json        model settings (seed, background, spatial CV, tuning grid)
notebooks/                  the single analysis notebook
scripts/
  run_notebook.py           executes the notebook end to end
  download_direct_seasonal.py   re-downloads the NDVI from Earth Engine
  ndvi_handoff.py           validates the NDVI file against its provenance
docs/
  assignment_brief.pdf      the assignment
  REPORT_PLAN.md            report structure, figures, tables, references
  SEASONAL_NDVI_RATIONALE.md  why October–December
data/raw/                   unchanged inputs (git-ignored)
data/interim, processed/    derived products (git-ignored, regenerated)
outputs/runs/               model outcomes (git-ignored)
```

## Inputs (`data/raw/`)

| Input | Path | Source |
|---|---|---|
| Occurrences | `occurrences/Sample Points_Species_dataset.xlsx` | Supplied with the assignment; WGS84 lat/long |
| Boundaries | `boundaries/india_soi_states.gpkg`, `india_soi_outline.geojson` | Survey of India |
| Climate + elevation | `predictors_india/bio1–19.tif`, `elevation.tif` | WorldClim 2.1, 30 arc-seconds, India-wide |
| NDVI | `ndvi/Odisha_S2_mean_NDVI_2025_OctDec_DIRECT_1KM.tif` + `.provenance.json` | Sentinel-2 L2A via Earth Engine |
| National context | `national/` | India grid, national occurrence review, variable inventory |

The data files are not in git. Keep a copy of `data/raw/` with the project.

### NDVI

- `COPERNICUS/S2_SR_HARMONIZED`, 2025-10-01 to 2025-12-31, temporal mean.
- Cloud mask: Cloud Score+ `cs_cdf` ≥ 0.6; at least 3 clear observations per cell.
- Computed by Earth Engine at the 30-arc-second model grid (aligned to
  WorldClim), not by averaging native 10 m pixels.
- 100% coverage of Odisha. Band 2 counts contributing granules.
- The earlier SCL-masked version is in `data/raw/ndvi/archive_scl_mask_v1/`
  (r = 0.997 with the current file).

Re-download (needs Earth Engine authentication):
`.venv/bin/python scripts/download_direct_seasonal.py`

## Design

- 323 presence cells (one per ~1 km cell) and 10,000 background cells within
  100 km of presences, clipped to Odisha.
- Four geographic regions; the easternmost (30 presences) is held out entirely.
  The other three give nested spatial cross-validation with a 20 km buffer.
- Predictors screened at |r| < 0.8 with an ecological priority order, at most 7:
  ndvi, elevation, bio6, bio12, bio15, bio14, bio3.
- Tuned with a one-standard-error rule → linear features, regularisation 4.

## Results (run `odisha_gee_octdec2025_directgrid_757c0b7c_f3c34e`)

| Metric | Value |
|---|---|
| Held-out AUC | 0.751 (bootstrap 95% CI 0.668–0.824) |
| Nested spatial CV AUC | 0.823 ± 0.067 |
| Training AUC | 0.878 |
| Held-out omission at T10 | 46.7% |
| Most important variable | NDVI |

Suitability is relative habitat suitability, not confirmed occupancy. See the
HTML report's limitations section and `docs/REPORT_PLAN.md`.

The assessed PDF report must be written by the student.
