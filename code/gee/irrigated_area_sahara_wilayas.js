// Irrigated (green) cropland area in Algeria's Saharan wilayas, 2000–2025
// Run in the Google Earth Engine Code Editor (code.earthengine.google.com).
// Output: one CSV in Google Drive (folder GEE_ICDE2027), columns: wilaya, year, irrigated_ha.
//
// Method (author's pick, documented for the paper):
//  1. Landsat Collection 2 Level-2 surface reflectance (L5, L7, L8, L9), cloud-masked with QA_PIXEL.
//  2. For each agricultural year t (1 Oct t-1 to 31 May t, the potato/cereal season in the Sahara),
//     take the 90th percentile of NDVI per pixel (robust "seasonal maximum").
//  3. A pixel counts as irrigated cropland if that NDVI >= 0.40. In the hyper-arid Sahara, natural
//     vegetation almost never reaches this level, so green pixels are irrigated fields or palm groves.
//  4. Palm groves are permanent: to separate seasonal crops (pivots, vegetables) from date palms,
//     pixels that are green in the dry season (Jun–Sep NDVI p90 >= 0.40) are counted separately.
//  5. Area summed per wilaya (FAO GAUL level 1, 48-wilaya boundaries).
// Sensitivity: rerun with NDVI_THRESHOLD = 0.35 and 0.45 and report both.

var NDVI_THRESHOLD = 0.40;
var YEARS = ee.List.sequence(2000, 2025);
var SAHARA = ['Adrar','Laghouat','Biskra','Bechar','Tamanrasset','Ouargla','Illizi','Tindouf','El Oued','Ghardaia'];

var wilayas = ee.FeatureCollection('FAO/GAUL/2015/level1')
  .filter(ee.Filter.eq('ADM0_NAME', 'Algeria'));
// Check the GAUL spelling of each Saharan wilaya before running:
print('GAUL wilaya names', wilayas.aggregate_array('ADM1_NAME'));
var sahara = wilayas.filter(ee.Filter.inList('ADM1_NAME', SAHARA));
print('Saharan wilayas matched (should be 10):', sahara.size());

function maskL(img) {
  var qa = img.select('QA_PIXEL');
  var mask = qa.bitwiseAnd(1 << 3).eq(0)   // cloud
    .and(qa.bitwiseAnd(1 << 4).eq(0))      // cloud shadow
    .and(qa.bitwiseAnd(1 << 5).eq(0));     // snow
  return img.updateMask(mask);
}
function ndviL57(img) {
  var sr = img.select(['SR_B3','SR_B4']).multiply(0.0000275).add(-0.2);
  return maskL(img).addBands(sr.normalizedDifference(['SR_B4','SR_B3']).rename('ndvi')).select('ndvi');
}
function ndviL89(img) {
  var sr = img.select(['SR_B4','SR_B5']).multiply(0.0000275).add(-0.2);
  return maskL(img).addBands(sr.normalizedDifference(['SR_B5','SR_B4']).rename('ndvi')).select('ndvi');
}
var L5 = ee.ImageCollection('LANDSAT/LT05/C02/T1_L2').map(ndviL57);
var L7 = ee.ImageCollection('LANDSAT/LE07/C02/T1_L2').map(ndviL57);
var L8 = ee.ImageCollection('LANDSAT/LC08/C02/T1_L2').map(ndviL89);
var L9 = ee.ImageCollection('LANDSAT/LC09/C02/T1_L2').map(ndviL89);
var ALL = L5.merge(L7).merge(L8).merge(L9).filterBounds(sahara.geometry());

function areasFor(fc) {
 return ee.FeatureCollection(YEARS.map(function (y) {
  y = ee.Number(y);
  var season = ALL.filterDate(ee.Date.fromYMD(y.subtract(1), 10, 1), ee.Date.fromYMD(y, 6, 1))
                  .reduce(ee.Reducer.percentile([90])).rename('ndvi');
  var dry = ALL.filterDate(ee.Date.fromYMD(y.subtract(1), 6, 1), ee.Date.fromYMD(y.subtract(1), 10, 1))
               .reduce(ee.Reducer.percentile([90])).rename('ndvi');
  var green = season.gte(NDVI_THRESHOLD);
  var perennial = green.and(dry.gte(NDVI_THRESHOLD));     // mostly palm groves
  var seasonal = green.and(perennial.not());               // pivots, vegetables, cereals under irrigation
  var areas = ee.Image.pixelArea().divide(10000)
      .addBands([green, seasonal, perennial])
      .rename(['ha','green','seasonal','perennial']);
  var img = areas.select('ha').multiply(areas.select(['green','seasonal','perennial']))
      .rename(['green_ha','seasonal_ha','perennial_ha']);
  return img.reduceRegions({collection: fc, reducer: ee.Reducer.sum(), scale: 30, tileScale: 8})
            .map(function (f) {
              return ee.Feature(null, {wilaya: f.get('ADM1_NAME'), year: y,
                green_ha: f.get('green_ha'), seasonal_ha: f.get('seasonal_ha'),
                perennial_ha: f.get('perennial_ha'), ndvi_threshold: NDVI_THRESHOLD});
            });
})).flatten();
}
var results = areasFor(sahara);

Export.table.toDrive({
  collection: results,
  description: 'irrigated_area_sahara_wilayas_2000_2025',
  folder: 'GEE_ICDE2027',
  fileFormat: 'CSV',
  selectors: ['wilaya','year','green_ha','seasonal_ha','perennial_ha','ndvi_threshold']
});

// Fast companion task: core oasis wilayas only (finishes much sooner than the full run)
var CORE = ['El Oued','Biskra','Ouargla','Ghardaia','Adrar'];
Export.table.toDrive({
  collection: areasFor(wilayas.filter(ee.Filter.inList('ADM1_NAME', CORE))),
  description: 'irrigated_area_core_wilayas_2000_2025',
  folder: 'GEE_ICDE2027',
  fileFormat: 'CSV',
  selectors: ['wilaya','year','green_ha','seasonal_ha','perennial_ha','ndvi_threshold']
});

// Quick visual check for El Oued, season 2023
var eo = sahara.filter(ee.Filter.eq('ADM1_NAME','El Oued'));
var s23 = ALL.filterDate('2022-10-01','2023-06-01').reduce(ee.Reducer.percentile([90]));
Map.centerObject(eo, 9);
Map.addLayer(s23.clip(eo), {min:0, max:0.7, palette:['white','yellow','green']}, 'NDVI p90 Oct22–May23');
Map.addLayer(s23.gte(NDVI_THRESHOLD).selfMask().clip(eo), {palette:['red']}, 'irrigated (>= threshold)');
print('El Oued 2023 irrigated ha (quick check at 100 m)',
  s23.gte(NDVI_THRESHOLD).multiply(ee.Image.pixelArea()).divide(10000)
     .reduceRegion({reducer: ee.Reducer.sum(), geometry: eo.geometry(), scale: 100, maxPixels: 1e10}));
