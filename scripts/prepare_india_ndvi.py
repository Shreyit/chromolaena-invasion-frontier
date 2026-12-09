"""Finalise the India Sentinel-2 NDVI exports from the Earth Engine Code Editor.

The Drive exports (data/raw/ndvi/India_*.tif) cover the full rectangle around India
and came out one column wider than the WorldClim grid (same origin). This crops them
to the national grid, keeps NDVI only inside the Survey of India boundary where at
least 3 clear granules contributed, labels the bands, compresses, and writes
provenance next to each output in data/processed/predictors_india/.

Run:  .venv/bin/python scripts/prepare_india_ndvi.py
"""
from datetime import datetime, timezone
from pathlib import Path
import hashlib, json

import numpy as np, rasterio, geopandas as gpd
from rasterio.features import geometry_mask

ROOT = Path(__file__).resolve().parents[1]
GRID = json.loads((ROOT / "data/raw/national/india_reference_grid.json").read_text())
BOUNDARY = ROOT / "data/raw/boundaries/india_soi_outline.geojson"
OUT = ROOT / "data/processed/predictors_india"
MIN_GRANULES = 3
PRODUCTS = {
    "ndvi_annual": dict(source="India_S2_mean_NDVI_2025_DIRECT_1KM.tif", start="2025-01-01", end="2026-01-01",
                        label="January–December 2025"),
    "ndvi_octdec": dict(source="India_S2_mean_NDVI_2025_OctDec_DIRECT_1KM.tif", start="2025-10-01",
                        end="2026-01-01", label="October–December 2025"),
}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    height, width = GRID["shape"]
    transform = rasterio.Affine(*GRID["transform"])
    india = gpd.read_file(BOUNDARY).to_crs(4326)
    inside = geometry_mask(india.geometry, out_shape=(height, width), transform=transform, invert=True)

    for name, product in PRODUCTS.items():
        source = ROOT / "data/raw/ndvi" / product["source"]
        with rasterio.open(source) as src:
            assert src.crs.to_epsg() == 4326 and src.count == 2
            assert src.transform.almost_equals(transform), "export origin/resolution differs from the WorldClim grid"
            assert src.height >= height and src.width >= width
            array = src.read(window=((0, height), (0, width))).astype("float32")
            dropped = src.read(window=((0, src.height), (width, src.width)))
        assert not np.any(np.isfinite(dropped) & (dropped != -9999) & (dropped != 0)), "cropped column holds data"

        ndvi, granules = array
        granules_ok = np.isfinite(granules) & (granules != -9999)
        valid = inside & np.isfinite(ndvi) & (ndvi >= -1) & (ndvi <= 1) & granules_ok & (granules >= MIN_GRANULES)
        ndvi = np.where(valid, ndvi, -9999).astype("float32")
        granules = np.where(inside & granules_ok, granules, -9999).astype("float32")

        destination = OUT / f"{name}.tif"
        profile = dict(driver="GTiff", width=width, height=height, count=2, dtype="float32", crs="EPSG:4326",
                       transform=transform, nodata=-9999, compress="deflate", predictor=3, tiled=True)
        with rasterio.open(destination, "w", **profile) as dst:
            dst.write(np.stack([ndvi, granules]))
            dst.set_band_description(1, f"Sentinel-2 temporal mean NDVI {product['label']}, evaluated at 30 arc-seconds")
            dst.set_band_description(2, "Contributing clear granules, not independent dates")
            dst.update_tags(source=str(source.relative_to(ROOT)), study_area="India", minimum_granules=MIN_GRANULES)

        counts = granules[inside & (granules != -9999)]
        provenance = dict(
            product=name, study_area="India", source_file=str(source.relative_to(ROOT)),
            source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
            output_sha256=hashlib.sha256(destination.read_bytes()).hexdigest(),
            exported_with="Earth Engine Code Editor, Export.image.toDrive (crs EPSG:4326, crsTransform = WorldClim grid)",
            collection="COPERNICUS/S2_SR_HARMONIZED", start_date=product["start"], end_date_exclusive=product["end"],
            cloud_mask="GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED cs_cdf >= 0.6", ndvi="(B8 - B4) / (B8 + B4)",
            processing_method="per-granule NDVI evaluated at the requested 30-arcsecond scale, then temporal mean; "
                              "provider pyramid selection; no explicit native-10m spatial aggregation",
            minimum_granules=MIN_GRANULES, grid=GRID, boundary=str(BOUNDARY.relative_to(ROOT)),
            post_processing=f"cropped export from {src.width} to {width} columns (extra east column was empty); "
                            "masked to Survey of India boundary; NDVI set to NoData where granules < 3",
            india_cells=int(inside.sum()), ndvi_valid_cells=int(valid.sum()),
            coverage_percent=round(float(100 * valid.sum() / inside.sum()), 4),
            ndvi_median=round(float(np.median(ndvi[valid])), 4),
            granules_min_median_max=[float(counts.min()), float(np.median(counts)), float(counts.max())],
            processed_utc=datetime.now(timezone.utc).isoformat())
        destination.with_suffix(".provenance.json").write_text(json.dumps(provenance, indent=2) + "\n")
        print(f"{destination.relative_to(ROOT)}: coverage {provenance['coverage_percent']}%, "
              f"median NDVI {provenance['ndvi_median']}, granules {provenance['granules_min_median_max']}, "
              f"{destination.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
