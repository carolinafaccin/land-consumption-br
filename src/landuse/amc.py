"""Comparable areas between a census year and 2022.

The MapBiomas areas are on the current (2022) municipal division, but each census counts the population of
the municipalities that existed in its year. A municipality installed after the start of a period has no
population at the start, so it is merged with the municipality (or municipalities) it was split from, for
that period only. The parent is read from the IBGE census-tract comparability tables: a 2022 tract of the
new municipality is linked to the tract(s) of the earlier census it came from, and the first 7 digits of a
tract code are its municipality.

A new municipality is merged with every parent that gave it at least MIN_SHARE of its tract links (the
largest parent always counts). Smaller contributions, and boundary adjustments between municipalities
that existed in both years, are not merged: they move small pieces of land and would chain whole regions
into one unit (in 1991-2000, up to 66 municipalities in Piauí).
"""
import pandas as pd

from .config import COMPARABILITY

MIN_SHARE = 0.2
# installed after the 2022 census, so it has no population in any census and no comparability tables:
# Boa Esperança do Norte (MT), split from Sorriso and Nova Ubiratã, is in the MapBiomas statistics
POST_2022 = {"5101837": ("5107925", "5106240")}


def links(sources_dir, years):
    """Municipality links 2022 -> earlier census: year, cd_mun (2022), cd_mun_old, tracts (number of links)."""
    c = pd.read_parquet(sources_dir / COMPARABILITY)
    c = c[c["ano_antigo"].isin(years)]
    c = c.assign(cd_mun=c["setor_2022"].str[:7], cd_mun_old=c["setor_antigo"].str[:7])
    return (c.groupby(["ano_antigo", "cd_mun", "cd_mun_old"]).size().rename("tracts").reset_index()
            .rename(columns={"ano_antigo": "year"}))


def _find(parent, x):
    while parent[x] != x:
        parent[x] = parent[parent[x]]
        x = parent[x]
    return x


def comparable_units(munis_2022, existing_t1, mun_links, min_share=MIN_SHARE):
    """Map every 2022 municipality to a comparable unit for a period starting at t1.

    munis_2022   codes of the current municipalities (the MapBiomas units)
    existing_t1  codes of the municipalities with population at t1
    mun_links    links 2022 -> t1 (columns cd_mun, cd_mun_old, tracts)
    Returns a Series cd_mun -> unit id (the smallest 2022 code in the unit).
    """
    existing_t1 = set(existing_t1)
    parent = {m: m for m in munis_2022}
    new = mun_links[~mun_links["cd_mun"].isin(existing_t1) & mun_links["cd_mun"].isin(parent)].copy()
    new["share"] = new["tracts"] / new.groupby("cd_mun")["tracts"].transform("sum")
    new = new[(new["share"] >= min_share) | (new["share"] == new.groupby("cd_mun")["share"].transform("max"))]
    for a, b in zip(new["cd_mun"], new["cd_mun_old"]):
        if b not in parent:  # a municipality of t1 that no longer exists in 2022
            parent[b] = b
        ra, rb = _find(parent, a), _find(parent, b)
        if ra != rb:
            parent[max(ra, rb)] = min(ra, rb)
    for a, parents in POST_2022.items():
        for b in parents:
            if a in parent and b in parent:
                ra, rb = _find(parent, a), _find(parent, b)
                if ra != rb:
                    parent[max(ra, rb)] = min(ra, rb)
    unit = pd.Series({m: _find(parent, m) for m in munis_2022}, name="unit")
    # the unit id is the smallest 2022 code among its members
    return unit.groupby(unit).transform(lambda s: min(s.index)).rename("unit")
