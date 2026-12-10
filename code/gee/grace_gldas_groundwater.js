// GRACE-derived groundwater storage proxy for the NWSAS / El Oued, 2002-2025
// GWS = TWS (JPL mascon CRI) - [soil moisture 0-200 cm + snow + canopy] (GLDAS-2.1 Noah), both as anomalies
// (anomalies are taken offline against the 2004-2009 mean; this script exports raw monthly regional means).
// Output: Google Drive folder GEE_ICDE2027, file grace_gldas_monthly_2002_2025.csv
// Columns: region, month (YYYY-MM), tws_jpl_cm, gldas_store_cm

var alg = ee.FeatureCollection('FAO/GAUL/2015/level0').filter(ee.Filter.eq('ADM0_NAME', 'Algeria'));
var box = ee.Geometry.Rectangle([-1, 27, 10, 34]).intersection(alg.geometry(), 1000);
var eloued = ee.FeatureCollection('FAO/GAUL/2015/level1')
  .filter(ee.Filter.eq('ADM0_NAME', 'Algeria')).filter(ee.Filter.eq('ADM1_NAME', 'El Oued')).geometry();
var regions = ee.FeatureCollection([
  ee.Feature(box, {region: 'nwsas_alg_box'}),
  ee.Feature(eloued, {region: 'el_oued_48'})
]);

var tws = ee.ImageCollection('NASA/GRACE/MASS_GRIDS_V04/MASCON_CRI').select('lwe_thickness'); // cm
var gldas = ee.ImageCollection('NASA/GLDAS/V021/NOAH/G025/T3H')
  .select(['SoilMoi0_10cm_inst','SoilMoi10_40cm_inst','SoilMoi40_100cm_inst','SoilMoi100_200cm_inst',
           'SWE_inst','CanopInt_inst']);
print('JPL mascon last image', ee.Date(tws.aggregate_max('system:time_start')));
print('GLDAS-2.1 last image', ee.Date(gldas.aggregate_max('system:time_start')));

var months = ee.List.sequence(0, (2025 - 2002) * 12 + 11);
var start = ee.Date('2002-01-01');
var out = ee.FeatureCollection(months.map(function (m) {
  var d0 = start.advance(m, 'month'), d1 = d0.advance(1, 'month');
  var g = gldas.filterDate(d0, d1);
  var t = tws.filterDate(d0, d1);
  var store = ee.Image(ee.Algorithms.If(g.size().gt(0),
    g.mean().reduce(ee.Reducer.sum()).divide(10).rename('gldas_store_cm'),   // kg/m2 = mm -> cm
    ee.Image.constant(-9999).rename('gldas_store_cm')));
  var tw = ee.Image(ee.Algorithms.If(t.size().gt(0),
    t.mean().rename('tws_jpl_cm'), ee.Image.constant(-9999).rename('tws_jpl_cm')));
  var img = tw.addBands(store);
  return img.reduceRegions({collection: regions, reducer: ee.Reducer.mean(), scale: 27830})
    .map(function (f) { return f.set('month', d0.format('YYYY-MM')).setGeometry(null); });
})).flatten();

Export.table.toDrive({
  collection: out,
  description: 'grace_gldas_monthly_2002_2025',
  folder: 'GEE_ICDE2027',
  fileFormat: 'CSV',
  selectors: ['region', 'month', 'tws_jpl_cm', 'gldas_store_cm']
});

// SPEI availability check (for the 2024 gap)
var spei = ee.ImageCollection('CSIC/SPEI/2_10');
print('SPEI 2.10 last image', ee.Date(spei.aggregate_max('system:time_start')));
