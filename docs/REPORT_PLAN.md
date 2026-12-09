# Report plan — *Chromolaena odorata* MaxEnt, India (main study)

Pointers and numbers for the assessed PDF. **These are notes, not text to paste:**
the brief says AI-generated text leads to supplementary assessment, so write every
sentence yourself from these points.

- **Main run:** `outputs/india/maxent/` (MaxEnt Java-style output, Python).
- **Submission ZIP:** `outputs/india/Chromolaena_odorata_India_outcomes.zip`
  (rebuild with `.venv/bin/python scripts/india_report_figures.py` after any rerun).
- **Format:** PDF, ~2,500–3,000 words, Times New Roman 12 pt,
  `Name_EnrolNo_Chromolaena_odorata.pdf`.

## Reproduce

```bash
.venv/bin/python scripts/prepare_india_ndvi.py          # NDVI exports -> aligned, masked layers
.venv/bin/python scripts/india_select_variables.py      # correlation screening, variable table
.venv/bin/python scripts/maxent_java_style.py --extent india --variables ndvi elev bio12 bio15 bio04 bio02 bio14 --curves-csv outputs/india/report_figures/data/response_curves.csv
.venv/bin/python scripts/india_spatial_validation.py    # spatial block cross-validation
.venv/bin/python scripts/maxent_java_style.py --extent india --ndvi data/processed/predictors_india/ndvi_octdec.tif \
    --variables ndvi elev bio12 bio15 bio04 bio02 bio14 --outputdirectory outputs/india/sensitivity_ndvi_octdec/maxent
.venv/bin/python scripts/india_spatial_validation.py --ndvi data/processed/predictors_india/ndvi_octdec.tif \
    --outputdirectory outputs/india/sensitivity_ndvi_octdec/spatial_validation
.venv/bin/python scripts/india_report_figures.py        # occurrence map, cleaning table, layer maps, ZIP
```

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

## Abstract — must contain
Species and why it matters → data (1,232 presence cells across India; WorldClim BIO1–19,
elevation, Sentinel-2 2025 annual NDVI at ~1 km) → method (MaxEnt, 25% random test, spatial
block cross-validation) → key result (test AUC 0.907; spatial CV AUC 0.84; NDVI most
important) → one-line implication.

## 1. Introduction
- *C. odorata* (Siam weed, Asteraceae), Neotropical shrub, among the worst invasive weeds
  in the tropics; widespread in India's forests, plantations and fallows.
- Impacts: smothers understorey, suppresses regeneration, reduces grazing, raises fire load.
- Why SDM: target surveillance/control where it could establish, not only where recorded.
- Why MaxEnt: presence-only data, no confirmed absences.
- Aims: (1) map suitability across India, (2) identify the climate/terrain/vegetation
  drivers, (3) evaluate reliability, including transfer to unsampled regions.

## 2. Study area and data
**Study area:** India, Survey of India national boundary; ~3.29 million km²; climates from
arid northwest to humid northeast and Western Ghats; includes Andaman & Nicobar Islands.

**Occurrences** (`outputs/india/data_preparation/occurrence_cleaning.csv`):

| Step | Records |
|---|---|
| *C. odorata* records in supplied workbook | 1,443 |
| Missing / non-numeric / out of range / 0,0 | 0 |
| Exact duplicate coordinates (extra copies) | 140 |
| Distinct coordinates | 1,303 |
| Outside Survey of India boundary | 3 |
| Without predictor data (outside / coastal NoData) | 5 |
| **Presence cells used (one per 30″ cell)** | **1,232** |

- Records by state (`occurrences_by_state.csv`): Odisha 323 cells, Karnataka 214, West
  Bengal 170, Andhra Pradesh 116, Jharkhand 97, Assam 81, Kerala 55, Tripura 48, Tamil Nadu
  33, Mizoram 33, Andaman & Nicobar 24, others < 25. Strongly clustered → sampling bias.
- WGS84 lat/long; no survey dates or positional accuracy supplied.

**Environmental data** (table: `outputs/india/variable_selection/environmental_variables.csv`):
- WorldClim 2.1 BIO1–19, 30″, 1970–2000.
- Elevation: SRTM-derived (WorldClim), 30″; slope derived from it.
- NDVI: Sentinel-2 L2A (`COPERNICUS/S2_SR_HARMONIZED`), 1 Jan–31 Dec 2025, Cloud Score+
  `cs_cdf` ≥ 0.6, mean of per-granule NDVI at 30″, ≥ 3 clear granules; 100% of India covered,
  median 57 clear granules per cell (`data/processed/predictors_india/ndvi_annual.provenance.json`).
- All layers same CRS (EPSG:4326), 30″ resolution, same extent (WorldClim India grid
  3641 × 3509), masked to India.

## 3. Methods
- **Why annual NDVI:** brief allows one year or a season; chosen before modelling because
  one season means different phenological stages across India (NE monsoon in Tamil Nadu,
  winter in the north) and the year gives more clear observations. Oct–Dec run as
  sensitivity check (see 5).
- **Variable selection** (`variable_selection/predictor_selection.csv`, `predictor_correlations.png`):
  predeclared ecological priority (vegetation → terrain → winter cold → water → seasonality),
  drop |r| ≥ 0.8 with an already kept variable, max 7; correlations on 10,000 random India
  cells, no presence data. Retained: **NDVI, elevation, BIO12, BIO15, BIO4, BIO2, BIO14**.
  Note BIO6 (cold) dropped: r = −0.91 with elevation (elevation stands in for temperature).
- **MaxEnt settings** (as MaxEnt 3.4.4 defaults): auto features → linear, quadratic,
  product, hinge; regularization multiplier 1; 10,000 random background + training
  presences (10,924); one record per cell; 25% random test (924 train / 308 test); cloglog
  output; jackknife; response curves; seed 42.
- **Implementation:** Python; features and regularization per MaxEnt Java (elapid),
  fitted on MaxEnt's own L1-penalised objective. Percent contribution approximated
  (Java's is path-dependent) — say this in one sentence.
- **Spatial validation** (`spatial_validation/`): 5 regions by k-means on presence
  coordinates; each held out in turn; 20 km buffer; AUC vs India background and vs
  background inside the held-out region.

## 4. Results
- **Map** (`maxent/plots/Chromolaena_odorata.png`, raster `maxent/Chromolaena_odorata.asc`):
  high suitability in Eastern Ghats (Odisha, north Andhra), Western Ghats/Malabar coast,
  sub-Himalayan West Bengal, Northeast hills, Andamans; low in Thar/northwest, Gangetic
  plain, Deccan interior, high Himalaya.
- **Thresholded area:** max training sens+spec threshold (cloglog 0.297) → 24.3% of
  background cells suitable, test omission 8.1%. 10th-percentile threshold (cloglog
  0.315) → 23.4%, test omission 9.1%.
- **Variable importance** (`maxent/maxentResults.csv`):

| Variable | % contribution* | Permutation importance | Train gain alone | Test AUC alone |
|---|---|---|---|---|
| NDVI | 31.7 | 26.5 | 0.84 | 0.857 |
| BIO4 temp seasonality | 26.0 | 12.5 | 0.49 | 0.763 |
| BIO15 precip seasonality | 19.4 | 8.6 | 0.40 | 0.770 |
| BIO2 diurnal range | 7.5 | 35.7 | 0.73 | 0.823 |
| Elevation | 7.2 | 9.5 | 0.13 | 0.629 |
| BIO12 annual precip | 5.0 | 4.7 | 0.57 | 0.775 |
| BIO14 driest-month precip | 3.3 | 2.5 | 0.09 | 0.644 |

  *approximate (see methods).
- **Jackknife** (`plots/*_jacknife*.png`): NDVI has highest gain alone and largest drop
  when omitted (1.190 → 1.072) → most unique information.
- **Response curves** (`plots/*_<var>.png`):
  - NDVI: rises sharply above ~0.3, peak ~0.7 → moist, green, partly open vegetation.
  - BIO4: declines above ~500 → prefers low temperature seasonality (tropical, frost-free).
  - BIO2: drops above ~12 °C → humid, maritime/forested climates; not arid interiors.
  - BIO15: peak ~110 → monsoonal rainfall, not uniform or extremely seasonal.
  - Elevation: peak ~400–800 m, falls above ~2,000 m.
  - BIO12: the high values at very low rainfall are an artefact (no presences there,
    other variables held at averages) — say so rather than interpreting it.

## 5. Model evaluation and interpretation
| Metric | Value |
|---|---|
| Training AUC | 0.899 |
| Test AUC (random 25%) | 0.907 ± 0.005 (DeLong) |
| Max achievable test AUC (Maxent bound) | 0.887 |
| Regularized / unregularized training gain | 1.190 / 1.280 |
| Test gain | 1.351 |
| Spatial CV AUC vs India background | 0.836 ± 0.10 |
| Spatial CV AUC within held-out region | 0.763 ± 0.19 |
| Spatial CV omission at T10 | 42.7% |

Spatial CV by region (`spatial_validation/spatial_cv.csv`):

| Held-out region | n | AUC vs India bg | AUC within region | Omission T10 |
|---|---|---|---|---|
| 1 Western Ghats | 302 | 0.79 | 0.82 | 50% |
| 2 Eastern Ghats/Odisha | 442 | 0.93 | 0.94 | 4% |
| 3 Bengal/Jharkhand/Sikkim | 294 | 0.84 | 0.93 | 51% |
| 4 Northeast | 170 | 0.93 | 0.62 | 8% |
| 5 Andamans | 24 | 0.69 | 0.51 (24 bg cells only) | 100% |

- AUC interpretation: 0.9 = high ranking ability *on random test points*.
- AUC weaknesses: depends on extent (India includes obviously unsuitable desert/Himalaya →
  inflates AUC); background ≠ absence; random test points are spatially close to training
  → interpolation not transfer; ignores calibration; maximum is < 1 for presence-background.
- Overfitting signs: train ≈ test AUC under random split (no gap) but spatial CV lower
  (0.84, within-region 0.76) and high omission in held-out regions → model partly learns
  region-specific conditions; Andamans (islands) and Northeast transfer poorly.
- Sensitivity, Oct–Dec NDVI (`sensitivity_ndvi_octdec/`): test AUC 0.909, spatial CV 0.853 /
  0.768, NDVI and BIO4 still top → conclusions not driven by the NDVI window. Don't pick a
  model by AUC; annual was fixed in advance.
- What the distribution says: species tied to humid, low-seasonality, green landscapes at
  low–mid elevation; climatically suitable areas exist beyond sampled states (e.g. parts of
  the Western Ghats and Northeast with few records).

## 6. Applications (brief asks for all three)
- **Conservation planning:** overlap suitability with protected areas / forest
  regeneration sites in Western & Eastern Ghats, Northeast → prioritise monitoring/removal.
- **Climate change:** project to CMIP6 WorldClim futures; BIO4/BIO2 dependence suggests
  warming with lower seasonality could expand range northward/upslope (hypothesis only).
- **Invasive risk:** early detection in suitable but unsampled areas; threshold map for
  survey planning; NDVI link → disturbance/land-cover change can raise risk.

## 7. Limitations
- Sampling bias: records clustered in a few states (survey effort, not true absence).
- Presence-only; background ≠ absence; output = relative suitability.
- Temporal mismatch: climate 1970–2000 vs NDVI 2025; one NDVI year.
- NDVI measures greenness, not the species; ~1 km resolution.
- No dispersal/biotic factors; correlative model.
- Poor transfer to the Andamans and within the Northeast.
- Python reimplementation of MaxEnt; percent contribution approximated.

## 8. Conclusion
One-line answers to the three aims + main caveat (spatial transfer).

---

## Figures (main text: ~9–10)
| # | Figure | File |
|---|---|---|
| 1 | Occurrences on India map (**required**) | `outputs/india/data_preparation/occurrences_india.png` |
| 2 | Clipped layers used (**required**) | `outputs/india/data_preparation/clipped_layers.png` |
| 3 | Predictor correlations | `outputs/india/variable_selection/predictor_correlations.png` |
| 4 | Habitat suitability map (**required**) | `outputs/india/maxent/plots/Chromolaena_odorata.png` |
| 5 | Response curves, key variables (**required**) | `outputs/india/maxent/plots/Chromolaena_odorata_{ndvi,bio04,bio15,bio02}.png` |
| 6 | Jackknife (**required**) | `outputs/india/maxent/plots/Chromolaena_odorata_jacknife.png` (+ `_test`, `_auc`) |
| 7 | ROC | `outputs/india/maxent/plots/Chromolaena_odorata_roc.png` |
| 8 | Omission/predicted area | `outputs/india/maxent/plots/Chromolaena_odorata_omission.png` |
| 9 | Spatial CV regions | `outputs/india/spatial_validation/spatial_regions.png` |
| App. | All candidate layers | `outputs/india/data_preparation/all_layers.png` |

## Tables (main text: 4–5)
1. Environmental variables (**required**) — `variable_selection/environmental_variables.csv`
2. Occurrence cleaning — `data_preparation/occurrence_cleaning.csv`
3. Variable contribution / permutation importance — `maxent/maxentResults.csv`
4. Evaluation metrics (random + spatial CV) — section 5 above
5. Thresholds — threshold table in `maxent/Chromolaena_odorata.html`

## Data citations for captions
WorldClim 2.1 (Fick & Hijmans 2017); Copernicus Sentinel-2 L2A, ESA, via Google Earth
Engine; Cloud Score+ (Pasquarella et al. 2023); SRTM elevation via WorldClim; Survey of
India boundaries; occurrence data: supplied course dataset; MaxEnt (Phillips et al. 2006;
Phillips et al. 2017 cloglog); elapid (Anderson 2023).
