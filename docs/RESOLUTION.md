# The 30 arc-second grid

Use **native WorldClim 2.1 BIO1–BIO19 at 30 arc-seconds** as the climate source.
This is the assignment's required resolution and the finest resolution offered
on the [WorldClim 2.1 download page](https://www.worldclim.org/data/worldclim21.html).
The climate baseline is 1970–2000. Native here means the published product grid;
WorldClim itself is an interpolated climate surface, not measurements at each cell.

Thirty arc-seconds is an angular interval, not 30 metres or 30 seconds of time:

```text
30 / 3600 degrees = 1 / 120 degree = 0.008333333333333333 degrees
```

It is approximately 0.93 km north–south at the equator; east–west spacing varies
with latitude. It is reasonable to describe this as an approximately 1 km grid,
but not as identical 1 km squares throughout India.

## Grid and source policy

1. Download the `wc2.1_30s_bio.zip` product linked from WorldClim. Keep the archive
   and extracted sources unchanged; record acquisition time, SHA-256, metadata,
   units and source resolution in `data/manifest.csv`.
2. After choosing the boundary, clip BIO1 on its existing grid. Use that raster
   as the template and inherit its CRS, transform, cell origin and snapped extent.
   Do not independently compute a new origin for every predictor.
3. Preserve climate cells when possible. Aggregate finer elevation and NDVI to
   the reference cells with an average over valid pixels. Record coverage fractions;
   do not let a small number of clear NDVI pixels silently represent an entire cell.
4. Use nearest-neighbour when reprojecting categorical masks. Continuous layers
   needing interpolation can use bilinear resampling; choose the method by data type.
5. Apply a shared study-boundary/valid-data mask across selected predictors, and
   retain a coverage summary explaining where data were lost. All outputs must
   agree on CRS, resolution, origin, shape, extent and effective valid-cell mask.

## If only coarser climate is available

The configuration includes an explicit fallback, disabled by default because the
native 30 arc-second WorldClim product is available. Before using coarser input,
record the reason, source resolution and product version, and set
`climate.resampling.allow_coarser_source: true` in a run-specific config with a
non-empty justification. The alignment stage must then use bilinear resampling
onto the same reference grid and save both source and output resolutions.
The alignment and fallback cells will be added to the notebook when predictor
processing begins.

Upsampling produces smaller output cells; it does **not** recover finer climate
information or improve measured spatial accuracy. Label a fallback as
“coarser climate resampled to a 30 arc-second grid,” and treat it as a deviation
from the assignment's native-resolution input requirement. Compare it with native
30 arc-second climate before claiming a final result. Do not make the national
model 10 m merely because Sentinel-2 has 10 m bands. A future finer-scale analysis
requires suitable predictors, accurate occurrences and independent validation.

See [rasterio's resampling guide](https://rasterio.readthedocs.io/en/stable/topics/resampling.html)
for interpolation choices and [the Sentinel-2 catalog](https://developers.google.com/earth-engine/datasets/catalog/COPERNICUS_S2_SR_HARMONIZED)
for B4/B8 band resolution and cloud-mask considerations. Dates, masks and
minimum valid observations must be resolved before creating the NDVI composite.
