"""Urbanized area by municipality and year, from the MapBiomas land-cover statistics (collection 11).

The MapBiomas table gives the area (ha) of each land-cover class for every biome x state x municipality
combination, 1985-2025, on the current municipal boundaries. A municipality that spans two biomes has
two rows per class, so the urban area is summed over biomes.
"""
import zipfile

import pandas as pd

from .config import MAPBIOMAS_ZIP, URBAN_CLASS

SHEET = "COVERAGE_11"


def read_coverage(sources_dir):
    """The COVERAGE sheet of the MapBiomas workbook, read straight from the zip in t0/."""
    path = sources_dir / MAPBIOMAS_ZIP
    with zipfile.ZipFile(path) as z:
        name = next(n for n in z.namelist() if n.endswith(".xlsx"))
        with z.open(name) as f:
            df = pd.read_excel(f, sheet_name=SHEET, dtype={"geocode": str}, engine="openpyxl")
    return df


def urban_area(cov):
    """Long table: cd_mun, year, urban_km2 (class 24) and the municipal area land_km2 (all classes)."""
    years = [c for c in cov.columns if str(c).startswith("y") and str(c)[1:].isdigit()]
    cov = cov.assign(cd_mun=cov["geocode"].astype(str).str.zfill(7))
    total = cov.groupby("cd_mun")[years].sum()
    urb = cov[cov["class"] == URBAN_CLASS].groupby("cd_mun")[years].sum().reindex(total.index, fill_value=0.0)
    names = cov.drop_duplicates("cd_mun").set_index("cd_mun")[["municipality", "state"]]
    out = []
    for y in years:
        out.append(pd.DataFrame({"cd_mun": total.index, "year": int(y[1:]),
                                 "urban_km2": urb[y].values / 100, "mapped_km2": total[y].values / 100}))
    df = pd.concat(out, ignore_index=True)
    df = df.join(names, on="cd_mun").rename(columns={"municipality": "nm_mun_mapbiomas", "state": "state"})
    return df.sort_values(["cd_mun", "year"]).reset_index(drop=True)
