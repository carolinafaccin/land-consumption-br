"""SDG 11.3.1 for every Brazilian municipality: land consumption rate vs population growth rate.

Steps:
  tables   urbanized area (MapBiomas), census population (IBGE SIDRA), comparable units, the indicator
           for 1991-2000, 2000-2010 and 2010-2022, and the comparison with the GHS-UCDB urban centres
  figures  map, distribution by municipality size, urban area per person, GHS-UCDB comparison
  docs     copy the README figures to docs/img/

Usage:
  python pipeline.py                     # everything
  python pipeline.py --only figures docs
"""
import argparse
import shutil
import sys
import zipfile
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from landuse import amc, config, metrics, population, ucdb, urban  # noqa: E402

README_FIGURES = ["map_ratio", "by_size", "urban_per_person", "ucdb_comparison"]


def write(df, path):
    df.to_csv(path, index=False, encoding="utf-8")


def municipalities(sources_dir):
    import geopandas as gpd

    m = gpd.read_file(sources_dir / config.MUNICIPALITIES, ignore_geometry=True)
    return m[["cd_mun", "nm_mun", "sigla_uf", "cd_regia"]].astype(str)


def run_tables(sources_dir, out, refresh):
    t = out / "tables"
    cov = urban.read_coverage(sources_dir)
    urb = urban.urban_area(cov)
    write(urb.round(4), t / "urban_area_mapbiomas.csv")
    pop = population.fetch(sources_dir, refresh=refresh)
    write(pop, t / "population_census.csv")
    mun = municipalities(sources_dir)
    names = mun.set_index("cd_mun").apply(lambda r: f"{r.nm_mun} ({r.sigla_uf})", axis=1)

    # analysis units: the MapBiomas municipalities that have people (drops the two lagoon areas of RS)
    with_pop = set(pop["cd_mun"]) | set(amc.POST_2022)
    munis = sorted(set(urb["cd_mun"]) & with_pop)
    dropped = sorted(set(pop["cd_mun"]) - set(urb["cd_mun"]))
    if dropped:  # Fernando de Noronha (PE) is not in the MapBiomas statistics
        print(f"  census municipalities without MapBiomas statistics, left out: {', '.join(names.get(c, c) for c in dropped)}")
        pop = pop[~pop["cd_mun"].isin(dropped)]

    links = amc.links(sources_dir, [p[0] for p in config.PERIODS])
    tables, unit_cols = [], {}
    for t1, t2 in config.PERIODS:
        units = amc.comparable_units(munis, pop.loc[pop.year == t1, "cd_mun"], links[links.year == t1])
        unit_cols[f"unit_{t1}_{t2}"] = units
        tables.append(metrics.period_table(urb, pop, units, t1, t2, names))
        merged = (units.value_counts() > 1).sum()
        print(f"  {t1}-{t2}: {units.nunique()} comparable units ({merged} merge municipalities created in the period)")
    res = pd.concat(tables, ignore_index=True)
    write(res.round(6), t / "sdg_11_3_1_units.csv")

    # one row per current municipality, with the value of the unit it belongs to in each period
    wide = mun[mun.cd_mun.isin(munis)].set_index("cd_mun")[["nm_mun", "sigla_uf"]]
    u = urb[urb.year.isin(config.CENSUS_YEARS)].pivot(index="cd_mun", columns="year", values="urban_km2")
    p = pop.pivot(index="cd_mun", columns="year", values="pop")
    for y in config.CENSUS_YEARS:
        wide[f"urban_km2_{y}"] = u[y].round(4)
        wide[f"pop_{y}"] = p[y].astype("Int64") if y in p else pd.NA
    for t1, t2 in config.PERIODS:
        key = f"{t1}_{t2}"
        r = res[res.period == f"{t1}-{t2}"].set_index("unit")
        units = unit_cols[f"unit_{key}"]
        wide[f"unit_{key}"] = units
        wide[f"lcrpgr_{key}"] = units.map(r["lcrpgr"]).round(4)
        wide[f"class_{key}"] = units.map(r["class"])
    write(wide.reset_index(), t / "sdg_11_3_1_municipalities.csv")

    agg = pd.concat([metrics.aggregate(res[res.period == pr]).assign(period=pr) for pr in res.period.unique()])
    write(agg.drop(columns="_all").round(6), t / "sdg_11_3_1_brazil.csv")
    size = pd.concat([metrics.aggregate(res[res.period == pr], "size_t2").assign(period=pr)
                      for pr in res.period.unique()])
    write(size.round(6), t / "sdg_11_3_1_by_size.csv")
    cls = res.groupby(["period", "class"]).agg(units=("unit", "size"), pop_t2=("pop_t2", "sum")).reset_index()
    write(cls, t / "sdg_11_3_1_classes.csv")
    for _, r in agg.iterrows():
        print(f"  Brazil {r.period}: LCR {r.lcr:.4f}, PGR {r.pgr:.4f}, ratio {r.lcrpgr:.2f}, "
              f"urban m²/person {r.urban_m2_per_person_t1:.0f} -> {r.urban_m2_per_person_t2:.0f}")

    zp = sources_dir / config.UCDB
    if zp.exists() and zipfile.is_zipfile(zp):
        centres = ucdb.load(zp)
        cmp = ucdb.compare(centres, res, unit_cols, sources_dir)
        write(cmp.round(6), t / "ucdb_comparison.csv")
        summ = ucdb.summary(cmp)
        write(summ.round(4), t / "ucdb_comparison_summary.csv")
        for _, r in summ.iterrows():
            print(f"  GHS-UCDB {r.period}: {r.centres} centres, Spearman ratio {r.rho_lcrpgr:.2f}, "
                  f"LCR {r.rho_lcr:.2f}, PGR {r.rho_pgr:.2f}, same class {r.same_class:.0%}")
    else:
        print(f"  GHS-UCDB not found ({zp}); comparison skipped")


def run_figures(sources_dir, out):
    from landuse import figures

    figures.draw_all(sources_dir, out)
    print(f"figures written to {out / 'figures'}")


def run_docs(out):
    dest = Path(__file__).parent / "docs" / "img"
    dest.mkdir(parents=True, exist_ok=True)
    n = 0
    for name in README_FIGURES:
        src = out / "figures" / f"{name}.png"
        if src.exists():
            shutil.copy(src, dest / src.name)
            n += 1
    print(f"copied {n} figures to {dest}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--only", nargs="+", choices=["tables", "figures", "docs"])
    p.add_argument("--refresh-population", action="store_true", help="download the SIDRA tables again")
    args = p.parse_args()
    steps = args.only or ["tables", "figures", "docs"]
    sources_dir, out = config.load()
    if "tables" in steps:
        run_tables(sources_dir, out, args.refresh_population)
    if "figures" in steps:
        run_figures(sources_dir, out)
    if "docs" in steps:
        run_docs(out)


if __name__ == "__main__":
    main()
