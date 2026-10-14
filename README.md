<p align="center">
  <img src="docs/assets/frontier-banner.svg" alt="Chromolaena Invasion Frontier — ecological modelling across climate, terrain and vegetation" width="1200">
</p>

# Mapping the Invasion Frontier

### Modelling the Potential Distribution of *Chromolaena odorata* in India

Reproducible species distribution modelling using MaxEnt, climate data, elevation, Sentinel-2 NDVI, GIS, and AI-assisted geospatial workflows.

**India · Statistical ecology · Presence-only modelling · Reproducible research**

[Research question](#research-question) · [Data](#data-and-predictors) · [Workflow](#the-modelling-workflow) · [Getting started](#getting-started) · [Project brain](docs/PROJECT_BRAIN.md)

> **Project status — research setup.** The assignment brief and occurrence workbook are available. The workflow below is the implementation plan; environmental layers, modelling code, fitted models, and evaluation results have yet to be added. The artwork illustrates the workflow and does not depict model predictions.

## Research question

**Where in India are environmental conditions potentially suitable for *Chromolaena odorata*, and how do climate, elevation, and vegetation relate to that suitability?**

The project will combine recorded occurrences with environmental predictors to fit a MaxEnt model, map potential suitability, and interpret the environmental relationships behind its predictions. Its intended applications are invasive-species surveillance, conservation planning, and identifying areas for field investigation.

The species anchors the research question. The planned code will keep species selection, study extent, predictor selection, and model settings in configuration so the workflow can be adapted to other species.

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

## The modelling workflow

<p align="center">
  <img src="docs/assets/workflow.gif" alt="Animated planned workflow: curate occurrence records, align environmental layers, fit MaxEnt, evaluate, and interpret" width="1200">
</p>

<p align="center"><sub>Conceptual workflow · <a href="docs/assets/workflow.svg">View the static SVG</a></sub></p>

1. **Curate occurrences.** Filter the focal species, check coordinates and duplicate records, map observations, and document exclusions and any spatial thinning.
2. **Prepare environmental layers.** Acquire climate, elevation, and imagery; create NDVI; clip and align rasters; inspect coverage and predictor correlations.
3. **Fit MaxEnt.** Justify the background region and sampling strategy, record model settings, and compare candidate feature classes and regularisation values. [MaxEnt guidance](https://doi.org/10.1111/j.1600-0587.2013.07872.x)
4. **Evaluate predictions.** Design spatially separated validation where feasible. Report held-out AUC alongside omission behaviour, fold variability, and evidence of overfitting; explain how background selection and spatial dependence affect interpretation.
5. **Interpret and communicate.** Export the suitability map, response curves, and jackknife results. Discuss ecological plausibility, uncertainty, and the limits of using suitability to guide invasion surveillance.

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

The repository currently contains:

```text
chromolaena-invasion-frontier/
├── README.md
├── Assignment - I_SE_2026.pdf
├── Sample Points_Species_dataset.xlsx
├── docs/
│   ├── PROJECT_BRAIN.md          # Research brief, decisions, and next steps
│   └── assets/
│       ├── frontier-banner.svg  # Custom vector artwork
│       ├── workflow.svg         # Static workflow
│       └── workflow.gif         # Animated workflow
└── scripts/
    └── generate_readme_assets.py # Rebuild documentation visuals
```

The proposed modelling layout is:

```text
configs/        # Species, extent, grid, predictor, and model settings
data/           # Raw references, intermediate layers, and processed inputs
src/            # Reusable occurrence, raster, modelling, and evaluation code
notebooks/      # Exploration and ecological interpretation
outputs/        # Run-specific maps, models, diagnostics, and logs
reports/        # Figures, tables, and the final report
```

These modelling directories will be introduced with their implementations. Track large raster inputs through manifests and checksums rather than adding them to ordinary Git history.

## Getting started

```bash
git clone https://github.com/Shreyit/chromolaena-invasion-frontier.git
cd chromolaena-invasion-frontier
```

Start with the [project brain](docs/PROJECT_BRAIN.md) and [assignment brief](Assignment%20-%20I_SE_2026.pdf), then inspect the occurrence workbook. The first implementation milestone is a reproducible occurrence audit and species-filtered export.

The planned tooling is **Python** for data and raster processing, **QGIS** for spatial inspection, **Google Earth Engine or Copernicus Data Space** for Sentinel-2 access, and **MaxEnt** for modelling. Dependency pins, installation instructions, and model execution commands will accompany the implementation.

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
- [ ] Export and validate focal-species occurrences; document the source CRS.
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
