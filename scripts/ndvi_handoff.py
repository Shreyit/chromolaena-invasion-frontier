"""Prefer a validated direct regional download; otherwise assemble four legacy tiles."""
import hashlib
import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import rasterio
from rasterio.features import geometry_mask
from rasterio.warp import reproject, Resampling

TILES = ["r1536_c1536", "r1536_c2048", "r2048_c1536", "r2048_c2048"]


def assemble_seasonal(root):
    root = Path(root)
    direct = root / "data/raw/ndvi/Odisha_S2_mean_NDVI_2025_OctDec_DIRECT_1KM.tif"
    if direct.is_file():
        provenance = json.loads(direct.with_suffix(".provenance.json").read_text())
        grid = json.loads((root / "data/interim/odisha_reference_grid.json").read_text())
        checksum = hashlib.sha256(direct.read_bytes()).hexdigest()
        if not (provenance.get("complete_region") and provenance["grid"] == grid and
                provenance["mosaic_sha256"] == checksum and provenance["start_date"] == "2025-10-01" and
                provenance["end_date_exclusive"] == "2026-01-01" and
                provenance["collection"] == "COPERNICUS/S2_SR_HARMONIZED"):
            raise ValueError("Direct seasonal NDVI provenance or checksum mismatch.")
        with rasterio.open(direct) as src:
            if not (src.count == 2 and src.shape == tuple(grid["shape"]) and str(src.crs) == grid["crs"] and
                    src.transform.almost_equals(rasterio.Affine(*grid["transform"]))):
                raise ValueError("Direct seasonal NDVI grid/band mismatch.")
        return {"available": True, "path": str(direct), "coverage_percent": provenance["coverage_percent"],
                "processing_method": provenance["processing_method"], "mode": "direct_requested_grid"}
    output = root / "data/raw/ndvi/Odisha_S2_mean_NDVI_2025_OctDec_with_counts.tif"
    folders = [root / "data/raw/ndvi/seasonal_tiles"]
    paths, missing = {}, []
    for tile in TILES:
        name = f"S2_NDVI_2025_OctDec_{tile}_with_counts.tif"
        matches = [folder / name for folder in folders if (folder / name).is_file()]
        if matches:
            paths[tile] = matches[0]
        else:
            missing.append(name)
    if missing:
        return {"available": False, "local_tiles": len(paths), "required_tiles": 4, "missing": missing}
    grid = json.loads((root / "data/interim/odisha_reference_grid.json").read_text())
    transform = rasterio.Affine(*grid["transform"])
    boundary = gpd.read_file(root / "data/processed/odisha_boundary.gpkg").to_crs(grid["crs"])
    inside = geometry_mask(boundary.geometry, out_shape=grid["shape"], transform=transform, invert=True)
    hashes = {}
    for tile, path in paths.items():
        with path.open("rb") as handle:
            hashes[tile] = hashlib.file_digest(handle, "sha256").hexdigest()
    sidecar = output.with_suffix(".provenance.json")
    if output.exists() and sidecar.exists():
        saved = json.loads(sidecar.read_text())
        with output.open("rb") as handle:
            checksum = hashlib.file_digest(handle, "sha256").hexdigest()
        if saved["tile_sha256"] == hashes and saved["mosaic_sha256"] == checksum and saved["grid"] == grid:
            return {"available": True, "path": str(output), "coverage_percent": saved["coverage_percent"]}
    sums = np.zeros(grid["shape"], dtype="float32")
    contributions = np.zeros(grid["shape"], dtype="uint8")
    counts = np.zeros(grid["shape"], dtype="float32")
    for path in paths.values():
        with rasterio.open(path) as src:
            if src.count != 2 or src.crs is None:
                raise ValueError(f"Expected georeferenced two-band seasonal tile: {path}")
            aligned = np.full((2, *grid["shape"]), np.nan, dtype="float32")
            for band in [1, 2]:
                reproject(src.read(band, masked=True).filled(np.nan), aligned[band - 1],
                    src_transform=src.transform, src_crs=src.crs, src_nodata=np.nan,
                    dst_transform=transform, dst_crs=grid["crs"], dst_nodata=np.nan,
                    resampling=Resampling.average if band == 1 else Resampling.nearest)
        valid = np.isfinite(aligned).all(axis=0) & (aligned[0] >= -1) & (aligned[0] <= 1) & (aligned[1] >= 3)
        sums[valid] += aligned[0, valid]
        contributions[valid] += 1
        counts[valid] = np.maximum(counts[valid], aligned[1, valid])
    if np.any(contributions[inside] > 1):
        raise ValueError("Seasonal tiles overlap on the Odisha grid; review alignment before compositing.")
    valid = inside & (contributions == 1)
    if not valid.any():
        raise ValueError("No valid seasonal NDVI cells; review the downloaded files.")
    values = np.full((2, *grid["shape"]), -9999, dtype="float32")
    values[0, valid], values[1, valid] = sums[valid], counts[valid]
    profile = dict(driver="GTiff", width=grid["shape"][1], height=grid["shape"][0], count=2,
        dtype="float32", crs=grid["crs"], transform=transform, nodata=-9999, tiled=True, compress="deflate")
    temporary = output.with_suffix(".partial.tif")
    with rasterio.open(temporary, "w", **profile) as dst:
        dst.write(values)
        dst.set_band_description(1, "Sentinel-2 seasonal mean NDVI October–December 2025")
        dst.set_band_description(2, "Contributing granules, not independent dates")
        dst.update_tags(source="COPERNICUS/S2_SR_HARMONIZED", start_date="2025-10-01", end_date_exclusive="2026-01-01")
    with temporary.open("rb") as handle:
        checksum = hashlib.file_digest(handle, "sha256").hexdigest()
    metadata = dict(complete_spatial_tile_set=True, required_tile_ids=TILES, tile_sha256=hashes,
        mosaic_sha256=checksum, grid=grid, coverage_percent=float(100 * valid.sum() / inside.sum()),
        start_date="2025-10-01", end_date_exclusive="2026-01-01", minimum_granules=3,
        mean_order="spatial_mean_per_granule_then_temporal_mean")
    sidecar.write_text(json.dumps(metadata, indent=2) + "\n")
    temporary.replace(output)
    return {"available": True, "path": str(output), "coverage_percent": metadata["coverage_percent"]}
