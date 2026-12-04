"""Nitrate leaching from a nitrogen balance and a leaching coefficient (decisions L77, L81, L82).

NO3-N = N balance x leaching coefficient, computed next to the SQCB-NO3 regression for every crop except the flooded
crops (column "flooded" of data/crop_types.csv) other than upland rice, which keep SQCB only. written_method() selects
the nitrate written in the dataset and used in the indirect N2O (decisions L81 DC-1, L82 DC-6).

Leaching coefficient: Sio J., Serra J., Lopez A., Boixadera J., Teixidor N. (2008) Gestio de l'adobat nitrogenat en
el conreu dels cereals d'hivern, 4th ed., DAR Generalitat de Catalunya / Fundacio Mas Badia, Taula 6 (p. 5),
transcribed in data/sio2008_taula6_leaching.csv: fraction of the residual N retained in the soil from 1 October to
1 March, by soil depth (90, 60, 30 cm), rain of the period (100 to 500 mm) and texture (clay, silty, loam, sandy), for
a previous crop irrigated in summer and for a rain-fed summer or a winter previous crop. Per column:

    retained = linear interpolation between the rain rows (above the last row: its value)
               x drainage factor (data/sio2008_drainage_factors.csv), never above 1
    leached  = 1 - mean of the two columns
    rain below the first row (100 mm): leached(100 mm) x rain / 100

The coefficient of a dataset is the sum over the 36 soil classes (depth x texture x drainage group,
data/hwsd2_leaching_soil_shares.csv) of share x leached at the drainage-season rain of the crop cycle.
"""
from functools import lru_cache

import dataloader
from models import ricech4model
from models.atomicmass import N_TO_NO3_FACTOR

TAULA6 = "sio2008_taula6_leaching.csv"
DRAINAGE_FACTORS = "sio2008_drainage_factors.csv"
SOIL_SHARES = "hwsd2_leaching_soil_shares.csv"
COLUMNS = ("retained_irrigated_summer_previous", "retained_rainfed_or_winter_previous")
FIRST_RAIN_ROW_MM = 100.0

# Units of the optional template field irrigation_water_nitrate (T18) -> factor to mg NO3-N/l
IRRIGATION_NITRATE_UNITS = {"mg NO3/l": 1.0 / N_TO_NO3_FACTOR, "mg NO3-N/l": 1.0}


def drainage_month(ppt, pet):
    """Precipitation of a month that counts for the drainage season: ppt when ppt > pet, else 0.

    Works on numbers and on numpy arrays (scripts/build_terraclimate_climate.py); NaN stays NaN."""
    return ppt * (ppt > pet) + 0.0 * pet


def drainage_season_precipitation(ppt_by_month, pet_by_month):
    """Sum of the monthly precipitation of the months with precipitation above PET [mm/yr] (decision L77)."""
    return sum(drainage_month(ppt, pet) for ppt, pet in zip(ppt_by_month, pet_by_month))


def _rows(depth_cm, texture):
    """[(rain_mm, (retained per column))] of Taula 6 for a depth and texture, by increasing rain."""
    out = [(float(r["rain_mm"]), tuple(float(r[c]) for c in COLUMNS))
           for r in dataloader.rows(TAULA6) if int(r["depth_cm"]) == int(depth_cm) and r["texture"] == texture]
    if not out:
        raise KeyError("No row of %s for depth %s cm and texture %s" % (TAULA6, depth_cm, texture))
    return sorted(out)


def retained_fractions(depth_cm, texture, rain_mm):
    """Retained fraction of each column of Taula 6, interpolated linearly in the rain (constant above the last row)."""
    rows = _rows(depth_cm, texture)
    if rain_mm <= rows[0][0]:
        return rows[0][1]
    for (r0, v0), (r1, v1) in zip(rows, rows[1:]):
        if rain_mm <= r1:
            w = (rain_mm - r0) / (r1 - r0)
            return tuple(a + w * (b - a) for a, b in zip(v0, v1))
    return rows[-1][1]


def drainage_factor(group):
    """Factor of the note of Taula 6 for a drainage group (well, moderately_well, poorly)."""
    return dataloader.table(DRAINAGE_FACTORS)[group]["factor"]


def leached_fraction(depth_cm, texture, drainage_group, rain_mm):
    """Leached fraction of the residual N for one soil class at the drainage-season rain [mm]."""
    if rain_mm < 0:
        raise ValueError("rain must not be negative, got %r" % rain_mm)
    factor = drainage_factor(drainage_group)
    retained = [min(v * factor, 1.0)
                for v in retained_fractions(depth_cm, texture, max(rain_mm, FIRST_RAIN_ROW_MM))]
    leached = 1.0 - sum(retained) / len(retained)
    if rain_mm < FIRST_RAIN_ROW_MM:
        return leached * rain_mm / FIRST_RAIN_ROW_MM
    return leached


def parse_class(column):
    """(depth_cm, texture, drainage_group) of a column share_d<depth>_<texture>_<drainage group>."""
    depth, texture, group = column[len("share_d"):].split("_", 2)
    return int(depth), texture, group


def weighted_leached_fraction(shares, rain_mm):
    """Leaching coefficient of a dataset: sum of share x leached fraction over the soil classes.

    shares: {(depth_cm, texture, drainage_group): share}."""
    return sum(share * leached_fraction(depth, texture, group, rain_mm)
               for (depth, texture, group), share in shares.items() if share)


def soil_shares(crop, country):
    """{(depth_cm, texture, drainage_group): share} of the crop in the country; row all_crops of the country for a
    crop outside the table (as the other HWSD defaults, decision L63)."""
    table = _soil_share_table()
    row = table.get((crop, country)) or table[("all_crops", country)]
    return dict(row)


@lru_cache(maxsize=None)
def _soil_share_table():
    return {(r["crop"], r["country"]): tuple((parse_class(c), float(v)) for c, v in r.items()
                                             if c.startswith("share_d") and v != "")
            for r in dataloader.rows(SOIL_SHARES)}


def irrigation_water_n(concentration, unit, water_m3_per_ha, irrigated):
    """N applied with the irrigation water [kg N/ha and crop cycle] (template field T18, decision L77).

    All the N of the water: concentration as mg NO3-N/l x water [m3/ha] / 1000. None (N/A) -> 0; 0 when the crop
    is not irrigated."""
    if irrigated != "yes" or concentration is None:
        return 0.0
    if unit not in IRRIGATION_NITRATE_UNITS:
        raise ValueError("irrigation_water_nitrate_unit must be one of %s, got %r"
                         % (", ".join(IRRIGATION_NITRATE_UNITS), unit))
    return concentration * IRRIGATION_NITRATE_UNITS[unit] * water_m3_per_ha / 1000.0



def _crop_type_row(crop):
    return dataloader.table("crop_types.csv", numeric=False)[crop]


def is_perennial(crop):
    """The 30 perennial crops: planting_amortised_over_lifetime = yes in data/crop_types.csv (decision L81)."""
    return _crop_type_row(crop)["planting_amortised_over_lifetime"] == "yes"


def written_method(crop, rice_water_regime):
    """Nitrate written in the dataset and used in the indirect N2O (EF5): "balance" or "sqcb" (decisions L81 DC-1,
    L82 DC-6, L85).

    Flooded crops (column flooded of data/crop_types.csv: rice): "balance" for upland rice (rice_water_regime
    "upland"), "sqcb" when the regime is not given or is any other regime. Perennial crops
    (planting_amortised_over_lifetime = yes): column nitrate_written_method of data/tree_n_requirement.csv (L82,
    DC-6; L85): "balance" for the crops with a sourced tree N requirement (apple, pear, apricot, peach, almond and the
    five citrus crops, L82; banana, coffee arabica and robusta, oil palm, mango, raspberry and blueberry, L85) and for
    the crops with no missing term (asparagus and sugarcane: residues or whole plant already in the N uptake, L28);
    "sqcb" for the other perennial crops (nitrate_written_method = sqcb; column sqcb_reason: evaluated for olive,
    grape, pineapple, cocoa, coconut, tea and cashew, pending for cranberry, pomegranate and mulberry, whose tree N
    requirement is 0 without a source). Annual crops that are not flooded (crop_type annual, flooded no): "balance".

    Reason (DC-1): for the annual crops the balance has a mass constraint that SQCB lacks (in the default datasets the
    SQCB NO3-N exceeds the N surplus in 249 of 1475 and all the N inputs in 44), it falls with the drainage-season rain
    (cold countries: the balance halves, SQCB does not fall), and its zeros are defects of the defaults. DC-6: the
    balance is written where no term of it is missing; olive and grape stay on SQCB (SQCB above the balance surplus in
    only 1 of their 44 default datasets, balance 1.20 x SQCB, above the SALCA vineyard default of 30; grape term
    provisional). L85: the balance is written for the 7 crops of L83 whose default balance has no structural zero
    (with the floor of L84 for banana, coffee and oil palm); pineapple, cocoa, coconut, tea and cashew stay on SQCB
    after evaluation (zeros structural: gross litter term as uptake, litter N not an input, L84).
    Both methods stay computed for every crop
    (NModel.last_balance_nitrate, NModel.last_sqcb_nitrate).
    """
    row = _crop_type_row(crop)
    if row["flooded"] == "yes":
        return "balance" if ricech4model.water_regime(rice_water_regime) == "upland" else "sqcb"
    if row["planting_amortised_over_lifetime"] == "yes":
        methods = dataloader.perennial_nitrate_written_methods()
        if crop not in methods:
            raise ValueError("Perennial crop %r has no row in %s" % (crop, dataloader.TREE_N_REQUIREMENT_TABLE))
        return methods[crop]
    if row["crop_type"] == "annual":
        return "balance"
    raise ValueError("No written nitrate method for crop %r (crop_types.csv: %r)" % (crop, row))


def tree_n_requirement(crop, yield_kg_per_crop_cycle, crop_cycle_per_year):
    """(N requirement of the non-fruit organs [kg N per ha and crop cycle], no_source) of a perennial crop (data/
    tree_n_requirement.csv, decision L81, DC-3): per_t_fruit x yield [t per crop cycle], or per_ha [kg N/(ha yr)] x t
    (t = 1 / crop_cycle_per_year). Gross: all the N the new leaves, wood growth, prunings and roots take from the soil
    in the year, whether or not it returns to the soil. Crops outside the table (annual crops): (0, False). no_source:
    True for the rows with 0 and no source (warning of the caller)."""
    rows = dataloader.tree_n_requirements()
    if crop not in rows:
        return 0.0, False
    basis, value, no_source = rows[crop]
    if basis == "per_t_fruit":
        return value * yield_kg_per_crop_cycle / 1000.0, no_source
    return value / crop_cycle_per_year, no_source
