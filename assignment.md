# Assignment checklist — Chromolaena odorata across India

Source: [Assignment I, Statistical Ecology, TISS](docs/assignment_brief.pdf).
This checklist tracks evidence for the India-wide study; it is not report prose.

## Required inputs and preparation

- [x] Select one species: *Chromolaena odorata*.
- [x] Check duplicate records and spatial errors; retain cleaning evidence in
  `outputs/india/data_preparation/`.
- [x] Map occurrences on India (`occurrences_india.png`).
- [x] Acquire WorldClim **2.1 BIO1–BIO19**, **30 arc-seconds** (approximately 1 km).
- [x] Include elevation from SRTM or Copernicus: SRTM-derived WorldClim elevation is used.
- [x] Include a Sentinel-2 mean NDVI composite for one year or season: annual 2025
  is the main input; October–December 2025 is sensitivity.
- [x] Prepare layers at a common CRS, cell size and extent; keep provenance.
- [x] Include environmental-variable inventory and clipped-layer maps.

## Required model outputs and discussion

- [x] Habitat suitability map.
- [x] Response curves for key variables.
- [x] Jackknife variable-importance test.
- [x] Evaluation results, including random-test and spatial-validation AUC.
- [ ] Final student review of variable contributions and their ecological meaning.
- [ ] Final student discussion of AUC strengths/weaknesses and overfitting.
- [ ] Final student interpretation of predicted distribution and limitations.
- [ ] Final student discussion of conservation planning, climate-change impact
  studies and invasive-species risk.

The completed figures and metrics are under `outputs/india/`. The existing report
is under `docs/report/`; verify its reasoning against the saved evidence before
submission. Java-style outputs were produced by Python code with elapid feature
utilities and a custom objective, not a Java run. Approximate contribution
percentages and presence-background AUC require that qualification.

## Submission checks

- [ ] PDF report, approximately **2,500–3,000 words**, **Times New Roman 12 pt**.
- [ ] Filename: `Name_Enrol No._<Species Name>.pdf`.
- [ ] Proper citations for every figure, table and dataset.
- [ ] All MaxEnt outcomes packaged in a ZIP; refresh it after changing results.
- [ ] Submit the report and outcomes to **TISSOL**.
- [ ] Report reflects the student's own analysis and language. The brief states
  that direct AI-generated text leads to supplementary assessment.

The study covers **India**, including state-level summaries and islands where
represented by the boundary and inputs. Predicted suitability is an environmental
association, not confirmed occupancy or inevitable invasion. Future climate
projection is a possible application, not a separate analysis required by this brief.
