"""Phase 1 — is Saharan irrigated agriculture a climate hedge for the North?

Outcome  : ln seasonal irrigated area (GEE Landsat, ha), Saharan wilaya i, agricultural year t (Oct t-1..May t).
Key term : north_spei_lag = mean SPEI-6 (May) of the 38 northern wilayas in year t-1.
           Planting for season t is decided in autumn t-1, after the northern harvest of t-1 is known,
           so a dry North in t-1 (low SPEI) should raise Saharan planting in t if the hedge works: beta < 0.
Controls : own SPEI-6 (May, year t) absorbs local rain-fed / ephemeral greening; wilaya FE;
           wilaya-specific linear trends (the El Oued boom is a trend, not a climate response).
           Year FE cannot be used: north_spei_lag is common to all units in a year.
Inference: Driscoll-Kraay (kernel) SEs, robust to cross-sectional dependence and autocorrelation.
Samples  : main = 5 core oasis wilayas; robustness = 10 Saharan wilayas, with and without spike-flagged years.
Then     : MM-QR (Machado & Santos Silva 2019) on the main sample, block-bootstrap SEs by year.
"""
import pathlib, json
import numpy as np, pandas as pd
from linearmodels.panel import PanelOLS
import statsmodels.api as sm

ROOT = next(p for p in pathlib.Path(__file__).resolve().parents if (p / "data").is_dir())
D = ROOT / "data"
OUT = ROOT / "tables"
OUT.mkdir(exist_ok=True)

p = pd.read_csv(D / "panel_sahara_irrigated_2000_2025.csv")
s = pd.read_csv(D / "spei_v211_wilaya_1982_2024.csv")
clim = pd.read_csv(D / "climate_panel_wilaya_1982_2025.csv")
north_codes = clim.loc[clim.sahara == 0, "code"].unique()
north = (s[s.code.isin(north_codes)].groupby("year")[["spei6_may_v211", "spei12_aug_v211"]].mean()
         .rename(columns={"spei6_may_v211": "north_spei6", "spei12_aug_v211": "north_spei12"}))
north["north_spei6_lag"] = north["north_spei6"].shift(1)
north["north_spei12_lag"] = north["north_spei12"].shift(1)
north.index = north.index.astype(int)

d = p.merge(s[["code", "year", "spei6_may_v211"]].rename(columns={"spei6_may_v211": "own_spei6"}),
            on=["code", "year"], how="left")
d = d.merge(north.reset_index(), on="year", how="left")
d["t"] = d["year"] - 2000
d = d[(d.year >= 2001) & (d.year <= 2024)].dropna(subset=["ln_seasonal_ha", "own_spei6", "north_spei6_lag"])
print("north SPEI-6 (lagged) by year:", north.loc[2000:2024, "north_spei6"].round(2).to_dict())


def fit(df, x=("north_spei6_lag", "own_spei6"), y="ln_seasonal_ha", trends=True, bw=None):
    df = df.copy().set_index(["code", "year"])
    X = df[list(x)].copy()
    if trends:
        for c in df.index.get_level_values(0).unique():
            X[f"trend_{c}"] = (df.index.get_level_values(0) == c) * df["t"].values
    m = PanelOLS(df[y], X, entity_effects=True, drop_absorbed=True)
    T = df.index.get_level_values(1).nunique()
    bw = bw if bw is not None else int(np.floor(4 * (T / 100) ** (2 / 9)))
    return m.fit(cov_type="kernel", kernel="bartlett", bandwidth=bw), bw


rows = []
specs = [
    ("M1 core5, trends", d[d.core_oasis == 1], dict()),
    ("M2 core5, no spikes", d[(d.core_oasis == 1) & (d.spike_flag == 0)], dict()),
    ("M3 core5, SPEI-12 Aug", d[d.core_oasis == 1], dict(x=("north_spei12_lag", "own_spei6"))),
    ("M4 core5, contemporaneous north (placebo timing)", d[d.core_oasis == 1], dict(x=("north_spei6", "own_spei6"))),
    ("R1 all10, trends", d, dict()),
    ("R2 all10, no spikes", d[d.spike_flag == 0], dict()),
    ("R3 core5, ln green_ha (incl. palms)", d[d.core_oasis == 1], dict(y="ln_green_ha")),
]
for name, df, kw in specs:
    r, bw = fit(df, **kw)
    key = kw.get("x", ("north_spei6_lag",))[0]
    rows.append(dict(model=name, n=int(r.nobs), N=df.code.nunique(), T=df.year.nunique(), bw=bw,
                     regressor=key, coef=r.params[key], se=r.std_errors[key], p=r.pvalues[key],
                     own_spei6=r.params.get("own_spei6", np.nan), own_p=r.pvalues.get("own_spei6", np.nan),
                     r2_within=r.rsquared_within))
tab = pd.DataFrame(rows)
tab.to_csv(OUT / "phase1_driscoll_kraay.csv", index=False)
pd.set_option("display.width", 200)
print(tab.round(4).to_string(index=False))

# ---------------- MM-QR (location-scale, Machado & Santos Silva 2019) ----------------
def mmqr(df, taus, x=("north_spei6_lag", "own_spei6")):
    df = df.copy()
    Xc = list(x)
    # wilaya dummies + wilaya trends absorbed by within-transform on the augmented design
    Z = pd.get_dummies(df["code"], prefix="w", dtype=float)
    for c in df.code.unique():
        Z[f"tr_{c}"] = (df.code == c) * df.t
    X = pd.concat([df[Xc].reset_index(drop=True), Z.reset_index(drop=True)], axis=1).values
    y = df["ln_seasonal_ha"].values
    b = np.linalg.lstsq(X, y, rcond=None)[0]
    e = y - X @ b
    g = np.linalg.lstsq(X, np.abs(e), rcond=None)[0]
    sigma = X @ g
    ok = sigma > 1e-6
    u = e[ok] / sigma[ok]
    out = {}
    for tau in taus:
        q = np.quantile(u, tau)
        out[tau] = b[: len(Xc)] + q * g[: len(Xc)]
    return out, b[: len(Xc)], g[: len(Xc)]


main = d[d.core_oasis == 1].reset_index(drop=True)
taus = [0.1, 0.25, 0.5, 0.75, 0.9]
est, loc, scale = mmqr(main, taus)
rng = np.random.default_rng(20261210)
years = main.year.unique()
boot = {t: [] for t in taus}
B = 999
for _ in range(B):  # moving-block bootstrap over years (block length 3), keeps cross-section intact
    starts = rng.integers(0, len(years) - 2, size=int(np.ceil(len(years) / 3)))
    yrs = np.concatenate([years[s_:s_ + 3] for s_ in starts])[: len(years)]
    bs = pd.concat([main[main.year == y_].assign(year=i) for i, y_ in enumerate(yrs)])
    try:
        e_, _, _ = mmqr(bs, taus)
        for t_ in taus:
            boot[t_].append(e_[t_][0])
    except Exception:
        pass
qr = pd.DataFrame([dict(tau=t_, coef=est[t_][0], se=np.std(boot[t_], ddof=1),
                        ci_lo=np.percentile(boot[t_], 2.5), ci_hi=np.percentile(boot[t_], 97.5),
                        own_spei6=est[t_][1]) for t_ in taus])
qr["z"] = qr.coef / qr.se
qr.to_csv(OUT / "phase1_mmqr_core5.csv", index=False)
print("\nMM-QR core5 (north_spei6_lag), location", round(loc[0], 4), "scale", round(scale[0], 4), "B =", len(boot[0.5]))
print(qr.round(4).to_string(index=False))
json.dump(dict(n_core=len(main), years=[int(years.min()), int(years.max())]), open(OUT / "phase1_meta.json", "w"))
