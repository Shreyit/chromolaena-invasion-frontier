"""Download a seasonal Sentinel-2 mean evaluated directly on the model grid.

This is intentionally NOT a native-10m spatial-average product. Earth Engine
selects image pyramid levels at the requested export scale. Clouds are masked
with Cloud Score+ cs_cdf, a continuous clear-sky score whose mean pyramid
remains meaningful at that scale (SCL class codes are also MEAN-pyramided, so
an SCL remap at ~1 km would test averaged class codes).
The scientific statistic is a mean of valid per-granule NDVI evaluations on
the requested grid. Band 2 is contributing granules, not independent dates.
"""
import hashlib,json
from datetime import datetime, timezone
from pathlib import Path
import ee,numpy as np,rasterio,geopandas as gpd,requests
from rasterio.features import geometry_mask

ROOT=Path(__file__).resolve().parents[1]
grid=json.loads((ROOT/'data/interim/odisha_reference_grid.json').read_text())
project='academic-emblem-431916-n9'
ee.Initialize(project=project)
ee.data.setDeadline(600000)
CLEAR_THRESHOLD=0.6
region=ee.Geometry.Rectangle(grid['bounds'],proj='EPSG:4326',geodesic=False)
collection=(ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED').filterBounds(region)
            .filterDate('2025-10-01','2026-01-01').select(['B4','B8'])
            .linkCollection(ee.ImageCollection('GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED'),['cs_cdf']))
def ndvi(image):
    clear=image.select('cs_cdf').gte(CLEAR_THRESHOLD)
    red,nir=image.select('B4'),image.select('B8')
    value=nir.subtract(red).divide(nir.add(red)).rename('NDVI')
    return value.updateMask(clear).updateMask(nir.add(red).gt(0))
values=collection.map(ndvi)
count=values.count().rename('valid_granules')
mean=values.mean().rename('NDVI_mean_2025_OctDec').updateMask(count.gte(3))
image=mean.addBands(count).toFloat().unmask(-9999)
folder=ROOT/'data/raw/ndvi';folder.mkdir(parents=True,exist_ok=True)
output=folder/'Odisha_S2_mean_NDVI_2025_OctDec_DIRECT_1KM.tif'
log=ROOT/'data/interim/direct_seasonal_download_status.json'
def status(stage,**extra):
    record={'stage':stage,'checked_utc':datetime.now(timezone.utc).isoformat(),**extra}
    log.write_text(json.dumps(record,indent=2)+'\n');print(json.dumps(record),flush=True)
status('requesting_download_manifest',shape=grid['shape'])
try:
    url=image.getDownloadURL({'region':region,'crs':grid['crs'],'crs_transform':grid['transform'],'format':'GEO_TIFF'})
    status('downloading_directly_no_drive')
    response=requests.get(url,timeout=900);response.raise_for_status()
    temporary=output.with_suffix('.partial.tif');temporary.write_bytes(response.content)
    transform=rasterio.Affine(*grid['transform'])
    with rasterio.open(temporary) as src:
        assert src.count==2 and src.crs.to_epsg()==4326 and src.shape==tuple(grid['shape'])
        assert src.transform.almost_equals(transform)
        array=src.read(masked=True).filled(np.nan)
    country=gpd.read_file(ROOT/'data/processed/odisha_boundary.gpkg').to_crs(4326)
    inside=geometry_mask(country.geometry,out_shape=grid['shape'],transform=transform,invert=True)
    valid=inside & np.isfinite(array).all(axis=0) & (array[0]>=-1)&(array[0]<=1)&(array[1]>=3)
    assert valid.any(), 'No usable seasonal NDVI cells'
    array[0,~valid]=-9999;array[1,~inside]=-9999;array[~np.isfinite(array)]=-9999
    profile=dict(driver='GTiff',width=grid['shape'][1],height=grid['shape'][0],count=2,
        dtype='float32',crs=grid['crs'],transform=transform,nodata=-9999,compress='deflate',tiled=True)
    with rasterio.open(temporary,'w',**profile) as dst:
        dst.write(array.astype('float32'))
        dst.set_band_description(1,'Sentinel-2 temporal mean NDVI October–December 2025, evaluated at 30 arc-seconds')
        dst.set_band_description(2,'Contributing granules, not independent dates')
    checksum=hashlib.sha256(temporary.read_bytes()).hexdigest()
    provenance=dict(complete_region=True,start_date='2025-10-01',end_date_exclusive='2026-01-01',
        collection='COPERNICUS/S2_SR_HARMONIZED',grid=grid,mosaic_sha256=checksum,minimum_granules=3,
        cloud_mask=f'GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED cs_cdf >= {CLEAR_THRESHOLD}',clear_scl_classes=None,
        processing_method='per-granule NDVI evaluated at requested 30-arcsecond scale, then temporal mean; provider pyramid selection; no explicit native-10m spatial aggregation',
        clear_area_fraction_threshold=None,coverage_percent=float(100*valid.sum()/inside.sum()),
        downloaded_utc=datetime.now(timezone.utc).isoformat())
    output.with_suffix('.provenance.json').write_text(json.dumps(provenance,indent=2)+'\n')
    temporary.replace(output)
    status('COMPLETED',file=str(output),bytes=output.stat().st_size,coverage_percent=provenance['coverage_percent'])
except Exception as error:
    status('FAILED',error_type=type(error).__name__,error=str(error)[:1000])
    raise
