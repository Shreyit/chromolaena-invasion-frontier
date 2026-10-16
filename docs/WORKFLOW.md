# Research workflow

Use [assignment.md](../assignment.md) as the deliverable checklist.
The current notebook implements the numeric occurrence audit and initial plots.
Geographic review, predictor preparation and modelling follow next.

## Start the analysis

From the repository root:

```bash
uv sync --locked --extra notebooks
```

Open `notebooks/01_occurrence_audit.ipynb` in Cursor or VS Code using the Python
and Jupyter extensions. Select the project's `.venv` Python kernel and run cells
from top to bottom. Each cell performs a small, visible step with direct pandas,
NumPy or plotting code. Data checks and interpretation stay in the notebook.

The notebook reads the workbook without changing it. Coordinate flags can
overlap. Exact duplicates are set aside provisionally; original records and
identifiers remain available for review. The coordinate scatterplot still needs
to be followed by an occurrence map on a cited India boundary after confirming CRS.

## Export when ready

The notebook's writing cells are commented out. Choose a fresh audit directory,
uncomment and run its directory-creation cell, then uncomment the exports you
need. Existing folders/files are protected by `exist_ok=False` and `mode="x"`.

Exports include the full focal-species audit, candidate coordinates, excluded
records, summary counts and source/environment metadata. These belong in
`data/interim/`, because numeric candidates have not passed geographic or raster
checks. No command-line audit or separate test suite is required.

## Remaining analysis stages

| Stage | Work | Evidence |
| :--- | :--- | :--- |
| Geographic review | Confirm occurrence CRS, dates and uncertainty; select India and accessible-background boundaries. | Cited occurrence map and justified exclusions/background. |
| Predictor preparation | Acquire native WorldClim 2.1 BIO1–BIO19 at 30 arc-seconds, elevation and a mean Sentinel-2 NDVI composite. | Source inventory, dates, checksums and clipped-layer maps. |
| Raster checks | Inspect CRS, resolution, affine transform, extent, valid-data coverage and units in notebook cells; align layers. | Matching reference-grid metadata and coverage summaries. |
| Predictor selection and sampling | Inspect correlations, justify retained variables, consolidate presence cells and sample accessible background. | Variable table, complete predictor rows and sampling decisions. |
| Fitting and evaluation | Verify installed elapid API; record features, regularisation, solver and spatial validation. | Models, held-out AUC, omission behaviour and overfitting assessment. |
| Interpretation | Produce suitability, response curves and the required refit jackknife. | Cited figures, ecological explanation and limitations. |
| Submission | Write the report from the completed analysis and package MaxEnt outcomes. | PDF and ZIP meeting the assignment checklist. |

When preparing spatial data, install the `geo` extra alongside `notebooks`.
When fitting is ready, use `model` alongside `notebooks`; it includes the spatial
libraries. The notebook's visible parameters govern execution; `config/` retains
proposed settings for later decisions and is not currently loaded by the notebook.

## Evaluation decisions

Justify spatial partitions from dependence and sampling coverage. The proposed
five folds and 10,000 background cells in planning templates are starting points,
not settled scientific decisions. Use an appropriate projected CRS for metre-based
blocks and check that folds have sufficient presence/background records.

Keep cells from one location in the same partition. Tune features,
regularisation and data-dependent preprocessing within training partitions.
Derive omission thresholds from training presences, and save fold definitions.
Report presence-versus-background AUC and its limitations; background points
are not confirmed absences. Avoid choosing candidates and claiming final
performance on the same held-out data.

The required jackknife compares the complete model with single-variable and
leave-one-variable-out refits using consistent partitions and a documented
metric. Permutation importance can supplement it. Do not imply these reproduce
Java-specific gain or contribution outputs.

Suitability describes environmental association. It does not establish occupancy,
dispersal or inevitable spread. Document the 1970–2000 climate baseline, the NDVI
period and occurrence-date limitations when interpreting the result.
