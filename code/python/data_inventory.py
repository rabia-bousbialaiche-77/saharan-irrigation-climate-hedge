"""Inventory of the data archive: rows, columns, spatial units and period of every CSV in data/.

Writes tables/data_inventory.csv (one row per file) and prints the totals quoted in the paper
(section III, "Description des données").
"""
import pathlib
import pandas as pd

HERE = pathlib.Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / "data").is_dir())
D, T = ROOT / "data", ROOT / "tables"

BLOCK = {
    "irrigated_area_sahara_wilayas_2000_2025.csv": "1 Landsat irrigated area (GEE)",
    "irrigated_area_core_wilayas_2000_2025.csv": "1 Landsat irrigated area (GEE)",
    "panel_sahara_irrigated_2000_2025.csv": "2 Estimation panel",
    "validation_irrigated_area.csv": "2 Estimation panel",
    "climate_panel_wilaya_1982_2025.csv": "3 Climate by wilaya",
    "spei_v211_wilaya_1982_2024.csv": "3 Climate by wilaya",
    "gee_spei_v211_wilaya_1982_2024.csv": "3 Climate by wilaya",
    "grace_tws_monthly_algeria.csv": "4 Water storage (GRACE, GLDAS)",
    "grace_tws_annual_algeria.csv": "4 Water storage (GRACE, GLDAS)",
    "grace_tws_trends.csv": "4 Water storage (GRACE, GLDAS)",
    "gee_grace_gldas_monthly_2002_2025.csv": "4 Water storage (GRACE, GLDAS)",
    "grace_gldas_gws_monthly_2002_2025.csv": "4 Water storage (GRACE, GLDAS)",
    "grace_gldas_gws_annual_2002_2024.csv": "4 Water storage (GRACE, GLDAS)",
    "production_wilaya_serieB_2016_2019.csv": "5 Official statistics (MADR, DSA)",
    "el_oued_potato_1999_2024.csv": "5 Official statistics (MADR, DSA)",
    "el_oued_local_anchors.csv": "5 Official statistics (MADR, DSA)",
    "faostat_algeria_national_2000_2024.csv": "6 National series (FAOSTAT, WDI)",
    "faostat_producer_prices_algeria_2000_2024.csv": "6 National series (FAOSTAT, WDI)",
    "wdi_algeria_water_agri_2000_2025.csv": "6 National series (FAOSTAT, WDI)",
    "wdi_indicator_names.csv": "6 National series (FAOSTAT, WDI)",
}


def period(d):
    for c in ("year", "Year", "date", "month"):
        if c in d.columns:
            v = d[c].dropna().astype(str).str[:7 if c in ("date", "month") else 4]
            return f"{v.min()}–{v.max()}"
    return ""


def units(d):
    for c in ("code", "wilaya", "region", "Item"):
        if c in d.columns:
            return f"{d[c].nunique()} {c}"
    return ""


rows = []
for f in sorted(D.glob("*.csv")):
    d = pd.read_csv(f)
    rows.append(dict(block=BLOCK.get(f.name, "other"), file=f.name, rows=len(d), columns=d.shape[1],
                     cells=d.size, missing_cells=int(d.isna().sum().sum()), units=units(d), period=period(d),
                     kb=round(f.stat().st_size / 1024, 1)))
inv = pd.DataFrame(rows).sort_values(["block", "file"])
T.mkdir(exist_ok=True)
inv.to_csv(T / "data_inventory.csv", index=False)
print(inv.groupby("block")[["rows", "cells", "kb"]].sum().assign(files=inv.groupby("block").size()))
print("TOTAL files", len(inv), "rows", inv.rows.sum(), "cells", inv.cells.sum(),
      "missing", inv.missing_cells.sum(), "KB", round(inv.kb.sum(), 1))
