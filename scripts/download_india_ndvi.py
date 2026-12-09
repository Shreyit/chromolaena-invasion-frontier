"""Download an India-wide seasonal Sentinel-2 NDVI on the national 30 arc-second grid.

Method: S2_SR_HARMONIZED,
2025-10-01 to 2025-12-31, Cloud Score+ cs_cdf >= 0.6, per-granule NDVI evaluated
at the export scale, temporal mean, at least 3 clear granules per cell.

The national grid (3641 x 3509 cells, 2 bands) is too large for one direct
download, so it is fetched in tiles on the exact WorldClim-aligned grid and
mosaicked. Finished tiles are kept, so rerunning resumes where it stopped.

Run:  .venv/bin/python scripts/download_india_ndvi.py --project YOUR_GEE_PROJECT --workers 4
"""
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
import argparse, hashlib, json, time

import ee, numpy as np, rasterio, geopandas as gpd, requests
from rasterio.features import geometry_mask

ROOT = Path(__file__).resolve().parents[1]
GRID = json.loads((ROOT / "data/raw/national/india_reference_grid.json").read_text())
BOUNDARY = ROOT / "data/raw/boundaries/india_soi_outline.geojson"
OUTPUT = ROOT / "data/raw/ndvi/India_S2_mean_NDVI_2025_OctDec_DIRECT_1KM.tif"
TILES = ROOT / "data/interim/india_ndvi_tiles"
CLEAR_THRESHOLD = 0.6
MIN_GRANULES = 3
START, END = "2025-10-01", "2026-01-01"


def build_image():
    collection = (ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
                  .filterDate(START, END).select(["B4", "B8"])
                  .linkCollection(ee.ImageCollection("GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED"), ["cs_cdf"]))

    def ndvi(image):
        clear = image.select("cs_cdf").gte(CLEAR_THRESHOLD)
        red, nir = image.select("B4"), image.select("B8")
        value = nir.subtract(red).divide(nir.add(red)).rename("NDVI")
        return value.updateMask(clear).updateMask(nir.add(red).gt(0))

    values = collection.map(ndvi)
    count = values.count().rename("valid_granules")
    mean = values.mean().rename("NDVI_mean_2025_OctDec").updateMask(count.gte(MIN_GRANULES))
    return mean.addBands(count).toFloat().unmask(-9999), collection


def download_tile(image, row0, col0, rows, cols, retries=4):
    path = TILES / f"tile_r{row0:04d}_c{col0:04d}.tif"
    if path.exists():
        return path, "cached"
    a, _, c, _, e, f = GRID["transform"]
    left, top = c + col0 * a, f + row0 * e
    region = ee.Geometry.Rectangle([left, top + rows * e, left + cols * a, top], proj="EPSG:4326", geodesic=False)
    params = {"region": region, "crs": GRID["crs"], "crs_transform": [a, 0, left, 0, e, top],
              "dimensions": f"{cols}x{rows}", "format": "GEO_TIFF"}
    for attempt in range(1, retries + 1):
        try:
            url = image.getDownloadURL(params)
            response = requests.get(url, timeout=900)
            response.raise_for_status()
            partial = path.with_suffix(".partial.tif")
            partial.write_bytes(response.content)
            with rasterio.open(partial) as src:
                assert src.count == 2 and src.shape == (rows, cols), (src.count, src.shape)
            partial.replace(path)
            return path, f"downloaded (attempt {attempt})"
        except Exception as error:
            if attempt == retries:
                raise RuntimeError(f"tile r{row0} c{col0} failed: {error}") from error
            time.sleep(15 * attempt)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project", required=True, help="Your authenticated Earth Engine cloud project")
    ap.add_argument("--tile", type=int, default=512, help="tile size in cells")
    ap.add_argument("--workers", type=int, default=4, help="parallel tile requests")
    args = ap.parse_args()

    ee.Initialize(project=args.project)
    ee.data.setDeadline(600000)
    image, collection = build_image()
    TILES.mkdir(parents=True, exist_ok=True)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)

    height, width = GRID["shape"]
    transform = rasterio.Affine(*GRID["transform"])
    india = gpd.read_file(BOUNDARY).to_crs(4326)
    inside = geometry_mask(india.geometry, out_shape=(height, width), transform=transform, invert=True)

    # only request tiles that touch India
    jobs = []
    for row0 in range(0, height, args.tile):
        for col0 in range(0, width, args.tile):
            rows, cols = min(args.tile, height - row0), min(args.tile, width - col0)
            if inside[row0:row0 + rows, col0:col0 + cols].any():
                jobs.append((row0, col0, rows, cols))
    print(f"{len(jobs)} tiles of up to {args.tile}x{args.tile} cells", flush=True)

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = {pool.submit(download_tile, image, *job): job for job in jobs}
        for done, future in enumerate(as_completed(futures), 1):
            path, state = future.result()
            print(f"[{done}/{len(jobs)}] {path.name}: {state}", flush=True)

    # mosaic
    array = np.full((2, height, width), np.nan, dtype="float32")
    for row0, col0, rows, cols in jobs:
        with rasterio.open(TILES / f"tile_r{row0:04d}_c{col0:04d}.tif") as src:
            array[:, row0:row0 + rows, col0:col0 + cols] = src.read(masked=True).filled(np.nan)
    valid = inside & np.isfinite(array).all(axis=0) & (array[0] >= -1) & (array[0] <= 1) & (array[1] >= MIN_GRANULES)
    array[0, ~valid] = -9999
    array[1, ~inside] = -9999
    array[~np.isfinite(array)] = -9999

    profile = dict(driver="GTiff", width=width, height=height, count=2, dtype="float32", crs=GRID["crs"],
                   transform=transform, nodata=-9999, compress="deflate", tiled=True)
    temporary = OUTPUT.with_suffix(".partial.tif")
    with rasterio.open(temporary, "w", **profile) as dst:
        dst.write(array)
        dst.set_band_description(1, "Sentinel-2 temporal mean NDVI October–December 2025, evaluated at 30 arc-seconds")
        dst.set_band_description(2, "Contributing granules, not independent dates")
    coverage = float(100 * valid.sum() / inside.sum())
    provenance = dict(complete_region=True, start_date=START, end_date_exclusive=END,
                      collection="COPERNICUS/S2_SR_HARMONIZED", grid=GRID, study_area="India",
                      mosaic_sha256=hashlib.sha256(temporary.read_bytes()).hexdigest(),
                      minimum_granules=MIN_GRANULES, tile_size_cells=args.tile, tiles=len(jobs),
                      cloud_mask=f"GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED cs_cdf >= {CLEAR_THRESHOLD}",
                      processing_method="per-granule NDVI evaluated at requested 30-arcsecond scale, then temporal "
                                        "mean; provider pyramid selection; no explicit native-10m spatial aggregation",
                      coverage_percent=coverage, downloaded_utc=datetime.now(timezone.utc).isoformat())
    OUTPUT.with_suffix(".provenance.json").write_text(json.dumps(provenance, indent=2) + "\n")
    temporary.replace(OUTPUT)
    print(f"COMPLETED {OUTPUT.relative_to(ROOT)}  coverage {coverage:.2f}% of India cells "
          f"(cells with < {MIN_GRANULES} clear granules are NoData)")


if __name__ == "__main__":
    main()
