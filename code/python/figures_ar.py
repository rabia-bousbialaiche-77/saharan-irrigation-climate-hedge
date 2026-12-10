"""Arabic-labelled figures for the Arabic version of the paper (same data and code as figures_fr.py)."""
def A(s):
    return s  # matplotlib >= 3.11 shapes and orders Arabic text itself
import pathlib
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
for _f in font_manager.findSystemFonts():
    if "Amiri" in _f: font_manager.fontManager.addfont(_f)

HERE = pathlib.Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / "data").is_dir())
D, T, F = ROOT / "data", ROOT / "tables", ROOT / "figures"
plt.rcParams.update({"font.family": ["Amiri", "DejaVu Sans"], "font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
NAVY, ORANGE, GREEN = "#1F3864", "#C55A11", "#548235"

# Figure 1
p = pd.read_csv(D / "panel_sahara_irrigated_2000_2025.csv"); eo = p[p.code == 39].set_index("year")
pot = pd.read_csv(D / "el_oued_potato_1999_2024.csv").set_index("year")
fig, ax = plt.subplots(figsize=(6.3, 3.2))
# Methods: El Oued (limites à 48 wilayas); surface irriguée saisonnière Landsat (NDVI p90 >= 0,40, octobre-mai, palmeraies exclues)
# et surface en pomme de terre de la DSA (numérisée depuis Amrouni Sais et al. 2026); points Série B 2016-2019.
ax.plot(eo.index, eo.seasonal_ha / 1000, "-o", ms=3, color=NAVY, label=A("المساحة المروية الموسمية، Landsat (هذه الدراسة)"))
ax.plot(pot.index, pot.potato_area_ha / 1000, "-s", ms=3, color=ORANGE, label=A("مساحة البطاطا، مديرية المصالح الفلاحية بالوادي"))
sb = pot.dropna(subset=["serieB_area_ha"])
ax.scatter(sb.index, sb.serieB_area_ha / 1000, marker="x", color="k", zorder=5, label=A("مساحة البطاطا، وزارة الفلاحة، السلسلة B"))
ax.set_ylabel(A("آلاف الهكتارات")); ax.set_xlabel(A("الموسم الفلاحي (أكتوبر t−1 إلى ماي t)")); ax.legend(frameon=False, fontsize=8)
fig.tight_layout(); fig.savefig(F / "fig1_ar.png", dpi=300); plt.close(fig)

# Figure 3
gfz = pd.read_csv(D / "grace_tws_annual_algeria.csv"); gw = pd.read_csv(D / "grace_gldas_gws_annual_2002_2024.csv")
fig, ax = plt.subplots(figsize=(6.3, 3.0))
# Methods: anomalies annuelles de stock d'eau total (GFZ GravIS RL06), boîte NWSAS en Algérie et cellules d'El Oued;
# eaux souterraines = TWS JPL moins stock GLDAS-2.1, référence 2004-2009, jusqu'en 2019 (rupture GLDAS en 2020).
g = gfz[(gfz.year >= 2002) & (gfz.year <= 2025)]
ax.plot(g.year, g.tws_nwsas_alg_box_cm, "-o", ms=3, color=NAVY, label=A("المخزون المائي الكلي، النظام المائي للصحراء الشمالية (GFZ)"))
ax.plot(g.year, g.tws_eloued_cells_cm, "-s", ms=3, color=ORANGE, label=A("المخزون المائي الكلي، خلايا الوادي (GFZ)"))
w = gw[(gw.region == "el_oued_48") & (gw.year <= 2019)]
ax.plot(w.year, w.gws, "--", color=GREEN, label=A("المياه الجوفية، الوادي (JPL − GLDAS)، حتى 2019"))
ax.axhline(0, color="k", lw=0.5); ax.set_ylabel(A("سم مكافئ مائي")); ax.legend(frameon=False, fontsize=8)
fig.tight_layout(); fig.savefig(F / "fig3_ar.png", dpi=300); plt.close(fig)

# Figure 4
fig, ax = plt.subplots(figsize=(6.3, 3.0))
# Methods: part du coût d'usage d'El Serafy, 1/(1+r)^(n+1), dans la rente hydrique, selon le taux r et la durée de vie n de l'aquifère;
# points : cas central (r = 5 %, n = 40) et cas de stress (r = 3 %, n = 17).
for r in [0.03, 0.05, 0.08]:
    n_ = np.linspace(5, 100, 200); ax.plot(n_, 100 / (1 + r) ** (n_ + 1), label=f"r = {int(r*100)}%")
ax.scatter([40], [100 / 1.05 ** 41], color="k", zorder=5)
ax.annotate(A("الحالة المركزية (n = 40، r = 5%)"), (40, 100 / 1.05 ** 41), xytext=(45, 30), fontsize=8, arrowprops=dict(arrowstyle="-", lw=0.6))
ax.scatter([16.9], [100 / 1.03 ** 17.9], color="#C00000", zorder=5)
ax.annotate(A("حالة الإجهاد (n = 17، r = 3%)"), (16.9, 100 / 1.03 ** 17.9), xytext=(25, 75), fontsize=8, arrowprops=dict(arrowstyle="-", lw=0.6))
ax.set_xlabel(A("العمر الاقتصادي المتبقي للطبقة المائية، n (سنوات)")); ax.set_ylabel(A("تكلفة الاستخدام، % من الريع"))
ax.legend(frameon=False, fontsize=8); fig.tight_layout(); fig.savefig(F / "fig4_ar.png", dpi=300); plt.close(fig)

# Figure 5
src = (HERE / "estimate_hedge.py").read_text()
exec(src.split("rows = []")[0].replace("__file__", repr(str(HERE / "estimate_hedge.py"))))
core = d[d.core_oasis == 1].copy()
core["resid"] = core.groupby("code", group_keys=False).apply(lambda q: q.ln_seasonal_ha - np.polyval(np.polyfit(q.t, q.ln_seasonal_ha, 1), q.t))
m = core.groupby("year").resid.mean()
fig, ax = plt.subplots(figsize=(6.3, 3.1))
# Methods: SPEI-6 (mai) moyen des 38 wilayas du Nord (SPEIbase v2.11), retardé d'un an, et moyenne sur les cinq oasis du résidu
# de ln surface irriguée saisonnière après tendances linéaires par wilaya (2001-2024).
ax.bar(north.loc[2001:2024].index, north.loc[2001:2024, "north_spei6_lag"], color="#9DC3E6", label=A("مؤشر SPEI-6 للشمال، السنة السابقة (المحور الأيسر)"))
ax2 = ax.twinx(); ax2.spines["right"].set_visible(True)
ax2.plot(m.index, m.values, "-o", ms=3, color=NAVY, label=A("الواحات: انحراف لوغاريتم المساحة عن الاتجاه (المحور الأيمن)"))
ax.axhline(0, color="k", lw=0.5); ax.set_ylabel("SPEI"); ax2.set_ylabel(A("الانحراف اللوغاريتمي عن الاتجاه"))
h1, l1 = ax.get_legend_handles_labels(); h2, l2 = ax2.get_legend_handles_labels()
fig.legend(h1 + h2, l1 + l2, frameon=False, fontsize=8, loc="upper center", ncol=1, bbox_to_anchor=(0.5, 1.0))
fig.tight_layout(rect=(0, 0, 1, 0.86)); fig.savefig(F / "fig5_ar.png", dpi=300); plt.close(fig)

# Figure 6: wilaya-specific coefficients
ws = pd.read_csv(T / "extra_wilaya_effects.csv")
fig, ax = plt.subplots(figsize=(6.3, 3.0))
# Methods: coefficient du SPEI du Nord (t-1) estimé wilaya par wilaya (MCO en séries temporelles, tendance et SPEI local, Newey-West, 2 retards)
# et dans le panel en retirant une oasis à la fois (Driscoll-Kraay); intervalles à 95 %.
AR = {"Adrar": "أدرار", "Biskra": "بسكرة", "Ouargla": "ورقلة", "El Oued": "الوادي", "Ghardaia": "غرداية", "Ghardaïa": "غرداية"}
def lab_ar(s):
    for k, v in AR.items():
        if s.startswith(k): return A(v + " وحدها (سلسلة زمنية)")
        if s.startswith("Panel without " + k): return A("اللوحة دون " + v)
    return s
labs = [lab_ar(s) for s in ws["sample"]]
y = np.arange(len(ws))[::-1]
ax.errorbar(ws.coef, y, xerr=1.96 * ws.se, fmt="o", color=NAVY, ecolor="#7F8FA6", capsize=2); ax.axvline(0, color="k", lw=0.7)
ax.set_yticks(y); ax.set_yticklabels(labs, fontsize=8); ax.set_xlabel(A("أثر مؤشر SPEI للشمال (t−1)"))
fig.tight_layout(); fig.savefig(F / "fig6_ar.png", dpi=300); plt.close(fig)
print("Arabic figures written")
