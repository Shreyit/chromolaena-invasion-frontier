"""Screen India-wide predictors with the same rule as the Odisha notebook.

Predeclared ecological priority (vegetation, terrain, winter cold, water supply,
seasonality, then the rest), drop any variable with |Pearson r| >= 0.8 to one
already retained, cap at 7. Correlations use random background cells across
India only (no presence data, no model performance).

Writes outputs/india/variable_selection/:
  predictor_selection.csv, correlation_matrix.csv, predictor_correlations.png,
  environmental_variables.csv, selected_variables.json

Run:  .venv/bin/python scripts/india_select_variables.py
"""
from pathlib import Path
import json

import numpy as np, pandas as pd, rasterio
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
CONFIG = json.loads((ROOT / "config/analysis.json").read_text())
OUT = ROOT / "outputs/india/variable_selection"
# Same order as the Odisha notebook (section 7); slope appended because Odisha had no slope layer.
PRIORITY = ["ndvi", "elev", "bio06", "bio12", "bio15", "bio04", "bio02", "bio05", "bio14", "bio03", "bio01",
            "bio13", "bio07", "bio16", "bio17", "bio10", "bio11", "bio08", "bio09", "bio18", "bio19", "slope"]


def main():
    import sys
    sys.path.insert(0, str(ROOT / "scripts"))
    from maxent_java_style import load_stack, EXTENTS

    extent = EXTENTS["india"]
    OUT.mkdir(parents=True, exist_ok=True)
    stack, valid, _ = load_stack(PRIORITY, extent)
    rng = np.random.default_rng(CONFIG["seed"])
    cells = rng.choice(np.flatnonzero(valid.ravel()), CONFIG["background_size"], replace=False)
    sample = pd.DataFrame(stack.reshape(-1, len(PRIORITY))[cells], columns=PRIORITY)
    corr = sample.corr()
    corr.round(3).to_csv(OUT / "correlation_matrix.csv")

    retained, rows = [], []
    for name in PRIORITY:
        partner = corr.loc[name, retained].abs().idxmax() if retained else None
        r = float(corr.loc[name, partner]) if partner else np.nan
        if sample[name].std() <= 1e-10:
            decision = "not retained: constant"
        elif partner and abs(r) >= CONFIG["correlation_limit"]:
            decision = f"not retained: |r| >= {CONFIG['correlation_limit']} with {partner}"
        elif len(retained) >= CONFIG["max_predictors"]:
            decision = "not retained: predictor cap reached"
        else:
            decision = "retained"
            retained.append(name)
        rows.append({"priority": len(rows) + 1, "variable": name, "retained": decision == "retained",
                     "most_correlated_retained": partner, "r": round(r, 3) if partner else None,
                     "decision": decision})
    table = pd.DataFrame(rows)
    table.to_csv(OUT / "predictor_selection.csv", index=False)
    (OUT / "selected_variables.json").write_text(json.dumps({"variables": retained}, indent=2) + "\n")

    inventory = pd.read_csv(ROOT / "data/raw/national/environmental_variables.csv")
    inventory["key"] = inventory.variable.str.replace(r"^bio(\d)$", r"bio0\1", regex=True).replace(
        {"elevation": "elev"})
    inventory = inventory.drop(columns=["final_model_selection"], errors="ignore")
    inventory = inventory.merge(table[["variable", "retained", "decision"]].rename(columns={"variable": "key"}),
                                on="key", how="left")
    ndvi = json.loads((ROOT / "data/processed/predictors_india/ndvi_annual.provenance.json").read_text())
    inventory.loc[inventory.key.eq("ndvi"), ["description", "source", "period"]] = [
        "Mean NDVI (Sentinel-2 surface reflectance, Cloud Score+ masked)", "Copernicus Sentinel-2 via Google Earth Engine",
        f"{ndvi['start_date']} to 2025-12-31"]
    if not inventory.key.eq("slope").any():
        inventory = pd.concat([inventory, pd.DataFrame([{
            "variable": "slope", "key": "slope", "description": "Slope derived from elevation", "units": "degrees",
            "source": "Derived from SRTM-based WorldClim elevation", "period": "static",
            "reference_resolution": "30 arc-seconds"}])], ignore_index=True)
        inventory = inventory.merge(table[["variable", "retained", "decision"]].rename(columns={"variable": "key"}),
                                    on="key", how="left", suffixes=("_x", ""))
        inventory["retained"] = inventory["retained"].fillna(inventory.pop("retained_x"))
        inventory["decision"] = inventory["decision"].fillna(inventory.pop("decision_x"))
    inventory.drop(columns="key").to_csv(OUT / "environmental_variables.csv", index=False)

    fig, ax = plt.subplots(figsize=(10, 8.5))
    image = ax.imshow(corr, cmap="RdBu_r", vmin=-1, vmax=1)
    ax.set_xticks(range(len(PRIORITY)), PRIORITY, rotation=90, fontsize=8)
    ax.set_yticks(range(len(PRIORITY)), PRIORITY, fontsize=8)
    for i, name in enumerate(PRIORITY):
        if name in retained:
            ax.get_xticklabels()[i].set_fontweight("bold")
            ax.get_yticklabels()[i].set_fontweight("bold")
    fig.colorbar(image, ax=ax, fraction=0.04, label="Pearson r (10,000 random cells across India)")
    ax.set_title("Predictor correlations, India (bold = retained)")
    fig.tight_layout()
    fig.savefig(OUT / "predictor_correlations.png", dpi=150)
    print(table.to_string(index=False))
    print("\nRetained:", " ".join(retained))


if __name__ == "__main__":
    main()
