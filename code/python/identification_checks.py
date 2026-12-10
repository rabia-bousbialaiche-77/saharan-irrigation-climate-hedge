"""Identification checks for the Phase-1 hedge coefficient (core 5 oasis wilayas)."""
import pathlib, numpy as np, pandas as pd
src = (pathlib.Path(__file__).resolve().parent / "estimate_hedge.py").read_text()
exec(src.split("rows = []")[0].replace("__file__", repr(str(pathlib.Path(__file__).resolve().parent / "estimate_hedge.py"))))
n = north.loc[2001:2024]
print("corr(north SPEI lag, north SPEI current) =", round(n[["north_spei6_lag", "north_spei6"]].corr().iloc[0, 1], 3))
core = d[d.core_oasis == 1].copy()
def fitq(df, x):
    df = df.copy().set_index(["code", "year"]); X = df[list(x)].copy()
    for c in df.index.get_level_values(0).unique():
        m = (df.index.get_level_values(0) == c)
        X[f"tr_{c}"] = m * df.t.values; X[f"tr2_{c}"] = m * (df.t.values ** 2)
    return PanelOLS(df["ln_seasonal_ha"], X, entity_effects=True, drop_absorbed=True).fit(cov_type="kernel", kernel="bartlett", bandwidth=2)
show = lambda r, ks: {k: (round(r.params[k], 4), round(r.pvalues[k], 3)) for k in ks if k in r.params}
for x in [("north_spei6_lag", "own_spei6"), ("north_spei6", "own_spei6"), ("north_spei6_lag", "north_spei6", "own_spei6")]:
    print("quadratic wilaya trends", show(fitq(core, x), x))
r, _ = fit(core, x=("north_spei6_lag", "north_spei6", "own_spei6"))
print("linear trends, lag + current:", show(r, ["north_spei6_lag", "north_spei6", "own_spei6"]))
core = core.sort_values(["code", "year"])
for v in ["ln_seasonal_ha", "north_spei6_lag", "own_spei6"]:
    core["d_" + v] = core.groupby("code")[v].diff()
fd = core.dropna(subset=["d_ln_seasonal_ha", "d_north_spei6_lag"])
r, _ = fit(fd.assign(ln_seasonal_ha=fd.d_ln_seasonal_ha), x=("d_north_spei6_lag", "d_own_spei6"), trends=False)
print("first differences + wilaya drift:", show(r, ["d_north_spei6_lag", "d_own_spei6"]), "n", r.nobs)
r, _ = fit(d[(d.core_oasis == 1) & (d.year <= 2015)])
print("core5 2001-2015 only:", show(r, ["north_spei6_lag", "own_spei6"]), "n", r.nobs)
r, _ = fit(d[(d.core_oasis == 1) & (d.code != 39)])
print("core5 without El Oued:", show(r, ["north_spei6_lag", "own_spei6"]), "n", r.nobs)
