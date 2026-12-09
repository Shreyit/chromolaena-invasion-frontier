"""Academic-format figures and tables for the India report (Times New Roman, 300 dpi).

Reads the finished outputs under outputs/india/ (run the India pipeline first, with
--curves-csv outputs/india/report_figures/data/response_curves.csv on the main run) and writes
outputs/india/report_figures/:

  fig01_study_area_occurrences.png      fig06_response_curves.png
  fig02_predictors.png                  fig07_variable_importance.png
  fig03_predictor_correlations.png      fig08_jackknife.png
  fig04_habitat_suitability.png         fig09_roc_omission.png
  fig05_suitable_area_by_state.png      fig10_spatial_cv.png
  figA1_all_candidate_layers.png        figA2_ndvi_window_sensitivity.png
  tables/*.csv

Run:  .venv/bin/python scripts/india_report_plots.py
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

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from maxent_java_style import EXTENTS, cell_of, load_stack  # noqa: E402
from india_select_variables import PRIORITY  # noqa: E402

INDIA = ROOT / "outputs/india"
OUT = INDIA / "report_figures"
TABLES = OUT / "tables"
SP = "Chromolaena_odorata"
plt.rcParams.update({
    "font.family": "serif", "font.serif": ["Times New Roman", "Times", "DejaVu Serif"],
    "mathtext.fontset": "stix", "font.size": 9, "axes.titlesize": 10, "axes.labelsize": 9,
    "xtick.labelsize": 8, "ytick.labelsize": 8, "legend.fontsize": 8, "axes.linewidth": 0.6,
    "savefig.dpi": 300, "savefig.bbox": "tight", "savefig.pad_inches": 0.05,
})
NAMES = {"ndvi": "NDVI", "elev": "Elevation", "bio12": "BIO12", "bio15": "BIO15", "bio04": "BIO4",
         "bio02": "BIO2", "bio14": "BIO14"}
UNITS = {"ndvi": "NDVI (2025 annual mean)", "elev": "Elevation (m)", "bio12": "BIO12 annual precipitation (mm)",
         "bio15": "BIO15 precipitation seasonality (CV, %)", "bio04": "BIO4 temperature seasonality (SD × 100)",
         "bio02": "BIO2 mean diurnal range (°C)", "bio14": "BIO14 precipitation of driest month (mm)"}
SOURCE = "Boundary: Survey of India. Projection: WGS84 (EPSG:4326)."


def label(name):
    return NAMES.get(name, name.upper().replace("BIO0", "BIO"))


def map_axes(ax, lon=(67.5, 98), lat=(6, 37.5)):
    ax.set_xlim(*lon)
    ax.set_ylim(*lat)
    ax.set_aspect(1 / np.cos(np.radians(22)))
    ax.set_xlabel("Longitude (°E)")
    ax.set_ylabel("Latitude (°N)")
    ax.tick_params(direction="out", length=2)


def north_arrow_scale(ax, x=0.93, y=0.92, lat=10):
    ax.annotate("N", xy=(x, y), xytext=(x, y - 0.08), xycoords="axes fraction", ha="center", va="center",
                fontsize=10, fontweight="bold", arrowprops=dict(arrowstyle="-|>", color="black", lw=1))
    km = 500
    deg = km / (111.32 * np.cos(np.radians(lat)))
    x0, y0 = 87.5, 8.0
    ax.plot([x0, x0 + deg], [y0, y0], color="black", lw=2.2, solid_capstyle="butt")
    ax.plot([x0, x0 + deg / 2], [y0, y0], color="white", lw=1.2, solid_capstyle="butt")
    ax.text(x0, y0 + 0.45, "0", ha="center", fontsize=7)
    ax.text(x0 + deg, y0 + 0.45, f"{km} km", ha="center", fontsize=7)


def read_grid(path):
    with rasterio.open(path) as src:
        return src.read(1, masked=True).astype("float64").filled(np.nan), src.transform


def extent_of(transform, shape):
    return (transform.c, transform.c + transform.a * shape[1], transform.f + transform.e * shape[0], transform.f)


def cell_area_km2(transform, shape):
    lat = transform.f + (np.arange(shape[0]) + 0.5) * transform.e
    width = np.radians(transform.a) * 6371.0 * np.cos(np.radians(lat))
    height = np.radians(abs(transform.e)) * 6371.0
    return np.repeat((width * height)[:, None], shape[1], axis=1)


def results():
    r = pd.read_csv(INDIA / "maxent/maxentResults.csv").iloc[0]
    return r


# ------------------------------------------------------------------ figures

def fig01(states, india, presences, cleaning):
    fig, ax = plt.subplots(figsize=(6.3, 6.6))
    states.plot(ax=ax, color="#f4f4f0", edgecolor="#a0a0a0", linewidth=0.3)
    india.boundary.plot(ax=ax, color="#333333", linewidth=0.6)
    ax.scatter(presences.lon, presences.lat, s=5, color="#1b7a5a", edgecolor="#0b3d2c", linewidth=0.2,
               label=f"Presence cells used in the model (n = {len(presences):,})", zorder=3)
    map_axes(ax)
    north_arrow_scale(ax)
    steps = dict(zip(cleaning.step, cleaning.records))
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.08), frameon=False, fontsize=7,
              title=f"{steps['Chromolaena odorata records in supplied workbook']:,} records; "
                    f"{steps['Exact duplicate coordinates (additional copies)']} duplicates removed",
              title_fontsize=6.5)
    ax.set_title("Occurrence records of $Chromolaena\\ odorata$ in India")
    fig.savefig(OUT / "fig01_study_area_occurrences.png")
    plt.close(fig)


def fig02(selected, stack, transform):
    cmaps = {"ndvi": "YlGn", "elev": "terrain", "bio12": "Blues", "bio15": "PuBu", "bio04": "magma",
             "bio02": "inferno", "bio14": "GnBu"}
    fig, axes = plt.subplots(2, 4, figsize=(7.2, 4.6))
    extent = extent_of(transform, stack.shape[:2])
    for ax, (j, name) in zip(axes.ravel(), enumerate(selected)):
        layer = stack[:, :, j]
        lo, hi = np.nanpercentile(layer, [1, 99])
        image = ax.imshow(np.ma.masked_invalid(layer[::2, ::2]), extent=extent, cmap=cmaps[name], vmin=lo, vmax=hi)
        ax.set_aspect(1 / np.cos(np.radians(22)))
        ax.set_xticks([])
        ax.set_yticks([])
        for spine in ax.spines.values():
            spine.set_visible(False)
        head, _, rest = UNITS[name].partition(" ")
        ax.set_title(f"({chr(97 + j)}) {head}\n{rest}" if name.startswith("bio") else f"({chr(97 + j)}) {UNITS[name]}",
                     fontsize=7.5)
        bar = fig.colorbar(image, ax=ax, fraction=0.045, pad=0.01)
        bar.ax.tick_params(labelsize=6, length=1.5)
    axes.ravel()[-1].axis("off")
    axes.ravel()[-1].text(0.02, 0.5, "All layers: 30 arc-seconds (~1 km),\nWGS84, masked to India.\n\n"
                          "Climate: WorldClim 2.1 (1970–2000)\nElevation: SRTM via WorldClim\n"
                          "NDVI: Sentinel-2 L2A, 2025,\nCloud Score+ masked", fontsize=7, va="center")
    fig.suptitle("Environmental predictors retained for the model", fontsize=10, y=1.0)
    fig.tight_layout()
    fig.savefig(OUT / "fig02_predictors.png")
    plt.close(fig)


def fig03(selected):
    corr = pd.read_csv(INDIA / "variable_selection/correlation_matrix.csv", index_col=0)
    names = [label(v) for v in corr.index]
    mask = np.triu(np.ones_like(corr, dtype=bool), k=1)
    fig, ax = plt.subplots(figsize=(6.6, 5.8))
    image = ax.imshow(np.ma.masked_where(mask, corr.values), cmap="RdBu_r", vmin=-1, vmax=1)
    for i in range(len(corr)):
        for j in range(i + 1):
            value = corr.values[i, j]
            if i != j:
                ax.text(j, i, f"{value:.1f}".replace("0.", ".").replace("-.", "−."), ha="center", va="center",
                        fontsize=4.6, color="white" if abs(value) >= 0.8 else "#222222")
    ax.set_xticks(range(len(names)), names, rotation=90)
    ax.set_yticks(range(len(names)), names)
    for ticks in (ax.get_xticklabels(), ax.get_yticklabels()):
        for tick, name in zip(ticks, corr.index):
            if name in selected:
                tick.set_fontweight("bold")
                tick.set_color("#b2182b")
    ax.tick_params(length=0)
    for spine in ax.spines.values():
        spine.set_visible(False)
    fig.colorbar(image, ax=ax, fraction=0.04, pad=0.02, label="Pearson r")
    ax.set_title("Correlation between candidate predictors (10,000 random cells)\n"
                 "Retained predictors in red; white values have |r| ≥ 0.8")
    fig.savefig(OUT / "fig03_predictor_correlations.png")
    plt.close(fig)


def fig04(suit, transform, india, presences, threshold):
    extent = extent_of(transform, suit.shape)
    fig, axes = plt.subplots(1, 2, figsize=(7.4, 4.5))
    image = axes[0].imshow(np.ma.masked_invalid(suit), extent=extent, cmap="YlOrRd", vmin=0, vmax=1)
    binary = np.where(np.isnan(suit), np.nan, (suit >= threshold).astype(float))
    axes[1].imshow(np.ma.masked_invalid(binary), extent=extent, cmap=ListedColormap(["#e8e6dc", "#c0392b"]),
                   norm=BoundaryNorm([-0.5, 0.5, 1.5], 2), interpolation="nearest")
    axes[1].scatter(presences.lon, presences.lat, s=1.2, color="black", linewidth=0, label="Presence cells")
    for ax, title in zip(axes, ["(a) Habitat suitability (cloglog)",
                                f"(b) Suitable / unsuitable (threshold {threshold:.3f})"]):
        india.boundary.plot(ax=ax, color="#333333", linewidth=0.4)
        map_axes(ax)
        ax.set_title(title)
    axes[1].set_ylabel("")
    north_arrow_scale(axes[0])
    bar = fig.colorbar(image, ax=axes[0], fraction=0.04, pad=0.02)
    bar.set_label("Relative suitability")
    axes[1].legend(handles=[Patch(color="#c0392b", label="Suitable"), Patch(color="#e8e6dc", label="Unsuitable"),
                            plt.Line2D([], [], marker="o", ls="", ms=2, color="black", label="Presence cells")],
                   loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=3, frameon=False, fontsize=6.5)
    fig.suptitle("Predicted habitat suitability of $Chromolaena\\ odorata$ across India", y=0.98)
    fig.tight_layout()
    fig.savefig(OUT / "fig04_habitat_suitability.png")
    plt.close(fig)


def fig05_and_table(suit, transform, states, threshold):
    area = cell_area_km2(transform, suit.shape)
    shapes = [(geom, i + 1) for i, geom in enumerate(states.geometry)]
    zones = rasterize(shapes, out_shape=suit.shape, transform=transform, fill=0, dtype="int32")
    rows = []
    for i, name in enumerate(states.STATE_UT):
        cells = (zones == i + 1) & np.isfinite(suit)
        if not cells.any():
            continue
        total = area[cells].sum()
        suitable = area[cells & (suit >= threshold)].sum()
        rows.append({"state_ut": name.title().replace("&", "and"), "area_km2": round(total),
                     "suitable_km2": round(suitable), "suitable_percent": round(100 * suitable / total, 1),
                     "mean_suitability": round(float(np.nanmean(suit[cells])), 3)})
    table = pd.DataFrame(rows).sort_values("suitable_km2", ascending=False)
    total_area = area[np.isfinite(suit)].sum()
    total_suitable = area[np.isfinite(suit) & (suit >= threshold)].sum()
    table.to_csv(TABLES / "suitable_area_by_state.csv", index=False)
    top = table.head(15).iloc[::-1]
    fig, ax = plt.subplots(figsize=(6.4, 4.4))
    bars = ax.barh(top.state_ut, top.suitable_km2 / 1000, color="#c0392b", height=0.65)
    for bar, pct in zip(bars, top.suitable_percent):
        ax.text(bar.get_width() + 1.5, bar.get_y() + bar.get_height() / 2, f"{pct:.0f}% of state",
                va="center", fontsize=7, color="#444444")
    ax.set_xlabel("Suitable area (thousand km²)")
    ax.set_xlim(0, top.suitable_km2.max() / 1000 * 1.25)
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_title(f"Suitable area by state/UT (top 15). India total: {total_suitable / 1e3:,.0f} thousand km² "
                 f"({100 * total_suitable / total_area:.1f}%)")
    fig.tight_layout()
    fig.savefig(OUT / "fig05_suitable_area_by_state.png")
    plt.close(fig)
    return total_suitable, total_area


def fig06(curves, presence_values, selected, r):
    order = sorted(selected, key=lambda v: -float(r[f"{v} permutation importance"]) - float(r[f"{v} contribution"]))
    fig, axes = plt.subplots(2, 4, figsize=(7.4, 4.0), sharey=True)
    for ax, (k, name) in zip(axes.ravel(), enumerate(order)):
        c = curves[curves.variable.eq(name)]
        ax.plot(c.value, c.marginal, color="#d62728", lw=1.6, label="Response curve")
        ax.set_ylim(0, 1.02)
        ax.set_title(f"({chr(97 + k)}) {label(name)}", fontsize=9)
        ax.set_xlabel(UNITS[name].split(" ", 1)[1] if name.startswith("bio") else UNITS[name], fontsize=7)
        ax.grid(color="#e5e5e5", lw=0.5)
        ax.spines[["top", "right"]].set_visible(False)
    for ax in axes[:, 0]:
        ax.set_ylabel("Suitability (cloglog)")
    axes.ravel()[-1].axis("off")
    axes.ravel()[-1].legend([plt.Line2D([], [], color="#d62728", lw=1.6)],
                            ["Response curve\n(other variables held\nat their average value)"], loc="center", frameon=False)
    fig.suptitle("Response curves (ordered by importance)", y=1.0)
    fig.tight_layout()
    fig.savefig(OUT / "fig06_response_curves.png")
    plt.close(fig)


def fig07(selected, r):
    table = pd.DataFrame({"variable": selected,
                          "contribution": [float(r[f"{v} contribution"]) for v in selected],
                          "permutation": [float(r[f"{v} permutation importance"]) for v in selected]})
    table = table.sort_values("contribution")
    table.iloc[::-1].round(1).to_csv(TABLES / "variable_importance.csv", index=False)
    y = np.arange(len(table))
    fig, ax = plt.subplots(figsize=(5.6, 3.4))
    ax.barh(y + 0.19, table.contribution, height=0.38, color="#2c7fb8", label="Percent contribution")
    ax.barh(y - 0.19, table.permutation, height=0.38, color="#f39c12", label="Permutation importance")
    for yy, a, b in zip(y, table.contribution, table.permutation):
        ax.text(a + 0.5, yy + 0.19, f"{a:.1f}", va="center", fontsize=6.5)
        ax.text(b + 0.5, yy - 0.19, f"{b:.1f}", va="center", fontsize=6.5)
    ax.set_yticks(y, [UNITS[v] for v in table.variable], fontsize=7.5)
    ax.set_xlabel("Importance (%)")
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(loc="lower right", frameon=False)
    ax.set_title("Relative importance of the predictors")
    fig.tight_layout()
    fig.savefig(OUT / "fig07_variable_importance.png")
    plt.close(fig)


def fig08(selected, r):
    panels = [("Training gain", "Regularized training gain", "(a) Regularized training gain"),
              ("Test gain", "Test gain", "(b) Test gain"), ("AUC", "Test AUC", "(c) Test AUC")]
    fig, axes = plt.subplots(1, 3, figsize=(7.4, 3.2), sharey=True)
    y = np.arange(len(selected))[::-1] + 1
    for ax, (metric, full_key, title) in zip(axes, panels):
        without = [float(r[f"{metric} without {v}"]) for v in selected]
        only = [float(r[f"{metric} with only {v}"]) for v in selected]
        full = float(r[full_key])
        ax.barh(y + 0.18, without, height=0.36, color="#76c7c0", label="Without variable")
        ax.barh(y - 0.18, only, height=0.36, color="#2c5aa0", label="With only variable")
        ax.barh([0], [full], height=0.5, color="#c0392b", label="All variables")
        ax.set_title(title, fontsize=9)
        if metric == "AUC":
            ax.set_xlim(0.5, 1.0)
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].set_yticks([*y, 0], [label(v) for v in selected] + ["All"])
    axes[1].legend(loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=3, frameon=False)
    fig.suptitle("Jackknife test of variable importance", y=1.0)
    fig.tight_layout()
    fig.savefig(OUT / "fig08_jackknife.png")
    plt.close(fig)


def auc3(value):
    # round half up, matching the MaxEnt results page (0.8985 -> 0.899)
    from decimal import Decimal, ROUND_HALF_UP
    return str(Decimal(str(value)).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP))


def fig09(r):
    om = pd.read_csv(INDIA / f"maxent/{SP}_omission.csv")
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.3))
    ax = axes[0]
    ax.plot(om["Fractional area"], 1 - om["Training omission"], color="#c0392b", lw=1.4,
            label=f"Training (AUC = {auc3(r['Training AUC'])})")
    ax.plot(om["Fractional area"], 1 - om["Test omission"], color="#2c5aa0", lw=1.4,
            label=f"Test (AUC = {auc3(r['Test AUC'])})")
    ax.plot([0, 1], [0, 1], color="black", lw=0.7, ls=":", label="Random (AUC = 0.5)")
    ax.set(xlim=(0, 1), ylim=(0, 1.01), xlabel="1 − specificity (fractional predicted area)",
           ylabel="Sensitivity (1 − omission)", title="(a) ROC curve")
    ax.legend(loc="lower right", frameon=False)
    ax = axes[1]
    om = om.sort_values("Corresponding cumulative value")
    ax.plot(om["Corresponding cumulative value"], om["Fractional area"], color="#2c7fb8", lw=1.3,
            label="Fraction of background predicted")
    ax.plot(om["Corresponding cumulative value"], om["Training omission"], color="#c0392b", lw=1.2,
            label="Omission, training")
    ax.plot(om["Corresponding cumulative value"], om["Test omission"], color="#8e44ad", lw=1.2,
            label="Omission, test")
    ax.plot([0, 100], [0, 1], color="black", lw=0.7, ls=":", label="Predicted omission")
    ax.set(xlim=(0, 100), ylim=(0, 1), xlabel="Cumulative threshold", ylabel="Fraction",
           title="(b) Omission and predicted area")
    ax.legend(loc="upper left", bbox_to_anchor=(0.05, 1.0), frameon=False, fontsize=7)
    for a in axes:
        a.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(OUT / "fig09_roc_omission.png")
    plt.close(fig)


def fig10(india, presences_region):
    cv = pd.read_csv(INDIA / "spatial_validation/spatial_cv.csv")
    names = {1: "Western Ghats", 2: "Eastern Ghats", 3: "Bengal–Jharkhand", 4: "Northeast", 5: "Andamans"}
    colours = ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd"]
    fig, axes = plt.subplots(1, 2, figsize=(7.4, 3.9), gridspec_kw={"width_ratios": [1, 1.15]})
    ax = axes[0]
    india.plot(ax=ax, color="#f4f4f0", edgecolor="#555555", linewidth=0.4)
    for region in range(1, 6):
        sub = presences_region[presences_region.region.eq(region)]
        ax.scatter(sub.lon, sub.lat, s=3, color=colours[region - 1], label=f"{region}. {names[region]} (n = {len(sub)})")
    map_axes(ax)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.13), ncol=2, fontsize=6, frameon=False, markerscale=1.5,
              columnspacing=0.8, handletextpad=0.3)
    ax.set_title("(a) Held-out regions")
    ax = axes[1]
    x = np.arange(len(cv))
    ax.bar(x - 0.2, cv.test_auc_vs_india_background, width=0.38, color="#7fa7d1", label="vs India background")
    ax.bar(x + 0.2, cv.test_auc_vs_region_background, width=0.38, color="#2c5aa0", label="Within held-out region")
    ax.axhline(0.5, color="black", lw=0.7, ls=":")
    ax.text(4.6, 0.51, "random", fontsize=6.5, ha="right")
    ax.set_xticks(x, [names[i] for i in cv.held_out_region], rotation=25, ha="right")
    ax.set(ylim=(0.4, 1.0), ylabel="Test AUC on held-out region", title="(b) Spatial cross-validation AUC")
    ax.legend(loc="upper right", frameon=False, fontsize=7)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(OUT / "fig10_spatial_cv.png")
    plt.close(fig)


def figA1(stack, transform):
    fig, axes = plt.subplots(4, 6, figsize=(7.4, 6.6))
    extent = extent_of(transform, stack.shape[:2])
    for ax in axes.ravel():
        ax.axis("off")
    for ax, (j, name) in zip(axes.ravel(), enumerate(PRIORITY)):
        layer = stack[::4, ::4, j]
        lo, hi = np.nanpercentile(layer, [1, 99])
        ax.imshow(np.ma.masked_invalid(layer), extent=extent, cmap="viridis", vmin=lo, vmax=hi)
        ax.set_aspect(1 / np.cos(np.radians(22)))
        ax.set_title(label(name), fontsize=7)
    fig.suptitle("All 22 candidate predictors, clipped to India (colour scaled 1st–99th percentile)", fontsize=9)
    fig.tight_layout()
    fig.savefig(OUT / "figA1_all_candidate_layers.png")
    plt.close(fig)


def figA2(suit, transform, india):
    alt, _ = read_grid(INDIA / f"sensitivity_ndvi_octdec/maxent/{SP}.asc")
    diff = alt - suit
    extent = extent_of(transform, suit.shape)
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 4.2))
    a = axes[0].imshow(np.ma.masked_invalid(alt), extent=extent, cmap="YlOrRd", vmin=0, vmax=1)
    b = axes[1].imshow(np.ma.masked_invalid(diff), extent=extent, cmap="PuOr_r", vmin=-0.4, vmax=0.4)
    for ax, title in zip(axes, ["(a) Suitability with Oct–Dec NDVI", "(b) Oct–Dec minus annual-NDVI model"]):
        india.boundary.plot(ax=ax, color="#333333", linewidth=0.4)
        map_axes(ax)
        ax.set_title(title)
    fig.colorbar(a, ax=axes[0], fraction=0.04, pad=0.02, label="Relative suitability")
    fig.colorbar(b, ax=axes[1], fraction=0.04, pad=0.02, label="Difference in suitability")
    valid = np.isfinite(diff)
    r = np.corrcoef(alt[valid], suit[valid])[0, 1]
    fig.suptitle(f"Sensitivity to the NDVI time window (cell-wise r = {r:.2f})", y=0.98)
    fig.tight_layout()
    fig.savefig(OUT / "figA2_ndvi_window_sensitivity.png")
    plt.close(fig)
    return r


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    TABLES.mkdir(parents=True, exist_ok=True)
    selected = json.loads((INDIA / "variable_selection/selected_variables.json").read_text())["variables"]
    r = results()
    india = gpd.read_file(ROOT / "data/raw/boundaries/india_soi_outline.geojson").to_crs(4326)
    states = gpd.read_file(ROOT / "data/raw/boundaries/india_soi_states.gpkg").to_crs(4326)
    cleaning = pd.read_csv(INDIA / "data_preparation/occurrence_cleaning.csv")

    stack, valid, transform = load_stack(PRIORITY, EXTENTS["india"])
    preds = pd.read_csv(INDIA / f"maxent/{SP}_samplePredictions.csv")
    row, col = cell_of(transform, preds.X.to_numpy(), preds.Y.to_numpy())
    presences = pd.DataFrame({"lon": transform.c + (col + 0.5) * transform.a,
                              "lat": transform.f + (row + 0.5) * transform.e})
    presence_values = {v: stack[row, col, PRIORITY.index(v)] for v in selected}

    suit, suit_transform = read_grid(INDIA / f"maxent/{SP}.asc")
    threshold = float(r["Maximum training sensitivity plus specificity Cloglog threshold"])

    fig01(states, india, presences, cleaning)
    fig02(selected, stack[:, :, [PRIORITY.index(v) for v in selected]], transform)
    fig03(selected)
    fig04(suit, suit_transform, india, presences, threshold)
    total_suitable, total_area = fig05_and_table(suit, suit_transform, states, threshold)
    curves = pd.read_csv(OUT / "data/response_curves.csv")
    fig06(curves, presence_values, selected, r)
    fig07(selected, r)
    fig08(selected, r)
    fig09(r)

    # spatial CV region membership, recomputed exactly as in india_spatial_validation.py
    from sklearn.cluster import KMeans
    cells = presences.drop_duplicates().reset_index(drop=True)
    km = KMeans(n_clusters=5, n_init=20, random_state=42).fit(cells[["lon", "lat"]])
    order = np.argsort(km.cluster_centers_[:, 0])
    cells["region"] = pd.Series(km.labels_).map({old: new + 1 for new, old in enumerate(order)})
    fig10(india, cells)
    figA1(stack, transform)
    r_window = figA2(suit, suit_transform, india)

    cv = json.loads((INDIA / "spatial_validation/spatial_cv_summary.json").read_text())
    alt = json.loads((INDIA / "sensitivity_ndvi_octdec/spatial_validation/spatial_cv_summary.json").read_text())
    alt_r = pd.read_csv(INDIA / "sensitivity_ndvi_octdec/maxent/maxentResults.csv").iloc[0]
    summary = pd.DataFrame([
        ("Training AUC", r["Training AUC"], alt_r["Training AUC"]),
        ("Test AUC (random 25%)", r["Test AUC"], alt_r["Test AUC"]),
        ("Test AUC SD (DeLong)", r["AUC Standard Deviation"], alt_r["AUC Standard Deviation"]),
        ("Regularized training gain", r["Regularized training gain"], alt_r["Regularized training gain"]),
        ("Test gain", r["Test gain"], alt_r["Test gain"]),
        ("Spatial CV AUC vs India background (mean)", cv["mean_test_auc_vs_india_background"],
         alt["mean_test_auc_vs_india_background"]),
        ("Spatial CV AUC within held-out region (mean)", cv["mean_test_auc_vs_region_background"],
         alt["mean_test_auc_vs_region_background"]),
        ("Spatial CV omission at T10 (mean)", cv["mean_test_omission_at_T10"], alt["mean_test_omission_at_T10"]),
        ("Suitable area, % of India (MTSS threshold)", 100 * total_suitable / total_area, np.nan),
        ("Cell-wise correlation of suitability maps", np.nan, r_window),
    ], columns=["metric", "annual NDVI (main)", "Oct–Dec NDVI (sensitivity)"])
    summary.round(3).to_csv(TABLES / "evaluation_summary.csv", index=False)
    print(summary.round(3).to_string(index=False))
    print(f"threshold {threshold}; suitable {total_suitable:,.0f} of {total_area:,.0f} km²")


if __name__ == "__main__":
    main()
