# Assignment and project checklist

Source of requirements: [Assignment - I_SE_2026.pdf](Assignment%20-%20I_SE_2026.pdf),
pages 1–2. This file summarises the brief and tracks our work; it is not the
assessed report.

## Assignment

| Field | Requirement |
| :--- | :--- |
| Course | Statistical Ecology, BS in Analytics and Sustainability Studies (2024–28), TISS Mumbai |
| Assignment | Assignment I — Species Distribution Modelling using MaxEnt: Climate, Topography, and Vegetation Drivers in India |
| Weightage | 50% |
| Goal | Prepare spatial layers, run MaxEnt, evaluate performance, and interpret the ecological meaning. |
| Species | Pick one species from the supplied data. Our choice is *Chromolaena odorata*. |

## Required inputs

| Input | What the assignment specifies | Our status |
| :--- | :--- | :--- |
| Occurrences | Supplied species occurrences; the brief describes CSV. | Supplied artifact is `Sample Points_Species_dataset.xlsx`; audit in the notebook and export CSV when ready. |
| Climate | WorldClim **2.1**, **BIO1–BIO19**, **30 arc-seconds** (approximately 1 km). | Acquisition pending; use the native 30 arc-second product. |
| Elevation | **SRTM or Copernicus DEM**. | Product selection and acquisition pending. |
| Vegetation | **Sentinel-2 NDVI**, mean composite for **one year or season**; Copernicus access or Google Earth Engine. | Dates, masking and composite preparation pending. |

## Required work and evidence

### 1. Occurrences

- [x] Select the focal species and implement visible numeric/duplicate checks in the notebook.
- [ ] Review the flags and document retained and excluded records.
- [ ] Check spatial errors, including study-boundary membership after confirming CRS.
- [ ] Visualise the species occurrences **on a map of India**.

The current coordinate scatterplot is an initial check. It does not satisfy the
India-map requirement. Exact unique coordinates are not the final model sample.

### 2. Environmental layers

- [ ] Acquire the required climate, elevation and NDVI inputs.
- [ ] Clip all layers to the species study extent.
- [ ] Ensure the same **projection, spatial resolution and extent**.
- [ ] Verify cell alignment and valid-data coverage before extracting values.
- [ ] Include a table of all environmental variables actually used.
- [ ] Include maps of the clipped environmental layers.

Acquire BIO1–BIO19. If fitting a reduced subset after correlation assessment,
document what was retained and why, while keeping the full acquired inventory.

### 3. MaxEnt outputs and ecological explanation

- [ ] Produce a **habitat suitability map**.
- [ ] Produce **response curves for key variables**.
- [ ] Produce a **jackknife test of variable importance**.
- [ ] Explain which variables contribute most and what ecological processes they represent.

Permutation importance can supplement the jackknife. It does not replace the
required jackknife test. For elapid, document the single-variable and
leave-one-variable-out refits and comparison metric used; do not relabel them
as Java-specific gain or percentage-contribution outputs.

### 4. Evaluation and interpretation

- [ ] Explain the AUC value and the strengths and weaknesses of AUC.
- [ ] Discuss evidence of overfitting.
- [ ] Explain what the predicted distribution tells us and its limitations.
- [ ] Discuss applications to **conservation planning**.
- [ ] Discuss applications to **climate change impact studies**.
- [ ] Discuss applications to **invasive-species risk**.

Climate-change discussion is required. A separate future-climate projection
experiment is not explicitly required by this brief. Keep suitability distinct
from confirmed occupancy or inevitable invasion.

## Submission requirements

- [ ] PDF report of approximately **2,500–3,000 words**.
- [ ] **Times New Roman, 12-point**.
- [ ] Filename: `Name_Enrol No._<Species Name>.pdf`.
- [ ] Submit the report to **TISSOL**.
- [ ] Submit **all MaxEnt outcomes in a ZIP file**.
- [ ] Properly cite **every figure, table and dataset**.
- [ ] Write the submission in the student's own analysis and language.

The brief states that direct use of AI-generated text, including ChatGPT, leads
to supplementary assessment. Use the notebook to carry out and inspect your
analysis; write the assessed report from that work in your own words.

## Our implementation choices

These support the assignment; they are project choices rather than additional
requirements from the brief:

- Work locally in **Cursor or VS Code**, using short, readable notebook cells.
- Keep the analysis and its data checks in the notebook; use no separate Python package or test suite.
- Use Python **elapid** for MaxEnt-style modelling and document its implementation,
  solver, feature classes, regularisation, background strategy and evaluation.
- Use pandas/NumPy for tables; rasterio/geopandas for spatial work when needed.
- Keep original inputs unchanged and record sources, dates, versions and decisions.
- Use native WorldClim 30 arc-second climate as the reference grid; aggregate
  finer elevation/NDVI to it. Coarser-source resampling must be labelled and
  justified, as it does not create additional climate information.
- Define background and spatial validation from ecological and sampling context.

Start with [01_occurrence_audit.ipynb](notebooks/01_occurrence_audit.ipynb).
Update this checklist only when the corresponding evidence is available.
