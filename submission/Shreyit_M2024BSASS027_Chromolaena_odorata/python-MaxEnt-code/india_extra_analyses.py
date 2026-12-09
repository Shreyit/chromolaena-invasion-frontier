"""Two extra analyses for the India report.

1. Survey-priority areas: cells predicted suitable (>= MTSS threshold) that lie more than
   50 km from any recorded presence -> where to look first for unrecorded or new populations.
2. Environmental novelty (MESS; Elith, Kearney & Phillips 2010) relative to conditions at the
   recorded presence cells, with the most dissimilar variable -> where the map extrapolates.

Writes outputs/india/report_figures/fig11_survey_priority.png, fig12_environmental_novelty.png,
tables/survey_priority_by_state.csv, tables/novelty_summary.csv and data/*.tif.

Run:  .venv/bin/python scripts/india_extra_analyses.py   (after india_report_plots.py)
"""
from pathlib import Path
import json, sys

import numpy as np, pandas as pd, geopandas as gpd, rasterio
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap, BoundaryNorm
from matplotlib.patches import Patch
from rasterio.features import rasterize
from sklearn.neighbors import BallTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from maxent_java_style import EXTENTS, cell_of, load_stack  # noqa: E402
from india_report_plots import (INDIA, OUT, TABLES, SP, map_axes, north_arrow_scale, read_grid, extent_of,  # noqa: E402
                                cell_area_km2, label)

GAP_KM = 50


def main():
    selected = json.loads((INDIA / "variable_selection/selected_variables.json").read_text())["variables"]
    r = pd.read_csv(INDIA / "maxent/maxentResults.csv").iloc[0]
    threshold = float(r["Maximum training sensitivity plus specificity Cloglog threshold"])
    india = gpd.read_file(ROOT / "data/raw/boundaries/india_soi_outline.geojson").to_crs(4326)
    states = gpd.read_file(ROOT / "data/raw/boundaries/india_soi_states.gpkg").to_crs(4326)
    suit, transform = read_grid(INDIA / f"maxent/{SP}.asc")
    area = cell_area_km2(transform, suit.shape)
    extent = extent_of(transform, suit.shape)

    preds = pd.read_csv(INDIA / f"maxent/{SP}_samplePredictions.csv")
    prow, pcol = cell_of(transform, preds.X.to_numpy(), preds.Y.to_numpy())
    plat = transform.f + (prow + 0.5) * transform.e
    plon = transform.c + (pcol + 0.5) * transform.a

    # ---- 1. survey priority
    valid = np.isfinite(suit)
    rows, cols = np.nonzero(valid)
    lat = transform.f + (rows + 0.5) * transform.e
    lon = transform.c + (cols + 0.5) * transform.a
    tree = BallTree(np.radians(np.c_[plat, plon]), metric="haversine")
    distance = np.full(suit.shape, np.nan)
    for chunk in np.array_split(np.arange(len(rows)), 40):
        distance[rows[chunk], cols[chunk]] = tree.query(np.radians(np.c_[lat[chunk], lon[chunk]]), k=1)[0][:, 0] * 6371.0
    classes = np.full(suit.shape, np.nan)
    classes[valid] = 0
    classes[valid & (suit >= threshold) & (distance <= GAP_KM)] = 1
    classes[valid & (suit >= threshold) & (distance > GAP_KM)] = 2

    zones = rasterize([(g, i + 1) for i, g in enumerate(states.geometry)], out_shape=suit.shape,
                      transform=transform, fill=0, dtype="int32")
    out_rows = []
    for i, name in enumerate(states.STATE_UT):
        z = zones == i + 1
        gap = area[z & (classes == 2)].sum()
        near = area[z & (classes == 1)].sum()
        if gap + near == 0:
            continue
        out_rows.append({"state_ut": name.title().replace("&", "and"), "suitable_km2": round(gap + near),
                         "suitable_far_from_records_km2": round(gap),
                         "share_of_suitable_far_from_records_percent": round(100 * gap / (gap + near), 1)})
    table = pd.DataFrame(out_rows).sort_values("suitable_far_from_records_km2", ascending=False)
    table.to_csv(TABLES / "survey_priority_by_state.csv", index=False)
    total_gap, total_suit = area[classes == 2].sum(), area[classes >= 1].sum()

    fig, axes = plt.subplots(1, 2, figsize=(7.4, 4.3), gridspec_kw={"width_ratios": [1.1, 1]})
    ax = axes[0]
    ax.imshow(np.ma.masked_invalid(classes), extent=extent, interpolation="nearest",
              cmap=ListedColormap(["#ebe9e0", "#e6a57e", "#8e1b1b"]), norm=BoundaryNorm([-0.5, 0.5, 1.5, 2.5], 3))
    ax.scatter(plon, plat, s=0.8, color="black", linewidth=0)
    india.boundary.plot(ax=ax, color="#333333", linewidth=0.4)
    map_axes(ax)
    north_arrow_scale(ax)
    ax.legend(handles=[Patch(color="#8e1b1b", label=f"Suitable, > {GAP_KM} km from any record"),
                       Patch(color="#e6a57e", label=f"Suitable, within {GAP_KM} km of a record"),
                       Patch(color="#ebe9e0", label="Unsuitable"),
                       plt.Line2D([], [], marker="o", ls="", ms=2, color="black", label="Presence cells")],
              loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=2, fontsize=6, frameon=False,
              columnspacing=0.8, handletextpad=0.4)
    ax.set_title("(a) Suitable areas far from known records")
    ax = axes[1]
    top = table.head(10).iloc[::-1]
    bars = ax.barh(top.state_ut, top.suitable_far_from_records_km2 / 1000, color="#8e1b1b", height=0.65)
    for bar, pct in zip(bars, top.share_of_suitable_far_from_records_percent):
        ax.text(bar.get_width() + 0.6, bar.get_y() + bar.get_height() / 2, f"{pct:.0f}%", va="center", fontsize=7)
    ax.set_xlabel(f"Suitable area > {GAP_KM} km from records (thousand km²)")
    ax.set_xlim(0, top.suitable_far_from_records_km2.max() / 1000 * 1.2)
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_title("(b) Survey-priority area by state (top 10)")
    ax.text(0.98, 0.02, "% = share of the state's suitable area", transform=ax.transAxes, ha="right", fontsize=6.5,
            color="#555555")
    fig.tight_layout()
    fig.savefig(OUT / "fig11_survey_priority.png")
    plt.close(fig)

    # ---- 2. MESS relative to presence conditions
    stack, svalid, stransform = load_stack(selected, EXTENTS["india"])
    ref = stack[prow, pcol, :]
    flat = stack.reshape(-1, len(selected))
    mess = np.full(flat.shape[0], np.nan)
    mod = np.full(flat.shape[0], -1)
    cells = np.flatnonzero(svalid.ravel())
    for chunk in np.array_split(cells, 30):
        x = flat[chunk]
        sims = np.empty_like(x, dtype="float64")
        for j in range(len(selected)):
            rj = np.sort(ref[:, j])
            lo, hi = rj[0], rj[-1]
            span = hi - lo if hi > lo else 1.0
            f = 100 * np.searchsorted(rj, x[:, j], side="right") / len(rj)
            s = np.where(f <= 50, 2 * f, 2 * (100 - f))
            s = np.where(x[:, j] < lo, 100 * (x[:, j] - lo) / span, s)
            s = np.where(x[:, j] > hi, 100 * (hi - x[:, j]) / span, s)
            sims[:, j] = s
        mess[chunk] = sims.min(axis=1)
        mod[chunk] = sims.argmin(axis=1)
    mess = mess.reshape(svalid.shape)
    mod = mod.reshape(svalid.shape)
    novel = svalid & (mess < 0)
    novel_area = area[novel].sum()
    india_area = area[svalid].sum()
    mod_share = pd.Series([area[novel & (mod == j)].sum() for j in range(len(selected))],
                          index=[label(v) for v in selected]).sort_values(ascending=False)
    pd.DataFrame({"variable": mod_share.index, "novel_area_km2": mod_share.round().values,
                  "share_of_novel_area_percent": (100 * mod_share / novel_area).round(1).values}) \
        .to_csv(TABLES / "novelty_summary.csv", index=False)

    fig, axes = plt.subplots(1, 2, figsize=(7.4, 4.3))
    ax = axes[0]
    image = ax.imshow(np.ma.masked_invalid(np.clip(mess, -50, 50)), extent=extent, cmap="RdBu", vmin=-50, vmax=50)
    india.boundary.plot(ax=ax, color="#333333", linewidth=0.4)
    map_axes(ax)
    bar = fig.colorbar(image, ax=ax, fraction=0.04, pad=0.02)
    bar.set_label("MESS (negative = conditions not seen at records)")
    ax.set_title("(a) Similarity to conditions at recorded sites")
    ax = axes[1]
    palette = ["#1b9e77", "#d95f02", "#7570b3", "#e7298a", "#66a61e", "#e6ab02", "#a6761d"]
    shown = np.where(novel, mod, np.nan)
    ax.imshow(np.ma.masked_invalid(np.where(svalid, -1, np.nan)), extent=extent, cmap=ListedColormap(["#ebe9e0"]))
    ax.imshow(np.ma.masked_invalid(shown), extent=extent, interpolation="nearest",
              cmap=ListedColormap(palette[:len(selected)]), norm=BoundaryNorm(np.arange(-0.5, len(selected)), len(selected)))
    india.boundary.plot(ax=ax, color="#333333", linewidth=0.4)
    map_axes(ax)
    ax.set_ylabel("")
    ax.legend(handles=[Patch(color=palette[j], label=label(v)) for j, v in enumerate(selected)]
              + [Patch(color="#ebe9e0", label="Not novel")], loc="upper center", bbox_to_anchor=(0.5, -0.13), ncol=4,
              fontsize=6.5, frameon=False, title="Most different variable", title_fontsize=6.5)
    ax.set_title("(b) Variable driving novelty")
    fig.tight_layout()
    fig.savefig(OUT / "fig12_environmental_novelty.png")
    plt.close(fig)

    summary = {"threshold": threshold, "gap_km": GAP_KM, "suitable_km2": round(total_suit),
               "suitable_far_from_records_km2": round(total_gap),
               "suitable_far_from_records_percent_of_suitable": round(100 * total_gap / total_suit, 1),
               "novel_km2": round(novel_area), "novel_percent_of_india": round(100 * novel_area / india_area, 1),
               "novel_suitable_km2": round(area[novel & (suit >= threshold)].sum()),
               "novel_driver_top": mod_share.index[0],
               "presence_mess_median_andaman": None}
    (TABLES / "extra_analyses_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))
    print(table.head(10).to_string(index=False))
    print(mod_share.round())


if __name__ == "__main__":
    main()
