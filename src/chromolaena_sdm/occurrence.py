"""First-stage coordinate audit; candidates are not yet modelling-ready presences."""

from pathlib import Path

import numpy as np
import pandas as pd


def read_occurrences(path: Path, sheet: str = "Sheet1") -> pd.DataFrame:
    if path.suffix.lower() == ".xlsx":
        return pd.read_excel(path, sheet_name=sheet, engine="openpyxl")
    if path.suffix.lower() == ".csv":
        return pd.read_csv(path)
    raise ValueError("Occurrence input must be .xlsx or .csv")


def audit_occurrences(
    frame: pd.DataFrame,
    species: str,
    species_column: str,
    longitude_column: str,
    latitude_column: str,
) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """Keep every focal row with flags and retain the first valid coordinate pair.

    Source row is the one-based data-record position plus the header, independent
    of dataframe index labels. Input columns remain intact, including IDs.
    """
    required = {species_column, longitude_column, latitude_column}
    missing = required - set(frame.columns)
    if missing:
        raise ValueError(f"Missing occurrence columns: {sorted(missing)}")
    reserved = {
        "source_row", "longitude", "latitude", "missing_coordinates",
        "non_numeric_coordinates", "non_finite_coordinates",
        "out_of_range", "zero_zero", "duplicate_coordinates", "candidate",
    }
    collisions = reserved & set(frame.columns)
    if collisions:
        raise ValueError(f"Input uses reserved audit columns: {sorted(collisions)}")
    work = frame.copy()
    work.insert(0, "source_row", range(2, len(work) + 2))
    focal = work.loc[work[species_column].astype("string").str.strip().eq(species).fillna(False)].copy()
    raw = focal[[longitude_column, latitude_column]]
    blank = raw.isna() | raw.astype("string").apply(
        lambda col: col.str.strip().eq("").fillna(False)
    ).astype(bool)
    coords = raw.apply(pd.to_numeric, errors="coerce").astype(float)
    focal["longitude"] = coords[longitude_column]
    focal["latitude"] = coords[latitude_column]
    focal["missing_coordinates"] = blank.any(axis=1)
    focal["non_numeric_coordinates"] = (coords.isna() & ~blank).any(axis=1)
    focal["non_finite_coordinates"] = ((~np.isfinite(coords)) & coords.notna()).any(axis=1)
    focal["out_of_range"] = (
        focal["longitude"].abs().gt(180) | focal["latitude"].abs().gt(90)
    )
    focal["zero_zero"] = focal["longitude"].eq(0) & focal["latitude"].eq(0)
    flags = ["missing_coordinates", "non_numeric_coordinates", "non_finite_coordinates", "out_of_range", "zero_zero"]
    valid = ~focal[flags].any(axis=1)
    focal["duplicate_coordinates"] = False
    focal.loc[valid, "duplicate_coordinates"] = focal.loc[valid].duplicated(["longitude", "latitude"])
    focal["candidate"] = valid & ~focal["duplicate_coordinates"]
    candidates = focal.loc[focal["candidate"]].copy()
    summary = {
        "input_records": len(frame),
        "focal_records": len(focal),
        "coordinate_valid_records": int(valid.sum()),
        "candidate_records": len(candidates),
        "excluded_records": int((~focal["candidate"]).sum()),
        "flag_counts": {name: int(focal[name].sum()) for name in flags + ["duplicate_coordinates"]},
        "flag_counts_overlap": True,
        "modelling_ready": False,
        "pending_checks": ["confirm_source_crs", "study_boundary", "spatial_bias", "coordinate_uncertainty", "one_presence_per_model_cell", "predictor_coverage"],
    }
    return focal, candidates, summary
