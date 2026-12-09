"""Figures in the project's visual identity (brand palette, Source Code Pro)."""
import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import shapely
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

from . import metrics, style
from .config import MUNICIPALITIES

HEAD, FOOT = 1.35, 0.6
# diverging around a ratio of 1: orange = land grew faster than people, green = slower.
# Adjacent pairs validated with the dataviz palette validator (worst CVD dE 8.6, normal-vision dE 21).
COLORS = {
    "pop_fell_urban_grew": style.LARANJA[4],
    "above_2": style.LARANJA[2],
    "1_to_2": style.LARANJA[0],
    "0_to_1": style.VERDE[1],
    "urban_flat": style.VERDE[3],
    "other": style.GREY,
}
LABELS = dict(metrics.CLASSES)
SHORT = {
    "pop_fell_urban_grew": "Population fell,\nurban area grew",
    "above_2": "Ratio > 2",
    "1_to_2": "Ratio 1–2",
    "0_to_1": "Ratio 0–1",
    "urban_flat": "Urban area\ndid not grow",
    "other": "Other",
}


def _fmt(n):
    return f"{n:,.0f}"


def _legend(fig, handles, x, y, title=None, **kw):
    opts = dict(loc="upper left", bbox_to_anchor=(x, y), fontsize=8.5, title_fontsize=9, handlelength=1.2,
                alignment="left", labelspacing=0.7)
    opts.update(kw)
    leg = fig.legend(handles=handles, title=title, **opts)
    if title:
        leg.get_title().set_fontweight("semibold")
    return leg


def municipal_shapes(sources_dir, out):
    """Municipal boundaries simplified as a coverage (shared edges stay shared), cached in outputs."""
    cache = out / "cache" / "municipios_simplified.parquet"
    if cache.exists():
        return gpd.read_parquet(cache)
    cache.parent.mkdir(exist_ok=True)
    b = gpd.read_file(sources_dir / MUNICIPALITIES, columns=["cd_mun", "sigla_uf"])
    b = b.assign(geometry=shapely.coverage_simplify(b.geometry.values, 2_000))
    b.to_parquet(cache)
    return b


def mainland_bounds(mun, min_km2=100):
    """Bounds without the small oceanic islands (Fernando de Noronha, Trindade, Saint Peter and Saint Paul)."""
    parts = mun.geometry.explode(index_parts=False)
    return parts[parts.area > min_km2 * 1e6].total_bounds


def _pct(v):
    return "<1%" if 0 < v < 0.5 else f"{v:.0f}%"


def map_ratio(res, mun, out, period="2010-2022"):
    """Map of the ratio classes, by municipality (merged units share their value)."""
    W, H = 9.5, 8.0
    fig = plt.figure(figsize=(W, H))
    t = res[res.period == period]
    members = t.assign(cd_mun=t.municipalities.str.split(";")).explode("cd_mun")[["cd_mun", "class"]]
    m = mun.merge(members, on="cd_mun", how="left")
    states = mun.assign(uf=mun.cd_mun.str[:2]).dissolve("uf")
    ax = fig.add_axes([0.0, (FOOT + 0.05) / H, 0.66, 1 - (HEAD + FOOT + 0.05) / H])
    m[m["class"].isna()].plot(ax=ax, color=style.MAP_WATER, edgecolor="none")  # the two lagoons of RS
    for k, c in COLORS.items():
        sub = m[m["class"] == k]
        if len(sub):
            sub.plot(ax=ax, color=c, edgecolor="white", linewidth=0.08)
    states.boundary.plot(ax=ax, color="white", linewidth=0.9)
    states.boundary.plot(ax=ax, color=style.INK, linewidth=0.25)
    style.map_axes(ax, mainland_bounds(mun), pad=30_000)

    n = t["class"].value_counts()
    pop = t.groupby("class").pop_t2.sum() / t.pop_t2.sum() * 100
    handles = [Patch(facecolor=COLORS[k], edgecolor="none",
                     label=f"{LABELS[k]}\n{n.get(k, 0):,} units · {_pct(pop.get(k, 0))} of people")
               for k, _ in metrics.CLASSES if n.get(k, 0) > 0]
    _legend(fig, handles, 0.64, 1 - (HEAD + 0.15) / H, "Land consumption rate ÷\npopulation growth rate",
            labelspacing=1.1, handlelength=1.6, handleheight=1.4, fontsize=8.2)
    tot = metrics.aggregate(t).iloc[0]
    fig.text(0.655, 1 - (HEAD + 3.95) / H,
             f"Brazil as a whole: {tot.lcrpgr:.1f}\n"
             f"Urban area +{(tot.urban_km2_t2 / tot.urban_km2_t1 - 1) * 100:.0f}%,\n"
             f"population +{(tot.pop_t2 / tot.pop_t1 - 1) * 100:.0f}%",
             fontsize=8.5, color=style.INK, va="top", linespacing=1.5)
    t1, t2 = period.split("-")
    style.header(fig, f"Urban land grew faster than population, {t1}–{t2}",
                 "SDG 11.3.1: ratio of land consumption rate to population growth rate, by municipality.\n"
                 "Municipalities created in the period are merged with the ones they were split from.")
    style.footer(fig)
    style.save(fig, out)


def _ratio_label(r):
    if r.pgr <= 0:
        return "pop. fell"
    return ">10" if r.lcrpgr > 10 else f"{r.lcrpgr:.1f}"


def by_size(res, out):
    """Share of municipalities in each class, by population size, with the ratio of each size group."""
    periods = ["2000-2010", "2010-2022"]
    sizes = [s[2] for s in metrics.SIZES]
    keys = [k for k, _ in metrics.CLASSES]
    W, H = 9.5, HEAD + FOOT + 1.75 + 0.34 * len(sizes)
    fig, axes = plt.subplots(1, 2, figsize=(W, H), sharey=True)
    fig.subplots_adjust(left=0.1, right=0.9, top=1 - (HEAD + 1.05) / H, bottom=(FOOT + 0.6) / H, wspace=0.22)
    for ax, pr in zip(axes, periods):
        t = res[res.period == pr]
        n, _ = metrics.class_shares(t)
        n = n.reindex(sizes).fillna(0)
        share = n.div(n.sum(axis=1), axis=0) * 100
        agg = metrics.aggregate(t, "size_t2").set_index("size_t2").reindex(sizes)
        y = np.arange(len(sizes))[::-1]
        left = np.zeros(len(sizes))
        for k in keys:
            ax.barh(y, share[k].values, left=left, height=0.72, color=COLORS[k], edgecolor="white", linewidth=1)
            left += share[k].values
        for yi, s in zip(y, sizes):
            ax.text(103, yi, _ratio_label(agg.loc[s]), va="center", ha="left", fontsize=8.5, color=style.INK)
        ax.text(103, len(sizes) - 0.4, "ratio", fontsize=7.5, color=style.MUTED, ha="left")
        ax.set_xlim(0, 100)
        ax.set_yticks(y)
        ax.set_yticklabels(sizes, fontsize=8.5)
        ax.tick_params(axis="y", length=0)
        ax.spines["left"].set_visible(False)
        ax.grid(axis="y", visible=False)
        ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0f}%"))
        t1, t2 = pr.split("-")
        ax.set_title(f"{t1}–{t2} · {len(t):,} units", loc="left", fontsize=10.5, fontweight="semibold",
                     color=style.INK, pad=14)
    handles = [Patch(facecolor=COLORS[k], label=SHORT[k].replace("\n", " ")) for k in keys]
    _legend(fig, handles, 0.035, 1 - (HEAD + 0.02) / H, ncol=3, columnspacing=1.4, fontsize=8, labelspacing=0.4)
    fig.text(0.1, (FOOT + 0.08) / H,
             "Bars: share of units in each class. Ratio: for the size group as a whole (summed areas and people).",
             fontsize=7.8, color=style.MUTED)
    style.header(fig, "The smaller the municipality, the more land per new resident",
                 "SDG 11.3.1 ratio by population at the end of the period. Municipalities created in the period\n"
                 "are merged with the ones they were split from.")
    style.footer(fig)
    style.save(fig, out)


def urban_per_person(urb, pop, units, out):
    """Urbanized area per person (m²) at each census, by population size in 2022."""
    years = [1991, 2000, 2010, 2022]
    u = urb[urb.year.isin(years)].assign(unit=lambda d: d.cd_mun.map(units)).dropna(subset=["unit"])
    p = pop[pop.year.isin(years)].assign(unit=lambda d: d.cd_mun.map(units)).dropna(subset=["unit"])
    u = u.groupby(["unit", "year"]).urban_km2.sum().unstack()
    p = p.groupby(["unit", "year"])["pop"].sum().unstack()
    size = metrics.size_class(p[2022])
    rows = []
    for s, idx in p.groupby(size, observed=True).groups.items():
        rows.append({"size": str(s), **{y: u.loc[idx, y].sum() * 1e6 / p.loc[idx, y].sum() for y in years}})
    allr = {"size": "Brazil", **{y: u[y].sum() * 1e6 / p[y].sum() for y in years}}
    d = pd.DataFrame(rows + [allr]).set_index("size")
    d.round(1).reset_index().to_csv(out.parent.parent / "tables" / "urban_m2_per_person_by_size.csv",
                                    index=False, encoding="utf-8")
    order = ["Brazil"] + [s[2] for s in metrics.SIZES]
    W, H = 9.5, HEAD + FOOT + 1.45 + 0.32 * len(order)
    fig, ax = plt.subplots(figsize=(W, H))
    fig.subplots_adjust(left=0.13, right=0.95, top=1 - (HEAD + 0.45) / H, bottom=(FOOT + 0.85) / H)
    cols = dict(zip(years, [style.LARANJA[0], style.LARANJA[1], style.LARANJA[2], style.LARANJA[4]]))
    for i, s in enumerate(order):
        yi = len(order) - 1 - i
        r = d.loc[s]
        ax.plot([r.min(), r.max()], [yi, yi], color=style.GREY, lw=2.5, zorder=1, solid_capstyle="round")
        for y in years:
            ax.scatter(r[y], yi, s=46, color=cols[y], edgecolor="white", linewidth=1.2, zorder=3)
        ax.annotate(f"{r[2022]:.0f}", (r.max(), yi), xytext=(9, 0), textcoords="offset points", va="center",
                    fontsize=8, color=style.MUTED)
    ax.axhspan(len(order) - 1.5, len(order) - 0.5, color=style.CREAM, zorder=0)
    ax.set_yticks(range(len(order)))
    ax.set_yticklabels(order[::-1], fontsize=8.5)
    ax.get_yticklabels()[-1].set_fontweight("semibold")
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)
    ax.grid(axis="y", visible=False)
    ax.set_ylim(-0.6, len(order) - 0.4)
    ax.set_xlim(0, d.values.max() * 1.1)
    ax.set_xlabel("Urbanized area per person (m²)")
    _legend(fig, [Line2D([], [], marker="o", ls="", color=cols[y], markersize=7, label=str(y)) for y in years],
            0.035, 1 - (HEAD - 0.05) / H, ncol=4, columnspacing=1.6)
    fig.text(0.13, (FOOT + 0.05) / H, "Size: population of the municipality (or merged unit) in 2022. "
             "Value labels: 2022.", fontsize=7.8, color=style.MUTED)
    style.header(fig, "Every size group has more urban land per person than in 1991",
                 "Urbanized area (MapBiomas) divided by census population, at each census year.")
    style.footer(fig)
    style.save(fig, out)


def ucdb_comparison(cmp, out):
    """Ratio of the municipalities covered by each GHS-UCDB urban centre vs the centre's own ratio."""
    from .ucdb import summary

    W, H = 9.5, 7.2
    periods = sorted(cmp.period.unique())
    summ = summary(cmp).set_index("period")
    fig, axes = plt.subplots(1, len(periods), figsize=(W, H), squeeze=False)
    axes = axes[0]
    fig.subplots_adjust(left=0.09, right=0.97, top=1 - (HEAD + 1.05) / H, bottom=(FOOT + 0.95) / H, wspace=0.22)
    lim = 5
    vmax = cmp.pop_ucdb_2025.max()
    for ax, pr in zip(axes, periods):
        d = cmp[cmp.period == pr].dropna(subset=["lcrpgr_mun", "lcrpgr_ucdb"]).sort_values("pop_ucdb_2025",
                                                                                            ascending=False)
        x, y = d.lcrpgr_ucdb.clip(-lim, lim), d.lcrpgr_mun.clip(-lim, lim)
        ax.axhspan(-lim, 0, color=style.CREAM, zorder=0)
        ax.scatter(x, y, s=6 + 300 * np.sqrt(d.pop_ucdb_2025 / vmax), color=style.ORANGE, alpha=0.6,
                   edgecolor="white", linewidth=0.5, zorder=3)
        ax.plot([-lim, lim], [-lim, lim], color=style.MUTED, lw=0.8, ls="--", zorder=1)
        ax.axhline(1, color=style.GREY, lw=0.8, zorder=1)
        ax.axvline(1, color=style.GREY, lw=0.8, zorder=1)
        ax.set_xlim(-lim, lim)
        ax.set_ylim(-lim, lim)
        ax.set_aspect("equal")
        s = summ.loc[pr]
        epoch = d.ucdb_epoch.iloc[0].replace("-", "–")
        ax.set_title(f"{pr.replace('-', '–')} (UCDB {epoch})", loc="left", fontsize=10.5, fontweight="semibold",
                     color=style.INK, pad=50)
        ax.text(0.0, 1.02, f"{int(s.centres)} centres · Spearman ρ: ratio {s.rho_lcrpgr:.2f},\n"
                f"land rate {s.rho_lcr:.2f}, population rate {s.rho_pgr:.2f}\n"
                f"Population fell: {s.pop_fell_mun:.0%} (census), {s.pop_fell_ucdb:.0%} (UCDB)",
                transform=ax.transAxes, va="bottom", fontsize=7.8, color=style.INK, linespacing=1.45)
        ax.set_xlabel("GHS-UCDB urban centre", fontsize=8.5)
    axes[0].set_ylabel("Municipalities it covers (this repository)", fontsize=8.5)
    fig.text(0.09, (FOOT + 0.12) / H, f"Values beyond ±{lim} drawn at the edge. Dot size: centre population in 2025. "
             "Shaded: population fell (census).\nUCDB land rate converted to the log form of the UN-Habitat method "
             "before the ratio.", fontsize=7.6, color=style.MUTED, linespacing=1.4)
    style.header(fig, "The census sees falling populations that GHS-POP does not",
                 "SDG 11.3.1 ratio of each Brazilian urban centre in the GHS-UCDB R2024A and of the municipalities\n"
                 "it covers, from MapBiomas urbanized area and census population.")
    style.footer(fig, style.SOURCE_UCDB)
    style.save(fig, out)


def draw_all(sources_dir, out):
    style.setup()
    tables, figs = out / "tables", out / "figures"
    res = pd.read_csv(tables / "sdg_11_3_1_units.csv", dtype={"unit": str, "municipalities": str}, encoding="utf-8")
    mun = municipal_shapes(sources_dir, out)
    map_ratio(res, mun, figs / "map_ratio.png")
    map_ratio(res, mun, figs / "map_ratio_2000_2010.png", period="2000-2010")
    by_size(res, figs / "by_size.png")
    urb = pd.read_csv(tables / "urban_area_mapbiomas.csv", dtype={"cd_mun": str}, encoding="utf-8")
    pop = pd.read_csv(tables / "population_census.csv", dtype={"cd_mun": str}, encoding="utf-8")
    wide = pd.read_csv(tables / "sdg_11_3_1_municipalities.csv", dtype=str, encoding="utf-8")
    units = wide.set_index("cd_mun")["unit_1991_2000"]  # the 1991 units hold for every later census too
    urban_per_person(urb, pop, units, figs / "urban_per_person.png")
    if (tables / "ucdb_comparison.csv").exists():
        cmp = pd.read_csv(tables / "ucdb_comparison.csv", encoding="utf-8")
        ucdb_comparison(cmp, figs / "ucdb_comparison.png")
