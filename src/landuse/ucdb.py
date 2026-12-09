"""Comparison with the GHS Urban Centre Database (GHS-UCDB R2024A, European Commission JRC).

The UCDB gives SDG 11.3.1 for each urban centre (a fixed 2025 boundary), from the GHSL built-up surface
and population grids, for 2000-2010 and 2010-2020. Two differences matter:

- its land consumption rate is linear, (BU_t2 - BU_t1) / BU_t1 / n, while the population growth rate is
  logarithmic. It is converted here to the UN-Habitat log form, ln(1 + LCR * n) / n, before the ratio;
- its 2020 population comes from GHS-POP, which does not include the 2022 census.

Each centre is matched to the municipalities it covers: those holding at least 5% of the centre's area, or
with at least 20% of their own area inside the centre. Their comparable units are summed (urbanized area,
census population) and the ratio is recomputed for the group.
"""
import zipfile

import geopandas as gpd
import numpy as np
import pandas as pd

from . import metrics
from .config import MUNICIPALITIES

LAYER = "GHSL_UCDB_THEME_SDG_GLOBE_R2024A"
CRS = 5880
# this repository's period -> UCDB epoch
PERIODS = {"2000-2010": "2000_2010", "2010-2022": "2010_2020"}
MIN_SHARE_CENTRE, MIN_SHARE_MUN = 0.05, 0.20


def load(zp):
    """Brazilian urban centres with the SDG 11.3.1 attributes."""
    with zipfile.ZipFile(zp) as z:
        gpkg = next(n for n in z.namelist() if n.endswith(".gpkg"))
    g = gpd.read_file(f"/vsizip/{zp}/{gpkg}", layer=LAYER)
    g = g[g["GC_CNT_GAD_2025"] == "Brazil"].to_crs(CRS)
    return g.rename(columns={"ID_UC_G0": "id_uc", "GC_UCN_MAI_2025": "name_uc",
                             "GC_POP_TOT_2025": "pop_ucdb_2025", "GC_UCA_KM2_2025": "area_uc_km2"})


def match(centres, mun):
    """Pairs (id_uc, cd_mun) of each centre and the municipalities it covers."""
    c = centres[["id_uc", "geometry"]].assign(area_c=centres.geometry.area)
    m = mun[["cd_mun", "geometry"]].assign(area_m=mun.geometry.area)
    x = gpd.overlay(c, m, how="intersection", keep_geom_type=True)
    x["share_c"] = x.geometry.area / x["area_c"]
    x["share_m"] = x.geometry.area / x["area_m"]
    top = x.groupby("id_uc")["share_c"].transform("max")
    keep = (x["share_c"] >= MIN_SHARE_CENTRE) | (x["share_m"] >= MIN_SHARE_MUN) | (x["share_c"] == top)
    return pd.DataFrame(x.loc[keep, ["id_uc", "cd_mun", "share_c"]])


def compare(centres, res, unit_cols, sources_dir):
    mun = gpd.read_file(sources_dir / MUNICIPALITIES, columns=["cd_mun"]).to_crs(CRS)
    pairs = match(centres, mun)
    rows = []
    for period, epoch in PERIODS.items():
        t1, t2 = (int(y) for y in period.split("-"))
        units = unit_cols[f"unit_{t1}_{t2}"]
        r = res[res.period == period].set_index("unit")
        n = 10.0  # both UCDB epochs are 10 years long
        for _, c in centres.iterrows():
            munis = sorted(pairs.loc[pairs.id_uc == c.id_uc, "cd_mun"].unique())
            us = sorted(set(units.reindex(munis).dropna()))
            if not us:
                continue
            s = r.loc[us, ["urban_km2_t1", "urban_km2_t2", "pop_t1", "pop_t2"]].sum()
            lcr, pgr, ratio = metrics.rates(s.urban_km2_t1, s.urban_km2_t2, s.pop_t1, s.pop_t2, r["years"].iloc[0])
            lcr_u = np.log1p(float(c[f"SD_LUE_LCR_{epoch}"]) * n) / n
            pgr_u = float(c[f"SD_LUE_PGR_{epoch}"])
            rows.append({
                "period": period, "ucdb_epoch": epoch.replace("_", "-"), "id_uc": c.id_uc, "name_uc": c.name_uc,
                "pop_ucdb_2025": c.pop_ucdb_2025, "n_municipalities": len(munis), "municipalities": ";".join(munis),
                "lcr_mun": float(lcr), "pgr_mun": float(pgr), "lcrpgr_mun": float(ratio),
                "lcr_ucdb": lcr_u, "pgr_ucdb": pgr_u, "lcrpgr_ucdb": lcr_u / pgr_u if pgr_u else np.nan,
                "lcrpgr_ucdb_published": c[f"SD_LUE_LPR_{epoch}"],
            })
    return pd.DataFrame(rows)


def _side(v):
    return np.select([v < 0, v <= 1], ["negative", "0-1"], "above 1")


def summary(cmp):
    """Spearman correlations and agreement on the class (negative, 0-1, above 1), by period."""
    out = []
    for pr, d in cmp.groupby("period"):
        d = d.dropna(subset=["lcrpgr_mun", "lcrpgr_ucdb"])
        out.append({"period": pr, "centres": len(d),
                    "rho_lcrpgr": d[["lcrpgr_mun", "lcrpgr_ucdb"]].corr("spearman").iloc[0, 1],
                    "rho_lcr": d[["lcr_mun", "lcr_ucdb"]].corr("spearman").iloc[0, 1],
                    "rho_pgr": d[["pgr_mun", "pgr_ucdb"]].corr("spearman").iloc[0, 1],
                    "same_class": (_side(d.lcrpgr_mun) == _side(d.lcrpgr_ucdb)).mean(),
                    "above_1_mun": (d.lcrpgr_mun > 1).mean(), "above_1_ucdb": (d.lcrpgr_ucdb > 1).mean(),
                    "pop_fell_mun": (d.pgr_mun < 0).mean(), "pop_fell_ucdb": (d.pgr_ucdb < 0).mean(),
                    "lcr_mun_median": d.lcr_mun.median(), "lcr_ucdb_median": d.lcr_ucdb.median(),
                    "pgr_mun_median": d.pgr_mun.median(), "pgr_ucdb_median": d.pgr_ucdb.median(),
                    "lcrpgr_mun_median": d.lcrpgr_mun.median(), "lcrpgr_ucdb_median": d.lcrpgr_ucdb.median()})
    return pd.DataFrame(out)
