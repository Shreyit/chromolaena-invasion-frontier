<div align="center">

# Mapping the Invasion Frontier

### Environmental suitability of *Chromolaena odorata* across India

**Species distribution modelling · Climate, terrain and vegetation · Reproducible Python research**

[Explore the notebook](notebooks/india_analysis.ipynb) · [Read the report](docs/report/latex/main.pdf) · [Reproduce the analysis](docs/WORKFLOW.md) · [Assignment checklist](assignment.md)

</div>

![India-wide continuous habitat suitability and thresholded suitability with presence locations](outputs/india/report_figures/fig04_habitat_suitability.png)

*National prediction at 30 arc-seconds: continuous cloglog suitability on the left; thresholded suitability and modelled presence locations on the right. The threshold is 0.2972, chosen by maximum training sensitivity plus specificity. These are fitted model outputs; predicted suitability does not establish occupancy or inevitable invasion.*

## Abstract

Where in India are environmental conditions potentially suitable for *Chromolaena odorata*, and which environmental associations shape that pattern? This study combines supplied occurrence records with WorldClim 2.1 climate, SRTM-derived elevation and annual Sentinel-2 NDVI on a common 30 arc-second grid. Occurrence preparation reduces 1,443 records to 1,232 usable presence cells. Seven predictors are retained after ecological prioritisation and correlation screening. A Python MaxEnt implementation achieves random-test AUC of **0.907**, while five-region spatial validation yields mean AUC of **0.836** against India-wide background and **0.763** within held-out regions. Higher suitability follows parts of the Western and Eastern Ghats, sub-Himalayan eastern India, the Northeast and the Andaman Islands. Vegetation greenness and temperature variability feature prominently in the diagnostics. Approximately **18.1% of the mapped area** exceeds the selected suitability threshold. Spatial omission and environmental novelty identify substantial limits to geographic transfer. The results support prioritising field surveillance and ecological investigation, with sampling bias, temporal mismatch and model extrapolation central to their interpretation.

## Research at a glance

| Component | This study |
| :--- | :--- |
| Focal species | *Chromolaena odorata* |
| Geographic scope | India, including islands represented by the study boundary |
| Data design | Species presences and environmental background; background points are not confirmed absences |
| Model grid | EPSG:4326, 30 arc-seconds (`1/120°`), approximately 1 km; 3,641 × 3,509 cells |
| Main vegetation input | Mean Sentinel-2 NDVI, January–December 2025 |
| Sensitivity analysis | October–December 2025 NDVI |
| Training / random-test presences | 924 / 308 |
| Evaluation | Random 25% test split and five-region spatial cross-validation with a 20 km buffer |
| Deliverables | Suitability maps, response curves, jackknife tests, importance diagnostics, spatial evaluation, survey-priority and novelty maps |

The model uses **elapid feature and regularisation utilities with a custom penalised MaxEnt objective**. Its Java-style results files were produced by Python, rather than the Java software or `elapid.MaxentModel`. Contribution percentages are approximations; equivalence with Java MaxEnt is not assumed. The implementation is in [maxent_java_style.py](scripts/maxent_java_style.py).

## 1. From observations to modelling locations

The supplied workbook contains repeated observations and uneven geographic sampling. Each retained model location represents one environmental grid cell.

| Audit stage | Count |
| :--- | ---: |
| Focal-species records in the supplied workbook | 1,443 |
| Records with missing, malformed or numerically invalid coordinates | 0 |
| Additional records sharing exact coordinate pairs | 140 |
| Distinct coordinate pairs | 1,303 |
| Focal records outside the national boundary | 3 |
| Records without predictor data, including outside-boundary/coastal cells | 5 |
| Final presence cells after coverage checks and cell consolidation | **1,232** |

The five records without predictor data are a separate coverage count that includes outside-boundary/coastal cases; do not subtract both exclusion counts as independent steps. The full audit is in [occurrence_cleaning.csv](outputs/india/data_preparation/occurrence_cleaning.csv), with [reviewed records](outputs/india/data_preparation/occurrence_records_reviewed.csv) and [state counts](outputs/india/data_preparation/occurrences_by_state.csv).

![India study boundary and the geographic distribution of occurrence records](outputs/india/report_figures/fig01_study_area_occurrences.png)

*Occurrences cluster in particular regions. This pattern reflects survey coverage as well as the species' recorded distribution; unsampled areas cannot be treated as confirmed absences.*

## 2. Environmental evidence and predictor selection

| Input | Source and period | Role |
| :--- | :--- | :--- |
| BIO1–BIO19 | WorldClim 2.1, 1970–2000 | Climate candidates, acquired at native 30 arc-seconds |
| Elevation | SRTM-derived WorldClim elevation | Terrain and broad elevational context |
| NDVI | Sentinel-2 surface reflectance, 2025 | Vegetation greenness; annual main composite and seasonal sensitivity |
| National/state boundaries | Survey of India | Clipping, mapping and state summaries |
| Occurrences | Supplied course workbook | Presence records and traceable cleaning |

Screening uses an ecological priority order, a pairwise correlation cutoff of `|r| ≥ 0.8` and a cap of seven retained variables, assessed on sampled national environmental cells. The retained set is **NDVI, elevation, BIO12, BIO15, BIO4, BIO2 and BIO14**. See the [variable inventory](outputs/india/variable_selection/environmental_variables.csv) and [selection decisions](outputs/india/variable_selection/predictor_selection.csv).

The NDVI composite uses Cloud Score+ `cs_cdf ≥ 0.6` and at least three contributing clear granules. Earth Engine evaluates it at the requested 30 arc-second scale; the workflow does not explicitly average every native 10 m pixel. Angular cells vary in ground area with latitude. Dates, grids, processing details and source/output hashes are saved in the [annual NDVI provenance](data/processed/predictors_india/ndvi_annual.provenance.json) and explained in [NDVI methods](docs/NDVI_METHOD.md).

<details>
<summary><strong>View predictor maps and correlation screening</strong></summary>

![The seven selected environmental predictors mapped across India](outputs/india/report_figures/fig02_predictors.png)

*Climate, terrain and vegetation inputs for the national model.*

![Correlation matrix for environmental predictor screening](outputs/india/report_figures/fig03_predictor_correlations.png)

*Correlation screening supports interpretation and avoids retaining highly redundant predictors under the selected rule.*

![Maps of all candidate environmental layers](outputs/india/report_figures/figA1_all_candidate_layers.png)

*Full candidate-layer gallery, including variables excluded from the final fit.*

</details>

## 3. What the suitability map suggests

The fitted surface highlights parts of the **Western Ghats, Eastern Ghats, sub-Himalayan eastern India, Northeast and Andaman Islands**. Much of the dry northwest and high Himalaya receives low suitability under this model. The national prediction is an environmental screening layer for further investigation.

At the training-derived threshold of **0.2972**, approximately **593,802 km²**, or **18.1% of the mapped area**, is classified as suitable. That estimate depends on the model, boundary and threshold; it is not an estimate of land already invaded. State totals and percentages answer different questions: a large state can contribute substantial suitable area without having the highest suitable proportion.

<details>
<summary><strong>View suitable-area summaries by state</strong></summary>

![Thresholded suitable area and suitable proportion by state](outputs/india/report_figures/fig05_suitable_area_by_state.png)

*Area summaries use the national model and the same training-derived threshold. States are reporting units within the India-wide analysis.*

[Download the state-area table](outputs/india/report_figures/tables/suitable_area_by_state.csv).

</details>

## 4. Which variables matter?

![Approximate contributions and permutation importance of the retained predictors](outputs/india/report_figures/fig07_variable_importance.png)

| Predictor | Approximate contribution (%) | Permutation importance (%) |
| :--- | ---: | ---: |
| NDVI — vegetation greenness | **31.7** | 26.5 |
| BIO4 — temperature seasonality | 26.0 | 12.5 |
| BIO15 — precipitation seasonality | 19.4 | 8.6 |
| BIO2 — mean diurnal temperature range | 7.5 | **35.7** |
| Elevation | 7.2 | 9.5 |
| BIO12 — annual precipitation | 5.0 | 4.7 |
| BIO14 — precipitation of the driest month | 3.3 | 2.5 |

**NDVI leads approximate contribution; BIO2 leads permutation importance.** These diagnostics measure different aspects of the fitted model, so there is no single interchangeable variable ranking. The associations point to vegetation greenness and temperature variability as useful environmental signals, without establishing causal effects. [Source table](outputs/india/report_figures/tables/variable_importance.csv).

<details>
<summary><strong>View response curves and the required jackknife test</strong></summary>

![Conditional response curves for the seven retained predictors](outputs/india/report_figures/fig06_response_curves.png)

*With other predictors held at their average values, suitability rises with greenness over much of the observed NDVI range and falls at high diurnal range, temperature seasonality and elevation. Such curves can combine unrealistic environmental conditions; the annual-precipitation curve is particularly unsuitable for a simple habitat-preference claim. Correlation and sparse environmental support limit ecological interpretation.*

![Jackknife comparisons using individual predictors and models with each predictor omitted](outputs/india/report_figures/fig08_jackknife.png)

*Single-variable and leave-one-variable-out refits assess information supplied by each predictor. Read them alongside permutation importance and the full model.*

</details>

## 5. Strong random-test ranking, uneven spatial transfer

| Evaluation measure | Result |
| :--- | ---: |
| Training AUC | 0.8985 |
| Random-test AUC | **0.9065** |
| Spatial CV AUC vs India-wide background, mean ± SD | **0.8357 ± 0.1015** |
| Spatial CV AUC within held-out regions, mean ± SD | **0.7634 ± 0.1943** |
| Spatial CV omission at the training T10 threshold, mean | **42.73%** |

![Five geographic evaluation regions and AUC against national and regional background](outputs/india/report_figures/fig10_spatial_cv.png)

*AUC changes when evaluation asks the model to rank locations within an unseen region, rather than against environmentally diverse national background.*

The spatial results qualify the random-split score. Within-region AUC falls to **0.619 in the Northeast** and **0.505 in the Andamans**. The island fold has only 24 test presences and 24 sampled regional background cells, so that estimate has limited support. High omission in several held-out regions further cautions against treating the national map as uniformly reliable. Similar training and random-test AUC alone does not establish good geographic transfer.

[Main model metrics](outputs/india/maxent/maxentResults.csv) · [Spatial summary](outputs/india/spatial_validation/spatial_cv_summary.json) · [Per-region results](outputs/india/spatial_validation/spatial_cv.csv)

<details>
<summary><strong>View ROC/omission diagnostics and NDVI sensitivity</strong></summary>

![ROC and omission diagnostics for the national model](outputs/india/report_figures/fig09_roc_omission.png)

*Presence–background discrimination and training-derived threshold behaviour; these are not occupancy-calibration results.*

![Annual versus October–December NDVI model sensitivity](outputs/india/report_figures/figA2_ndvi_window_sensitivity.png)

*Annual NDVI remains the main analysis. The seasonal run has random-test AUC 0.909 and spatial mean AUC 0.853 against national background; the suitability maps correlate at 0.975. Broad agreement supports stability to this particular NDVI-window change, without resolving sampling bias or validating other years.*

[Annual/seasonal comparison table](outputs/india/report_figures/tables/evaluation_summary.csv).

</details>

## 6. From suitability to field-survey priorities

![Predicted suitable locations near and far from recorded presence cells](outputs/india/report_figures/fig11_survey_priority.png)

*Survey-priority screening combines thresholded suitability with distance from recorded presence cells. It identifies locations to investigate, not verified new populations.*

Approximately **193,455 km²**, or **32.6% of the thresholded suitable area**, lies more than 50 km from the modelled presence cells. This provides a reproducible starting point for planning additional surveys. Environmental novelty supplies a second check on how cautiously to interpret those predictions.

![Environmental similarity to recorded sites and the predictor driving novelty](outputs/india/report_figures/fig12_environmental_novelty.png)

*Negative MESS values indicate at least one predictor outside the range represented at the recorded presence cells. They flag extrapolation relative to that reference sample, not a probability that a prediction is wrong.*

The novelty analysis flags **54.6% of the mapped national area** as environmentally novel relative to recorded sites. BIO2 accounts for the largest share of this novel area. Combine suitability, novelty, survey coverage and field feasibility when setting priorities. [Extra-analysis summary](outputs/india/report_figures/tables/extra_analyses_summary.json) · [Novelty table](outputs/india/report_figures/tables/novelty_summary.csv).

## Interpretation and limits

- **Sampling:** records cluster geographically; both predictions and evaluation depend on where surveys occurred and how background was defined.
- **Time:** climate represents 1970–2000, while NDVI represents 2025. Survey dates and positional accuracy were not supplied.
- **Resolution:** a 30 arc-second environmental grid cannot identify fine-scale infestations. Resampling to smaller cells would not add climate information.
- **Transfer:** spatial omission, regional AUC and novelty reveal limitations hidden by a single random-test score.
- **Ecology:** greenness is not a species-specific signal. Dispersal, disturbance history, biotic interactions and management are not fully represented.

The maps can guide surveillance, conservation-area screening and future sampling. Climate-change applications would require explicit future predictors and a separate projection/validation design; this repository's current map is not a future-climate forecast.

## Explore and reproduce

```bash
uv sync --locked --extra model --extra notebooks
```

Open [india_analysis.ipynb](notebooks/india_analysis.ipynb) in **Cursor or VS Code** and select the project's `.venv` kernel. Its 27 short code cells inspect the saved national tables and figures without refitting or overwriting outputs. For pip, install [requirements.txt](requirements.txt) in a Python 3.11 virtual environment. Python 3.11 is recommended; the project supports 3.11–3.12.

The existing national scripts reproduce NDVI preparation, variable selection, model fitting, spatial validation and report figures. Commands and execution order are in [docs/WORKFLOW.md](docs/WORKFLOW.md). `config/analysis.json` controls variable screening; the workflow documents the separate model/evaluation settings. Earth Engine authentication is needed only to acquire NDVI again.

```text
chromolaena-invasion-frontier/
├── README.md                         research overview and results gallery
├── assignment.md                     required work and submission checklist
├── notebooks/india_analysis.ipynb     readable exploration of saved results
├── config/analysis.json              national screening settings
├── scripts/                          national preparation, modelling and plotting
├── data/
│   ├── raw/                          supplied/source data and national inventories
│   └── processed/predictors_india/    aligned annual/seasonal NDVI and provenance
├── outputs/india/
│   ├── data_preparation/             occurrence review and input maps
│   ├── variable_selection/           inventory, screening and correlations
│   ├── maxent/                       main model outputs and diagnostics
│   ├── spatial_validation/           geographic evaluation
│   ├── sensitivity_ndvi_octdec/       seasonal comparison
│   └── report_figures/               publication figures and supporting tables
├── docs/                             methods, workflow, assignment and report
├── pyproject.toml                    Python environment and optional dependencies
├── requirements.txt                  pinned pip environment
└── uv.lock                           resolved dependency versions
```

## What is tracked, and what is ignored?

The repository **tracks national source/processed GeoTIFFs, maps, result tables, coefficients, notebooks, scripts, dependency files, and report source/PDF/Word files**. `.gitignore` keeps the following local artifacts out of new commits:

| Patterns in [.gitignore](.gitignore) | Excluded content |
| :--- | :--- |
| `.venv/` | Installed Python environment; recreate it from dependency files. |
| `__pycache__/`, `*.py[cod]` | Python bytecode and caches. |
| `.ipynb_checkpoints/` | Notebook autosave checkpoints. |
| `.DS_Store` | macOS folder metadata. |
| `.env`, `.env.*` | Local environment/configuration files, including any `.env.example` under the current rule. |
| `*.asc` | Large ASCII suitability grids; regenerate with the model script. |
| `*.zip` | Generated outcome, report and submission archives, wherever they appear. |
| `*.partial.tif` | Incomplete raster downloads. Complete `.tif` inputs remain tracked. |
| `/data/interim/` | Temporary processing files and download caches at the repository root. |
| `*.aux`, `*.out`, `*.synctex.gz` | LaTeX build artifacts. |
| `docs/report/latex/*.log` | LaTeX build logs in that directory; this does not exclude every model log. |
| `~$*`, `.*backup*` | Word lock files and hidden backup files. |
| `submission/` | Locally assembled submission bundles. |

Ignoring files does not delete them or automatically untrack files already in Git. The final model grids and ZIP can remain available locally while the figures and tabular evidence are reviewable on GitHub. See the workflow for regenerating the [outcomes bundle](docs/WORKFLOW.md#figures-extra-analyses-and-final-outcomes-zip).

## Report, sources and attribution

This research forms part of **Statistical Ecology Assignment I, TISS, BS Analytics and Sustainability Studies**. The [assignment checklist](assignment.md) records the required maps, response curves, jackknife, evaluation and submission format.

[Report PDF](docs/report/latex/main.pdf) · [LaTeX source](docs/report/latex/main.tex) · [Word version](docs/report/Shreyit_m2024bsass027_Chromolaena_odorata.docx) · [Report build notes](docs/report/README.md) · [Reference notes](docs/report/references.md)

All figures above are generated outputs from this national analysis. Climate and elevation derive from WorldClim/SRTM, vegetation from Copernicus Sentinel-2 via Google Earth Engine with Cloud Score+, boundaries from Survey of India, and occurrences from the supplied course workbook. Source inventories and NDVI provenance accompany the analysis. Cite the datasets and actual modelling implementation when reusing results.

The README is a research overview. The assessed report must reflect the student's own analysis and language, with cited figures, tables and data, as specified in the [original brief](docs/assignment_brief.pdf).
