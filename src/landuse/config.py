"""Paths, read from config/config.local.json (gitignored), like the other repositories.

- sources_dir   shared raw-data catalog (read; the IBGE population download is saved here under t0/)
- outputs_dir   shared outputs: this project's go to outputs_dir/land-consumption-brazil/{tables,figures}
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROJECT = "land-consumption-brazil"

CENSUS_YEARS = (1991, 2000, 2010, 2022)
PERIODS = ((1991, 2000), (2000, 2010), (2010, 2022))
# reference dates of the censuses (1 Sep 1991, 1 Aug 2000, 1 Aug 2010, 1 Aug 2022), for the period lengths
CENSUS_DATES = {1991: 1991 + 8 / 12, 2000: 2000 + 7 / 12, 2010: 2010 + 7 / 12, 2022: 2022 + 7 / 12}

MAPBIOMAS_ZIP = "mapbiomas/estatisticas_cobertura/colecao_11/t0/MAPBIOMAS_BRAZIL-COL.11-BIOME_STATE_MUNICIPALITY.zip"
URBAN_CLASS = 24  # MapBiomas collection 11, "4.2. Urban Area" (Área Urbanizada)
SIDRA = "ibge/censo/populacao_municipal_sidra"
COMPARABILITY = "ibge/tabelas_comparabilidade/t1/comparabilidade_2022.parquet"
MUNICIPALITIES = "ibge/malha_municipal/2024/t1/municipios.gpkg"
UCDB = "jrc/ghs_ucdb/R2024A/t0/GHS_UCDB_REGION_LATIN_AMERICA_AND_THE_CARIBBEAN_R2024A_V1_2.zip"


def _utf8_console():
    for s in (sys.stdout, sys.stderr):
        if s.encoding and s.encoding.lower() not in ("utf-8", "utf8"):
            s.reconfigure(encoding="utf-8")


def load():
    """Return (sources_dir, out_dir) and create the output folders."""
    _utf8_console()
    cfg_path = ROOT / "config" / "config.local.json"
    if not cfg_path.exists():
        raise SystemExit(f"Missing {cfg_path.name}: copy config/config.local.json.example and set sources_dir and outputs_dir.")
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    sources_dir, outputs_dir = Path(cfg["sources_dir"]), Path(cfg["outputs_dir"])
    if not sources_dir.exists():
        raise SystemExit(f"sources_dir not found: {sources_dir}")
    out = outputs_dir / PROJECT
    for sub in ("tables", "figures"):
        (out / sub).mkdir(parents=True, exist_ok=True)
    return sources_dir, out
