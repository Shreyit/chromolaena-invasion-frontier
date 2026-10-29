# Report plan — *Chromolaena odorata* MaxEnt, Odisha

Pointers and numbers for the assessed PDF. **These are notes, not text to paste:**
the brief says AI-generated text leads to supplementary assessment, so write
every sentence yourself from these points.

- **Final run:** `outputs/runs/odisha_gee_octdec2025_directgrid_757c0b7c_f3c34e/`
  (all paths below are relative to this folder).
- **Format:** PDF, ~2,500–3,000 words (figure captions and references usually
  not counted, so check with your instructor), Times New Roman 12 pt.
- **File names:** `Name_EnrolNo_Chromolaena_odorata.pdf` and the ZIP of
  `Chromolaena_odorata_outcomes.zip` → submit both on TISSOL.

---

## Word budget

| # | Section | Words |
|---|---|---|
| — | Title page + abstract | 150–200 |
| 1 | Introduction | 300 |
| 2 | Study area and data | 400 |
| 3 | Methods | 550 |
| 4 | Results | 550 |
| 5 | Model evaluation and interpretation | 550 |
| 6 | Applications | 350 |
| 7 | Limitations | 200 |
| 8 | Conclusion | 100 |
| — | References, appendix | not counted |

---

## Title page and abstract

- Title idea: "Climate, topography and vegetation drivers of *Chromolaena odorata* habitat suitability in Odisha, India: a MaxEnt analysis".
- Name, enrolment number, course (Statistical Ecology, BS Analytics & Sustainability Studies, TISS), date.
- Abstract must contain: species + why it matters → data (323 presence cells, 19 BIO + elevation + Sentinel-2 NDVI at ~1 km) → method (MaxEnt via elapid, spatial cross-validation) → key result (held-out AUC 0.751, NDVI most important) → one-line implication.

## 1. Introduction

- *C. odorata* (Siam weed, Asteraceae): Neotropical shrub, one of the world's worst invasive weeds; widespread in India, including Odisha forests and fallows.
- Impacts to mention: smothers native understorey, reduces grazing, increases fire load, affects forest regeneration and agriculture.
- Why model suitability: helps target surveillance and control where it could establish, not only where it is recorded.
- Why MaxEnt: presence-only data (no confirmed absences), widely used, handles mixed predictors.
- Why Odisha: brief allows clipping to the species' study extent; a national model transferred poorly (held-out AUC ≈ 0.5), so a regional extent with consistent data was chosen. One sentence is enough; don't compare AUC values across extents.
- End with aims: (1) map current suitability, (2) identify which climate/terrain/vegetation variables matter, (3) evaluate reliability honestly.

## 2. Study area and data

**Study area**
- Odisha, eastern India: ~155,700 km²; coast to Eastern Ghats; tropical monsoon climate; moist and dry deciduous and semi-evergreen forests.
- Boundary: Survey of India official state boundary.

**Occurrences**
- Supplied dataset (`Sample Points_Species_dataset.xlsx`): 326 *C. odorata* records inside Odisha.
- Coordinates WGS84 latitude/longitude (EPSG:4326).
- Cleaning: 325 distinct coordinates → **323 presence cells** (one per 1 km cell, to avoid double-counting).
- All 325 inside Odisha; 2 within 1 km of the state boundary (flagged, kept).
- Mention the record attributes available (vegetation type, life form) but that survey dates and positional accuracy were not supplied.

**Environmental layers** (Table 1)
- WorldClim 2.1, BIO1–BIO19, 30 arc-seconds (~1 km), 1970–2000 baseline.
- Elevation: WorldClim SRTM-derived, 30 arc-seconds.
- NDVI: Sentinel-2 L2A (`COPERNICUS/S2_SR_HARMONIZED`) via Google Earth Engine, **October–December 2025 mean**.
  - Why that season: post-monsoon/late-year flowering period of *C. odorata* in India (Lakshmi & Raju 2011); chosen *before* seeing model results.
  - Cloud masking: Cloud Score+ (`cs_cdf ≥ 0.6`); at least 3 clear observations per cell; 100% coverage of Odisha; median 22 observations per cell.
- Harmonisation: all layers EPSG:4326, same 30 arc-second grid, same extent (572 × 733 cells), clipped to Odisha.

## 3. Methods

**Software:** Python, `elapid` MaxEnt implementation (sklearn solver), rasterio/geopandas. Say clearly it is a MaxEnt implementation, not the Java program.

**Background (pseudo-absence) points**
- 10,000 random cells within 100 km of presences, clipped to Odisha.
- Why: represents the area the species could plausibly have reached; 100 km is an assumption, state it.

**Predictor selection**
- Ecological priority list (vegetation, terrain, winter cold, water, seasonality first), then drop any variable with |r| ≥ 0.8 to one already kept; maximum 7.
- Done on training data only.
- Result: **ndvi, elevation, bio6, bio12, bio15, bio14, bio3** (Table 1, Fig. 4).

**Spatial validation design**
- Presences grouped into 4 geographic regions (Fig. 3); easternmost region (30 presences) held out completely as an independent test.
- Other 3 regions → nested spatial cross-validation to tune settings; 20 km buffer between training and test.
- Why: random splits inflate AUC because nearby points are similar (Hijmans 2012).

**Tuning**
- Compared linear vs linear+quadratic features × regularisation multipliers 0.5/1/2/4.
- One-standard-error rule → simplest adequate model: **linear features, multiplier 4** (strong regularisation, less overfitting).

**Outputs and tests**
- Cloglog suitability (0–1); threshold = 10th percentile training presence (T10).
- Jackknife: refit with each variable alone and each variable removed; measured with held-out AUC (not Java "training gain"; say so).
- Permutation importance (10 shuffles).
- Robustness: bootstrap 95% CI on AUC; spatial thinning (5 and 10 km); alternative background from other-species survey points.

## 4. Results

**Habitat suitability (Fig. 5)**
- Describe where suitability is high vs low (look at the map: forested Eastern Ghats/interior vs coastal plain/agricultural areas). Name districts if you can identify them.
- Area above T10 threshold: **≈49,357 km²**, roughly a third of Odisha. That is potentially suitable, not invaded.

**Variable importance (Fig. 7, Fig. 8, Table 3)**
- NDVI clearly dominates:
  - Permutation: AUC drop 0.199 (next: bio14 0.066, bio6 0.040, elevation 0.027).
  - Jackknife: NDVI alone AUC 0.790; model without NDVI 0.671 (largest loss).
- bio12 (annual rainfall) and bio3 contribute ~nothing on the test region.
- Dropping elevation, bio14 or bio3 slightly raises test AUC → overlapping information between climate variables; not used to change the model.

**Response curves (Fig. 6)**: linear model, so curves are monotonic.
- NDVI ↑ → suitability ↑ strongly (peaks at highest NDVI ≈ 0.84).
- bio14 (driest-month rainfall) ↑ → suitability ↑ (strong).
- bio3 (isothermality) ↑ → suitability ↓.
- elevation ↑ → suitability ↓ (mild); bio6 (coldest-month minimum) slightly ↓ with warmer winters. Note this is weak and opposite to the literature's "warm-winter" idea; discuss rather than hide it.
- bio12, bio15 ≈ flat.
- Response curves come from the full-data model; importance from the development model. Mention once.

## 5. Model evaluation and interpretation

**AUC values (Table 2, Fig. 9)**
- Training AUC 0.878 → held-out region **0.751 (95% CI 0.668–0.824)**; nested spatial CV 0.823 ± 0.067.
- Interpretation: "fair to good" discrimination; clearly better than random (0.5), but the CI is wide because there are only 30 test presences.
- Distance-only baseline: 0.399, so the environmental model beats simple geography by +0.35.

**Strengths of AUC**
- Threshold-independent; single summary; comparable across settings within the same data.

**Weaknesses of AUC** (cite Lobo et al. 2008)
- Background ≠ absence: measures presence vs background, not presence vs absence.
- Depends on extent: larger background → inflated AUC; can't compare regional vs national.
- Ignores calibration and spatial error pattern; sensitive to spatial sorting bias.
- Weights all thresholds equally, including irrelevant ones.

**Signs of overfitting**
- Train–test gap 0.127.
- Held-out omission at T10: 46.7% (CI 30–63%) vs 10% expected, so many test presences are predicted unsuitable.
- Fold variation: region 1 test AUC 0.754 vs region 0 0.886.
- Mitigations already used: strong regularisation (β = 4), linear features only, 7 variables, spatial CV.
- Thinning check: AUC rises to 0.763–0.770 (5 km) and 0.771–0.782 (10 km), so clustered sampling slightly over-trains the model but doesn't drive the result.

**What the distribution tells us**
- Suitability tracks greener, vegetated landscapes with wetter dry seasons; NDVI matters more than broad climate within Odisha (climate varies less within one state).
- Sampling bias: background from other species' survey sites → AUC 0.443. Part of the pattern reflects where surveyors went.
- NDVI may be partly *caused by* the invasion (dense *Chromolaena* stands are green). Circularity to acknowledge.

## 6. Applications (the brief asks for all three)

**Conservation planning**
- Prioritise field surveys and early removal in high-suitability forest areas not yet recorded.
- Overlay with protected areas/forest divisions (not done here, so suggest as next step).
- Use the T10 map as a screening layer, not a decision map, given 46.7% omission.

**Climate change impact studies**
- Current-condition model only; no future projection run.
- Next steps: project onto future WorldClim CMIP6 scenarios (e.g. SSP2-4.5/SSP5-8.5); check novel climates (only 129 novel cells now); NDVI has no future equivalent, which is a limitation.
- bio14 importance suggests changing dry-season rainfall could shift suitability.

**Invasive species risk**
- Early-warning/surveillance targeting; inform forest-department weed management.
- Suitability ≠ spread: propagule pressure, roads, fire, land use and grazing not modelled.

## 7. Limitations

- Occurrence data: no survey dates or positional accuracy; clustered sampling (227 of 323 presences in one region).
- Climate (1970–2000) vs NDVI (2025): different periods.
- NDVI computed at ~1 km scale, not native 10 m averaging; single season.
- 100 km background buffer and 0.8 correlation cut-off are assumptions.
- Single held-out region with 30 presences; bootstrap CI ignores spatial autocorrelation.
- Missing drivers: land use, disturbance, roads, soil, fire.
- Python elapid, not Java MaxEnt: no percent contribution / training gain.

## 8. Conclusion

- 2–3 sentences: main driver (vegetation greenness + dry-season moisture), fair transfer (AUC 0.75), use as a surveillance screening tool, and the most useful next step (better survey data / future climate projection).

---

## Figures (main text: 9–10)

Captions must say what, where, source, and cite data (e.g. "Data: WorldClim 2.1; Sentinel-2 (ESA/Copernicus); boundary: Survey of India").

| Fig | What | File | Section |
|---|---|---|---|
| 1 | Occurrences on map of India, Odisha highlighted (**brief requires this**) | `maps/occurrences_india_context.png` | 2 |
| 2 | Clipped environmental layers (**brief requires**) | `maps/clipped_environmental_layers.png` | 2 |
| 3 | Spatial validation regions + held-out region | `maps/spatial_regions.png` | 3 |
| 4 | Correlation matrix of the 7 retained predictors | `maps/predictor_correlations.png` | 3 |
| 5 | **Habitat suitability map** (required) | `maps/habitat_suitability.png` | 4 |
| 6 | **Response curves** (required) | `maps/response_curves.png` | 4 |
| 7 | **Jackknife test** (required) | `maps/jackknife.png` | 4 |
| 8 | Permutation importance | `maps/permutation_importance.png` | 4 |
| 9 | ROC curves: training, held-out, distance baseline | `maps/roc.png` | 5 |
| 10 | Omission vs threshold | `maps/omission.png` | 5 |

**Appendix figures (optional):** `maps/active_ndvi.png` (NDVI layer alone),
`maps/evaluation_suitability_points.png` (test points on map),
`maps/fold_model_disagreement_sd.png` (model uncertainty),
`maps/projection_applicability.png` / `environmental_novelty_count.png` (extrapolation).

## Tables (main text: 4–5)

| Table | What | Source file | Section |
|---|---|---|---|
| 1 | **All 21 environmental variables** with description, unit, source, period, resolution, used Y/N (**brief requires**) | `tables/environmental_variables.csv` | 2 |
| 2 | Occurrence cleaning: records → distinct coordinates → presence cells; exclusions | `tables/occurrence_audit.csv` (summarise counts) | 2 |
| 3 | Model settings: features, β, background n, threshold, test design | `models/run_metadata.json`, `metrics/development_tuning.csv` | 3 |
| 4 | Evaluation metrics: training AUC, held-out AUC + CI, nested CV, omission + CI, gap, baseline | `metrics/evaluation.json` | 5 |
| 5 | Variable importance combined: permutation drop, jackknife only/without AUC, response direction | `tables/driver_interpretation_evidence.csv` | 4 |
| 6 | Robustness: thinning (0/5/10 km) + alternative background | `metrics/thinning_sensitivity.csv`, `metrics/background_sensitivity.csv` | 5 |

Make tables in Word yourself with rounded values (3 decimals for AUC, % for omission), not screenshots of CSVs.

---

## References to cite

Already in `tables/references.csv`: Fick & Hijmans (2017) WorldClim 2; Hijmans (2012) spatial sorting bias; Lakshmi & Raju (2011) flowering; Patil & Janarthanam (2013); India invasive-plant assessment; elapid documentation; Survey of India; Sentinel-2 dataset page; Java MaxEnt tutorial; assignment brief.

Add:
- Phillips, Anderson & Schapire (2006). Maximum entropy modeling of species geographic distributions. *Ecological Modelling* 190: 231–259.
- Phillips et al. (2017). Opening the black box: an open-source release of Maxent. *Ecography* 40: 887–893.
- Elith et al. (2011). A statistical explanation of MaxEnt for ecologists. *Diversity and Distributions* 17: 43–57.
- Lobo, Jiménez-Valverde & Real (2008). AUC: a misleading measure of the performance of predictive distribution models. *Global Ecology and Biogeography* 17: 145–151.
- Pasquarella et al. (2023). Cloud Score+ (CVPR Workshops). Cloud masking.
- Drusch et al. (2012). Sentinel-2: ESA's optical high-resolution mission. *Remote Sensing of Environment* 120: 25–36.
- Gorelick et al. (2017). Google Earth Engine. *Remote Sensing of Environment* 202: 18–27.
- Optional, *Chromolaena* invasion: Zachariades et al. (2009) *Chromolaena odorata* review, and an Indian distribution/impact paper (find via Google Scholar).

Check each reference yourself before citing; verify volume/page numbers.

## Final checklist

- [ ] India occurrence map included (Fig. 1)
- [ ] Clipped layers map + variable table (Fig. 2, Table 1)
- [ ] Suitability map, response curves, jackknife (Figs 5–7)
- [ ] AUC meaning, strengths, weaknesses, overfitting discussed
- [ ] Conservation, climate change, invasive-risk applications
- [ ] Every figure/table/dataset cited
- [ ] 2,500–3,000 words, Times New Roman 12 pt
- [ ] PDF + ZIP named correctly, uploaded to TISSOL
