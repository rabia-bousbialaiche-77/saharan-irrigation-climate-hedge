"""Additional analyses (French version of the paper).

1. Climate independence: correlation between northern and Saharan SPEI (a hedge needs weakly correlated shocks).
2. Growth of seasonal irrigated area by wilaya (2001-2024, CAGR).
3. Dynamics: distributed lags (t-1, t-2), two-year mean, and a lead placebo (t+1).
4. Placebo outcome: perennial (palm-grove) area should not react to one northern season.
5. Wilaya-specific coefficients (time-series OLS, Newey-West) and leave-one-wilaya-out panels.
6. El Serafy user-cost share over a grid of discount rates and aquifer lives (figure).
7. Electricity: energy and subsidy cost of the water mobilised by the hedge.
"""
import pathlib, json
import numpy as np, pandas as pd
import statsmodels.api as sm
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = pathlib.Path(__file__).resolve().parent
src = (HERE / "estimate_hedge.py").read_text()
exec(src.split("rows = []")[0].replace("__file__", repr(str(HERE / "estimate_hedge.py"))))
ROOT = next(p for p in HERE.parents if (p / "data").is_dir())
T, F = ROOT / "tables", ROOT / "figures"
plt.rcParams.update({"font.family": "DejaVu Serif", "font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
res = {}

# 1. climate independence ------------------------------------------------------------
sp = pd.read_csv(ROOT / "data" / "spei_v211_wilaya_1982_2024.csv")
cl = pd.read_csv(ROOT / "data" / "climate_panel_wilaya_1982_2025.csv")
nc = cl.loc[cl.sahara == 0, "code"].unique()
sah = sp[sp.code.isin([39, 7, 30, 47, 1])].groupby("year").spei6_may_v211.mean()
nor = sp[sp.code.isin(nc)].groupby("year").spei6_may_v211.mean()
yrs = range(1982, 2025)
r_all = np.corrcoef(nor.loc[1982:2024], sah.loc[1982:2024])[0, 1]
r_0124 = np.corrcoef(nor.loc[2001:2024], sah.loc[2001:2024])[0, 1]
joint = ((nor.loc[1982:2024] < -1) & (sah.loc[1982:2024] < -1)).sum()
dry_n = (nor.loc[1982:2024] < -1).sum()
res["climate"] = dict(corr_north_oases_1982_2024=r_all, corr_2001_2024=r_0124, north_dry_years=int(dry_n), joint_dry_years=int(joint))
print("1. corr(north, oases SPEI-6):", round(r_all, 3), "(1982-2024);", round(r_0124, 3), "(2001-2024); north dry years", dry_n, "joint", joint)

# 2. growth by wilaya ------------------------------------------------------------------
pp = pd.read_csv(ROOT / "data" / "panel_sahara_irrigated_2000_2025.csv")
g = []
for (c, w), dd in pp.groupby(["code", "wilaya"]):
    dd = dd.set_index("year")
    a0, a1 = dd.loc[2001:2003, "seasonal_ha"].mean(), dd.loc[2022:2024, "seasonal_ha"].mean()
    t = np.arange(2001, 2025); y = np.log(dd.loc[2001:2024, "seasonal_ha"])
    slope = np.polyfit(t, y, 1)[0]
    g.append(dict(code=c, wilaya=w, core=int(c in [39, 7, 30, 47, 1]), area_2001_03=a0, area_2022_24=a1,
                  ratio=a1 / a0, trend_growth_pct=100 * (np.exp(slope) - 1),
                  perennial_2022_24=dd.loc[2022:2024, "perennial_ha"].mean(), spikes=int(dd.spike_flag.sum())))
g = pd.DataFrame(g).sort_values("area_2022_24", ascending=False)
g.to_csv(T / "extra_growth_by_wilaya.csv", index=False)
print("\n2. growth by wilaya\n", g.round(1).to_string(index=False))

# 3. dynamics ---------------------------------------------------------------------------
north = sp[sp.code.isin(nc)].groupby("year").spei6_may_v211.mean().rename("n0").to_frame()
north["n_lag1"] = north.n0.shift(1); north["n_lag2"] = north.n0.shift(2); north["n_lead1"] = north.n0.shift(-1)
north["n_mean2"] = north[["n_lag1", "n_lag2"]].mean(axis=1)
north.index = north.index.astype(int)
dd = d.merge(north.reset_index().rename(columns={"index": "year"}), on="year", how="left")
core = dd[dd.core_oasis == 1]
rows = []
def put(name, r, keys):
    for k in keys:
        rows.append(dict(model=name, regressor=k, coef=r.params[k], se=r.std_errors[k], p=r.pvalues[k], n=int(r.nobs)))
put("Lags t-1 and t-2", fit(core.dropna(subset=["n_lag2"]), x=("n_lag1", "n_lag2", "own_spei6"))[0], ["n_lag1", "n_lag2"])
r2, _ = fit(core.dropna(subset=["n_lag2"]), x=("n_lag1", "n_lag2", "own_spei6"))
cov = r2.cov.loc[["n_lag1", "n_lag2"], ["n_lag1", "n_lag2"]].values
s_coef = r2.params["n_lag1"] + r2.params["n_lag2"]; s_se = np.sqrt(cov.sum())
from scipy import stats
rows.append(dict(model="Lags t-1 and t-2", regressor="sum of lags", coef=s_coef, se=s_se, p=2 * stats.norm.sf(abs(s_coef / s_se)), n=int(r2.nobs)))
put("Two-year mean (t-1, t-2)", fit(core.dropna(subset=["n_mean2"]), x=("n_mean2", "own_spei6"))[0], ["n_mean2"])
put("Lead placebo (t+1) with t-1", fit(core.dropna(subset=["n_lead1"]), x=("n_lag1", "n_lead1", "own_spei6"))[0], ["n_lag1", "n_lead1"])
# 4. placebo outcome: palms
core2 = core.copy(); core2["ln_perennial_ha"] = np.log(core2.perennial_ha.clip(lower=1))
put("Placebo outcome: ln perennial (palm) area", fit(core2, y="ln_perennial_ha")[0], ["north_spei6_lag"])
dyn = pd.DataFrame(rows); dyn.to_csv(T / "extra_dynamics_placebos.csv", index=False)
print("\n3-4. dynamics and placebos\n", dyn.round(4).to_string(index=False))

# 5. wilaya-specific and leave-one-out ------------------------------------------------
ws = []
for (c, w), q in core.groupby(["code", "wilaya"]):
    X = sm.add_constant(q[["north_spei6_lag", "own_spei6", "t"]])
    m = sm.OLS(q.ln_seasonal_ha, X).fit(cov_type="HAC", cov_kwds={"maxlags": 2})
    ws.append(dict(sample=f"{w} only (time series)", coef=m.params["north_spei6_lag"], se=m.bse["north_spei6_lag"], p=m.pvalues["north_spei6_lag"], n=int(m.nobs)))
for (c, w), _ in core.groupby(["code", "wilaya"]):
    r, _ = fit(core[core.code != c])
    ws.append(dict(sample=f"Panel without {w}", coef=r.params["north_spei6_lag"], se=r.std_errors["north_spei6_lag"], p=r.pvalues["north_spei6_lag"], n=int(r.nobs)))
ws = pd.DataFrame(ws); ws.to_csv(T / "extra_wilaya_effects.csv", index=False)
print("\n5. wilaya-specific / leave-one-out\n", ws.round(4).to_string(index=False))

# 6. El Serafy grid ------------------------------------------------------------------
rr = np.array([0.02, 0.03, 0.04, 0.05, 0.06, 0.08, 0.10]); nn = np.array([10, 15, 20, 25, 30, 40, 50, 75, 100])
grid = pd.DataFrame([[100 / (1 + r) ** (n + 1) for n in nn] for r in rr], index=[f"{int(r*100)}%" for r in rr], columns=nn)
grid.to_csv(T / "extra_elserafy_grid.csv")
fig, ax = plt.subplots(figsize=(6.3, 3.0))
# Methods: El Serafy user-cost share 1/(1+r)^(n+1) of the water-based rent, for discount rates r and remaining aquifer lives n (years);
# markers show the central case (r = 5%, n = 40) and the stress case (r = 3%, n = 17) of the paper.
for r in [0.03, 0.05, 0.08]:
    n_ = np.linspace(5, 100, 200)
    ax.plot(n_, 100 / (1 + r) ** (n_ + 1), label=f"r = {int(r*100)} %")
ax.scatter([40], [100 / 1.05 ** 41], color="k", zorder=5); ax.annotate("central (n = 40, r = 5 %)", (40, 100 / 1.05 ** 41), xytext=(45, 30), fontsize=8, arrowprops=dict(arrowstyle="-", lw=0.6))
ax.scatter([16.9], [100 / 1.03 ** 17.9], color="#C00000", zorder=5); ax.annotate("stress (n = 17, r = 3 %)", (16.9, 100 / 1.03 ** 17.9), xytext=(25, 75), fontsize=8, arrowprops=dict(arrowstyle="-", lw=0.6))
ax.set_xlabel("Remaining economic life of the aquifer, n (years)"); ax.set_ylabel("User cost, % of rent"); ax.legend(frameon=False, fontsize=8)
fig.tight_layout(); fig.savefig(F / "fig4_elserafy_share.png", dpi=300); plt.close(fig)

# 7. electricity ---------------------------------------------------------------------
hv = pd.read_csv(T / "phase2_hedge_value.csv")
c0 = hv[(hv.beta_case == "beta_point") & (hv.econ_case == "central")].iloc[0]
kwh = 1000 * 9.81 * 50 / (3.6e6 * 0.55)
gwh = c0.extra_water_Mm3 * 1e6 * kwh / 1e6
res["electricity"] = dict(extra_water_Mm3=c0.extra_water_Mm3, energy_GWh=gwh, cost_full_MDA=gwh * 1e6 * 5.4796 / 1e6,
                          subsidy_MDA=gwh * 1e6 * 5.4796 * 0.65 / 1e6)
print("\n7. electricity", {k: round(v, 2) for k, v in res["electricity"].items()})

# 8. figure: northern SPEI and core area growth (detrended) ------------------------------
fig, ax = plt.subplots(figsize=(6.3, 2.9))
# Methods: northern SPEI-6 (May, 38 wilayas, SPEIbase v2.11) lagged one year, and the mean across the five oasis wilayas of the residual
# of ln seasonal irrigated area after wilaya-specific linear trends (2001-2024).
cc = core.copy()
cc["resid"] = cc.groupby("code", group_keys=False).apply(lambda q: q.ln_seasonal_ha - np.polyval(np.polyfit(q.t, q.ln_seasonal_ha, 1), q.t))
m = cc.groupby("year").resid.mean()
ax.bar(north.loc[2001:2024].index, north.loc[2001:2024, "n_lag1"], color="#9DC3E6", label="Northern SPEI-6, previous year")
ax2 = ax.twinx(); ax2.plot(m.index, m.values, "-o", ms=3, color="#1F3864", label="Oases: detrended ln irrigated area")
ax.axhline(0, color="k", lw=0.5); ax.set_ylabel("SPEI"); ax2.set_ylabel("log deviation from trend")
h1, l1 = ax.get_legend_handles_labels(); h2, l2 = ax2.get_legend_handles_labels(); ax.legend(h1 + h2, l1 + l2, frameon=False, fontsize=8, loc="lower left")
fig.tight_layout(); fig.savefig(F / "fig5_north_spei_vs_oases.png", dpi=300); plt.close(fig)
res["corr_detrended_area_vs_north_lag"] = float(np.corrcoef(m.loc[2001:2024], north.loc[2001:2024, "n_lag1"])[0, 1])
print("corr(mean detrended area, north lag) =", round(res["corr_detrended_area_vs_north_lag"], 3))
json.dump(res, open(T / "extra_results.json", "w"), indent=1, default=float)
