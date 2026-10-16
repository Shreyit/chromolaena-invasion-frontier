# Data inventory

The supplied XLSX and assignment remain in the repository root. Never overwrite
them. Put downloaded sources in `raw/`, intermediates in `interim/` and validated
modelling inputs in `processed/`. Generated data are ignored by Git.

`manifest.csv` records source-level provenance. Blank acquisition times, hashes,
CRS and resolutions mean **not yet acquired or confirmed**, not completed checks.
Add one row per acquired file. Record resampling parameters, reference raster,
mask and source/output resolution in a processing sidecar when predictors are
aligned. Record workbook CRS and redistribution terms when confirmed.
