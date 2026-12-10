"""Figures 1-3 of the ICDE 2027 paper and the specification table behind Figure 2."""
import pathlib
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = next(p for p in pathlib.Path(__file__).resolve().parents if (p / "data").is_dir())
R_ = ROOT
D, T, F = R_ / "data", R_ / "tables", R_ / "figures"
F.mkdir(exist_ok=True)
plt.rcParams.update({"font.family": "DejaVu Serif", "font.size": 9, "axes.spines.top": False, "axes.spines.right": False})

# ---- Figure 1: El Oued boom, satellite vs official ----
p = pd.read_csv(D / "panel_sahara_irrigated_2000_2025.csv")
eo = p[p.code == 39].set_index("year")
pot = pd.read_csv(D / "el_oued_potato_1999_2024.csv").set_index("year")
fig, ax = plt.subplots(figsize=(6.3, 3.2))
# Methods: El Oued (48-wilaya boundary); Landsat seasonal irrigated area (NDVI p90 >= 0.40, Oct-May, dry-season-green palms excluded)
# vs DSA potato area (digitized from Amrouni Sais et al. 2026); Série B 2016-2019 points for reference.
ax.plot(eo.index, eo.seasonal_ha / 1000, "-o", ms=3, color="#1F3864", label="Landsat seasonal irrigated area (this study)")
ax.plot(pot.index, pot.potato_area_ha / 1000, "-s", ms=3, color="#C55A11", label="Potato area, DSA El Oued")
sb = pot.dropna(subset=["serieB_area_ha"])
ax.scatter(sb.index, sb.serieB_area_ha / 1000, marker="x", color="k", zorder=5, label="Potato area, MADR Série B")
ax.set_ylabel("Thousand hectares"); ax.set_xlabel("Agricultural year (Oct t-1 to May t)")
ax.legend(frameon=False, fontsize=8); fig.tight_layout()
fig.savefig(F / "fig1_el_oued_area.png", dpi=300); plt.close(fig)

# ---- Figure 2: hedge coefficient across specifications ----
src = (pathlib.Path(__file__).resolve().parent / "estimate_hedge.py").read_text()
exec(src.split("rows = []")[0].replace("__file__", repr(str(pathlib.Path(__file__).resolve().parent / "estimate_hedge.py"))))
core = d[d.core_oasis == 1].copy()
def fitq(df, x):
    df = df.copy().set_index(["code", "year"]); X = df[list(x)].copy()
    for c in df.index.get_level_values(0).unique():
        m = (df.index.get_level_values(0) == c)
        X[f"tr_{c}"] = m * df.t.values; X[f"tr2_{c}"] = m * (df.t.values ** 2)
    return PanelOLS(df["ln_seasonal_ha"], X, entity_effects=True, drop_absorbed=True).fit(cov_type="kernel", kernel="bartlett", bandwidth=2)
specs = []
def add(name, r, k):
    specs.append(dict(spec=name, coef=r.params[k], se=r.std_errors[k], p=r.pvalues[k], n=int(r.nobs)))
add("Baseline: 5 oases, linear trends", fit(core)[0], "north_spei6_lag")
add("Spike-flagged years dropped", fit(core[core.spike_flag == 0])[0], "north_spei6_lag")
add("2001-2015 only", fit(core[core.year <= 2015])[0], "north_spei6_lag")
add("Without El Oued", fit(core[core.code != 39])[0], "north_spei6_lag")
add("SPEI-12 (August)", fit(core, x=("north_spei12_lag", "own_spei6"))[0], "north_spei12_lag")
add("Green area incl. palms", fit(core, y="ln_green_ha")[0], "north_spei6_lag")
add("Quadratic wilaya trends", fitq(core, ("north_spei6_lag", "own_spei6")), "north_spei6_lag")
cs = core.sort_values(["code", "year"]).copy()
for v in ["ln_seasonal_ha", "north_spei6_lag", "own_spei6"]:
    cs["d_" + v] = cs.groupby("code")[v].diff()
fd = cs.dropna(subset=["d_ln_seasonal_ha", "d_north_spei6_lag"])
add("First differences", fit(fd.assign(ln_seasonal_ha=fd.d_ln_seasonal_ha), x=("d_north_spei6_lag", "d_own_spei6"), trends=False)[0], "d_north_spei6_lag")
add("All 10 Saharan wilayas", fit(d)[0], "north_spei6_lag")
sp = pd.DataFrame(specs); sp.to_csv(T / "phase1_specifications.csv", index=False)
print(sp.round(4).to_string(index=False))
fig, ax = plt.subplots(figsize=(6.3, 3.4))
# Methods: coefficient on lagged northern SPEI-6 (May), Driscoll-Kraay 95% CIs (Bartlett, bandwidth 2);
# wilaya fixed effects and wilaya trends; own SPEI-6 controlled.
y = np.arange(len(sp))[::-1]
ax.errorbar(sp.coef, y, xerr=1.96 * sp.se, fmt="o", color="#1F3864", ecolor="#7F8FA6", capsize=2)
ax.axvline(0, color="k", lw=0.7)
ax.set_yticks(y); ax.set_yticklabels(sp.spec, fontsize=8)
ax.set_xlabel("Effect of northern SPEI (t-1) on ln Saharan irrigated area")
fig.tight_layout(); fig.savefig(F / "fig2_hedge_specifications.png", dpi=300); plt.close(fig)

# ---- Figure 3: groundwater storage ----
gfz = pd.read_csv(D / "grace_tws_annual_algeria.csv")
gw = pd.read_csv(D / "grace_gldas_gws_annual_2002_2024.csv")
fig, ax = plt.subplots(figsize=(6.3, 3.0))
# Methods: annual mean TWS anomalies (GFZ GravIS RL06) for the NWSAS box in Algeria and the El Oued cells;
# GWS = JPL mascon TWS minus GLDAS-2.1 storage, 2004-2009 baseline, shown to 2019 only (GLDAS break in 2020).
g = gfz[(gfz.year >= 2002) & (gfz.year <= 2025)]
ax.plot(g.year, g.tws_nwsas_alg_box_cm, "-o", ms=3, color="#1F3864", label="TWS, NWSAS (GFZ)")
ax.plot(g.year, g.tws_eloued_cells_cm, "-s", ms=3, color="#C55A11", label="TWS, El Oued cells (GFZ)")
w = gw[(gw.region == "el_oued_48") & (gw.year <= 2019)]
ax.plot(w.year, w.gws, "--", color="#548235", label="Groundwater, El Oued (JPL - GLDAS), to 2019")
ax.axhline(0, color="k", lw=0.5); ax.set_ylabel("cm of equivalent water"); ax.legend(frameon=False, fontsize=8)
fig.tight_layout(); fig.savefig(F / "fig3_groundwater.png", dpi=300); plt.close(fig)
print("figures written")
