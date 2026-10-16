<p align="center">
  <img src="docs/assets/frontier-banner.svg" alt="Chromolaena Invasion Frontier — ecological modelling across climate, terrain and vegetation" width="1200">
</p>

# Mapping the Invasion Frontier

### Modelling the Potential Distribution of *Chromolaena odorata* in India

Python-first, reproducible species distribution modelling using elapid MaxEnt, climate data, elevation, Sentinel-2 NDVI, GIS, and AI-assisted geospatial workflows.

**India · Statistical ecology · Presence-only modelling · Reproducible research**

[Architecture](docs/ARCHITECTURE.md) · [Workflow](docs/WORKFLOW.md) · [30 arc-second grid](docs/RESOLUTION.md) · [Starter notebook](notebooks/01_occurrence_audit.ipynb) · [Getting started](#getting-started) · [Project brain](docs/PROJECT_BRAIN.md)

> **Project status — runnable preparation scaffold.** Occurrence auditing, a starter notebook, YAML configurations, and raster-alignment checks are implemented. Environmental acquisition, fitting, spatial evaluation, and final maps are subsequent milestones. No fitted model or performance result is claimed. The artwork illustrates the workflow and does not depict model predictions.

## Research question

**Where in India are environmental conditions potentially suitable for *Chromolaena odorata*, and how do climate, elevation, and vegetation relate to that suitability?**

The project will combine recorded occurrences with environmental predictors to fit a MaxEnt model, map potential suitability, and interpret the environmental relationships behind its predictions. Its intended applications are invasive-species surveillance, conservation planning, and identifying areas for field investigation.

The species anchors the research question. The planned code will keep species selection, study extent, predictor selection, and model settings in configuration so the workflow can be adapted to other species.

## Project stack

This is a **presence–background, single-species SDM**, using occurrence records and raster predictors. The supplied workbook's abundance column is preserved for provenance; it is not a community abundance matrix or the model response.

| Role | Tools | Installation stage |
| :--- | :--- | :--- |
| Occurrence audit | Python 3.11, NumPy, pandas, openpyxl, PyYAML | Base environment |
| Raster and spatial processing | rasterio, geopandas, shapely, pyproj | `geo` extra |
| MaxEnt-style fitting and evaluation | elapid, scikit-learn | `model` extra, includes `geo` |
| Exploration and checks | Cursor or VS Code, ipykernel, matplotlib, pytest, Git | Editor extensions plus `notebooks` and `dev` extras |
| GIS inspection | QGIS and optional QGIS MCP integration | Separate desktop/server setup |
| NDVI preparation | Google Earth Engine, Sentinel-2 surface reflectance | Separate authenticated project |

Use **elapid**, with an explicitly recorded solver, feature settings, regularisation and background strategy. It is not assumed to reproduce Java MaxEnt settings or outputs exactly. The initial solver will be scikit-learn; glmnet is optional and has separate installation considerations. Verify the installed API before implementing fitting. [elapid installation and solver documentation](https://earth-chris.github.io/elapid/install/)

statsmodels and other model comparisons can be added when needed. scikit-bio, PyMC, microbiome and ecopy are outside the first version. QGIS MCP and Earth Engine are planned integrations; this scaffold does not connect or authenticate them.

## A first look at the data

The following counts were checked directly against the supplied workbook on **14 October 2026**.

| Workbook snapshot | Verified count |
| :--- | ---: |
| Non-empty data rows, across all species | 79,889 |
| Distinct species labels | 53 |
| Rows labelled `Chromolaena odorata` | 1,443 |
| Distinct longitude–latitude pairs for that label | 1,303 |
| Additional rows sharing those coordinate pairs | 140 |

The 1,303 coordinate pairs are a **raw inventory**, before checking coordinate reference system, spatial errors, study boundaries, or occupancy of the same modelling cell. Shared coordinates may represent repeated observations; retain their provenance before deciding how to consolidate them.

Source: [Sample Points_Species_dataset.xlsx](Sample%20Points_Species_dataset.xlsx). The verified schema and audit procedure are documented in the [project brain](docs/PROJECT_BRAIN.md#verified-inputs).

## Data and predictors

| Input | Source | Planned use |
| :--- | :--- | :--- |
| Species occurrences | Supplied workbook: `Sheet1` | Select the focal species; validate and prepare presence records. |
| BIO1–BIO19 | [WorldClim 2.1](https://www.worldclim.org/data/worldclim21.html) | Start with the 19 bioclimatic predictors, then document a justified subset. |
| Elevation | [SRTM](https://developers.google.com/earth-engine/datasets/catalog/USGS_SRTMGL1_003) or [Copernicus DEM](https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM) | Represent topographic context; record the chosen product and release. |
| Vegetation greenness | [Sentinel-2 surface reflectance](https://developers.google.com/earth-engine/datasets/catalog/COPERNICUS_S2_SR_HARMONIZED) | Build a cloud-masked mean NDVI composite for a documented year or season. |
| Study boundary | Source to be selected | Define clipping, accessible background, and prediction regions explicitly. |

WorldClim 2.1 describes the **1970–2000 climate baseline**. The assignment specifies 30 arc-second climate layers, approximately 1 km; the ground size of these angular cells varies with latitude. Record the Sentinel-2 composite dates and discuss their temporal mismatch with that climate baseline. [WorldClim documentation](https://www.worldclim.org/data/worldclim21.html)

For Sentinel-2, calculate `NDVI = (B8 − B4) / (B8 + B4)` using near-infrared and red surface reflectance. Both bands have a native 10 m pixel size. Aggregate the vegetation layer to the modelling grid and record cloud and shadow masking, compositing, and resampling choices. [Sentinel-2 band reference](https://developers.google.com/earth-engine/datasets/catalog/COPERNICUS_S2_SR_HARMONIZED)

Every final predictor must share a documented **CRS, cell size, grid origin, extent, and NoData mask**. Publish a variable inventory with units, sources, dates, transformations, and selection rationale.

**Resolution policy:** use native 30 arc-second WorldClim climate (`1/120°`, approximately 1 km) as the common EPSG:4326 modelling grid. Aggregate finer elevation and NDVI to it. If a coarser climate source must be resampled, record its original resolution and the reason, enable the fallback explicitly, and label the result as resampled. Smaller cells do not create additional climate information. Native WorldClim 30 arc-second data are available, so artificial upsampling is unnecessary for the preferred workflow. See the [grid and fallback policy](docs/RESOLUTION.md).

## The modelling workflow

<p align="center">
  <img src="docs/assets/workflow.gif" alt="Animated planned workflow: curate occurrence records, align environmental layers, fit MaxEnt, evaluate, and interpret" width="1200">
</p>

<p align="center"><sub>Conceptual workflow · <a href="docs/assets/workflow.svg">View the static SVG</a></sub></p>

1. **Curate occurrences.** Filter the focal species, check coordinates and duplicate records, map observations, and document exclusions and any spatial thinning.
2. **Prepare environmental layers.** Acquire climate, elevation, and imagery; create NDVI; clip and align rasters; inspect coverage and predictor correlations.
3. **Fit elapid MaxEnt.** Justify the background region and sampling strategy, record model settings, and compare candidate feature classes and regularisation values inside training partitions. [MaxEnt guidance](https://doi.org/10.1111/j.1600-0587.2013.07872.x)
4. **Evaluate predictions.** Design spatially separated validation where feasible. Report held-out AUC alongside omission behaviour, fold variability, and evidence of overfitting; explain how background selection and spatial dependence affect interpretation.
5. **Interpret and communicate.** Export the suitability map, response curves, permutation importance and refit jackknife results. Document how these differ from Java-specific contributions or gain outputs. Discuss ecological plausibility, uncertainty, and the limits of using suitability to guide invasion surveillance.

[MaxEnt](https://biodiversityinformatics.amnh.org/open_source/maxent/) relates occurrence localities to environmental grids. Treat its output here as modelled environmental suitability; interpreting it as probability of presence requires additional assumptions. Field verification and ecological context remain part of interpreting an invasion frontier.

## Expected research outputs

| Deliverable | What it should contain |
| :--- | :--- |
| Occurrence audit and map | Raw-to-retained counts, spatial checks, exclusions, and study extent. |
| Environmental inventory | Predictor sources, units, temporal coverage, grid properties, and selection decisions. |
| Predictor maps | Clipped climate, elevation, and NDVI layers with readable legends. |
| Suitability map | MaxEnt output with its scale, projection, study boundary, and interpretation. |
| Model diagnostics | Response curves, jackknife results, and variable contribution summaries. |
| Evaluation summary | Validation design, AUC limitations, omission behaviour, and overfitting assessment. |
| Reproducibility record | Versions, configuration, seeds, input provenance, and run logs. |
| Research report | Student-authored ecological interpretation supported by cited figures and tables. |

These are planned deliverables. No suitability map, variable ranking, or performance score has been produced yet.

## Repository layout

The preparation scaffold contains:

```text
chromolaena-invasion-frontier/
├── README.md
├── pyproject.toml                # Minimal base plus geo/model/notebooks/dev extras
├── uv.lock                       # Resolved environment, including optional extras
├── requirements.txt              # Pinned notebook + audit environment for pip
├── .python-version               # Python 3.11
├── .gitignore
├── Assignment - I_SE_2026.pdf
├── Sample Points_Species_dataset.xlsx
├── config/
│   ├── study_area.yaml           # Species, source columns, pending boundaries, 30s grid
│   ├── predictors.yaml           # Climate, elevation, NDVI and resampling policy
│   └── model.yaml                # Proposed elapid settings and spatial validation
├── data/
│   ├── manifest.csv              # Source inventory; planned is distinct from acquired
│   ├── raw/                      # Immutable sources
│   ├── interim/                  # Audit runs and processing intermediates
│   └── processed/                # Validated modelling inputs
├── notebooks/
│   └── 01_occurrence_audit.ipynb  # Ready to run; no saved analytical outputs
├── src/chromolaena_sdm/
│   ├── occurrence.py             # Coordinate audit, exclusions, provenance
│   ├── raster_validation.py      # Common-grid and effective-mask checks
│   └── cli.py                    # Audit and raster-validation commands
├── tests/
│   ├── test_cli.py
│   ├── test_occurrence.py
│   └── test_rasters.py
├── outputs/{maps,metrics,response_curves,models}/
├── logs/
├── references/literature.csv
├── docs/
│   ├── ARCHITECTURE.md            # Components, data contracts, tools and future modules
│   ├── WORKFLOW.md                # Stages, commands and evaluation design
│   ├── RESOLUTION.md              # Native 30s grid and explicit coarser-source fallback
│   ├── PROJECT_BRAIN.md           # Research brief, decisions, and next steps
│   └── assets/
│       ├── frontier-banner.svg  # Custom vector artwork
│       ├── workflow.svg         # Static workflow
│       └── workflow.gif         # Animated workflow
└── scripts/
    └── generate_readme_assets.py # Rebuild documentation visuals
```

Add predictor preparation, sampling, modelling, evaluation and mapping modules as their input contracts are resolved; their responsibilities are described in the [architecture](docs/ARCHITECTURE.md). Track large raster inputs through manifests and checksums rather than adding them to ordinary Git history.

## Getting started

```bash
git clone https://github.com/Shreyit/chromolaena-invasion-frontier.git
cd chromolaena-invasion-frontier
```

Use Python **3.11** (recommended) or 3.12. The project does not target the system's newer Python versions yet. With [uv](https://docs.astral.sh/uv/), install the audit, notebook and test environment:

```bash
uv sync --locked --extra notebooks --extra dev
uv run --locked chromolaena-sdm audit-occurrences --output-dir data/interim/audit-001
uv run --locked pytest
```

Open the project folder in **Cursor or VS Code**, install the **Python** (`ms-python.python`) and **Jupyter** (`ms-toolsai.jupyter`) extensions, then open [01_occurrence_audit.ipynb](notebooks/01_occurrence_audit.ipynb). Choose **Select Kernel → Python Environments** and select the project's `.venv` interpreter (`.venv/bin/python` on macOS/Linux, `.venv/Scripts/python.exe` on Windows). The `notebooks` extra supplies ipykernel for executing cells inside the editor.

The notebook inspects the supplied workbook and shows the audit flags, counts and candidate coordinates. It has no saved analysis outputs. Its optional export cell is disabled initially. Candidates still require confirmed CRS, study-boundary checks, cell consolidation and predictor coverage before modelling.

For pip, `requirements.txt` contains the pinned audit, notebook and test environment plus the editable local package:

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Then open the notebook in Cursor or VS Code and select that virtual environment as its kernel.

Install the geospatial or model stage only when ready:

```bash
uv sync --locked --extra notebooks --extra dev --extra geo
# Later, after predictors and the validation design are ready:
uv sync --locked --extra notebooks --extra dev --extra model
```

The lock records resolved versions for all extras; only selected extras are installed. Raster tests skip when `geo` is absent. There is no fitting command yet. Confirm boundaries, occurrence CRS and NDVI dates in `config/` before preparing modelling samples. See the [workflow](docs/WORKFLOW.md) and [assignment brief](Assignment%20-%20I_SE_2026.pdf).

To rebuild the README visuals only, use Python with Pillow installed:

```bash
python3 scripts/generate_readme_assets.py
```

## AI-assisted work

AI assistance can support code scaffolding, GIS automation, debugging, and documentation. Record material assistance and verify generated code against the data and the intended methodology. Scientific choices, interpretation, and the submitted report remain the student's responsibility.

The [assignment brief](Assignment%20-%20I_SE_2026.pdf) requires the submission to reflect the student's own analysis and language, and states that direct use of AI-generated text leads to supplementary assessment. This README is project documentation; write the assessed report in your own words from your completed analysis.

## Roadmap

- [x] Establish the project identity, research brief, and visual documentation.
- [x] Inspect the supplied workbook and verify the focal-species record counts.
- [x] Add the Python package, staged environment, starter notebook and occurrence-audit command.
- [x] Specify the 30 arc-second grid policy and implement raster-alignment checks.
- [ ] Complete geographic occurrence validation and confirm source CRS.
- [ ] Define the study extent, accessible background, and common raster grid.
- [ ] Acquire environmental layers and document the NDVI composite period.
- [ ] Align predictors and assess their coverage and correlations.
- [ ] Implement, tune, and evaluate MaxEnt runs.
- [ ] Produce maps, diagnostics, uncertainty discussion, and the final report.

## References and attribution

- [Assignment brief](Assignment%20-%20I_SE_2026.pdf) — Statistical Ecology, BS in Analytics and Sustainability Studies, Tata Institute of Social Sciences, Mumbai.
- [Fick & Hijmans (2017), WorldClim 2](https://doi.org/10.1002/joc.5086) — climate dataset citation, also provided in the [WorldClim documentation](https://www.worldclim.org/data/worldclim21.html).
- [MaxEnt software and publications](https://biodiversityinformatics.amnh.org/open_source/maxent/) — cite the software version actually used in the analysis.
- [Merow, Smith & Silander (2013), A practical guide to MaxEnt](https://doi.org/10.1111/j.1600-0587.2013.07872.x) — input choices, settings, and interpretation.
- [Sentinel-2 surface reflectance catalog](https://developers.google.com/earth-engine/datasets/catalog/COPERNICUS_S2_SR_HARMONIZED), [SRTM catalog](https://developers.google.com/earth-engine/datasets/catalog/USGS_SRTMGL1_003), and [Copernicus DEM collection](https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM) — cite the products actually selected.

The supplied workbook's original provenance, coordinate reference system, observation dates, and redistribution terms still need confirmation. No repository license has been selected; document code licensing and source-data permissions separately.

<details>
<summary><strong>GitHub repository description and topics</strong></summary>

**Repository:** `chromolaena-invasion-frontier`

**Description:** Reproducible species distribution modelling using MaxEnt, climate data, elevation, Sentinel-2 NDVI, GIS, and AI-assisted geospatial workflows.

**Topics:**

```text
species-distribution-modelling, maxent, statistical-ecology,
invasive-species, chromolaena-odorata, gis, remote-sensing,
python, reproducible-research
```

</details>
