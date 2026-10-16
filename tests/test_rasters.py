import numpy as np
import pytest

rasterio = pytest.importorskip("rasterio", reason="Install the geo extra for raster tests")
from rasterio.transform import from_origin

from chromolaena_sdm.raster_validation import RESOLUTION_DEGREES, validate_rasters


def write_raster(path, *, west=70, resolution=RESOLUTION_DEGREES, crs="EPSG:4326", values=None):
    if values is None:
        values = np.ones((2, 2), dtype="float32")
    with rasterio.open(
        path, "w", driver="GTiff", height=2, width=2, count=1,
        dtype="float32", crs=crs, transform=from_origin(west, 30, resolution, resolution),
        nodata=-9999,
    ) as dataset:
        dataset.write(np.asarray(values, dtype="float32"), 1)
    return path


def test_matching_grids_pass(tmp_path):
    validate_rasters([write_raster(tmp_path / "bio1.tif"), write_raster(tmp_path / "ndvi.tif")])


@pytest.mark.parametrize("changes,match", [
    ({"west": 70.001}, "origin"),
    ({"resolution": 2.5 / 60}, "30 arc-second"),
    ({"crs": "EPSG:3857"}, "EPSG:4326"),
    ({"values": [[-9999, 1], [1, 1]]}, "mask"),
    ({"values": [[float("inf"), 1], [1, 1]]}, "non-finite"),
])
def test_incompatible_inputs_fail(tmp_path, changes, match):
    reference = write_raster(tmp_path / "reference.tif")
    other = write_raster(tmp_path / "other.tif", **changes)
    with pytest.raises(ValueError, match=match):
        validate_rasters([reference, other])


def test_all_nodata_fails(tmp_path):
    path = write_raster(tmp_path / "empty.tif", values=np.full((2, 2), -9999))
    with pytest.raises(ValueError, match="no valid cells"):
        validate_rasters([path])
