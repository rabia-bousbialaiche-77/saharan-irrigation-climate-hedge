// SPEIbase v2.11 (CSIC/SPEI/2_11, to Dec 2024) averaged over each of the 48 wilayas (FAO GAUL L1), 1982-2024
// Variables: spei6_may (SPEI-6 of May = Dec-May season) and spei12_aug (SPEI-12 of August = Sep-Aug agricultural year)
// Output: Google Drive folder GEE_ICDE2027, file spei_v211_wilaya_1982_2024.csv
var wil = ee.FeatureCollection('FAO/GAUL/2015/level1').filter(ee.Filter.eq('ADM0_NAME', 'Algeria'));
var spei = ee.ImageCollection('CSIC/SPEI/2_11');
print('SPEI 2.11 last image', ee.Date(spei.aggregate_max('system:time_start')));
var years = ee.List.sequence(1982, 2024);
var out = ee.FeatureCollection(years.map(function (y) {
  y = ee.Number(y);
  var may = spei.filterDate(ee.Date.fromYMD(y, 5, 1), ee.Date.fromYMD(y, 6, 1)).first().select('SPEI_06_month').rename('spei6_may');
  var aug = spei.filterDate(ee.Date.fromYMD(y, 8, 1), ee.Date.fromYMD(y, 9, 1)).first().select('SPEI_12_month').rename('spei12_aug');
  return may.addBands(aug).reduceRegions({collection: wil, reducer: ee.Reducer.mean(), scale: 5000})
    .map(function (f) { return ee.Feature(null, {wilaya: f.get('ADM1_NAME'), year: y,
      spei6_may: f.get('spei6_may'), spei12_aug: f.get('spei12_aug')}); });
})).flatten();
Export.table.toDrive({collection: out, description: 'spei_v211_wilaya_1982_2024', folder: 'GEE_ICDE2027',
  fileFormat: 'CSV', selectors: ['wilaya', 'year', 'spei6_may', 'spei12_aug']});
