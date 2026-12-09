"""Census population by municipality, all of Brazil (IBGE, SIDRA API, variable 93 = resident population).

Table 200 has the 1991, 2000 and 2010 censuses; table 4714 the 2022 census. Each census is on the municipal
division of its own year: municipalities created later have no value. The raw responses are saved in
sources_dir under ibge/censo/populacao_municipal_sidra/t0/ (download manifest in _docs/) and re-used.
"""
import json
from datetime import date

import pandas as pd
import requests

from .config import SIDRA

API = "https://apisidra.ibge.gov.br/values"
HEADERS = {"User-Agent": "land-consumption-brazil/0.1 (github.com/carolinafaccin/land-consumption-brazil)"}
# file name -> SIDRA query (all municipalities, totals of sex, household situation and age group)
QUERIES = {
    "sidra_tabela_200_1991-2010_brasil.json": ("200", "1991|2000|2010", "/t/200/n6/all/v/93/p/1991,2000,2010/c2/0/c1/0/c58/0"),
    "sidra_tabela_4714_2022_brasil.json": ("4714", "2022", "/t/4714/n6/all/v/93/p/2022"),
}


def fetch(sources_dir, refresh=False):
    """Download (or read from sources_dir) the SIDRA responses; return cd_mun, year, pop."""
    t0 = sources_dir / SIDRA / "t0"
    docs = sources_dir / SIDRA / "_docs"
    t0.mkdir(parents=True, exist_ok=True)
    docs.mkdir(parents=True, exist_ok=True)
    manifest, rows = [], []
    for name, (table, periods, query) in QUERIES.items():
        path = t0 / name
        if refresh or not path.exists():
            r = requests.get(API + query, headers=HEADERS, timeout=300)
            r.raise_for_status()
            path.write_text(json.dumps(r.json(), ensure_ascii=False), encoding="utf-8")
            manifest.append({"arquivo": name, "tabela": table, "periodos": periods,
                             "baixado_em": date.today().isoformat(), "url": API + query})
        data = json.loads(path.read_text(encoding="utf-8"))
        for rec in data[1:]:  # the first record is the header
            rows.append({"cd_mun": rec["D1C"], "nm_mun_ibge": rec["D1N"], "year": int(rec["D3C"]),
                         "pop": pd.to_numeric(rec["V"], errors="coerce")})
    if manifest:
        m = pd.DataFrame(manifest)
        mp = docs / "manifesto_download.csv"
        if mp.exists():
            m = pd.concat([pd.read_csv(mp, encoding="utf-8"), m], ignore_index=True)
        m.to_csv(mp, index=False, encoding="utf-8")
    df = pd.DataFrame(rows).dropna(subset=["pop"])
    df = df[df["pop"] > 0]
    df["pop"] = df["pop"].astype("int64")
    return df.sort_values(["cd_mun", "year"]).reset_index(drop=True)
