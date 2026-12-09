"""Spatial block cross-validation for the India MaxEnt model.

The Java-style run tests on a random 25% of presences, which sit next to training
points, so its test AUC mostly measures interpolation. Here India's presence cells
are grouped into K regions (k-means on coordinates); every India grid cell joins
the region of its nearest centre. Each region is held out in turn: the model is
refit (same features and regularization as the main run) on the other regions'
presences and background, then evaluated on the held-out region with
  * AUC vs India-wide background (comparable to MaxEnt's test AUC), and
  * AUC vs background inside the held-out region only (can the model rank sites
    within a region it never saw? the stricter number).
Training presences within the buffer distance of the held-out region are dropped.

Writes outputs/india/spatial_validation/: spatial_cv.csv, spatial_cv_summary.json,
spatial_regions.png

Run:  .venv/bin/python scripts/india_spatial_validation.py
"""
from pathlib import Path
import argparse, json, sys

import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.cluster import KMeans
from sklearn.metrics import roc_auc_score
from sklearn.neighbors import BallTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from maxent_java_style import EXTENTS, JavaMaxent, auto_features, cell_of, load_stack, read_records  # noqa: E402

EARTH_KM = 6371.0


def main():
    selected = json.loads((ROOT / "outputs/india/variable_selection/selected_variables.json").read_text())["variables"]
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--variables", nargs="+", default=selected)
    ap.add_argument("--regions", type=int, default=5)
    ap.add_argument("--buffer-km", type=float, default=20)
    ap.add_argument("--background", type=int, default=10_000)
    ap.add_argument("--beta", type=float, default=1.0)
    ap.add_argument("--ndvi", type=Path)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--outputdirectory", type=Path, default=ROOT / "outputs/india/spatial_validation")
    args = ap.parse_args()

    extent = dict(EXTENTS["india"])
    if args.ndvi:
        extent["ndvi"] = args.ndvi.resolve()
    out = args.outputdirectory
    out.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(args.seed)
    stack, valid, transform = load_stack(args.variables, extent)
    flat = stack.reshape(-1, len(args.variables))

    records = read_records(extent["records"], "Chromolaena odorata")
    row, col = cell_of(transform, records.longitude.to_numpy(), records.latitude.to_numpy())
    keep = (row >= 0) & (row < valid.shape[0]) & (col >= 0) & (col < valid.shape[1])
    cells = pd.DataFrame({"row": row[keep], "col": col[keep]})
    cells = cells.loc[valid[cells.row, cells.col]].drop_duplicates().reset_index(drop=True)
    cells["lon"] = transform.c + (cells.col + 0.5) * transform.a
    cells["lat"] = transform.f + (cells.row + 0.5) * transform.e
    presence_flat = np.ravel_multi_index((cells.row, cells.col), valid.shape)

    kmeans = KMeans(n_clusters=args.regions, n_init=20, random_state=args.seed).fit(cells[["lon", "lat"]])
    cells["region"] = kmeans.labels_
    # order regions west->east for readable labels
    order = np.argsort(kmeans.cluster_centers_[:, 0])
    relabel = {old: new for new, old in enumerate(order)}
    cells["region"] = cells.region.map(relabel)
    centres = kmeans.cluster_centers_[order]

    valid_cells = np.flatnonzero(valid.ravel())
    background = rng.choice(valid_cells, args.background, replace=False)
    bg_rows, bg_cols = np.unravel_index(background, valid.shape)
    bg_lonlat = np.c_[transform.c + (bg_cols + 0.5) * transform.a, transform.f + (bg_rows + 0.5) * transform.e]
    bg_region = np.argmin(((bg_lonlat[:, None, :] - centres[None]) ** 2).sum(-1), axis=1)

    features = auto_features(len(cells))
    rows = []
    for region in range(args.regions):
        test = cells.region.eq(region).to_numpy()
        test_points = np.radians(cells.loc[test, ["lat", "lon"]].to_numpy())
        distance_km = BallTree(test_points, metric="haversine").query(
            np.radians(cells[["lat", "lon"]].to_numpy()), k=1)[0][:, 0] * EARTH_KM
        train = ~test & (distance_km > args.buffer_km)
        bg_train = background[bg_region != region]
        train_cells = presence_flat[train]
        bg_fit = np.r_[bg_train, np.setdiff1d(train_cells, bg_train)]
        x = np.r_[flat[train_cells], flat[bg_fit]]
        y = np.r_[np.ones(train.sum()), np.zeros(len(bg_fit))].astype(int)
        model = JavaMaxent(features, args.beta, 20, 20).fit(x, y, args.variables)

        p_test = model.cloglog(flat[presence_flat[test]])
        p_bg_all = model.cloglog(flat[background])
        p_bg_region = p_bg_all[bg_region == region]
        p_train = model.cloglog(flat[train_cells])
        auc = lambda pos, neg: roc_auc_score(np.r_[np.ones(len(pos)), np.zeros(len(neg))], np.r_[pos, neg])
        threshold = np.quantile(p_train, 0.10)  # 10 percentile training presence
        rows.append({
            "held_out_region": region + 1,
            "region_centre_lon": round(float(centres[region, 0]), 2),
            "region_centre_lat": round(float(centres[region, 1]), 2),
            "test_presences": int(test.sum()), "training_presences": int(train.sum()),
            "dropped_in_buffer": int((~test & ~train).sum()),
            "background_in_region": int((bg_region == region).sum()),
            "training_auc": round(auc(p_train, p_bg_all[bg_region != region]), 4),
            "test_auc_vs_india_background": round(auc(p_test, p_bg_all), 4),
            "test_auc_vs_region_background": round(auc(p_test, p_bg_region), 4),
            "test_omission_at_T10": round(float(np.mean(p_test < threshold)), 4),
        })
        print(rows[-1], flush=True)

    table = pd.DataFrame(rows)
    table.to_csv(out / "spatial_cv.csv", index=False)
    summary = {
        "variables": args.variables, "features": features, "beta_multiplier": args.beta,
        "regions": args.regions, "buffer_km": args.buffer_km, "ndvi": str(extent["ndvi"].relative_to(ROOT)),
        **{f"mean_{k}": round(float(table[k].mean()), 4) for k in
           ["training_auc", "test_auc_vs_india_background", "test_auc_vs_region_background", "test_omission_at_T10"]},
        **{f"sd_{k}": round(float(table[k].std(ddof=1)), 4) for k in
           ["test_auc_vs_india_background", "test_auc_vs_region_background"]},
    }
    (out / "spatial_cv_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))

    # map of the regions
    import geopandas as gpd
    india = gpd.read_file(ROOT / "data/raw/boundaries/india_soi_outline.geojson").to_crs(4326)
    fig, ax = plt.subplots(figsize=(7.5, 8))
    india.plot(ax=ax, color="#f2f2ee", edgecolor="#555555", linewidth=0.5)
    colours = plt.cm.tab10(np.arange(args.regions))
    ax.scatter(*bg_lonlat.T, s=1, c=colours[bg_region], alpha=0.25, linewidths=0)
    for region in range(args.regions):
        sub = cells[cells.region.eq(region)]
        r = table.iloc[region]
        ax.scatter(sub.lon, sub.lat, s=9, color=colours[region], edgecolor="black", linewidth=0.2,
                   label=f"Region {region + 1}: n={len(sub)}, AUC (within region) {r.test_auc_vs_region_background:.2f}")
    ax.set(xlim=(67, 98.5), ylim=(6, 38), xlabel="Longitude", ylabel="Latitude",
           title="Spatial cross-validation regions (presences and background)")
    ax.legend(fontsize=7, loc="lower left")
    fig.tight_layout()
    fig.savefig(out / "spatial_regions.png", dpi=160)


if __name__ == "__main__":
    main()
