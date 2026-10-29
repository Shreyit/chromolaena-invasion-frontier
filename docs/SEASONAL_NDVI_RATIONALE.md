# Odisha seasonal NDVI: active method and rationale

Use **1 October–31 December 2025**, end-exclusive `2026-01-01`. The assignment
permits an annual or seasonal mean. A regional Indian study reports
October–December flowering of *Chromolaena odorata*; this supports a meaningful
late-year window, not a random date choice. Phenology varies regionally, and
flowering does not establish the optimum NDVI window or indicate that an NDVI
pixel identifies this plant. The predictor describes landscape greenness.

The season was fixed before fitting a seasonal model. Processing feasibility
was also a consideration. Do not claim the window was empirically optimised,
that every place shares one dry season, or that a high AUC validates the period.
A mean across multiple granules is more temporally representative than a single
image, but sampling/overlap can still give different acquisitions unequal weight.

## Active downloaded product

`Odisha_S2_mean_NDVI_2025_OctDec_DIRECT_1KM.tif` was generated and downloaded
from `COPERNICUS/S2_SR_HARMONIZED` through the Earth Engine image-download API.
It uses B4/B8, NDVI=(B8-B4)/(B8+B4), a positive denominator, SCL classes 4/5/6,
and at least three valid contributing granules at each output cell. Band 2 is
a granule count, not an independent-date count. The final 30-arc-second grid
matches WorldClim in EPSG:4326 and is masked to the official Odisha boundary.

**The calculation is evaluated at the requested ~1 km scale**, where Earth
Engine selects image-pyramid levels and uses default reprojection behaviour.
It computes a temporal mean of per-granule NDVI evaluations. It is not an
explicit spatial mean of every native-10m NDVI pixel. The source red/NIR bands
are 10 m and SCL is 20 m, but the delivered product is a ~1 km analysis. SCL
masking is evaluated at that scale; a native-pixel clear-area threshold is not
applied. These methodological limits are part of the report/provenance.

Source/date/grid/band/range/mask/quality checks and SHA-256 are recorded. Every
Odisha state-grid cell has finite NDVI with at least three granules (actual
counts 5–160, median 22). That proves data availability, not perfect cloud
removal or correct ecological inference. The temporal mean and requested-grid
processing are reproducible from `scripts/download_direct_seasonal.py`.

## Difference from the old batch pipeline

The earlier annual and 39-tile jobs explicitly computed native-resolution NDVI,
spatially averaged each granule to the final grid, applied a 50% native clear-
area threshold, and then took a temporal mean. This more expensive aggregation
was an additional project choice, not an assignment requirement. Only four of
those tiles covered Odisha, but the active direct product needs none of them.
The old and new products are not identical estimators; preserve that distinction
rather than claiming native-resolution accuracy from a fast coarse-scale run.

The root TIFF and its fitted model are historical provisional results. Its
sensor/year/statistic were never verified. The current notebook refits all
stages using the documented seasonal source, without selecting the source by
held-out AUC. The new held-out AUC is 0.7564 and omission is 46.7%; report both
rather than choosing the older root model because its AUC was slightly higher.

Occurrence CRS/dates and survey effort remain unconfirmed. Climate baseline
1970–2000 differs from satellite year 2025. The final assessed PDF is a separate,
student-written deliverable.

Sources:

- [Lakshmi & Raju (2011), regional Indian flowering observations](https://www.threatenedtaxa.org/JoTT/article/download/603/1050?inline=1).
- [IISc flora entry: wider regional phenology](https://indiaflora-ces.iisc.ac.in/EasternGhats/herbsheet.php?cat=4&id=571).
- [Official Sentinel-2 harmonised surface-reflectance catalogue](https://developers.google.com/earth-engine/datasets/catalog/COPERNICUS_S2_SR_HARMONIZED).
- [Earth Engine scale and image-pyramid behaviour](https://developers.google.com/earth-engine/guides/scale).
- [Resampling versus explicit resolution reduction](https://developers.google.com/earth-engine/guides/resample).
