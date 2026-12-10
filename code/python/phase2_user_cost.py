"""Phase 2 — price channel, groundwater user cost and the net value of the Saharan climate hedge.

A. Price channel: does a dry North raise the real producer price of potatoes (FAOSTAT, 2000-2021)?
B. Pumping cost and marginal user cost of groundwater (Hotelling): the present value of the extra
   lifting cost that one m3 pumped today imposes on all future pumping,
       MUC = (dh/dt) * c_lift / r ,  c_lift = rho*g/(3.6e6*eta) * p_E  [DA per m3 per metre of head],
   where dh/dt is the observed water-table decline in the Souf monitoring network.
C. El Serafy user cost of the water-based resource rent R per hectare:
       UC = R / (1+r)^(n+1),  adjusted (sustainable) income X = R - UC,
   with n = remaining economic life of the aquifer (saturated thickness / decline rate).
D. Net value of the hedge in a one-SD dry year in the North: extra Saharan area (Phase 1 beta) x
   (margin - pumping cost - user cost), with the beta 95% CI carried through.
Every parameter carries its source tag (see tables/phase2_parameters.csv).
"""
import pathlib, json
import numpy as np, pandas as pd
import statsmodels.api as sm

ROOT = next(p for p in pathlib.Path(__file__).resolve().parents if (p / "data").is_dir())
R_ = ROOT
D, OUT = R_ / "data", R_ / "tables"

# ---------------- parameters (low, central, high) ----------------
P = pd.DataFrame([
    ("water_m3_ha_season", 6500, 6600, 6710, "m3/ha/season", "Blom-Zandstra & Michielsen 2020 (WUR WPR-1017): pivot 650 mm autumn 2018, 671 mm spring 2019"),
    ("head_m", 30, 50, 60, "m", "Aquifer at ~40-60 m (WUR 2020); phreatic substratum 50-90 m (Diaf et al. 2024); nexus-implied 50-65 m"),
    ("eta", 0.45, 0.55, 0.65, "-", "Pump-motor efficiency, engineering range (author's choice)"),
    ("price_kwh_full", 5.4796, 5.4796, 5.4796, "DA/kWh", "Sonelgaz/CREG low-voltage tariff (S24-S27); full, unsubsidised = social cost"),
    ("subsidy_south", 0.65, 0.65, 0.65, "-", "65% electricity reduction for southern farmers (press-confirmed)"),
    ("decline_m_yr", 0.29, 1.0, 2.37, "m/yr", "Khezzani & Bouchemal 2018: 0.29 m/yr (2011) to 2.37 m/yr (2015), Souf network; central = author's choice"),
    ("sat_thickness_m", 30, 40, 60, "m", "Exploitable saturated thickness of the phreatic aquifer (author's assumption, substratum 50-90 m)"),
    ("r", 0.03, 0.05, 0.08, "-", "Real discount rate (author's choice)"),
    ("yield_t_ha", 29.3, 32.0, 35.8, "t/ha", "DSA El Oued 2016-2024 (digitized series): range of annual yields"),
    ("price_da_kg", 30, 45, 60, "DA/kg", "Farm-gate 30-60 DA/kg, mean 45 (TSA survey of El Oued growers)"),
    ("cost_da_ha", 1200000, 850000, 500000, "DA/ha", "Production costs 0.5-1.2 M DA/ha (TSA survey); low case uses high cost"),
], columns=["param", "low", "central", "high", "unit", "source"]).set_index("param")
P.to_csv(OUT / "phase2_parameters.csv")
g, rho = 9.81, 1000.0


def scen(k):
    return {p: P.loc[p, k] for p in P.index}


res = {}
for k in ["low", "central", "high"]:
    s = scen(k)
    kwh_m3 = rho * g * s["head_m"] / (3.6e6 * s["eta"])
    c_lift = rho * g / (3.6e6 * s["eta"]) * s["price_kwh_full"]           # DA per m3 per metre
    pump_da_m3 = kwh_m3 * s["price_kwh_full"]
    muc_da_m3 = s["decline_m_yr"] * c_lift / s["r"]                         # Hotelling MUC
    revenue = s["yield_t_ha"] * 1000 * s["price_da_kg"]
    R = revenue - s["cost_da_ha"]                                           # water-based rent per ha-season
    n = s["sat_thickness_m"] / s["decline_m_yr"]
    uc_es = R / (1 + s["r"]) ** (n + 1) if R > 0 else 0.0                    # El Serafy
    res[k] = dict(kwh_m3=kwh_m3, pump_da_m3=pump_da_m3, pump_da_m3_subsidised=pump_da_m3 * (1 - s["subsidy_south"]),
                  muc_da_m3=muc_da_m3, muc_da_ha=muc_da_m3 * s["water_m3_ha_season"],
                  pump_da_ha=pump_da_m3 * s["water_m3_ha_season"], revenue_da_ha=revenue, rent_R_da_ha=R,
                  life_n_years=n, elserafy_uc_da_ha=uc_es, elserafy_share=1 / (1 + s["r"]) ** (n + 1),
                  adjusted_income_da_ha=R - uc_es - muc_da_m3 * s["water_m3_ha_season"])
# "Conservative user cost" case: central economics, fast decline and long horizon pessimism
s = scen("central"); s.update(decline_m_yr=2.37, r=0.03)
c_lift = rho * g / (3.6e6 * s["eta"]) * s["price_kwh_full"]
n = s["sat_thickness_m"] / s["decline_m_yr"]; R = s["yield_t_ha"] * 1000 * s["price_da_kg"] - s["cost_da_ha"]
res["stress"] = dict(muc_da_m3=s["decline_m_yr"] * c_lift / s["r"], life_n_years=n,
                     elserafy_share=1 / (1 + s["r"]) ** (n + 1), elserafy_uc_da_ha=R / (1 + s["r"]) ** (n + 1), rent_R_da_ha=R)
uc = pd.DataFrame(res).T
uc.to_csv(OUT / "phase2_user_cost.csv")
pd.set_option("display.width", 220)
print(uc.round(3).to_string())

# ---------------- A. price channel ----------------
pp = pd.read_csv(D / "faostat_producer_prices_algeria_2000_2024.csv")
pot = pp[(pp.Item == "Potatoes") & pp.Element.str.contains("LCU/tonne")][["Year", "Value"]].rename(columns={"Year": "year", "Value": "p"})
w = pd.read_csv(D / "wdi_algeria_water_agri_2000_2025.csv")[["year", "FP.CPI.TOTL.ZG"]].dropna()
w = w.sort_values("year"); w["cpi"] = (1 + w["FP.CPI.TOTL.ZG"] / 100).cumprod()
s_ = pd.read_csv(D / "spei_v211_wilaya_1982_2024.csv"); clim = pd.read_csv(D / "climate_panel_wilaya_1982_2025.csv")
nc = clim.loc[clim.sahara == 0, "code"].unique()
north = s_[s_.code.isin(nc)].groupby("year").spei6_may_v211.mean().rename("north_spei6").reset_index()
north["year"] = north.year.astype(int)
a = pot.merge(w[["year", "cpi"]], on="year").merge(north, on="year").sort_values("year")
a["ln_real_p"] = np.log(a.p / a.cpi)
a["north_lag"] = a.north_spei6.shift(1)
a["trend"] = a.year - 2000
a = a.dropna()
rows = []
for x in (["north_spei6"], ["north_lag"], ["north_spei6", "north_lag"]):
    X = sm.add_constant(a[x + ["trend"]])
    m = sm.OLS(a.ln_real_p, X).fit(cov_type="HAC", cov_kwds={"maxlags": 2})
    for v in x:
        rows.append(dict(spec="+".join(x), regressor=v, coef=m.params[v], se=m.bse[v], p=m.pvalues[v], n=int(m.nobs), years=f"{a.year.min()}-{a.year.max()}"))
pc = pd.DataFrame(rows); pc.to_csv(OUT / "phase2_price_channel.csv", index=False)
print("\nPrice channel (ln real potato producer price on northern SPEI-6, HAC):"); print(pc.round(4).to_string(index=False))

# ---------------- D. net value of the hedge ----------------
dk = pd.read_csv(OUT / "phase1_driscoll_kraay.csv").set_index("model")
b, se = dk.loc["M1 core5, trends", "coef"], dk.loc["M1 core5, trends", "se"]
panel = pd.read_csv(D / "panel_sahara_irrigated_2000_2025.csv")
base_ha = panel[(panel.core_oasis == 1) & (panel.year == 2024)].seasonal_ha.sum()
hv = []
for lab, bb in [("beta_hi_CI", b + 1.96 * se), ("beta_point", b), ("beta_lo_CI", b - 1.96 * se)]:
    extra_ha = base_ha * (np.exp(-bb) - 1)          # one-SD drier North (SPEI -1)
    for k in ["low", "central", "high"]:
        s = scen(k); r_ = res[k]
        out_t = extra_ha * s["yield_t_ha"]
        water = extra_ha * s["water_m3_ha_season"]
        gross = extra_ha * r_["rent_R_da_ha"]
        uc_tot = extra_ha * (r_["elserafy_uc_da_ha"] + r_["muc_da_ha"])
        hv.append(dict(beta_case=lab, beta=bb, econ_case=k, extra_ha=extra_ha, extra_output_t=out_t,
                       extra_water_Mm3=water / 1e6, rent_bnDA=gross / 1e9, user_cost_bnDA=uc_tot / 1e9,
                       pumping_social_bnDA=extra_ha * r_["pump_da_ha"] / 1e9,
                       net_bnDA=(gross - uc_tot) / 1e9, user_cost_share_of_rent=uc_tot / gross if gross > 0 else np.nan))
hv = pd.DataFrame(hv); hv.to_csv(OUT / "phase2_hedge_value.csv", index=False)
print(f"\nBase seasonal area core5 2024 = {base_ha:,.0f} ha; beta = {b:.4f} (SE {se:.4f})")
print(hv.round(3).to_string(index=False))
json.dump(dict(base_ha_core5_2024=float(base_ha), beta=float(b), se=float(se)), open(OUT / "phase2_meta.json", "w"))
