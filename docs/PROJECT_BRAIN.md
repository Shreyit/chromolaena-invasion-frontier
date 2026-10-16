# Project brain

A living research and implementation brief for **chromolaena-invasion-frontier**. Update it when a decision is resolved, a dataset is acquired, or an analysis is completed. The [README](../README.md) is the public overview.

## Identity and scope

| Field | Decision |
| :--- | :--- |
| Repository | `chromolaena-invasion-frontier` |
| Project title | Mapping the Invasion Frontier: Modelling the Potential Distribution of Chromolaena odorata in India |
| Focal species | *Chromolaena odorata* |
| Geographic focus | India; analytical extent and background region to be justified |
| Core method | Python elapid MaxEnt with climate, elevation, and Sentinel-2 NDVI predictors; explicitly use the scikit-learn solver initially |
| Design principle | Species-specific research with configuration-driven, reusable processing code |
| Notebook interface | Cursor or VS Code with Python/Jupyter extensions and the project's `.venv` ipykernel |
| Current phase | Preparation scaffold: audit command, notebook, YAML configs and raster checks; modelling and ecological analysis remain pending |

## Verified inputs

### Assignment

Source: [Assignment - I_SE_2026.pdf](../Assignment%20-%20I_SE_2026.pdf), two pages, Statistical Ecology, Tata Institute of Social Sciences, Mumbai.

The assignment requires occurrence mapping and spatial checks; WorldClim 2.1 BIO1–BIO19 at 30 arc-seconds; SRTM or Copernicus elevation; and mean Sentinel-2 NDVI for a year or season. Environmental layers must have the same projection, resolution, and extent. Include a variable table and clipped-layer maps.

MaxEnt outputs must include a suitability map, response curves, and a jackknife variable-importance test. Discuss important variables and their ecological meaning, AUC and its weaknesses, overfitting, and applications to conservation, climate impacts, and invasive-species risk.

Submission: PDF report of approximately 2,500–3,000 words, Times New Roman 12-point; filename `Name_Enrol No._<Species Name>`; submit to TISSOL with a ZIP of MaxEnt outcomes. Cite all figures, tables, and datasets. The brief explicitly requires the student's own analysis and language and says direct AI-generated text leads to supplementary assessment.

### Occurrence workbook

Source: [Sample Points_Species_dataset.xlsx](../Sample%20Points_Species_dataset.xlsx). Inspected on **2026-10-14** with `openpyxl`, using read-only mode and cached cell values.

| Property | Observed value |
| :--- | :--- |
| Worksheet | `Sheet1` |
| Rows including header | 79,890 |
| Non-empty data rows | 79,889 |
| Columns | 9 |
| Distinct stripped species labels | 53 |
| Exact focal-species label | `Chromolaena odorata` |
| Focal-species records | 1,443 |
| Distinct exact coordinate pairs | 1,303 |
| Additional records sharing coordinates | 140 |
| Raw longitude range | 74.39833333 to approximately 95.979 |
| Raw latitude range | 7.02976304 to approximately 28.485 |

Exact column names, in order:

```text
ID, False ID, LON, LAT, Species Na, Family, Vegetation, Life Form, No of Indi
```

Coordinate ranges describe the workbook entries; they do not establish validity, national boundaries, CRS, or a cleaned sample size. Keep the original workbook unchanged. The assignment describes CSV occurrences, while the supplied artifact is XLSX; produce and document the species-filtered CSV during implementation.

To reproduce the focal-species counts with Python and `openpyxl` installed, run this from the repository root:

```python
from openpyxl import load_workbook

workbook = load_workbook(
    "Sample Points_Species_dataset.xlsx", read_only=True, data_only=True
)
sheet = workbook["Sheet1"]
rows = [
    row for row in sheet.iter_rows(min_row=2, values_only=True)
    if str(row[4]).strip() == "Chromolaena odorata"
]
print("Species records:", len(rows))
print("Distinct coordinate pairs:", len({(row[2], row[3]) for row in rows}))
workbook.close()
```

## Decisions still to resolve

| Decision | Evidence needed |
| :--- | :--- |
| Occurrence CRS and provenance | Dataset documentation or confirmation from the provider. |
| Study and background regions | Ecological justification, sampling coverage, and boundary provenance. |
| Repeated records and spatial thinning | Record context, raster cell occupancy, and sensitivity to sampling density. |
| Final grid extent and mask | EPSG:4326 and native WorldClim 30 arc-seconds selected; inherit reference transform once boundary and predictor coverage are resolved. |
| Elevation product | Product availability, coverage, release, and processing requirements. |
| NDVI period | Observation dates where available, cloud coverage, and seasonal relevance. |
| Predictor subset | Ecological rationale and correlation assessment within the analytical region. |
| Model API verification | elapid chosen, scikit-learn solver initially; inspect installed API before fitting and record actual version. No Java GUI dependency assumed. |
| Background sampling and validation | Bias assessment, reproducible seeds, spatial separation, and sufficient records per fold. |
| Model settings | Candidate feature classes, regularisation values, and documented selection criterion. |
| Licensing | Code-license choice and source-data redistribution permissions. |

WorldClim's 1970–2000 baseline and a recent Sentinel-2 composite represent different periods. Document that limitation when choosing the composite; see [WorldClim 2.1](https://www.worldclim.org/data/worldclim21.html) and the [Sentinel-2 surface reflectance catalog](https://developers.google.com/earth-engine/datasets/catalog/COPERNICUS_S2_SR_HARMONIZED).

## Implementation sequence

Implementation details are maintained in [architecture](ARCHITECTURE.md),
[workflow](WORKFLOW.md) and [resolution policy](RESOLUTION.md). The initial
notebook is [01_occurrence_audit.ipynb](../notebooks/01_occurrence_audit.ipynb).
The scaffold records scientific decisions as unresolved `null` settings rather
than silently selecting boundaries, NDVI periods or spatial block sizes.

1. **Occurrence audit:** export the focal species with source identifiers; validate numeric coordinates, CRS, and spatial plausibility; create an exclusions log and an occurrence map.
2. **Spatial contract:** specify study boundary, background region, output grid, and shared mask in configuration.
3. **Environmental preparation:** acquire and inventory sources, compute NDVI, align rasters, and record checksums and transformations.
4. **Modelling:** prepare presence and background inputs, run documented candidate settings, and save configuration and logs per run.
5. **Evaluation and interpretation:** compare validation results, inspect curves and jackknife outputs, export maps, and discuss limitations.
6. **Submission:** write the report from the completed analysis and package cited figures, tables, and MaxEnt outcomes.

Each milestone should produce inspectable artifacts before the next stage depends on it. Record actual outcomes in the README roadmap.

## Reproducibility contract

- Keep raw observations immutable and link cleaned records back to source identifiers.
- Put species, extents, dates, raster settings, and model settings in configuration.
- Record source URLs, dataset versions, acquisition dates, checksums, and processing steps.
- Pin the computational environment when code is introduced; save seeds and software versions with each run.
- Preserve counts and exclusion reasons through occurrence processing; verify raster alignment before modelling.
- Separate source inputs, intermediate products, model artifacts, and publication figures.
- Label illustrative artwork and actual model outputs clearly; publish measured results only after evaluation.
- Record material AI assistance and manually verify its code and suggested methods.

## Documentation assets

The README uses a custom SVG banner, a static SVG workflow, and an animated GIF workflow. All are generated locally by [generate_readme_assets.py](../scripts/generate_readme_assets.py). The GIF supplies animation in GitHub's image rendering; the static SVG offers an alternative without motion. These visuals are conceptual and contain no suitability predictions or real occurrence locations.
