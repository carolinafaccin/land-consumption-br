"""SDG indicator 11.3.1: ratio of land consumption rate to population growth rate (LCRPGR).

UN-Habitat method (SDG metadata 11.3.1):
    LCR = ln(Urb_t2 / Urb_t1) / y        land consumption rate
    PGR = ln(Pop_t2 / Pop_t1) / y        population growth rate
    LCRPGR = LCR / PGR
with y the number of years between t1 and t2. The secondary indicator is the urbanized area per person.
"""
import numpy as np
import pandas as pd

from .config import CENSUS_DATES

# classes of the ratio, in map/legend order (key, label)
CLASSES = [
    ("pop_fell_urban_grew", "Population fell, urban area grew"),
    ("above_2", "Urban area grew more than 2× faster"),
    ("1_to_2", "Urban area grew 1–2× faster"),
    ("0_to_1", "Urban area grew slower than population"),
    ("urban_flat", "Population grew, urban area did not"),
    ("other", "Both fell, or no urban area at the start"),
]
SIZES = [(0, 5_000, "< 5k"), (5_000, 10_000, "5-10k"), (10_000, 20_000, "10-20k"), (20_000, 50_000, "20-50k"),
         (50_000, 100_000, "50-100k"), (100_000, 500_000, "100-500k"), (500_000, np.inf, "500k +")]


def rates(urb_t1, urb_t2, pop_t1, pop_t2, years):
    """LCR, PGR (per year) and their ratio. Non-positive inputs give NaN rates."""
    with np.errstate(divide="ignore", invalid="ignore"):
        lcr = np.log(np.where((urb_t1 > 0) & (urb_t2 > 0), urb_t2 / urb_t1, np.nan)) / years
        pgr = np.log(np.where((pop_t1 > 0) & (pop_t2 > 0), pop_t2 / pop_t1, np.nan)) / years
        ratio = np.where(pgr != 0, lcr / pgr, np.nan)
    return lcr, pgr, ratio


def classify(lcr, pgr, ratio):
    lcr, pgr, ratio = (pd.Series(np.asarray(v, dtype=float)) for v in (lcr, pgr, ratio))
    cond = [pgr.isna() | lcr.isna(),
            (pgr <= 0) & (lcr > 0),
            (pgr <= 0),
            lcr <= 0,
            ratio <= 1,
            ratio <= 2]
    keys = ["other", "pop_fell_urban_grew", "other", "urban_flat", "0_to_1", "1_to_2"]
    return pd.Series(np.select(cond, keys, "above_2"), index=lcr.index)


def size_class(pop):
    bins = [s[0] for s in SIZES] + [np.inf]
    return pd.cut(pop, bins=bins, right=False, labels=[s[2] for s in SIZES])


def period_table(urb, pop, units, t1, t2, names):
    """One row per comparable unit for the period t1-t2.

    urb     long table cd_mun, year, urban_km2 (2022 municipalities)
    pop     long table cd_mun, year, pop (municipalities of each census year)
    units   Series cd_mun (2022) -> unit id for this period
    names   Series cd_mun (2022) -> 'Name (UF)'
    """
    u = urb[urb["year"].isin([t1, t2])].pivot(index="cd_mun", columns="year", values="urban_km2")
    u = u.reindex(units.index).fillna(0.0).groupby(units).sum()
    # population: every municipality of t1 and t2 still exists, with the same code, so it maps to a unit
    p = pop[pop["year"].isin([t1, t2])].assign(unit=lambda d: d["cd_mun"].map(units))
    missing = p[p["unit"].isna()]
    if len(missing):
        raise ValueError(f"{len(missing)} census records without a mapped municipality: {missing.cd_mun.unique()[:5]}")
    p = p.pivot_table(index="unit", columns="year", values="pop", aggfunc="sum")
    members = units.groupby(units).apply(lambda s: list(s.index))
    t = pd.DataFrame({
        "period": f"{t1}-{t2}",
        "unit": u.index,
        "n_municipalities": members.reindex(u.index).str.len().values,
        "municipalities": members.reindex(u.index).str.join(";").values,
        "name": [" + ".join(names.get(m, m) for m in members[i]) for i in u.index],
        "urban_km2_t1": u[t1].values, "urban_km2_t2": u[t2].values,
        "pop_t1": p[t1].reindex(u.index).values, "pop_t2": p[t2].reindex(u.index).values,
    })
    years = CENSUS_DATES[t2] - CENSUS_DATES[t1]
    t["years"] = years
    t["lcr"], t["pgr"], t["lcrpgr"] = rates(t.urban_km2_t1, t.urban_km2_t2, t.pop_t1, t.pop_t2, years)
    t["urban_m2_per_person_t1"] = t.urban_km2_t1 * 1e6 / t.pop_t1
    t["urban_m2_per_person_t2"] = t.urban_km2_t2 * 1e6 / t.pop_t2
    t["class"] = classify(t.lcr, t.pgr, t.lcrpgr).values
    t["size_t2"] = size_class(t.pop_t2).astype(str)
    t["small_urban_area"] = t.urban_km2_t1 < 1.0  # under ~1,100 MapBiomas pixels of 30 m
    return t


def aggregate(t, by=None):
    """Indicator for a group of units, from the summed areas and populations (not the mean of ratios)."""
    g = t.groupby(by, observed=True) if by else t.assign(_all="Brazil").groupby("_all")
    a = g[["urban_km2_t1", "urban_km2_t2", "pop_t1", "pop_t2"]].sum()
    a["units"] = g.size()
    a["lcr"], a["pgr"], a["lcrpgr"] = rates(a.urban_km2_t1, a.urban_km2_t2, a.pop_t1, a.pop_t2, t["years"].iloc[0])
    a["urban_m2_per_person_t1"] = a.urban_km2_t1 * 1e6 / a.pop_t1
    a["urban_m2_per_person_t2"] = a.urban_km2_t2 * 1e6 / a.pop_t2
    return a.reset_index()


def class_shares(t, by="size_t2"):
    """Share of units and of t2 population in each class, by group."""
    keys = [k for k, _ in CLASSES]
    n = pd.crosstab(t[by], t["class"]).reindex(columns=keys, fill_value=0)
    pop = t.pivot_table(index=by, columns="class", values="pop_t2", aggfunc="sum").reindex(columns=keys).fillna(0)
    return n, pop
