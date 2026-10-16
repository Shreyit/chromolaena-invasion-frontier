# Research structure

This is a local, notebook-first study of *Chromolaena odorata* in India.
The [assignment checklist](../assignment.md) defines the required deliverables.

```mermaid
flowchart TD
    A[Assignment and research question] --> N[Notebook analysis]
    W[Original occurrence workbook] --> N
    N --> O[Visible coordinate and duplicate checks]
    O --> C[Candidate records and geographic review]
    P[Climate, elevation and NDVI] --> G[Common 30 arc-second grid]
    C --> S[Presence and background samples]
    G --> S
    S --> M[elapid MaxEnt and spatial evaluation]
    M --> R[Maps, response curves and jackknife importance]
    R --> F[Ecological interpretation and assignment report]
```

## Analysis notebook

[01_occurrence_audit.ipynb](../notebooks/01_occurrence_audit.ipynb) is the current
analysis file. It uses ordinary pandas and NumPy operations in short cells:

- Inspect the workbook and species labels.
- Select the focal species and preserve original row identifiers.
- Convert coordinates and inspect one issue at a time.
- Review repeated records and provisional candidate locations.
- Inspect counts and plots, and optionally export traceable CSV files.
- Record interpretation and decisions before the next analysis stage.

There are no separate source modules, CLI entry points or test files. Data
checks are visible beside the analysis they support. Add raster inspection,
predictor extraction, fitting and evaluation as readable notebook sections when
their inputs and scientific decisions are ready.

## Supporting files

| Location | Purpose |
| :--- | :--- |
| `assignment.md` | Requirements and submission checklist from the supplied PDF. |
| `requirements.txt`, `pyproject.toml`, `uv.lock` | Recreate the Python environment. The project is not installed as a package. |
| `config/` | Planning templates for later stages; the notebook currently uses visible parameters directly. |
| `data/raw/` | Original acquired inputs; leave unchanged. Supplied workbook and PDF remain at the repository root. |
| `data/interim/` | Audit exports and processing intermediates. |
| `data/processed/` | Modelling inputs after geographic, grid and coverage checks. |
| `data/manifest.csv` | Source versions, dates, checksums and acquisition status. |
| `outputs/` | Maps, metrics, curves and model outcomes. |
| `references/` | Citations and literature inventory. |

## Scientific and reproducibility decisions

Keep input paths, species, dates, spatial settings, seeds and model settings
visible in the notebook. Retain source-row links, audit flags, candidate and
excluded records, counts, source fingerprints and environment versions.
Document the rationale for background selection, predictor reduction and
spatial evaluation. Re-run the notebook from a fresh kernel before relying on
its results; inspect both outputs and the underlying data.

Use Cursor or VS Code with Python/Jupyter extensions and the project's `.venv`
kernel. QGIS supports geographic inspection. Earth Engine can prepare NDVI
through a separately authenticated project; neither external integration is
configured here.

The chosen modelling tool is elapid with an explicit solver and documented
settings. Verify its installed API when fitting begins. Its results and
regularisation can differ from Java MaxEnt; the required refit jackknife and
other diagnostics must be labelled accurately. See the
[elapid installation guide](https://earth-chris.github.io/elapid/install/).
