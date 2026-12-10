"""Build the ICDE 2027 estimation panel with satellite irrigated area as the Saharan outcome.

Design (decided 2026-12-10): wilaya production series are not public outside 2016-2019, so the
Saharan outcome is the Landsat irrigated area from Google Earth Engine (seasonal crops, i.e. pivots and
vegetables, separated from perennial palm groves), 2000-2025.

Inputs (data/):
  irrigated_area_sahara_wilayas_2000_2025.csv  or  irrigated_area_core_wilayas_2000_2025.csv  (GEE export)
  climate_panel_wilaya_1982_2025.csv, grace_tws_annual_algeria.csv,
  production_wilaya_serieB_2016_2019.csv, el_oued_potato_1999_2024.csv
Outputs (data/):
  panel_sahara_irrigated_2000_2025.csv
  validation_irrigated_area.csv  (+ printed correlations)

Usage: python3 build_panel_irrigated.py [path_to_gee_csv]
"""
import sys, pathlib
import numpy as np
import pandas as pd

ROOT = next(p for p in pathlib.Path(__file__).resolve().parents if (p / "data").is_dir())
D = ROOT / "data"

GAUL_TO_CODE = {"Adrar": 1, "Laghouat": 3, "Biskra": 7, "Bechar": 8, "Tamanrasset": 11,
                "Ouargla": 30, "Illizi": 33, "Tindouf": 37, "El Oued": 39, "Ghardaia": 47}


def load_gee(path=None):
    if path is None:
        for name in ("irrigated_area_sahara_wilayas_2000_2025.csv", "irrigated_area_core_wilayas_2000_2025.csv"):
            if (D / name).exists():
                path = D / name
                break
    if path is None:
        raise SystemExit("No GEE irrigated-area CSV in data/ yet.")
    g = pd.read_csv(path)
    g["code"] = g["wilaya"].map(GAUL_TO_CODE)
    if g["code"].isna().any():
        raise SystemExit(f"Unmapped GAUL names: {sorted(g.loc[g.code.isna(), 'wilaya'].unique())}")
    g["year"] = g["year"].astype(int)
    for c in ("green_ha", "seasonal_ha", "perennial_ha"):
        g[c] = pd.to_numeric(g[c], errors="coerce")
    print(f"GEE file: {path.name}  rows={len(g)}  wilayas={g.code.nunique()}  years={g.year.min()}-{g.year.max()}")
    return g.drop(columns=["wilaya"]), path.name


def build(path=None):
    g, src = load_gee(path)
    clim = pd.read_csv(D / "climate_panel_wilaya_1982_2025.csv")
    grace = pd.read_csv(D / "grace_tws_annual_algeria.csv")[["year", "tws_nwsas_alg_box_cm", "tws_eloued_cells_cm"]]

    p = g.merge(clim, on=["code", "year"], how="left").merge(grace, on="year", how="left")
    p["ln_seasonal_ha"] = np.log(p["seasonal_ha"].where(p["seasonal_ha"] > 0))
    p["ln_green_ha"] = np.log(p["green_ha"].where(p["green_ha"] > 0))
    # GRACE starts mid-2002: 2002 annual mean uses 7 months; years before 2002 left missing on purpose.
    p["gee_source_file"] = src
    p = p.sort_values(["code", "year"])
    # main sample: the five oasis wilayas with large irrigated areas; spike flag for ephemeral greening / sensor gaps
    p["core_oasis"] = p["code"].isin([39, 7, 30, 47, 1]).astype(int)
    p["dev_from_rollmed5"] = p.groupby("code")["ln_seasonal_ha"].transform(
        lambda s: s - s.rolling(5, center=True, min_periods=3).median())
    p["spike_flag"] = (p["dev_from_rollmed5"].abs() > 0.7).astype(int)
    p.to_csv(D / "panel_sahara_irrigated_2000_2025.csv", index=False)
    print(f"panel: {len(p)} rows -> panel_sahara_irrigated_2000_2025.csv")

    # ---- validation ----
    sb = pd.read_csv(D / "production_wilaya_serieB_2016_2019.csv")
    sb["sb_irrig_crops_ha"] = sb[["pot_area_ha", "veg_real_ha"]].sum(axis=1, min_count=1)
    v = p.merge(sb[["code", "year", "pot_area_ha", "veg_real_ha", "cer_harv_ha", "sb_irrig_crops_ha"]],
                on=["code", "year"], how="inner")
    v.to_csv(D / "validation_irrigated_area.csv", index=False)
    if len(v) > 3:
        print("\nSérie B 2016-2019 vs GEE (Saharan wilaya-years, n=%d):" % len(v))
        for col in ("pot_area_ha", "veg_real_ha", "sb_irrig_crops_ha"):
            r = np.corrcoef(np.log(v["seasonal_ha"].clip(lower=1)), np.log(v[col].clip(lower=1)))[0, 1]
            print(f"  corr(log seasonal_ha, log {col}) = {r:.3f}")
    eo = pd.read_csv(D / "el_oued_potato_1999_2024.csv")
    e = p[p.code == 39].merge(eo[["year", "potato_area_ha"]], on="year", how="inner")
    if len(e) > 3:
        r = np.corrcoef(np.log(e["seasonal_ha"].clip(lower=1)), np.log(e["potato_area_ha"]))[0, 1]
        print(f"\nEl Oued {e.year.min()}-{e.year.max()}: corr(log seasonal_ha, log potato area) = {r:.3f} (n={len(e)})")
        r22 = p[(p.code == 39) & (p.year == 2022)]
        if len(r22):
            print(f"El Oued 2022: GEE green_ha = {r22.green_ha.iloc[0]:,.0f}  vs DSA irrigated 75,800 ha")
    return p


if __name__ == "__main__":
    build(pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else None)
