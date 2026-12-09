// Google Earth Engine Code Editor script used to build the India Sentinel-2 NDVI layer.
// Run at https://code.earthengine.google.com, then start the export in the Tasks tab.
// Yearly composite (main model): START = '2025-01-01', END = '2026-01-01'.
// October–December check (Appendix A3): START = '2025-10-01', END = '2026-01-01'.
// Method: Cloud Score+ cs_cdf >= 0.6, per-image NDVI, temporal mean, at least 3 clear images per cell.

var START = '2025-01-01';
var END = '2026-01-01';          // exclusive
var CLEAR_THRESHOLD = 0.6;
var MIN_GRANULES = 3;

// Exact national grid of the WorldClim India layers (30 arc-seconds)
var CRS = 'EPSG:4326';
var CRS_TRANSFORM = [0.008333333333333333, 0, 68.17499999999998,
                     0, -0.008333333333333333, 37.09166666666667];
var region = ee.Geometry.Rectangle(
  [68.17499999999998, 6.75, 97.41666666666669, 37.09166666666667], CRS, false);

var csPlus = ee.ImageCollection('GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED');

var collection = ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED')
  .filterBounds(region)
  .filterDate(START, END)
  .select(['B4', 'B8'])
  .linkCollection(csPlus, ['cs_cdf']);

var ndvi = collection.map(function (image) {
  var clear = image.select('cs_cdf').gte(CLEAR_THRESHOLD);
  var red = image.select('B4');
  var nir = image.select('B8');
  return nir.subtract(red).divide(nir.add(red)).rename('NDVI')
    .updateMask(clear)
    .updateMask(nir.add(red).gt(0));
});

var count = ndvi.count().rename('valid_granules');
var mean = ndvi.mean().rename('NDVI_mean').updateMask(count.gte(MIN_GRANULES));
var image = mean.addBands(count).toFloat().unmask(-9999);

// Quick look on the map
Map.centerObject(region, 4);
Map.addLayer(mean, {min: 0, max: 0.9, palette: ['white', 'yellow', 'green', 'darkgreen']}, 'NDVI');
Map.addLayer(count, {min: 0, max: 40}, 'Clear granules', false);

// Export to Google Drive (band 1 = NDVI mean, band 2 = clear-observation count)
Export.image.toDrive({
  image: image,
  description: 'India_S2_mean_NDVI_2025_DIRECT_1KM',
  folder: 'earthengine',
  fileNamePrefix: 'India_S2_mean_NDVI_2025_DIRECT_1KM',
  region: region,
  crs: CRS,
  crsTransform: CRS_TRANSFORM,
  maxPixels: 1e10,
  fileDimensions: 4096,
  fileFormat: 'GeoTIFF'
});
