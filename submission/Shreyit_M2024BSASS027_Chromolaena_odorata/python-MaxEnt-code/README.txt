Chromolaena odorata habitat suitability in India (MaxEnt) - code
================================================================

Order in which the code was run
-------------------------------
1. earth_engine_ndvi_export.js   Google Earth Engine Code Editor: Sentinel-2 NDVI for 2025
                                 (yearly; October-December for the Appendix A3 check),
                                 exported to Google Drive as GeoTIFF.
2. prepare_india_ndvi.py         Aligns the NDVI exports to the WorldClim grid, masks them to the
                                 Survey of India boundary, keeps cells with >= 3 clear images.
3. india_select_variables.py     Correlation screening of 22 candidate variables
                                 (ecological priority order, |r| >= 0.8 dropped, max 7).
4. maxent_java_style.py          MaxEnt model (elapid features, MaxEnt 3.4.4 defaults) with output
                                 in the MaxEnt Java format (see the MaxEnt-output folder):
                                   python maxent_java_style.py --extent india \
                                     --variables ndvi elev bio12 bio15 bio04 bio02 bio14
5. india_spatial_validation.py   Spatial block cross-validation (5 regions, 20 km gap).
6. india_report_figures.py       Occurrence cleaning table, data-preparation maps.
7. india_report_plots.py         Report figures and tables (other-plots folder).
8. india_extra_analyses.py       Survey-priority areas and MESS novelty map.

analysis.json holds the shared settings (random seed 42, 10,000 background points,
correlation limit 0.8, maximum 7 predictors).

Data used (not included because of size)
----------------------------------------
- Occurrence records: Statistical Ecology course dataset (Sample Points_Species_dataset.xlsx)
- WorldClim 2.1 BIO1-BIO19 and SRTM elevation at 30 arc-seconds, clipped to India
- Sentinel-2 NDVI exported with step 1
- Survey of India national and state boundaries

Requirements
------------
Python 3.11 with numpy, pandas, geopandas, rasterio, scikit-learn, scipy, matplotlib,
joblib, openpyxl and elapid 1.0.4. The scripts expect the project folder layout
(data/raw, data/processed, outputs/india) and import maxent_java_style.py from the same folder.
