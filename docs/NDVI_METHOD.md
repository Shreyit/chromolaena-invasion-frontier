# India NDVI inputs

The main predictor is **mean Sentinel-2 NDVI for January–December 2025**.
October–December 2025 is retained as a separate sensitivity analysis. Annual
compositing provides a common year across India's different seasonal regimes;
the seasonal result checks how the greenness window affects the model.

Both products use `COPERNICUS/S2_SR_HARMONIZED`, B8/B4 NDVI,
Cloud Score+ `cs_cdf >= 0.6`, temporal mean and at least three contributing clear
granules per cell. The output grid is EPSG:4326 at 30 arc-seconds, aligned to
the national WorldClim grid. Counts are contributing granules, not necessarily
independent observation dates.

Earth Engine evaluates NDVI at the requested scale with provider pyramid
selection; this workflow does not explicitly aggregate all native 10 m pixels.
The grid therefore must not be described as native-10m detail retained at 1 km.

The existing export recipe is [earth_engine_ndvi_export.js](../scripts/earth_engine_ndvi_export.js).
It uses annual dates by default. For the seasonal export, change the start date
to `2025-10-01` and the description/filename to
`India_S2_mean_NDVI_2025_OctDec_DIRECT_1KM`. The end date `2026-01-01` is exclusive.

The raw exports remain unchanged in `data/raw/ndvi/`.
`prepare_india_ndvi.py` crops the empty extra column, applies the India boundary,
checks counts and NDVI range, and writes aligned two-band rasters and provenance
under `data/processed/predictors_india/`.

Read those provenance files for source and output hashes, dates, grid,
processing details and coverage. Climate represents 1970–2000; NDVI represents
2025, and survey dates are unavailable. Keep that temporal mismatch explicit
when interpreting associations or potential invasion risk.
