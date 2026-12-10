"""Analyses added in response to the referee report on the French version (v1.2.0).

R1  Validation of within-wilaya (detrended) variation of the Landsat series.
R2  Landsat sensor-era controls (Landsat 7-only seasons 2012-2013; Landsat 8/9 era from 2014).
R3  Trend sensitivity of the dynamic response: lags under quadratic trends; first differences with
    Delta SPEI(t-1) and Delta SPEI(t-2) jointly; joint SPEI(t), SPEI(t-1), SPEI(t-2) model.
R4  Unconditional lead placebo (SPEI(t+1) alone).
R5  Area-weighted fixed effects and Poisson PML in levels.
R6  The five non-oasis wilayas (why M6 is zero).
R7  Small-T inference: t(T-1) p-values and restricted wild bootstrap clustered by year (Webb weights).
R8  GRACE-GLDAS groundwater slopes, 2002-2019 vs 2002-2024.
R9  Finite-horizon Hotelling user cost; El Serafy sustainable income X = R - UC.
R10 Valuation sensitivity: specifications, wilaya-specific responses, stress user cost, undercount, capital share.
Outputs: tables/revision_*.csv and tables/revision_results.json
"""
import pathlib, json
import numpy as np, pandas as pd
import statsmodels.api as sm
from linearmodels.panel import PanelOLS

HERE = pathlib.Path(__file__).resolve().parent
src = (HERE / "estimate_hedge.py").read_text()
exec(src.split("rows = []")[0].replace("__file__", repr(str(HERE / "estimate_hedge.py"))))
ROOT = next(p for p in HERE.parents if (p / "data").is_dir())
T_, D_ = ROOT / "tables", ROOT / "data"
res = {}
core = d[d.core_oasis == 1].copy()
north = north.copy()
nmap = north["north_spei6"].to_dict()
for k in (1, 2):
    d[f"nlag{k}"] = d.year.map(lambda y: nmap.get(y - k))
d["nlead1"] = d.year.map(lambda y: nmap.get(y + 1))
d["n0"] = d.year.map(nmap)
core = d[d.core_oasis == 1].copy()
res["sd_north_lag_core"] = float(core.north_spei6_lag.std())


def dk(df, x, y="ln_seasonal_ha", trend="lin", w=None):
    df = df.dropna(subset=list(x) + [y]).copy().set_index(["code", "year"])
    X = df[list(x)].copy()
    codes = df.index.get_level_values(0)
    for c in codes.unique():
        X[f"tr_{c}"] = (codes == c) * df["t"].values
        if trend == "quad":
            X[f"tq_{c}"] = (codes == c) * df["t"].values ** 2
    m = PanelOLS(df[y], X, entity_effects=True, drop_absorbed=True, weights=w(df) if w else None)
    return m.fit(cov_type="kernel", kernel="bartlett", bandwidth=2)


rows = []
def add(name, r, keys):
    for k in keys:
        rows.append(dict(model=name, regressor=k, coef=r.params[k], se=r.std_errors[k], p=r.pvalues[k], n=int(r.nobs)))
    if len(keys) > 1 and name.startswith(("Lags", "Joint")):
        lag = [k for k in keys if k in ("nlag1", "nlag2")]
        if len(lag) == 2:
            cv = r.cov.loc[lag, lag].values; sm_ = r.params[lag].sum(); se_ = np.sqrt(cv.sum())
            from scipy import stats
            rows.append(dict(model=name, regressor="sum t-1,t-2", coef=sm_, se=se_, p=2 * (1 - stats.norm.cdf(abs(sm_ / se_))), n=int(r.nobs)))

# R2 sensor era
core["l7only"] = core.year.isin([2012, 2013]).astype(float)
core["l89"] = (core.year >= 2014).astype(float)
add("Sensor-era dummies", dk(core, ("north_spei6_lag", "own_spei6", "l7only", "l89")), ["north_spei6_lag", "l7only", "l89"])
add("Without 2012-2013", dk(core[~core.year.isin([2012, 2013])], ("north_spei6_lag", "own_spei6")), ["north_spei6_lag"])
# R3 dynamics vs trends
add("Lags, linear trends", dk(core, ("nlag1", "nlag2", "own_spei6")), ["nlag1", "nlag2"])
add("Lags, quadratic trends", dk(core, ("nlag1", "nlag2", "own_spei6"), trend="quad"), ["nlag1", "nlag2"])
add("Joint t, t-1, t-2, linear trends", dk(core, ("n0", "nlag1", "nlag2", "own_spei6")), ["n0", "nlag1", "nlag2"])
fd = core.sort_values(["code", "year"]).copy()
for v in ("ln_seasonal_ha", "nlag1", "nlag2", "own_spei6", "n0"):
    fd["d_" + v] = fd.groupby("code")[v].diff()
fdx = fd.dropna(subset=["d_ln_seasonal_ha", "d_nlag1", "d_nlag2", "d_own_spei6"]).set_index(["code", "year"])
rfd = PanelOLS(fdx["d_ln_seasonal_ha"], fdx[["d_nlag1", "d_nlag2", "d_own_spei6"]], entity_effects=True).fit(cov_type="kernel", kernel="bartlett", bandwidth=2)
for k in ("d_nlag1", "d_nlag2"):
    rows.append(dict(model="First differences, both lags", regressor=k, coef=rfd.params[k], se=rfd.std_errors[k], p=rfd.pvalues[k], n=int(rfd.nobs)))
cv = rfd.cov.loc[["d_nlag1", "d_nlag2"], ["d_nlag1", "d_nlag2"]].values
from scipy import stats
s_, se_ = rfd.params[["d_nlag1", "d_nlag2"]].sum(), np.sqrt(cv.sum())
rows.append(dict(model="First differences, both lags", regressor="sum", coef=s_, se=se_, p=2 * (1 - stats.norm.cdf(abs(s_ / se_))), n=int(rfd.nobs)))
# R4 unconditional lead placebo
add("Lead placebo alone", dk(core, ("nlead1", "own_spei6")), ["nlead1"])
# R5 weighted FE and PPML
wmean = core.groupby("code").seasonal_ha.mean()
add("Area-weighted FE", dk(core, ("north_spei6_lag", "own_spei6"), w=lambda df: df.index.get_level_values(0).map(wmean).to_series().values), ["north_spei6_lag"])
pp = core.dropna(subset=["north_spei6_lag", "own_spei6"]).copy()
Xp = pd.get_dummies(pp.code, prefix="w", dtype=float)
for c in pp.code.unique():
    Xp[f"tr_{c}"] = (pp.code == c) * pp.t
Xp = pd.concat([pp[["north_spei6_lag", "own_spei6"]], Xp], axis=1)
gm = sm.GLM(pp.seasonal_ha.values, Xp.values, family=sm.families.Poisson()).fit(cov_type="cluster", cov_kwds={"groups": pp.year.values})
rows.append(dict(model="Poisson PML, levels (cluster year)", regressor="north_spei6_lag", coef=gm.params[0], se=gm.bse[0], p=gm.pvalues[0], n=len(pp)))
# R6 the five other Saharan wilayas, spikes excluded
oth = d[(d.core_oasis == 0) & (d.spike_flag == 0)]
add("Five non-oasis wilayas, no spikes", dk(oth, ("north_spei6_lag", "own_spei6")), ["north_spei6_lag", "own_spei6"])
rev = pd.DataFrame(rows); rev.to_csv(T_ / "revision_econometrics.csv", index=False)
pd.set_option("display.width", 200); print(rev.round(4).to_string(index=False))

# R7 small-T inference for M1 and the lag sum
def wild_year(df, x, key, B=9999, seed=20261210, combo=None):
    df = df.dropna(subset=list(x) + ["ln_seasonal_ha"]).copy()
    Z = pd.get_dummies(df.code, prefix="w", dtype=float)
    for c in df.code.unique():
        Z[f"tr_{c}"] = (df.code == c) * df.t
    X = pd.concat([df[list(x)].reset_index(drop=True), Z.reset_index(drop=True)], axis=1).values
    y = df.ln_seasonal_ha.values; yrs = df.year.values; uy = np.unique(yrs)
    a = np.zeros(X.shape[1]); idx = [list(x).index(k) for k in (combo or [key])]; a[idx] = 1
    def tstat(yv, Xm):
        b = np.linalg.lstsq(Xm, yv, rcond=None)[0]; e = yv - Xm @ b
        XtXi = np.linalg.pinv(Xm.T @ Xm)
        S = sum(np.outer(Xm[yrs == u].T @ e[yrs == u], Xm[yrs == u].T @ e[yrs == u]) for u in uy)
        G = len(uy); V = XtXi @ S @ XtXi * G / (G - 1)
        return a @ b, (a @ b) / np.sqrt(a @ V @ a)
    est, t0 = tstat(y, X)
    # restricted model: impose a'b = 0 by dropping the combination direction (single-coefficient case)
    keep = [j for j in range(X.shape[1]) if j not in idx[:1]]
    Xr = X.copy()
    if len(idx) == 2:  # b1 + b2 = 0 -> regress on (x2 - x1)
        Xr[:, idx[1]] = X[:, idx[1]] - X[:, idx[0]]
    br = np.linalg.lstsq(Xr[:, keep], y, rcond=None)[0]; er = y - Xr[:, keep] @ br; yhat = Xr[:, keep] @ br
    rng = np.random.default_rng(seed); webb = np.array([-np.sqrt(1.5), -1, -np.sqrt(.5), np.sqrt(.5), 1, np.sqrt(1.5)])
    tb = []
    for _ in range(B):
        v = dict(zip(uy, rng.choice(webb, len(uy))))
        ys = yhat + er * np.array([v[u] for u in yrs])
        tb.append(tstat(ys, X)[1])
    tb = np.array(tb)
    return dict(est=float(est), t_cr=float(t0), p_wild=float(np.mean(np.abs(tb) >= abs(t0))), G=int(len(uy)))
m1 = dk(core, ("north_spei6_lag", "own_spei6"))
res["M1_t"] = float(m1.tstats["north_spei6_lag"]); res["M1_p_t23"] = float(2 * (1 - stats.t.cdf(abs(res["M1_t"]), 23)))
res["wild_M1"] = wild_year(core, ("north_spei6_lag", "own_spei6"), "north_spei6_lag")
lag = dk(core, ("nlag1", "nlag2", "own_spei6"))
tl = (lag.params["nlag1"] + lag.params["nlag2"]) / np.sqrt(lag.cov.loc[["nlag1", "nlag2"], ["nlag1", "nlag2"]].values.sum())
res["lagsum_p_t22"] = float(2 * (1 - stats.t.cdf(abs(tl), 22)))
res["wild_lagsum"] = wild_year(core, ("nlag1", "nlag2", "own_spei6"), "nlag1", combo=["nlag1", "nlag2"])
print({k: res[k] for k in ("M1_t", "M1_p_t23", "wild_M1", "lagsum_p_t22", "wild_lagsum")})

# R1 detrended validation
eo = core[core.code == 39].set_index("year")
pot = pd.read_csv(D_ / "el_oued_potato_1999_2024.csv").set_index("year")
v = pd.DataFrame({"sat": np.log(eo.seasonal_ha), "dsa": np.log(pot.potato_area_ha)}).dropna()
v = v.loc[2001:2024]
tt = np.arange(len(v)); det = v.apply(lambda s: s - np.polyval(np.polyfit(tt, s, 1), tt))
res["eo_raw_r"] = float(v.corr().iloc[0, 1]); res["eo_detrended_r"] = float(det.corr().iloc[0, 1])
res["eo_growth_r"] = float(v.diff().corr().iloc[0, 1]); res["eo_n"] = int(len(v))
val = pd.read_csv(D_ / "validation_irrigated_area.csv")
val = val[(val.sb_irrig_crops_ha > 0)].copy()
val["ls"], val["lo"] = np.log(val.seasonal_ha), np.log(val.sb_irrig_crops_ha)
for c in ("ls", "lo"):
    val[c + "_w"] = val[c] - val.groupby("code")[c].transform("mean")
res["serieB_raw_r"] = float(val[["ls", "lo"]].corr().iloc[0, 1]); res["serieB_within_r"] = float(val[["ls_w", "lo_w"]].corr().iloc[0, 1]); res["serieB_n"] = int(len(val))
ratio = (eo.seasonal_ha / pot.potato_area_ha).dropna().loc[2000:2024]
res["eo_ratio_by_period"] = {"2000-2004": float(ratio.loc[2000:2004].mean()), "2010-2014": float(ratio.loc[2010:2014].mean()), "2020-2024": float(ratio.loc[2020:2024].mean())}
print({k: res[k] for k in res if k.startswith(("eo_", "serieB"))})

# Figure 2 description: mean detrended residual by period
core["res_lin"] = core.groupby("code", group_keys=False).apply(lambda q: q.ln_seasonal_ha - np.polyval(np.polyfit(q.t, q.ln_seasonal_ha, 1), q.t))
mres = core.groupby("year").res_lin.mean()
res["resid_mean"] = {str(k): round(float(v_), 3) for k, v_ in mres.items()}

# R8 GRACE-GLDAS slopes
g = pd.read_csv(D_ / "grace_gldas_gws_monthly_2002_2025.csv"); g["year"] = g.month.str[:4].astype(int)
ga = g.dropna(subset=["gws_anom_cm"]).groupby(["region", "year"]).gws_anom_cm.mean().reset_index()
sl = {}
for reg in ga.region.unique():
    for a_, b_ in ((2002, 2019), (2002, 2024)):
        q = ga[(ga.region == reg) & ga.year.between(a_, b_)]
        sl[f"{reg}_{a_}_{b_}"] = float(np.polyfit(q.year, q.gws_anom_cm, 1)[0])
res["gws_slopes_cm_yr"] = sl; print(sl)

# R9 finite-horizon Hotelling and El Serafy X
uc = pd.read_csv(T_ / "phase2_user_cost.csv", index_col=0)
P = pd.read_csv(T_ / "phase2_parameters.csv", index_col=0)
fin = {}
for k in ("low", "central", "high", "stress"):
    r = {"low": .03, "central": .05, "high": .08, "stress": .03}[k]; n = uc.loc[k, "life_n_years"]
    inf = uc.loc[k, "muc_da_m3"]; f = (1 - (1 + r) ** -n)
    w = P.loc["water_m3_ha_season", k if k != "stress" else "central"]
    R = uc.loc[k, "rent_R_da_ha"]; es = uc.loc[k, "elserafy_uc_da_ha"]
    fin[k] = dict(r=r, n=n, b_m=n * {"low": .29, "central": 1.0, "high": 2.37, "stress": 2.37}[k], muc_inf=inf, muc_fin=inf * f,
                  muc_fin_da_ha=inf * f * w, X_elserafy=R - (es if R > 0 else 0), net_per_ha=R - (es if R > 0 else 0) - inf * f * w, water=w)
fin = pd.DataFrame(fin).T; fin.to_csv(T_ / "revision_user_cost_finite.csv"); print(fin.round(3).to_string())

# R10 valuation sensitivity (central economics, finite-horizon Hotelling)
meta = json.load(open(T_ / "phase2_meta.json")); base = meta["base_ha_core5_2024"]
c = uc.loc["central"]; w = 6600.0; R = c.rent_R_da_ha
def value(extra, Rha=R, es=c.elserafy_uc_da_ha, muc=fin.loc["central", "muc_fin"]):
    uc_ = extra * (es + muc * w)
    return dict(extra_ha=extra, water_Mm3=extra * w / 1e6, rent_bn=extra * Rha / 1e9, uc_bn=uc_ / 1e9, net_bn=(extra * Rha - uc_) / 1e9)
ws = pd.read_csv(T_ / "extra_wilaya_effects.csv")
b24 = core[core.year == 2024].set_index("wilaya").seasonal_ha
name = {"Adrar": "Adrar", "Biskra": "Biskra", "Ouargla": "Ouargla", "El Oued": "El Oued", "Ghardaia": "Ghardaia"}
extra_w = 0.0
for _, rr in ws[ws["sample"].str.contains("only")].iterrows():
    wil = rr["sample"].split(" only")[0]
    key = [k for k in b24.index if k.lower().startswith(wil.lower()[:5])][0]
    extra_w += b24[key] * (np.exp(-rr.coef) - 1)
sens = []
B1 = -0.1126310106510544
sens.append(dict(case="Référence (β = −0,113, CUM à horizon fini)", **value(base * (np.exp(-B1) - 1))))
sens.append(dict(case="Choc d'un écart-type (×0,90)", **value(base * (np.exp(-B1 * res["sd_north_lag_core"]) - 1))))
sens.append(dict(case="Tendances quadratiques (β = −0,056)", **value(base * (np.exp(0.056) - 1))))
sens.append(dict(case="Effet cumulé sur deux ans (−0,170)", **value(base * (np.exp(0.170) - 1))))
sens.append(dict(case="Réponses propres à chaque wilaya", **value(extra_w)))
st = uc.loc["stress"]
sens.append(dict(case="Cas de stress (n = 17 ans, r = 3 %)", **value(base * (np.exp(-B1) - 1), es=st.elserafy_uc_da_ha, muc=fin.loc["stress", "muc_fin"])))
sens.append(dict(case="Rente réduite de 25 % (rémunération du capital)", **value(base * (np.exp(-B1) - 1), Rha=R * 0.75, es=c.elserafy_uc_da_ha * 0.75)))
sens.append(dict(case="Surface de base corrigée du sous-dénombrement (÷0,55)", **value(base / 0.55 * (np.exp(-B1) - 1))))
sens = pd.DataFrame(sens); sens.to_csv(T_ / "revision_valuation_sensitivity.csv", index=False); print(sens.round(3).to_string(index=False))
# policy calibration
res["water_cost_full_plus_muc_da_ha"] = float((1.3574 + fin.loc["central", "muc_fin"]) * w)
res["share_of_rent"] = res["water_cost_full_plus_muc_da_ha"] / R
res["elserafy_da_m3"] = float(c.elserafy_uc_da_ha / w)
json.dump(res, open(T_ / "revision_results.json", "w"), indent=1, default=float)
print({k: res[k] for k in ("water_cost_full_plus_muc_da_ha", "share_of_rent", "elserafy_da_m3", "sd_north_lag_core")})
