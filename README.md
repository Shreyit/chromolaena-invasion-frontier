<p align="center">
  <img src="docs/assets/frontier-banner.svg" alt="Chromolaena Invasion Frontier — ecological modelling across climate, terrain and vegetation" width="1200">
</p>

# Mapping the Invasion Frontier

### Modelling the Potential Distribution of *Chromolaena odorata* in India

A notebook-first species distribution modelling study using Python, climate data, elevation and Sentinel-2 NDVI.

[Assignment checklist](assignment.md) · [Start the notebook](notebooks/01_occurrence_audit.ipynb) · [Workflow](docs/WORKFLOW.md) · [Research structure](docs/ARCHITECTURE.md) · [30 arc-second grid](docs/RESOLUTION.md) · [Project notes](docs/PROJECT_BRAIN.md)

> **Current stage:** occurrence auditing in short, readable notebook cells. Environmental acquisition, geographic validation, MaxEnt modelling and final maps are still pending. The artwork is conceptual and does not show model predictions.

## Research question

**Where in India are environmental conditions potentially suitable for *Chromolaena odorata*, and how do climate, elevation and vegetation relate to that suitability?**

We use species presence records and environmental rasters. The workbook's `No of Indi` column is retained as metadata; it is not a community abundance matrix or the MaxEnt response. Suitability represents an environmental association under the fitted model, not proof of occupancy or inevitable invasion.

The [assignment checklist](assignment.md) records the required inputs, maps, diagnostics, evaluation and submission format directly from the supplied PDF. Use it to keep the analysis focused.

## How we work

The analysis and data checks live in the notebook. Use many short cells with ordinary pandas, NumPy and plotting operations. Keep the cleaning decisions visible: inspect missing values, flag coordinate problems, review duplicates and record retained/excluded counts before modelling.

The notebook contains no custom package imports, loops, comprehensions or subprocess commands. Separate source modules, a CLI and a separate test suite are not part of this workflow. Reproducibility comes from running cells in order, preserving original inputs, recording decisions and versions, and retaining source-row links and input fingerprints.

| Role | Tools | When needed |
| :--- | :--- | :--- |
| Tables and numeric checks | Python 3.11, pandas, NumPy, openpyxl | Occurrence audit |
| Notebook execution and plots | Cursor or VS Code, ipykernel, matplotlib | `notebooks` extra |
| Raster and spatial processing | rasterio, geopandas, shapely, pyproj | `geo` extra |
| MaxEnt-style modelling and evaluation | elapid, scikit-learn | `model` extra, including geospatial tools |
| Geographic inspection | QGIS; optional MCP integration | Separate GIS setup when needed |
| Sentinel-2 NDVI preparation | Google Earth Engine | Separate authenticated project when needed |

elapid is our selected Python MaxEnt implementation. Record its actual version, solver, feature classes, regularisation and background strategy when fitting. Its solver and output behaviour can differ from Java MaxEnt. glmnet is optional and is not installed here. [elapid documentation](https://earth-chris.github.io/elapid/install/)

## Data and resolution

| Input | Source | Use |
| :--- | :--- | :--- |
| Occurrences | [Supplied workbook](Sample%20Points_Species_dataset.xlsx), `Sheet1` | Select and audit the focal species. |
| BIO1–BIO19 | [WorldClim 2.1](https://www.worldclim.org/data/worldclim21.html) | Required climate predictors at native **30 arc-seconds**. |
| Elevation | SRTM or Copernicus DEM | Topographic predictor; select and cite a product. |
| Mean NDVI | [Sentinel-2 surface reflectance](https://developers.google.com/earth-engine/datasets/catalog/COPERNICUS_S2_SR_HARMONIZED) | Cloud/shadow-masked composite for a documented year or season. |
| Boundaries | Source to be selected | India occurrence map, study extent and justified accessible background. |

The workbook inventory, reproduced during setup on 16 October 2026, contains **79,889 records**, **53 stripped species labels**, **1,443 focal-species records**, and **1,303 unique focal coordinate pairs**. The 140 additional records at repeated coordinates remain traceable in the audit. These are inventory and numeric-audit counts, not a geographically validated modelling sample.

Use native WorldClim **30 arc-second climate** (`1/120°`, approximately 1 km) as the reference grid. Aggregate finer elevation and NDVI to it. The final predictors must share CRS, cell size, origin, extent and valid-data coverage. Resampling coarser climate to smaller cells does not create finer climate information; label and justify any fallback. See the [resolution policy](docs/RESOLUTION.md).

WorldClim represents 1970–2000. Record the NDVI dates and discuss the temporal mismatch. Source CRS, occurrence dates, coordinate uncertainty and workbook provenance remain unresolved.

## Getting started in Cursor or VS Code

Use Python **3.11** (recommended) or 3.12. With [uv](https://docs.astral.sh/uv/):

```bash
uv sync --locked --extra notebooks
```

Or use pip in a Python 3.11 virtual environment:

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Open the project folder in **Cursor or VS Code**, install the **Python** and **Jupyter** extensions, then open [01_occurrence_audit.ipynb](notebooks/01_occurrence_audit.ipynb). Use **Select Kernel → Python Environments** to choose `.venv/bin/python` on macOS/Linux or `.venv/Scripts/python.exe` on Windows. Run the cells from top to bottom.

Exports are optional and commented out. When ready, use a fresh audit folder and uncomment only the exports you need. The notebook retains flags, source identifiers, candidate records, exclusion records, summary counts and source/environment metadata. Candidates still need CRS, boundary, raster-cell and predictor-coverage checks.

Install additional tools when their analysis stage begins:

```bash
uv sync --locked --extra notebooks --extra geo
# Later, when fitting is ready:
uv sync --locked --extra notebooks --extra model
```

`pyproject.toml` describes the environment, `uv.lock` records resolved versions, and `requirements.txt` provides the audit/notebook environment for pip. There is no editable local-package installation.

## Repository layout

```text
chromolaena-invasion-frontier/
├── README.md
├── assignment.md                  # Required tasks and submission checklist
├── Assignment - I_SE_2026.pdf
├── Sample Points_Species_dataset.xlsx
├── notebooks/
│   └── 01_occurrence_audit.ipynb   # Visible analysis and data checks
├── requirements.txt               # Pinned audit/notebook dependencies
├── pyproject.toml                 # Environment and optional geo/model tools
├── uv.lock
├── .python-version
├── .vscode/extensions.json
├── config/                        # Planning templates; notebook parameters govern execution
├── data/
│   ├── manifest.csv               # Data provenance inventory
│   ├── raw/                       # Original inputs; do not overwrite
│   ├── interim/                   # Audit exports and intermediate processing
│   └── processed/                 # Inputs after geographic and raster checks
├── outputs/{maps,metrics,response_curves,models}/
├── logs/
├── references/literature.csv
├── docs/
│   ├── ARCHITECTURE.md
│   ├── WORKFLOW.md
│   ├── RESOLUTION.md
│   ├── PROJECT_BRAIN.md
│   └── assets/
└── scripts/generate_readme_assets.py  # Documentation artwork only
```

Keep large rasters and generated outputs outside ordinary Git history. `config/` holds proposed settings for later stages; the notebook currently uses its own visible input/species parameters and does not load those templates.

## Analysis sequence

<p align="center">
  <img src="docs/assets/workflow.gif" alt="Conceptual workflow: audit occurrences, align predictors, fit MaxEnt, evaluate and interpret" width="1200">
</p>

1. Audit occurrences and complete the India occurrence map.
2. Acquire, clip, align and inspect climate, elevation and NDVI; inventory units, coverage and collinearity.
3. Define accessible background, prepare presence/background samples and justify spatial validation.
4. Fit and evaluate elapid MaxEnt with documented settings.
5. Produce suitability maps, response curves and the required jackknife importance test; interpret the ecology and uncertainty.
6. Write the assessed report and package the required model outcomes using [assignment.md](assignment.md).

The current notebook implements the numeric audit and initial plots. The India occurrence map, predictor preparation and all model outputs remain to be completed.

## References and academic work

- [Assignment brief](Assignment%20-%20I_SE_2026.pdf) — Statistical Ecology, TISS Mumbai; requirements summarised in [assignment.md](assignment.md).
- [Fick & Hijmans (2017), WorldClim 2](https://doi.org/10.1002/joc.5086) — climate dataset citation.
- [elapid](https://earth-chris.github.io/elapid/) — cite the implementation/version actually used.
- [Merow, Smith & Silander (2013), a practical guide to MaxEnt](https://doi.org/10.1111/j.1600-0587.2013.07872.x) — modelling choices and interpretation.
- [Sentinel-2 catalog](https://developers.google.com/earth-engine/datasets/catalog/COPERNICUS_S2_SR_HARMONIZED) — NDVI input documentation.

The assignment requires the student's own analysis and language and states that direct AI-generated text leads to supplementary assessment. Verify AI-assisted code and write the assessed report in your own words from completed analysis. Cite every figure, table and dataset. Code licensing and source-data redistribution permissions remain to be resolved.
