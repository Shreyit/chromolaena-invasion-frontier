"""Data-preparation figures and tables the assignment brief asks for (India extent).

  outputs/india/data_preparation/
    occurrences_india.png          occurrence points on a map of India (brief 1a)
    occurrence_cleaning.csv        duplicate / spatial-error checks, record counts per step (brief 1a)
    occurrences_by_state.csv       records and model cells per state/UT
    clipped_layers.png             maps of the clipped predictors used in the model (brief 1b)
    all_layers.png                 maps of every candidate predictor
  outputs/india/Chromolaena_odorata_India_outcomes.zip   all model outcomes for submission

Run:  .venv/bin/python scripts/india_report_figures.py
"""
from pathlib import Path
import json, sys, zipfile

import numpy as np, pandas as pd, geopandas as gpd, rasterio
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from maxent_java_style import EXTENTS, cell_of, load_stack  # noqa: E402
from india_select_variables import PRIORITY  # noqa: E402

OUT = ROOT / "outputs/india/data_preparation"
SPECIES = "Chromolaena odorata"
LABELS = {"ndvi": "NDVI (2025 annual mean)", "elev": "Elevation (m)", "slope": "Slope (°)",
          "bio01": "BIO1 Annual mean temp (°C)", "bio02": "BIO2 Mean diurnal range (°C)",
          "bio03": "BIO3 Isothermality (%)", "bio04": "BIO4 Temp seasonality (SD×100)",
          "bio05": "BIO5 Max temp warmest month (°C)", "bio06": "BIO6 Min temp coldest month (°C)",
          "bio07": "BIO7 Temp annual range (°C)", "bio08": "BIO8 Mean temp wettest qtr (°C)",
          "bio09": "BIO9 Mean temp driest qtr (°C)", "bio10": "BIO10 Mean temp warmest qtr (°C)",
          "bio11": "BIO11 Mean temp coldest qtr (°C)", "bio12": "BIO12 Annual precipitation (mm)",
          "bio13": "BIO13 Precip wettest month (mm)", "bio14": "BIO14 Precip driest month (mm)",
          "bio15": "BIO15 Precip seasonality (CV)", "bio16": "BIO16 Precip wettest qtr (mm)",
          "bio17": "BIO17 Precip driest qtr (mm)", "bio18": "BIO18 Precip warmest qtr (mm)",
          "bio19": "BIO19 Precip coldest qtr (mm)"}


def occurrence_checks(extent, valid, transform, india, states):
    raw = pd.read_excel(extent["records"], sheet_name="Sheet1", engine="openpyxl")
    raw["source_excel_row"] = raw.index + 2
    focal = raw.loc[raw["Species Na"].astype("string").str.strip().eq(SPECIES)].copy()
    focal["longitude"] = pd.to_numeric(focal.LON, errors="coerce")
    focal["latitude"] = pd.to_numeric(focal.LAT, errors="coerce")
    focal["missing_or_non_numeric"] = focal[["longitude", "latitude"]].isna().any(axis=1)
    focal["out_of_range"] = ~focal.longitude.between(-180, 180) | ~focal.latitude.between(-90, 90)
    focal["zero_zero"] = focal.longitude.eq(0) & focal.latitude.eq(0)
    focal["exact_duplicate_coordinate"] = focal.duplicated(["longitude", "latitude"])
    points = gpd.GeoDataFrame(focal, geometry=gpd.points_from_xy(focal.longitude, focal.latitude), crs=4326)
    focal["inside_india_boundary"] = points.within(india.geometry.union_all()).to_numpy()
    joined = gpd.sjoin(points[["geometry"]], states[["STATE_UT", "geometry"]], how="left", predicate="within")
    focal["state_ut"] = joined.loc[~joined.index.duplicated(), "STATE_UT"].reindex(points.index).fillna("outside boundary")
    row, col = cell_of(transform, focal.longitude.to_numpy(), focal.latitude.to_numpy())
    on_grid = (row >= 0) & (row < valid.shape[0]) & (col >= 0) & (col < valid.shape[1])
    focal["has_predictor_data"] = False
    focal.loc[on_grid, "has_predictor_data"] = valid[row[on_grid], col[on_grid]]
    focal["cell"] = np.where(on_grid, row * valid.shape[1] + col, -1)
    usable = focal.has_predictor_data & ~focal.missing_or_non_numeric
    focal["model_cell_kept"] = usable & ~focal.cell.where(usable).duplicated(keep="first")
    focal["model_cell_kept"] &= usable

    steps = [
        ("Chromolaena odorata records in supplied workbook", len(focal)),
        ("Missing / non-numeric coordinates", int(focal.missing_or_non_numeric.sum())),
        ("Coordinates out of range or at 0,0", int((focal.out_of_range | focal.zero_zero).sum())),
        ("Exact duplicate coordinates (additional copies)", int(focal.exact_duplicate_coordinate.sum())),
        ("Distinct coordinates", int((~focal.exact_duplicate_coordinate).sum())),
        ("Records outside the Survey of India boundary", int((~focal.inside_india_boundary).sum())),
        ("Records without predictor data (outside boundary or coastal NoData)", int((~focal.has_predictor_data).sum())),
        ("Presence cells used by MaxEnt (one per 30 arc-second cell)", int(focal.model_cell_kept.sum())),
    ]
    pd.DataFrame(steps, columns=["step", "records"]).to_csv(OUT / "occurrence_cleaning.csv", index=False)
    focal.drop(columns="cell").to_csv(OUT / "occurrence_records_reviewed.csv", index=False)
    by_state = (focal.groupby("state_ut").agg(records=("ID", "size"), model_cells=("model_cell_kept", "sum"))
                .sort_values("records", ascending=False))
    by_state.to_csv(OUT / "occurrences_by_state.csv")
    return focal, steps


def occurrence_map(focal, india, states):
    fig, ax = plt.subplots(figsize=(8, 9))
    states.plot(ax=ax, color="#f2f2ee", edgecolor="#9a9a9a", linewidth=0.3)
    india.boundary.plot(ax=ax, color="#444444", linewidth=0.6)
    kept = focal[focal.model_cell_kept]
    dropped = focal[~focal.model_cell_kept & ~focal.exact_duplicate_coordinate]
    ax.scatter(kept.longitude, kept.latitude, s=7, color="#1b7a5a", edgecolor="black", linewidth=0.15,
               label=f"Presence cells used in model (n = {len(kept)})")
    if len(dropped):
        ax.scatter(dropped.longitude, dropped.latitude, s=16, marker="x", color="#d1495b",
                   label=f"Removed: same cell or no predictor data (n = {len(dropped)})")
    ax.set(xlim=(67, 98.5), ylim=(6, 38), xlabel="Longitude (°E)", ylabel="Latitude (°N)",
           title=f"$Chromolaena\\ odorata$ occurrence records in India (n = {len(focal)} records)")
    ax.legend(loc="lower left", fontsize=8)
    ax.text(0.99, 0.01, "Boundary: Survey of India; records: supplied dataset; CRS: WGS84",
            transform=ax.transAxes, ha="right", va="bottom", fontsize=6.5, color="#555555")
    fig.tight_layout()
    fig.savefig(OUT / "occurrences_india.png", dpi=200)
    plt.close(fig)


def layer_panel(variables, stack, transform, path, title, ncols):
    extent = (transform.c, transform.c + transform.a * stack.shape[1],
              transform.f + transform.e * stack.shape[0], transform.f)
    nrows = int(np.ceil(len(variables) / ncols))
    fig, axes = plt.subplots(nrows, ncols, figsize=(3.3 * ncols, 3.5 * nrows))
    for ax in np.ravel(axes):
        ax.axis("off")
    cmaps = {"ndvi": "YlGn", "elev": "terrain", "slope": "copper_r"}
    for ax, (j, name) in zip(np.ravel(axes), enumerate(variables)):
        layer = stack[:, :, j]
        lo, hi = np.nanpercentile(layer, [1, 99])
        cmap = cmaps[name] if name in cmaps else ("Blues" if int(name[3:]) >= 12 else "inferno")
        image = ax.imshow(np.ma.masked_invalid(layer[::3, ::3]), extent=extent, cmap=cmap, vmin=lo, vmax=hi)
        ax.set_title(LABELS[name], fontsize=8)
        fig.colorbar(image, ax=ax, fraction=0.04, pad=0.02).ax.tick_params(labelsize=6)
    fig.suptitle(title, fontsize=11)
    fig.tight_layout()
    fig.savefig(path, dpi=170)
    plt.close(fig)


def outcomes_zip():
    india = ROOT / "outputs/india"
    target = india / "Chromolaena_odorata_India_outcomes.zip"
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(india.rglob("*")):
            if path.is_file() and path != target and path.suffix != ".zip":
                archive.write(path, path.relative_to(india))
    return target


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    extent = EXTENTS["india"]
    selected = json.loads((ROOT / "outputs/india/variable_selection/selected_variables.json").read_text())["variables"]
    stack, valid, transform = load_stack(PRIORITY, extent)
    india = gpd.read_file(ROOT / "data/raw/boundaries/india_soi_outline.geojson").to_crs(4326)
    states = gpd.read_file(ROOT / "data/raw/boundaries/india_soi_states.gpkg").to_crs(4326)

    focal, steps = occurrence_checks(extent, np.isfinite(stack[:, :, [PRIORITY.index(v) for v in selected]]).all(-1),
                                     transform, india, states)
    for step, n in steps:
        print(f"{n:6d}  {step}")
    occurrence_map(focal, india, states)
    order = [PRIORITY.index(v) for v in selected]
    layer_panel(selected, stack[:, :, order], transform, OUT / "clipped_layers.png",
                "Environmental layers used in the model, clipped to India (30 arc-seconds, WGS84)", ncols=4)
    layer_panel(PRIORITY, stack, transform, OUT / "all_layers.png",
                "All candidate environmental layers, clipped to India (30 arc-seconds, WGS84)", ncols=5)
    print("zip:", outcomes_zip().relative_to(ROOT))


if __name__ == "__main__":
    main()
