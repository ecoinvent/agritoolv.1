# Default yield per crop and country, kg/(ha and crop cycle), decisions L23-L24: FAOSTAT yield (per
# area harvested, i.e. per harvest), mean of the latest 4 years (WFLDB Guidelines v3.0, section
# 3.2.1), GLO = FAOSTAT World; built from the FAOSTAT download by scripts/build_default_yield.py
# into data/default_yield.csv. Column yield_basis (decision L84): open_ground, or protected where the FAOSTAT yield is
# a yield of protected cultivation (greenhouses); a protected yield is never the default of an open-ground dataset.
import dataloader

_DEFAULT_YIELD_TABLE = "default_yield.csv"
YIELD_BASES = ("open_ground", "protected")


def _load_default_yields():
    yields, bases = {}, {}
    for row in dataloader.rows(_DEFAULT_YIELD_TABLE):
        if row["yield_basis"] not in YIELD_BASES:
            raise ValueError("yield_basis of %s %s in %s must be one of %s, got %r"
                             % (row["crop"], row["country"], _DEFAULT_YIELD_TABLE, YIELD_BASES, row["yield_basis"]))
        yields.setdefault(row["crop"], {})[row["country"]] = float(row["yield_kg_per_ha_crop_cycle"])
        bases.setdefault(row["crop"], {})[row["country"]] = row["yield_basis"]
    return yields, bases


YIELD_PER_CROP_CYCLE_PER_CROP_PER_COUNTRY, YIELD_BASIS_PER_CROP_PER_COUNTRY = _load_default_yields()


def default_yield(crop, country):
    """(FAOSTAT default yield [kg/(ha and crop cycle)], yield_basis) of the crop in the country, the GLO row when the
    country has none (as CropCountryMatrixLookupDefaultGenerator)."""
    key = country if country in YIELD_PER_CROP_CYCLE_PER_CROP_PER_COUNTRY[crop] else "GLO"
    return YIELD_PER_CROP_CYCLE_PER_CROP_PER_COUNTRY[crop][key], YIELD_BASIS_PER_CROP_PER_COUNTRY[crop][key]


def is_protected(crop, country):
    """True when the default yield of the crop in the country is a protected-cultivation yield (decision L84)."""
    return crop in YIELD_BASIS_PER_CROP_PER_COUNTRY and default_yield(crop, country)[1] == "protected"
