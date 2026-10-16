"""Validate the common modelling grid without loading a whole India raster stack."""

from contextlib import ExitStack
from pathlib import Path

import numpy as np
import rasterio
from rasterio.crs import CRS

RESOLUTION_DEGREES = 30 / 3600


def validate_rasters(paths: list[Path]) -> None:
    """Require EPSG:4326, 30 arc-seconds, identical grids and finite valid cells.

    Numeric NoData sentinels may differ; the effective valid-cell masks must agree.
    This validates alignment, not ecological suitability or boundary provenance.
    """
    if not paths:
        raise ValueError("Provide at least one raster")
    with ExitStack() as stack:
        datasets = [stack.enter_context(rasterio.open(path)) for path in paths]
        reference = datasets[0]
        for dataset in datasets:
            if dataset.count != 1:
                raise ValueError(f"{dataset.name}: expected a single-band predictor")
            if dataset.crs != CRS.from_epsg(4326):
                raise ValueError(f"{dataset.name}: expected EPSG:4326")
            affine = dataset.transform
            if not np.allclose(
                [affine.a, affine.e, affine.b, affine.d],
                [RESOLUTION_DEGREES, -RESOLUTION_DEGREES, 0, 0], rtol=0, atol=1e-12,
            ):
                raise ValueError(f"{dataset.name}: expected a north-up 30 arc-second grid")
            if (dataset.width, dataset.height) != (reference.width, reference.height) or not np.allclose(
                tuple(affine), tuple(reference.transform), rtol=0, atol=1e-12,
            ):
                raise ValueError(f"{dataset.name}: grid shape/origin/extent differs from reference")
        valid_total = 0
        for _, window in reference.block_windows(1):
            expected_mask = reference.read_masks(1, window=window) > 0
            valid_total += int(expected_mask.sum())
            for dataset in datasets:
                values = dataset.read(1, masked=True, window=window)
                if not np.array_equal(~np.ma.getmaskarray(values), expected_mask):
                    raise ValueError(f"{dataset.name}: valid-cell mask differs from reference")
                if not np.isfinite(values.compressed()).all():
                    raise ValueError(f"{dataset.name}: non-finite values in unmasked cells")
        if valid_total == 0:
            raise ValueError("Predictor stack has no valid cells")
