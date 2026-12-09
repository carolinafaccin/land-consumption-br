import numpy as np
import pandas as pd
import pytest

from landuse import amc, metrics


def test_rates_follow_the_un_habitat_formula():
    lcr, pgr, ratio = metrics.rates(np.array([10.0]), np.array([20.0]), np.array([100.0]), np.array([150.0]), 10)
    assert lcr[0] == pytest.approx(np.log(2) / 10)
    assert pgr[0] == pytest.approx(np.log(1.5) / 10)
    assert ratio[0] == pytest.approx(np.log(2) / np.log(1.5))


def test_classes_cover_declining_population_and_missing_urban_area():
    lcr = [0.02, 0.02, 0.01, 0.005, -0.01, -0.01, np.nan]
    pgr = [-0.01, 0.005, 0.0075, 0.01, 0.01, -0.01, 0.01]
    ratio = [l / p if p else np.nan for l, p in zip(lcr, pgr)]
    got = list(metrics.classify(lcr, pgr, ratio))
    assert got == ["pop_fell_urban_grew", "above_2", "1_to_2", "0_to_1", "urban_flat", "other", "other"]


def test_new_municipality_is_merged_with_its_parents():
    munis = ["1000001", "1000002", "1000003", "1000004"]
    # 1000003 did not exist at t1: 70% of its tracts came from 1000001, 25% from 1000002, 5% from 1000004
    links = pd.DataFrame({"cd_mun": ["1000003"] * 3 + ["1000001", "1000002", "1000004"],
                          "cd_mun_old": ["1000001", "1000002", "1000004", "1000001", "1000002", "1000004"],
                          "tracts": [14, 5, 1, 50, 40, 30]})
    u = amc.comparable_units(munis, ["1000001", "1000002", "1000004"], links)
    assert u["1000003"] == u["1000001"] == u["1000002"] == "1000001"
    assert u["1000004"] == "1000004"  # a small contribution does not chain it in


def test_period_table_sums_units():
    urb = pd.DataFrame({"cd_mun": ["1", "2", "1", "2"], "year": [2010, 2010, 2022, 2022],
                        "urban_km2": [1.0, 0.5, 2.0, 1.0]})
    pop = pd.DataFrame({"cd_mun": ["1", "1", "2"], "year": [2010, 2022, 2022], "pop": [100, 80, 40]})
    units = pd.Series({"1": "1", "2": "1"})
    t = metrics.period_table(urb, pop, units, 2010, 2022, pd.Series({"1": "A", "2": "B"}))
    r = t.iloc[0]
    assert (r.urban_km2_t1, r.urban_km2_t2, r.pop_t1, r.pop_t2) == (1.5, 3.0, 100, 120)
    assert r.lcrpgr == pytest.approx(np.log(2) / np.log(1.2))
    assert r["name"] == "A + B"
