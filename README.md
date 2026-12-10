# Is Saharan irrigation a climate hedge? Northern drought, groundwater mining and adjusted farm income in Algeria

Code and data for the paper prepared for the 7th International Conference on Development Economics (ICDE 2027, AFEDEV, University of Rennes, 1–2 July 2027).

Authors: **Rabia Bousbia Laiche** (ORCID [0000-0002-0150-4310](https://orcid.org/0000-0002-0150-4310)) and **Rachid Belmessaoud**, University of El Oued, Algeria.

Archive (all versions): [https://doi.org/10.5281/zenodo.25055629](https://doi.org/10.5281/zenodo.25055629) (Zenodo concept DOI). Version 1.2.0: [10.5281/zenodo.25071312](https://doi.org/10.5281/zenodo.25071312); version 1.1.0: [10.5281/zenodo.25068316](https://doi.org/10.5281/zenodo.25068316); version 1.0.0: [10.5281/zenodo.25055630](https://doi.org/10.5281/zenodo.25055630).

## What is new in v1.2.0

Version 1.2.0 goes with the French version revised after peer review. It adds:

- `code/python/revision_analyses.py`: detrended validation of the Landsat series; Landsat sensor-era controls; distributed lags under quadratic trends and in first differences; a joint contemporaneous-and-lagged model; the unconditional lead placebo; area-weighted and Poisson PML estimates; the five non-oasis wilayas; small-T inference (t with T-1 df and a restricted wild bootstrap clustered by year, Webb weights, 9,999 draws); GRACE-GLDAS groundwater slopes for 2002-2019; finite-horizon Hotelling user cost and El Serafy income X = R - UC; and a valuation sensitivity table. Outputs: `tables/revision_*.csv`, `tables/revision_results.json`.
- `code/python/figures_ar.py`: Arabic-labelled figures (`figures/fig*_ar.png`) for the Arabic version.
- Figure 3 (French) now spells Ghardaïa with its diaeresis.

The v1.0.0 and v1.1.0 scripts and data are unchanged.

## What is new in v1.1.0

Version 1.1.0 goes with the French version of the paper (*L'irrigation saharienne est-elle une couverture contre le risque climatique ?*). It adds:

- `code/python/extra_analyses.py`: correlation of northern and oasis droughts, growth by wilaya, distributed lags (t−1, t−2) and a lead placebo (t+1), a palm-grove placebo outcome, wilaya-specific and leave-one-oasis-out estimates, the El Serafy user-cost grid, and the electricity cost of the hedge;
- `code/python/figures_fr.py`: the six French-labelled figures (`figures/fig*_fr.png`);
- `code/python/data_inventory.py`: rows, columns, units and period of every data file (`tables/data_inventory.csv`), the counts quoted in the paper's data description;
- the corresponding tables (`tables/extra_*.csv`, `tables/extra_results.json`, `tables/descriptive_core5.csv`).

No input data changed; every v1.0.0 result is unchanged.

## Question and design

Between 2000 and 2024 the irrigated desert around El Oued went from a few thousand hectares to the first potato basin of Algeria, on fossil groundwater of the North-Western Sahara Aquifer System (NWSAS). The paper asks two questions.

1. **Hedge.** Does Saharan irrigated agriculture expand after drought years in rain-fed northern Algeria, so that the desert insures national food supply against climate shocks?
2. **Cost.** What is the hedge worth once the groundwater it mines is priced, with a Hotelling marginal user cost and the El Serafy user-cost rule?

Phase 1 estimates, for the five oasis wilayas with large irrigated areas (El Oued, Biskra, Ouargla, Ghardaïa, Adrar), 2001–2024,

ln A<sub>it</sub> = α<sub>i</sub> + δ<sub>i</sub>t + β SPEI<sup>North</sup><sub>t−1</sub> + γ SPEI<sub>it</sub> + ε<sub>it</sub>,

where A is the Landsat seasonal irrigated area (palm groves excluded), SPEI<sup>North</sup> the mean 6-month SPEI (May) of the 38 northern wilayas in the previous year, with Driscoll–Kraay standard errors and MM-QR. Phase 2 prices the water used by the extra area.

## Main results (from `tables/`)

| Result | Value |
|---|---|
| β, baseline (5 oases, linear wilaya trends) | −0.113 (DK s.e. 0.053, p = 0.035): a one-SD drier North raises Saharan seasonal irrigated area by about 12% the next season |
| Same, spike-flagged years dropped / 2001–2015 / without El Oued | −0.121 (p = 0.002) / −0.150 (p < 0.001) / −0.130 (p = 0.042) |
| Fragility | quadratic wilaya trends −0.056 (p = 0.37); first differences −0.006 (p = 0.90); all 10 Saharan wilayas −0.065 (p = 0.47) |
| Price channel | real potato producer price does not respond significantly to northern SPEI (FAOSTAT 2003–2021, n = 19) |
| Pumping energy, 50 m head | 0.25 kWh/m³; 1.36 DA/m³ at the full tariff, 0.48 DA/m³ after the 65% southern subsidy |
| Hotelling marginal user cost | 0.32–0.68 DA/m³ (2.15 DA/m³ at a 2.37 m/yr decline and r = 3%) |
| El Serafy user cost | 13–14% of the water-based rent (central life 40 years, r = 5%); 59% in the stress case (17 years, r = 3%) |
| Hedge in a one-SD dry northern year (central) | +16,700 ha, ~0.54 Mt of potatoes, 111 Mm³ of groundwater; rent 9.9 bn DA, user cost 1.4 bn DA, net 8.5 bn DA |

Validation of the satellite series: correlation (logs) 0.87 with MADR Série B potato + vegetable areas (40 wilaya-years, 2016–2019) and 0.87 with the DSA El Oued potato area (2000–2024).

## Repository layout

| Path | Content |
|---|---|
| `code/gee/irrigated_area_sahara_wilayas.js` | Earth Engine: Landsat 5/7/8/9 NDVI, irrigated area per Saharan wilaya, 2000–2025 (export used in the paper) |
| `code/gee/irrigated_area_persist_v2.js` | Earth Engine: stricter version (green in ≥ 3 of 8 months), for robustness; not yet run |
| `code/gee/grace_gldas_groundwater.js` | Earth Engine: JPL mascon TWS and GLDAS-2.1 storage, monthly, NWSAS box and El Oued |
| `code/gee/spei_v211_wilaya.js` | Earth Engine: SPEIbase v2.11 SPEI-6 (May) and SPEI-12 (August) per wilaya, 1982–2024 |
| `code/python/build_panel_irrigated.py` | Builds `data/panel_sahara_irrigated_2000_2025.csv` and the validation checks |
| `code/python/estimate_hedge.py` | Phase 1: Driscoll–Kraay models and MM-QR (block bootstrap, 999 draws, seed 20261210) |
| `code/python/identification_checks.py` | Quadratic trends, first differences, sub-periods |
| `code/python/phase2_user_cost.py` | Price channel, pumping cost, Hotelling and El Serafy user cost, net hedge value |
| `code/python/figures.py` | Figures 1–3 and `tables/phase1_specifications.csv` |
| `code/python/extra_analyses.py` | Additional analyses of the French version: lags, placebos, wilaya heterogeneity, climate correlation, El Serafy grid, electricity |
| `code/python/figures_fr.py` | French-labelled figures 1–6 |
| `code/python/data_inventory.py` | Data inventory (`tables/data_inventory.csv`) |
| `code/python/revision_analyses.py` | Analyses added after peer review (tables 7 and 14 of the revised French paper) |
| `code/python/figures_ar.py` | Arabic-labelled figures |
| `data/` | All inputs and derived series; see `data/DATA_README.md` for every file, column and source |
| `tables/`, `figures/` | Outputs reproduced by the scripts |

## Reproduce

```bash
pip install -r requirements.txt
python code/python/build_panel_irrigated.py data/irrigated_area_sahara_wilayas_2000_2025.csv
python code/python/estimate_hedge.py
python code/python/identification_checks.py > tables/phase1_identification_checks.txt
python code/python/phase2_user_cost.py
python code/python/figures.py
python code/python/extra_analyses.py
python code/python/figures_fr.py
python code/python/data_inventory.py
python code/python/revision_analyses.py
python code/python/figures_ar.py
```

The Earth Engine scripts run in the Code Editor (code.earthengine.google.com) and export CSV files to Google Drive; their outputs are included in `data/`, so the Python steps run without Earth Engine.

## Data inventory

20 CSV files in six blocks, 9,164 rows and 67,156 cells (848 KB); see `tables/data_inventory.csv`.

| Block | Files | Units and period | Rows |
|---|---|---|---|
| Landsat irrigated area (GEE) | 2 | 10 Saharan wilayas (5 oases), 2000–2025 | 390 |
| Estimation panel and validation | 2 | 10 wilayas × 26 seasons; 40 validated wilaya-years 2016–2019 | 300 |
| Climate by wilaya (CHIRPS, SPEI) | 3 | 48 wilayas, 1982–2025 | 6,240 |
| Water storage (GRACE, GLDAS) | 6 | 2 regions, monthly 2002–2025; TWS Apr 2002–Aug 2026 | 1,487 |
| Official statistics (MADR, DSA) | 3 | 48 wilayas 2016–2019; El Oued 1999–2024; 18 local indicators | 239 |
| National series (FAOSTAT, WDI) | 4 | 7 crops, 6 prices, 27 indicators, 2000–2025 | 508 |

Estimation samples: 120 wilaya-seasons (5 oases × 2001–2024) and 240 (10 Saharan wilayas).

## Known limits of the data

- Landsat greenness at 30 m undercounts the official irrigated area (El Oued 2022: 41,666 ha green against 75,800 ha reported by the DSA). The analysis uses logs and within-wilaya changes.
- 54 of 260 wilaya-years show transient spikes (wet years such as 2009 and 2025, the 2012 Landsat gap, wilayas with very small irrigated areas); 7 are in the five oasis wilayas. They are flagged (`spike_flag`), not removed.
- GLDAS-2.1 soil storage drops by about 5 cm in El Oued between 2019 and 2020; groundwater storage net of GLDAS is used up to 2019 only.
- The El Oued potato series was read from a published vector chart (digitised values, within 2% of Série B 2016–2019).
- Wilaya production statistics outside 2016–2019 are not published online; this is why the outcome is a satellite area.

## Licences

Code: MIT (`LICENSE`). Derived data, tables and figures: CC BY 4.0 (`LICENSE-DATA`). Third-party inputs keep their own terms (listed in `LICENSE-DATA`).
