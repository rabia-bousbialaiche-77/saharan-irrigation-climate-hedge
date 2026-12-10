# Data inventory — ICDE 2027 paper (Saharan agriculture, climate hedge, groundwater)

Collected 10 December 2026. Inventory: 20 CSV files, 9,164 rows, 67,156 cells (848 KB); per-file rows, columns, units and period in `tables/data_inventory.csv` (built by `code/python/data_inventory.py`). All files are wilaya-level unless stated. Wilaya codes are the 48-wilaya ONS codes (1 Adrar ... 48 Relizane).
Saharan group (sahara = 1, 10 wilayas): Adrar, Laghouat, Biskra, Béchar, Tamanrasset, Ouargla, Illizi, Tindouf, El Oued, Ghardaïa.

## 1. climate_panel_wilaya_1982_2025.csv  (48 wilayas x 1982-2025)
| Column | Definition | Source |
|---|---|---|
| precip_agyear_mm | Rainfall, Sep(t-1) to Aug(t) | CHIRPS v2.0 monthly, 0.05 deg, mean of pixels inside the wilaya |
| precip_season_octmay_mm | Rainfall, Oct(t-1) to May(t) (cereal season) | CHIRPS v2.0 |
| precip_season_z | Standardised season rainfall, base 1991-2020 | computed |
| spei6_may | SPEI 6-month ending May (Dec-May) | SPEIbase v2.10 (0.5 deg, to Dec 2023) |
| spei12_aug | SPEI 12-month ending August | SPEIbase v2.10 |
| spei6_may_north_mean | Mean spei6_may over the 38 non-Saharan wilayas | computed |
| precip_season_z_north_mean | Mean precip_season_z over the 38 non-Saharan wilayas | computed |
Notes: SPEI is missing for 2024-2025 (SPEIbase v2.10 ends 2023). Small coastal wilayas (Tipaza, Blida, Annaba) have no 0.5 deg cell centre inside them: SPEI is taken from the nearest cell.

## 2. GRACE terrestrial water storage
- grace_tws_monthly_algeria.csv: monthly TWS anomaly (cm water equivalent) 2002-04 to 2026-08, averaged (cos-lat weights) over (a) Algeria, (b) the 10 Saharan wilayas, (c) an NWSAS box (Algeria, 27-34 N, 1 W-10 E), (d) the four 1-degree cells whose centres fall in El Oued (48-wilaya polygon, i.e. including El M'Ghair). std_nwsas_alg_box_cm is the mean of cell standard errors (not the error of the regional mean).
- grace_tws_annual_algeria.csv: calendar-year means with number of months (gap June 2017 - May 2018 between GRACE and GRACE-FO).
- grace_tws_trends.csv: linear trend 2002-2026 with annual and semi-annual harmonics, HAC (12 lags) standard errors; volume = trend x area.
Source: GFZ GravIS RL06 Level-3 TWS, version 0006 (1 deg grid). Cite: Boergens, Dobslaw, Dill (2019), GFZ GravIS RL06 Continental Water Storage Anomalies, V. 0006, GFZ Data Services, https://doi.org/10.5880/GFZ.GRAVIS_06_L3_TWS
Caution: effective resolution is a few hundred km; use as a regional series, not as a wilaya variable. TWS includes soil moisture; in the Sahara it is dominated by groundwater but is not groundwater alone.
Cross-check: over 2002-2024 the El Oued cells give -1.15 cm/yr (SE 0.08) with GFZ GravIS, against -0.79 cm/yr with the JPL mascon in the author's earlier GEE study of the 22 post-2019 communes (see el_oued_local_anchors.csv, AUT-01). Same sign; the size depends on product and footprint, so report the NWSAS-box series as the main indicator and the El Oued value as a sensitivity.

## 3. production_wilaya_serieB_2016_2019.csv  (48 wilayas x 2016-2019)
Winter cereals (sown and harvested area, production, yield), potatoes (all seasons: area, production, yield), all vegetables incl. early and greenhouse (planted and real area, production, yield). Units: ha, quintals (qx), qx/ha.
Source: MADR, Statistiques agricoles - Série B (superficies et productions), years 2016-2019, downloaded from madr.gov.dz. These are the only Série B years on the ministry website.
Checks: every row satisfies production / area = published yield, except Illizi potatoes (2-3 ha; the source's own rounding); summed over wilayas, winter-cereal area and production for 2018-2019 match the Série B national summary page to within rounding (a few ha or qx), and potato area for 2016-2019 matches FAOSTAT to within 5 ha.

## 4. faostat_algeria_national_2000_2024.csv
National area, production and yield for wheat, barley, potatoes, dates, tomatoes, onions, watermelons. Source: FAOSTAT, Production_Crops_Livestock (bulk download, Dec 2026). Units: ha, tonnes, hg/ha.

## 5. wdi_algeria_water_agri_2000_2025.csv (+ wdi_indicator_names.csv)
27 national World Development Indicators for 2000-2025 taken from the author's own WDI file (API_DZA_DS2, last updated 2026-07-13): freshwater withdrawals (total, agricultural share, water stress), renewable internal resources, agricultural value added (constant LCU and 2015 US$), cereal production, area and yield, irrigated share of agricultural land, food and crop production indices, GDP deflator, exchange rate, lending and real interest rates (for the discount rate in the user-cost calculation), population. Water series end in 2022; irrigated share ends in 2019.

## 6. el_oued_local_anchors.csv
Benchmarks for El Oued taken from the author's audited appendix (ElOued_Raw_Data_Appendix.xlsx): DSA 2021/2022 figures reproduced by Diaf, Lifa & Mostfaoui (2024, doi:10.12775/bgeo-2024-0009) — irrigated area 75,800 ha (pivots 45,054; drip 26,180; gravity 4,566), potatoes 40,200 ha and 12.0 million qx, cereals 8,000 ha and 131,000 qx, date-palm area 15,400 ha, 34,788 phreatic wells; water-table decline of 0.29 m/yr (2011) and 2.37 m/yr (2015) from Khezzani & Bouchemal (2018); and four values from the author's GEE manuscript (TWS trend, Sentinel-2 vegetated area 2019, 2022, 2025). The 2022 date-production figure is flagged ambiguous in the source.

## 7. code/irrigated_area_sahara_wilayas.js
Earth Engine script (to run from the author's GEE account) that measures irrigated green area in the 10 Saharan wilayas, 2000-2025, from Landsat NDVI, split into seasonal crops and perennial (palm groves). Output goes to Google Drive.

## Gaps still open
1. Wilaya production 2000-2015 and 2020-2023: the 25-wilaya cereal panel of the Climatic Change manuscript is not in the three folders connected on 10 Dec 2026; El Oued alone has 2016-2019 (Série B) plus 2022 (DSA via Diaf et al.).
2. Satellite irrigated area: run the Earth Engine script.
3. Groundwater abstraction volumes by country (OSS / NWSAS reports) for the user-cost calculation: to be extracted from the reports.

## el_oued_potato_1999_2024.csv  (El Oued, annual, 1999-2024)
Potato area (ha) and production (t), DSA El Oued, as plotted in Amrouni Sais et al. (2026), Annals of Arid Zone 65(1):209-219, Fig. 3. Values were read from the vector chart in the PDF (marker coordinates calibrated on the axis ticks), not from a table: area rounded to 10 ha, production to 1,000 t.
Check against MADR Série B 2016-2019: area within 0.06 %, production within 2.1 %. Also matches 1999 (628 ha in text), 2008 (2.7 Mq, CIHEAM), 2022 (40,200 ha / 12 Mq, DSA via Diaf et al. 2024).
Caveat: DSA figures after 2021 may refer to the post-2019 El Oued (without El M'Ghair); potato area in El M'Ghair is small.

## GEE exports in progress (Google Drive, folder GEE_ICDE2027), started 2026-12-10
- irrigated_area_core_wilayas_2000_2025, irrigated_area_sahara_wilayas_2000_2025 (code/irrigated_area_sahara_wilayas.js)
- grace_gldas_monthly_2002_2025 (code/grace_gldas_groundwater.js): JPL mascon TWS ends 2024-09
- spei_v211_wilaya_1982_2024 (code/spei_v211_wilaya.js): SPEIbase v2.11 ends 2024-12

## Design decision (2026-12-10)
The author chose the GEE irrigated-area series as the Saharan outcome variable (wilaya production is not public outside 2016-2019).
When a GEE CSV arrives in data/, run: python3 code/build_panel_irrigated.py
It writes panel_sahara_irrigated_2000_2025.csv (GEE areas + SPEI + GRACE) and validation_irrigated_area.csv,
and prints the checks against Série B 2016-2019, the El Oued potato series 1999-2024 and DSA 2022 (75,800 ha).

## GEE exports received 2026-12-10 (Drive/GEE_ICDE2027)
- gee_grace_gldas_monthly_2002_2025.csv (raw export; -9999 = no GRACE month) -> grace_gldas_gws_monthly_2002_2025.csv, grace_gldas_gws_annual_2002_2024.csv
  GWS anomaly = JPL mascon TWS anomaly - GLDAS-2.1 Noah storage anomaly (soil 0-200 cm + SWE + canopy), baseline 2004-2009. Months 2002-04..2024-09 (227).
  Trends (cm/yr): El Oued TWS -0.79, GLDAS -0.46, GWS -0.33; NWSAS box TWS -0.40, GLDAS -0.12, GWS -0.28.
  WARNING: GLDAS storage drops ~5 cm in El Oued between 2019 and 2020 (-3.2 -> -8.5 cm) and stays there; implausible for a hyper-arid soil column, likely a forcing change in GLDAS-2.1. GWS after 2019 is not reliable. Use GFZ TWS as the main depletion indicator; GWS only as a 2002-2019 robustness check.
- gee_spei_v211_wilaya_1982_2024.csv (raw) -> spei_v211_wilaya_1982_2024.csv (with wilaya codes). SPEIbase v2.11 to Dec 2024.
  Agreement with the v2.10 panel over 1982-2023: r = 0.973 (SPEI-6 May) and 0.970 (SPEI-12 Aug), mean |diff| 0.17. Recommended: use v2.11 for the whole series (one version).

## Irrigated area from GEE (received 2026-12-10, tasks finished ~08:34 and ~10:25 UTC)
- irrigated_area_sahara_wilayas_2000_2025.csv (10 wilayas x 26 years, no missing); irrigated_area_core_wilayas_2000_2025.csv is identical for its 5 wilayas.
- panel_sahara_irrigated_2000_2025.csv now also has core_oasis (El Oued, Biskra, Ouargla, Ghardaia, Adrar), dev_from_rollmed5 and spike_flag (|log deviation from 5-yr rolling median| > 0.7).
- Validation: corr(log GEE seasonal_ha, log Série B potato+vegetable area) = 0.868 (n=40; core 5: 0.737, n=20); median GEE/Série B ratio 1.5 (GEE also counts cereals and forage). El Oued: corr with DSA potato area 2000-2024 = 0.865; 2022 green area 41,666 ha = 55 % of DSA irrigated 75,800 ha.
- Spikes: 54 of 260 wilaya-years, mostly small-irrigation wilayas (Tindouf, Illizi, Tamanrasset, Bechar) and wet years (2009, 2025); 7 in the core 5 (Adrar 2012, Biskra 2009, ...). Likely ephemeral greening after rain and the 2012 Landsat gap (only L7 SLC-off).
- A persistence-rule rerun (green in >= 3 of 8 months) is written in code/irrigated_area_persist_v2.js but NOT run: on 2026-12-10 the Earth Engine project showed "exceeded its noncommercial compute quota ... restricted mode".
