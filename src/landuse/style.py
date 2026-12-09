"""Figure style: the brand (brand.py, vendored) plus this repository's source line.
Colors, palettes and helpers come from brand.py; do not edit them here."""
from . import brand
from .brand import *  # noqa: F401,F403  colors, data palettes, header, scalebar, halo, save...

SOURCE = "Source: MapBiomas Collection 11 (urbanized area); IBGE censuses 1991-2022 (SIDRA). Own calculations."
SOURCE_UCDB = ("Source: MapBiomas Collection 11; IBGE censuses (SIDRA); GHS-UCDB R2024A (European Commission, JRC). "
               "Own calculations.")
REPO = "github.com/carolinafaccin/land-consumption-br"


def setup():
    """Set the fonts (Source Code Pro, if installed) and the matplotlib defaults."""
    brand.setup()


def footer(fig, note=SOURCE):
    brand.footer(fig, note, REPO)
