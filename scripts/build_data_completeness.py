"""Build the data completeness view of the defaults (crop x country x dimension).

For every crop of data/crop_types.csv and every country of the tool (L58) the script runs the model
(ModelsSequence) on the default dataset {crop, country, cultivation_type: open_ground}, every other input at its
default, Master Data seed lookup off as in tests/legacy_model/regression_support.run_case. The pairs whose FAOSTAT
yield is a protected-cultivation yield (L84, defaultMatrixYieldPerCropCycle.is_protected) run as greenhouse_soil. It
then reads, for twelve dimensions, the branch the default generator took on that dataset and writes:

- ``data/data_completeness.csv``: one row per crop, country and dimension (crop, country, cultivation, dimension,
  status, score, detail); reviewed, not signed (use check in data/sources.csv);
- ``docs/data_completeness.html``: a self-contained page (not committed) with every cell: the statuses, the default
  inputs the model used (VALUE_KEYS) and the field emissions it wrote (EMISSION_KEYS) per ha and crop cycle and per
  kg of main product (value / yield of the cycle).

Status scale (score), the same for every dimension:

- ``sourced`` (1.0): value of this crop and country from a documented source;
- ``derived`` (0.8): documented rule applied to sourced values (WFLDB level 1, IFA rate of a crop group, Ludemann +
  IPCC);
- ``fallback`` (0.6): documented value of a wider scope (GLO row, IFA region median, all-crops map);
- ``proxy`` (0.5): documented value of another crop, or a documented rule without data of the crop;
- ``legacy`` (0.4): legacy, undocumented, provisional value;
- ``warning`` (0.2): 0 with a warning at run time (nitrate: a written balance that is negative, DC-4, not a missing
  source);
- ``missing`` (0.0): no default (0 without a warning, or the template must give the value);
- ``n/a``: the dimension does not apply to the crop (excluded from the score).

Score of a cell = mean of the scores of its applicable dimensions.

The status functions call the same functions as the default generators of defaultGeneration.py on the same default
dataset (for example _level2 and MineralNitrogenDefaultGenerator.without_floor for the mineral N), so that the status
names the branch the generator took; the origin tables of the pesticides and of the irrigation water are rebuilt from
the tables their loaders read and checked against the values of the loaders.

Usage:
    python scripts/build_data_completeness.py            # writes the CSV and the page
    python scripts/build_data_completeness.py --check    # rebuilds, writes the page, exits 1 if the CSV differs
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import math
import sys
import warnings
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "legacy_model"))

import config  # noqa: E402
import dataloader  # noqa: E402
from defaultGeneration import (  # noqa: E402
    SEEDLINGS_BASED_CROPS, TREE_BASED_CROPS, MineralNitrogenDefaultGenerator, MineralPhosphorusPotassiumDefaultGenerator,
    _ifa_n_per_kg_crop_median, _ifa_rate, _level2)
from defaultMatrixEvapoTranspiration import EVAPO_TRANSPI_PER_CROP_PER_COUNTRY  # noqa: E402
from defaultMatrixSeed import (  # noqa: E402
    NB_PLANTED_TREES_PER_PARTIAL_CROP_PER_COUNTRY, NB_SEEDLINGS_PER_PARTIAL_CROP_PER_COUNTRY,
    NB_SEEDS_PER_PARTIAL_CROP_PER_COUNTRY, PLANTING_MAPPING, SEED_MAPPING)
from defaultMatrixTotalPesticides import TOTAL_PESTICIDES_PER_CROP_PER_COUNTRY  # noqa: E402
from defaultMatrixYieldPerCropCycle import (  # noqa: E402
    YIELD_BASIS_PER_CROP_PER_COUNTRY, YIELD_PER_CROP_CYCLE_PER_CROP_PER_COUNTRY, is_protected)
from defaultTables import (  # noqa: E402
    IFA_MATCH_LEVEL_PER_CROP_PER_COUNTRY, IFA_MINERAL_FERTILISER_PER_CROP_PER_COUNTRY, IFA_N_CAP_PER_CROP,
    LEGACY_N_UPTAKE_PER_CROP_PER_COUNTRY, LEGUME_CROPS, MINERAL_N_RULE_WITHOUT_IFA_RATE,
    N_UPTAKE_PER_KG_MAIN_PRODUCT_OTHER_CROPS, N_UPTAKE_PER_KG_MAIN_PRODUCT_PER_CROP, ORCHARD_LIFETIME_PER_CROP_PER_COUNTRY,
    PK_PER_KG_MAIN_PRODUCT_PER_CROP, _ifa_best_match)
from models import nitratebalance  # noqa: E402
from modelsSequence import ModelsSequence  # noqa: E402

OUT_CSV = ROOT / "data" / "data_completeness.csv"
OUT_HTML = ROOT / "docs" / "data_completeness.html"
CSV_COLUMNS = ["crop", "country", "cultivation", "dimension", "status", "score", "detail"]

SCORES = {
    "sourced": 1.0,
    "derived": 0.8,
    "fallback": 0.6,
    "proxy": 0.5,
    "legacy": 0.4,
    "warning": 0.2,
    "missing": 0.0,
    "n/a": None,
}

DIMENSIONS = [
    ("yield", "Yield", "default_yield.csv (L23, L24, L84)"),
    ("planting", "Seed / planting material", "default_seed.csv, ecoinvent312_seed_rates.csv, "
                                             "ecoinvent312_planting_rates.csv (L46, L47, L79)"),
    ("n_uptake", "N uptake", "n_uptake_crop_parameters.csv, n_uptake_other_crop_parameters.csv, legacy_n_uptake.csv "
                             "(L28, L32, L41, L55)"),
    ("mineral_n", "Mineral N", "ifa_fubc_rates.csv, n_uptake_*_crop_parameters.csv, tree_n_requirement.csv "
                               "(L28, L33, L34, L37, L53, L57, L82, L84)"),
    ("mineral_pk", "Mineral P and K", "ifa_fubc_rates.csv, pk_crop_parameters.csv (L31, L33, L34)"),
    ("manure", "Manure", "n_uptake_*_crop_parameters.csv, ifa_fubc_rates.csv, FAOSTAT manure shares (L29, L40, L57)"),
    ("pesticides", "Pesticides (total)", "atlas2026_pesticides_country.csv, wfldb2017_pesticides_total_ai.csv, "
                                         "default_pesticides.csv (L43, L48)"),
    ("water", "Irrigation water", "pfister2014_blue_water_country.csv, mialyk2024_national_blue_wf.csv, "
                                  "legacy_irrigation_water_consumption.csv (L44, L56)"),
    ("soil_climate", "Soil, climate, erosivity", "hwsd2_soil.csv and the other SPAM-weighted maps (L60-L64, L68, L77, "
                                                 "L80)"),
    ("nitrate", "Nitrate method", "crop_types.csv, tree_n_requirement.csv, nitratebalance.written_method (L81-L85)"),
    ("md_product", "Master Data 3.12 product", "crop_main_product.csv (L74, L76)"),
    ("orchard_lifetime", "Orchard lifetime", "orchard_lifetime_crop_mapping.csv, ecoinvent312_orchard_lifetime.csv "
                                             "(L50)"),
]

VALUE_KEYS = [
    # (input key, label, unit, source: a dimension key resolved per cell, or a fixed text)
    ("yield_main_product_per_crop_cycle", "Yield", "kg/ha", "yield"),
    ("crop_cycle_per_year", "Crop cycles per year", "-", "default 1 (template field crop_cycle_duration, T4)"),
    ("yield_main_product_dry_content", "Dry matter of the product", "kg/kg", "md_product"),
    ("nitrogen_uptake_by_crop", "N uptake (U)", "kg N/ha", "n_uptake"),
    ("nitrogen_from_mineral_fert", "Mineral N", "kg N/ha", "mineral_n"),
    ("p2O5_from_mineral_fert", "Mineral P2O5", "kg/ha", "mineral_pk"),
    ("k2O_from_mineral_fert", "Mineral K2O", "kg/ha", "mineral_pk"),
    ("total_manureliquid", "Liquid manure", "m3/ha", "manure"),
    ("total_manuresolid", "Solid manure", "kg/ha", "manure"),
    ("nitrogen_from_crop_residues", "Residue N (not in the balance)", "kg N/ha",
     "GRUDAF 2009 ratios / IPCC 2019 Table 11.1a (L28, L41, L80)"),
    ("soil_mineralisation_n", "Soil N mineralisation Mh", "kg N/(ha yr)",
     "salca_mh_soil_climate.csv: SALCA-NO3 on HWSD2 + TerraClimate (L80)"),
    ("pest_total", "Pesticides, total", "g a.i./ha", "pesticides"),
    ("irrigated", "Irrigated", "yes/no", "yes when the irrigation water default is above 0 (L66)"),
    ("water_use_total", "Irrigation water", "m3/ha", "water"),
    ("seed_quantities", "Seed", "kg/ha", "planting"),
    ("nb_seedlings", "Seedlings", "units/ha", "planting"),
    ("nb_planted_trees", "Planted trees", "units/ha", "planting"),
    ("orchard_lifetime", "Orchard lifetime", "years", "orchard_lifetime"),
    ("clay_content", "Clay", "kg/kg", "soil_climate"),
    ("organic_carbon_content", "Soil organic carbon", "kg C/kg", "soil_climate"),
    ("soil_with_ph_under_or_7", "Share of soils with pH <= 7", "-", "soil_climate"),
    ("soil_erodibility_factor", "Erodibility K", "t h/(MJ mm)", "soil_climate"),
    ("rainfall_erosivity", "Erosivity R", "MJ mm/(ha h yr)", "gloreda2023_rainfall_erosivity.csv: GloREDa 2023 (L60)"),
    ("crop_factor", "Cover factor C", "-", "borrelli2017_crop_group_c_factors.csv (L59)"),
    ("support_practice_factor", "Support practice factor P", "-",
     "ah537_p_factors.csv / Panagos 2015b in the EU (L59, L62)"),
    ("average_annual_precipitation", "Annual precipitation", "mm", "terraclimate1991_2020_climate.csv (L61)"),
    ("drainage_season_precipitation", "Drainage-season precipitation", "mm",
     "terraclimate1991_2020_climate.csv: months with precipitation above PET (L77)"),
    ("wet_climate_share", "Wet climate share (N2O)", "-",
     "ipcc_climate_wet_share.csv: CRU TS 4.10 with the IPCC 2019 rule (L64)"),
    ("mediterranean_climate_share", "Mediterranean share (PM)", "-",
     "koppen_mediterranean_share.csv: Beck et al. 2023 (L68)"),
    ("yearly_precipitation_as_snow", "Precipitation as snow", "-", "wfldb2017_agr_system_parameters.csv (L22)"),
    ("land_use_category", "Land use category (P)", "-",
     "defaultTables.py LAND_USE_CATEGORY_PER_CROP: Prasuhn 2006 classes (L19)"),
    ("luc_from_forest_or_grassland", "LUC share", "-", "luc_blonk_*_expansion.csv: Blonk direct LUC tool 2016 (L16)"),
]

EMISSION_KEYS = [
    ("ammonia_total", "NH3 to air", "kg"),
    ("N2o_air", "N2O to air", "kg"),
    ("Nox_as_n2o_air", "NOx to air", "kg"),
    ("nitrate_to_groundwater", "Nitrate to groundwater", "kg"),
    ("nitrate_to_surfacewater", "Nitrate to surface water", "kg"),
    ("PO4_groundwater", "Phosphate to groundwater", "kg"),
    ("PO4_surfacewater", "Phosphate to surface water", "kg"),
    ("P_surfacewater_erosion", "P with erosion", "kg"),
    ("ch4_rice_air", "CH4 (flooded rice)", "kg"),
    ("CO2_from_fertilisers", "CO2, fossil (urea, lime)", "kg"),
    ("CO2_from_yield", "CO2 uptake in the product", "kg"),
    ("pm2_5_field_operations_air", "PM2.5", "kg"),
    ("pm2_5_to_10_field_operations_air", "PM2.5-10", "kg"),
    ("heavymetal_to_soil_cd", "Cd to soil", "kg"),
    ("heavymetal_to_soil_cu", "Cu to soil", "kg"),
    ("heavymetal_to_soil_zn", "Zn to soil", "kg"),
    ("ecoinvent_water_to_air", "Water to air", "m3"),
]

NEGATIVE_BALANCE_WARNING = "the nitrogen balance is negative"


def _fmt(v):
    if isinstance(v, dict):
        return ", ".join(f"{k} {_fmt(x)}" for k, x in v.items()) or "0"
    if isinstance(v, bool):
        return "yes" if v else "no"
    if isinstance(v, float):
        return f"{v:.4g}" if abs(v) < 1 else f"{v:,.1f}".replace(",", " ")
    if hasattr(v, "name"):  # enum members
        return v.name
    return str(v)


def _num(v):
    """Number for a detail text: 1 decimal, no exponent."""
    return f"{v:.1f}"


# --- origin tables ---------------------------------------------------------------------------------------------------

class Context:
    """Tables read once: the rows the details quote and the origin of the values of the default tables whose loaders
    keep no origin (pesticides, irrigation water, IFA scope)."""

    def __init__(self):
        self.crop_types = {r["crop"]: r for r in dataloader.rows("crop_types.csv")}
        self.yield_rows = {(r["crop"], r["country"]): r for r in dataloader.rows("default_yield.csv")}
        self.seed_rows = {(r["crop"], r["country"]): r for r in dataloader.rows("default_seed.csv")}
        self.mappings = {SEED_MAPPING: {r["crop"]: r for r in dataloader.rows(SEED_MAPPING)},
                         PLANTING_MAPPING: {r["crop"]: r for r in dataloader.rows(PLANTING_MAPPING)}}
        self.planting_rates = {SEED_MAPPING: dataloader.rows("ecoinvent312_seed_rates.csv"),
                               PLANTING_MAPPING: dataloader.rows("ecoinvent312_planting_rates.csv")}
        self.n_other = {r["crop"]: r for r in dataloader.rows("n_uptake_other_crop_parameters.csv")}
        self.n_wfldb = {r["crop"]: r for r in dataloader.rows("n_uptake_crop_parameters.csv")}
        self.tree = {r["crop"]: r for r in dataloader.rows("tree_n_requirement.csv")}
        self.main_product = {r["crop"]: r for r in dataloader.rows("crop_main_product.csv")}
        self.orchard = {r["crop"]: r for r in dataloader.rows("orchard_lifetime_crop_mapping.csv")}
        self.soil = {(r["crop"], r["country"]): r for r in dataloader.rows("hwsd2_soil.csv")}
        # IFA, as defaultTables._n_uptake_per_kg_main_product... _ifa_mineral_fertiliser builds it
        self.ifa_mapping = {(r["fubc_crop"], crop): r["match"]
                            for r in dataloader.rows("ifa_fubc_crop_mapping.csv") for crop in r["crops"].split()}
        self.ifa_by_country = defaultdict(list)
        for r in dataloader.rows("ifa_fubc_rates.csv"):
            self.ifa_by_country[r["fubc_country"]].append(r)
        self.ifa_country = {r["country"]: r for r in dataloader.rows("ifa_fubc_country_mapping.csv")}
        self.pesticides = _pesticide_origins()
        self.water = _water_origins()


def _pesticide_origins():
    """{crop: {country: (status, detail)}} of TOTAL_PESTICIDES_PER_CROP_PER_COUNTRY, rebuilt from the tables that
    defaultMatrixTotalPesticides reads, in the same order (legacy table, WFLDB 2017, atlas; the atlas wins, WFLDB
    fills the countries without an atlas value or with review use fallback, the legacy rows only for crops neither
    covers); each value is checked against the loader's table."""
    origins = defaultdict(dict)
    values = defaultdict(dict)
    for row in dataloader.rows("default_pesticides.csv"):
        origins[row["crop"]][row["country"]] = ("legacy", "default_pesticides.csv, legacy GD_crop Pesticides_L1")
        values[row["crop"]][row["country"]] = float(row["pesticides_g_per_ha"])
    datasets = {row["wfldb_dataset_code"]: row for row in dataloader.rows("wfldb2017_pesticides_total_ai.csv")}
    wfldb, wfldb_values, direct = defaultdict(dict), defaultdict(dict), defaultdict(list)
    for use in ("direct", "other_grade"):
        for row in dataloader.rows("wfldb2017_pesticides_crop_mapping.csv"):
            if row["use"] != use:
                continue
            dataset = datasets[row["wfldb_dataset_code"]]
            grams = float(dataset["total_ai_kg_per_ha"]) * 1000.0
            if dataset["country"] in wfldb[row["crop"]]:
                continue
            if use == "direct":
                wfldb[row["crop"]][dataset["country"]] = (
                    "sourced", "WFLDB 2017 dataset %s (L43)" % dataset["wfldb_dataset_code"])
                direct[row["crop"]].append(grams)
            else:
                wfldb[row["crop"]][dataset["country"]] = (
                    "proxy", "WFLDB 2017 dataset %s of another grade of the crop (L43)" % dataset["wfldb_dataset_code"])
            wfldb_values[row["crop"]][dataset["country"]] = grams
    for crop in wfldb:
        wfldb[crop]["GLO"] = ("fallback", "GLO = mean of the %d WFLDB 2017 direct datasets of the crop (L43)"
                              % len(direct[crop]))
        wfldb_values[crop]["GLO"] = sum(direct[crop]) / len(direct[crop])
    atlas = defaultdict(dict)
    for row in dataloader.rows("atlas2026_pesticides_country.csv"):
        atlas[row["faostat_item_code"]][row["country"]] = row
    review = {(r["atlas_crop"], r["country"]): r["use"] for r in dataloader.rows("atlas2026_pesticides_review.csv")}
    atlas_crops = set()
    for item in dataloader.rows("faostat_crop_item_mapping.csv"):
        crop = item["crop"]
        if item["faostat_item_code"] not in atlas:
            continue
        atlas_crops.add(crop)
        table, table_values = {}, {}
        for country, row in atlas[item["faostat_item_code"]].items():
            if review.get((row["atlas_crop"], country), "atlas") != "atlas":
                continue
            grams = float(row["kg_ai_per_ha"]) * 1000.0
            if country == "GLO":
                table[country] = ("fallback", "Global atlas %s, GLO = all countries / FAOSTAT World area (L48)"
                                  % row["atlas_crop"])
            else:
                table[country] = ("sourced", "Global atlas %s, %s a.i. (L48)"
                                  % (row["atlas_crop"], row["n_active_ingredients"]))
            table_values[country] = grams
        for country, origin in wfldb.get(crop, {}).items():
            if country != "GLO" and country not in table:
                table[country] = origin
                table_values[country] = wfldb_values[crop][country]
        origins[crop], values[crop] = table, table_values
    for crop in wfldb:
        if crop not in atlas_crops:
            origins[crop], values[crop] = wfldb[crop], wfldb_values[crop]
    for crop, table in TOTAL_PESTICIDES_PER_CROP_PER_COUNTRY.items():
        for country, grams in table.items():
            if not math.isclose(values[crop].get(country, math.nan), grams, rel_tol=1e-12):
                raise ValueError("pesticide origin of %s %s does not match defaultMatrixTotalPesticides" % (crop, country))
    return origins


def _water_origins():
    """{crop: (use, label)} of EVAPO_TRANSPI_PER_CROP_PER_COUNTRY (defaultMatrixEvapoTranspiration): use of
    pfister2014_crop_mapping.csv (direct, proxy, mialyk, legacy)."""
    mialyk = {r["crop"]: r for r in dataloader.rows("mialyk2024_crop_mapping.csv")}
    out = {}
    for row in dataloader.rows("pfister2014_crop_mapping.csv"):
        if row["use"] == "mialyk":
            out[row["crop"]] = ("mialyk", "Mialyk et al. 2024 %s, 2010-2019 (L56)" % mialyk[row["crop"]]["mialyk_crop_name"])
        elif row["use"] == "legacy":
            out[row["crop"]] = ("legacy", "legacy_irrigation_water_consumption.csv (L55, L56)")
        else:
            out[row["crop"]] = (row["use"], "Pfister and Bayer 2014 %s, expected value (L44)" % row["pfister_crop"])
    return out


# --- dimensions ------------------------------------------------------------------------------------------------------

def d_yield(ctx, crop, country, d, notes):
    table = YIELD_PER_CROP_CYCLE_PER_CROP_PER_COUNTRY.get(crop)
    if table is None:
        return "missing", "crop not in default_yield.csv; give the yield in the template"
    key = country if country in table else "GLO"
    value = table[key]
    if value == 0:
        return "missing", "no default yield (default_yield.csv, %s row 0: no FAOSTAT item); give it in the template" % key
    if key == "GLO":
        return "fallback", "FAOSTAT World %s kg/ha (no FAOSTAT yield of the crop in %s)" % (_num(value), country)
    row = ctx.yield_rows[(crop, key)]
    basis = ", protected cultivation (greenhouse datasets only, L84)" \
        if YIELD_BASIS_PER_CROP_PER_COUNTRY[crop][key] == "protected" else ""
    if int(row["n_years"]) < 4:
        return "derived", "FAOSTAT %s, %s of 4 years, %s kg/ha%s" % (row["years"], row["n_years"], _num(value), basis)
    return "sourced", "FAOSTAT %s, %s kg/ha%s" % (row["years"], _num(value), basis)


def _planting_field(crop):
    """Template field, table and mapping of the sowing default of the crop (SeedQuantitiesDefaultGenerator)."""
    if crop in TREE_BASED_CROPS:
        return "nb_planted_trees", NB_PLANTED_TREES_PER_PARTIAL_CROP_PER_COUNTRY, PLANTING_MAPPING
    if crop in SEEDLINGS_BASED_CROPS:
        return "nb_seedlings", NB_SEEDLINGS_PER_PARTIAL_CROP_PER_COUNTRY, PLANTING_MAPPING
    return "seeds", NB_SEEDS_PER_PARTIAL_CROP_PER_COUNTRY, SEED_MAPPING


def d_planting(ctx, crop, country, d, notes):
    """SowingDefaultGenerator / PlantingDefaultGenerator: country value, else GLO; legacy crops with a warning."""
    field, table, mapping = _planting_field(crop)
    if crop not in table:
        return "missing", "%s: crop in no table of %s; give it in the template" % (field, mapping)
    row = ctx.mappings[mapping].get(crop, {})
    use = row.get("use")
    values = table[crop]
    if use == "legacy":
        value = values.get(country, values.get("GLO", 0.0))
        if value == 0:
            return "warning", "%s = 0 without source (legacy, warning at run time, L79)" % field
        return "legacy", "%s = %g without source (legacy GD_crop, warning at run time, L79)" % (field, value)
    key = country if country in values else "GLO"
    value = values[key]
    if use == "sua_tcf":
        seed = ctx.seed_rows.get((crop, key), {})
        if key == "GLO" or seed.get("source") == "glo":
            return "fallback", "seed %s kg/ha: GLO rate of default_seed.csv (%s; L46)" % (
                _num(value), seed.get("note") or "no rate of the country")
        label = {"faostat_sua": "FAOSTAT SUA seed / area harvested", "fao_tcf": "FAO Technical Conversion Factors"}
        return "sourced", "seed %s kg/ha, %s (L46)" % (_num(value), label[seed["source"]])
    activities = set(row["ecoinvent_activities"].split("|"))
    excluded = set(row["excluded_geographies"].split("|")) - {""}
    quantity = row.get("quantity") or "seed_kg_per_ha_and_crop_cycle"
    if key == "GLO":
        geographies = sorted({r["geography"] for r in ctx.planting_rates[mapping]
                              if r["activity_name"] in activities and r["geography"] not in excluded})
        scope = "RoW" if "RoW" in geographies else "mean of %s" % ", ".join(geographies)
        status = "proxy" if use == "proxy" else "fallback"
        return status, "%s %s (%s): no ecoinvent 3.12 dataset of %s, GLO = %s%s" % (
            field, _fmt(value), quantity, country, scope, ", datasets of a proxy crop" if use == "proxy" else "")
    geographies = sorted({r["geography"] for r in ctx.planting_rates[mapping]
                          if r["activity_name"] in activities and r["geography"] not in excluded
                          and r["geography"].split("-")[0] == country})
    if use == "proxy":
        return "proxy", "%s %s (%s): ecoinvent 3.12 datasets of a proxy crop in %s" % (
            field, _fmt(value), quantity, ", ".join(geographies))
    return "sourced", "%s %s (%s): ecoinvent 3.12 datasets of %s" % (field, _fmt(value), quantity, ", ".join(geographies))


def d_n_uptake(ctx, crop, country, d, notes):
    """NitrogenUptakeGenerator."""
    legume = "; legume: %g of it from the soil (L30)" % dataloader.param("legume_uptake_share") \
        if crop in LEGUME_CROPS else ""
    if crop in N_UPTAKE_PER_KG_MAIN_PRODUCT_PER_CROP:
        row = ctx.n_wfldb[crop]
        trees = " + N of the tree residues (L32)" if row["tree_residues"] else ""
        return "derived", "WFLDB 2017 %s: N per kg of main product incl. residues x yield%s (L28)%s" % (
            row["wfldb_crop"], trees, legume)
    if crop in N_UPTAKE_PER_KG_MAIN_PRODUCT_OTHER_CROPS:
        row = ctx.n_other[crop]
        source = ("Ludemann et al. 2023 %s" % row["ludemann_item"]) if row["ludemann_item"] \
            else "GRUDAF 2009 %s" % row["grudaf_crop"]
        residues = ", IPCC 2019 residues of %s" % row["ipcc_residue_crop"] if row["ipcc_residue_crop"] else ""
        return "derived", "%s%s x yield (L41)%s" % (source, residues, legume)
    if crop in LEGACY_N_UPTAKE_PER_CROP_PER_COUNTRY:
        table = LEGACY_N_UPTAKE_PER_CROP_PER_COUNTRY[crop]
        key = country if country in table else "GLO"
        return "legacy", "legacy_n_uptake.csv, %s row %s kg N/ha (L55)" % (key, _num(table[key]))
    return "missing", "no N uptake coefficients"


def _ifa_branch(ctx, crop, country, nutrient):
    """(status, text) of the IFA rate the level 2 default used: the country's own FUBC rate (exact match: sourced;
    subgroup or group: derived) or the median of its IFA region (fallback), as defaultTables._ifa_mineral_fertiliser
    chose it."""
    unit = {"n": "N", "p2o5": "P2O5", "k2o": "K2O"}[nutrient]
    rate = _ifa_rate(crop, country, nutrient)
    country_row = ctx.ifa_country[country]
    level, matched = _ifa_best_match(ctx.ifa_by_country.get(country_row["fubc_country"], []), crop, ctx.ifa_mapping)
    if level:
        fubc_crops = "/".join(sorted({r["fubc_crop"] for r in matched}))
        status = "sourced" if level == "exact" else "derived"
        text = "IFA FUBC %s %s (%s) %s kg %s/ha" % (country_row["fubc_country"], fubc_crops, level, _num(rate), unit)
    else:
        level = IFA_MATCH_LEVEL_PER_CROP_PER_COUNTRY[crop][country]
        status = "fallback"
        text = "IFA region %s median (%s match) %s kg %s/ha (L37)" % (country_row["region_ifa"], level, _num(rate), unit)
    raw = IFA_MINERAL_FERTILISER_PER_CROP_PER_COUNTRY[crop][country][nutrient]
    if nutrient == "n" and IFA_N_CAP_PER_CROP.get(crop) == "exact_crop_median" and rate < raw:
        text += ", capped from %s at the median of the exact matches (L84)" % _num(raw)
    return status, text


def _without_ifa_rate(crop, country, what):
    """(status, text) of MineralNitrogenDefaultGenerator.without_ifa_rate (decision L57)."""
    rule = MINERAL_N_RULE_WITHOUT_IFA_RATE.get(crop)
    if rule == "n_uptake":
        return "derived", "no IFA rate for %s: %s from the WFLDB level 1 split of the N uptake of L41 (L57)" % (
            country, what)
    if rule == "ifa_crop_median" and _ifa_n_per_kg_crop_median(crop) is not None:
        return "proxy", "no IFA rate for %s: %s from the median IFA N per kg of default yield of the crop in other " \
                        "countries (L57)" % (country, what)
    return "missing", "no IFA rate of the crop and no rule: %s 0 (L55, L57)" % what


def d_mineral_n(ctx, crop, country, d, notes):
    """MineralNitrogenDefaultGenerator: level 2 (IFA), else level 1 (WFLDB crops), else without_ifa_rate (L57); the
    floor of DC-7 in the detail when it raised the value."""
    level2 = _level2(d, "n", *MineralNitrogenDefaultGenerator.need(d))
    if level2 is not None:
        status, text = _ifa_branch(ctx, crop, country, "n")
        text = "level 2 (L33, L34): " + text
    elif crop in N_UPTAKE_PER_KG_MAIN_PRODUCT_PER_CROP:
        status, text = "derived", "level 1: %g x N uptake, no IFA rate for %s (WFLDB Guidelines 3.6.2, L28)" % (
            dataloader.param("mineral_n_share_of_n_uptake"), country)
    else:
        status, text = _without_ifa_rate(crop, country, "mineral N")
    floor = MineralNitrogenDefaultGenerator.floor(d)
    without = MineralNitrogenDefaultGenerator.without_floor(d)
    if floor is not None and floor > without:
        text += "; mineral_n_floor = yes: raised from %s to %s kg N (N uptake + tree N requirement, DC-7, L82, L84)" % (
            _num(without), _num(floor))
    return status, text


def d_mineral_pk(ctx, crop, country, d, notes):
    """MineralPhosphorusPotassiumDefaultGenerator for P2O5 and K2O; the lower status of the two."""
    results = []
    for nutrient, label in (("p2o5", "P2O5"), ("k2o", "K2O")):
        need, manure = MineralPhosphorusPotassiumDefaultGenerator.balance(d, nutrient)
        if _level2(d, nutrient, need, manure) is not None:
            status, text = _ifa_branch(ctx, crop, country, nutrient)
            text = "level 2 (L33, L34): " + text
        elif crop in PK_PER_KG_MAIN_PRODUCT_PER_CROP:
            status, text = "derived", "level 1: %s taken off with the product - manure %s (L31)" % (label, label)
        else:
            status, text = "missing", "no IFA rate and no content of the product: %s 0" % label
        results.append((status, text))
    status = min((s for s, _ in results), key=lambda s: SCORES[s])
    return status, "; ".join(t for _, t in results)


def d_manure(ctx, crop, country, d, notes):
    """ManureDefaultGenerator.organic_n: WFLDB crops from the N uptake (L29); other crops from the level 2 mineral N
    (L40), else from the mineral N of L57."""
    split = "liquid and solid split with the FAOSTAT country shares"
    share = dataloader.param("mineral_n_share_of_n_uptake")
    if crop in N_UPTAKE_PER_KG_MAIN_PRODUCT_PER_CROP:
        return "derived", "available N = %g x N uptake (WFLDB Guidelines 3.6.2, L29), %s" % (round(1 - share, 6), split)
    if _level2(d, "n", *MineralNitrogenDefaultGenerator.need(d)) is not None:
        return "derived", "available N = %g/%g x level 2 mineral N (IFA rate, L40), %s" % (
            round(1 - share, 6), share, split)
    status, text = _without_ifa_rate(crop, country, "manure")
    return status, text + ", " + split if status != "missing" else text


def d_pesticides(ctx, crop, country, d, notes):
    """pest_total: CropCountryMatrixLookupDefaultGenerator(TOTAL_PESTICIDES_PER_CROP_PER_COUNTRY)."""
    table = TOTAL_PESTICIDES_PER_CROP_PER_COUNTRY.get(crop)
    if table is None:
        return "missing", "crop in no pesticide table"
    key = country if country in table else "GLO"
    status, text = ctx.pesticides[crop][key]
    if key == "GLO" and status == "legacy":
        text += ", GLO row"
    return status, "%s g a.i./ha: %s" % (_num(table[key]), text)


def d_water(ctx, crop, country, d, notes):
    """water_use_total = irrigation water consumption of EVAPO_TRANSPI_PER_CROP_PER_COUNTRY (country, else GLO) /
    irrigation efficiency x yield."""
    table = EVAPO_TRANSPI_PER_CROP_PER_COUNTRY.get(crop)
    if table is None:
        return "missing", "crop not in pfister2014_crop_mapping.csv"
    use, text = ctx.water[crop]
    key = country if country in table else "GLO"
    value = "%s m3/t: " % _num(table[key])
    if use == "legacy":
        return "legacy", value + text + ("" if key == country else ", GLO row")
    if use == "proxy":
        return "proxy", value + text + " of a proxy crop" + ("" if key == country else ", GLO")
    if key == "GLO":
        return "fallback", value + text + ", GLO (no value of %s)" % country
    return "sourced", value + text


def d_soil(ctx, crop, country, d, notes):
    """CropCountryMapDefaultGenerator on the maps averaged over the SPAM 2020 area of the crop (hwsd2_soil.csv and
    the other maps built with scripts/spam_grid.py, same weights): the crop's row, weighted with the SPAM area of the
    crop, or with the area of all crops where the crop has no SPAM area in the country (column weights); the row
    all_crops for a crop outside the table. No coverage threshold is applied by the builders or the loader."""
    row = ctx.soil.get((crop, country))
    if row is None:
        return "fallback", "crop not in hwsd2_soil.csv: all-crops map of %s" % country
    coverage = "coverage %.2f" % float(row["coverage"])
    if row["weights"] == "all_crops":
        return "fallback", "no SPAM 2020 area of the crop in %s: weighted with all crops (%s)" % (country, coverage)
    return "sourced", "HWSD v2.0, TerraClimate, GloREDa over the SPAM 2020 area of %s (%s)" % (row["weights"], coverage)


def d_nitrate(ctx, crop, country, d, notes):
    """nitratebalance.written_method; a written balance that is negative gives 0 with a warning (L81, DC-4)."""
    method = nitratebalance.written_method(crop, d["rice_water_regime"])
    crop_type = ctx.crop_types[crop]
    tree = ctx.tree.get(crop)
    if method == "sqcb":
        if crop_type["flooded"] == "yes":
            return "proxy", "SQCB regression written (flooded rice, L81 DC-1)"
        if tree["sqcb_reason"] == "evaluated":
            return "proxy", "SQCB written, kept after evaluation of the balance (sqcb_reason evaluated, L83, L85)"
        return "legacy", "SQCB written, tree N requirement pending (sqcb_reason %s, L83, L85)" % tree["sqcb_reason"]
    negative = [n for n in notes if NEGATIVE_BALANCE_WARNING in n]
    if negative:
        return "warning", "nitrogen balance written: " + negative[0]
    if crop_type["planting_amortised_over_lifetime"] == "yes":
        tree_n, _ = nitratebalance.tree_n_requirement(crop, d["yield_main_product_per_crop_cycle"],
                                                      d["crop_cycle_per_year"])
        return "sourced", "nitrogen balance written, tree N requirement %s kg N (%s %s; L82, L85)" % (
            _num(tree_n), tree["tree_n_requirement"], tree["unit"])
    return "sourced", "nitrogen balance written (%s crop, L81 DC-1)" % crop_type["crop_type"]


def d_md_product(ctx, crop, country, d, notes):
    """MainProductPropertyGenerator: Master Data 3.12 product, else the legacy tables with a warning (L76)."""
    row = ctx.main_product.get(crop)
    if row is None:
        return "missing", "crop not in crop_main_product.csv"
    if not row["md312_product"]:
        return "legacy", "no Master Data 3.12 product (%s, L76): dry matter and carbon content from the legacy " \
                         "tables, warning at run time" % row["status"]
    return "sourced", "%s (Master Data 3.12, %s)" % (row["md312_product"], row["status"])


def d_orchard(ctx, crop, country, d, notes):
    """OrchardLifetimeDefaultGenerator: read only for the crops with planting_amortised_over_lifetime = yes (L51)."""
    if ctx.crop_types[crop]["planting_amortised_over_lifetime"] != "yes":
        return "n/a", ""
    table = ORCHARD_LIFETIME_PER_CROP_PER_COUNTRY.get(crop)
    if table is None:
        return "missing", "crop not in orchard_lifetime_crop_mapping.csv"
    row = ctx.orchard[crop]
    key = country if country in table else "GLO"
    years = "%g years" % table[key]
    if row["use"] == "legacy":
        return "legacy", "%s for all countries (legacy, L50)" % years
    if row["use"] == "fc":
        return "fallback", "%s for all countries, value of FC (L50)" % years
    proxy = row["use"] == "proxy"
    if key == country:
        return ("proxy" if proxy else "sourced"), "%s: ecoinvent 3.12 datasets of %s%s" % (
            years, country, " of a proxy crop" if proxy else "")
    return ("proxy" if proxy else "fallback"), "%s: GLO, no ecoinvent 3.12 dataset of %s%s" % (
        years, country, " (proxy crop)" if proxy else "")


#: dimensions whose default is proportional to the yield, with the inputs that carry it: without a default yield (0)
#: their default is 0 whatever the branch, so the status is missing (the branch stays in the detail)
YIELD_DRIVEN = {
    "n_uptake": ("nitrogen_uptake_by_crop",),
    "mineral_n": ("nitrogen_from_mineral_fert",),
    "mineral_pk": ("p2O5_from_mineral_fert", "k2O_from_mineral_fert"),
    "manure": ("total_manureliquid", "total_manuresolid"),
    "water": ("water_use_total",),
}


def without_yield(dims, d):
    """Set the yield-driven dimensions to missing when the yield of the dataset is 0 and their inputs are all 0."""
    if d["yield_main_product_per_crop_cycle"] != 0:
        return
    for key, inputs in YIELD_DRIVEN.items():
        if dims[key]["status"] != "missing" and all(d[name] == 0 for name in inputs):
            dims[key] = {"status": "missing", "score": SCORES["missing"],
                         "detail": "0: no default yield; " + dims[key]["detail"]}


FUNCTIONS = {
    "yield": d_yield,
    "planting": d_planting,
    "n_uptake": d_n_uptake,
    "mineral_n": d_mineral_n,
    "mineral_pk": d_mineral_pk,
    "manure": d_manure,
    "pesticides": d_pesticides,
    "water": d_water,
    "soil_climate": d_soil,
    "nitrate": d_nitrate,
    "md_product": d_md_product,
    "orchard_lifetime": d_orchard,
}


# --- build -----------------------------------------------------------------------------------------------------------

#: planting inputs of the Inputs tab -> sowing field of _planting_field: "Seed" only for the sown crops,
#: "Seedlings" only for SEEDLINGS_BASED_CROPS, "Planted trees" only for TREE_BASED_CROPS (for a tree or seedling crop
#: seed_quantities holds the planting quantity, not kg of seed)
PLANTING_INPUTS = {"seed_quantities": "seeds", "nb_seedlings": "nb_seedlings", "nb_planted_trees": "nb_planted_trees"}


def run_default_dataset(crop, country):
    """(inputs used, emissions {key: [per ha, per kg]}, error, warnings, cultivation type, default values) of the
    default dataset of a crop and country."""
    original = config.master_data_path
    config.master_data_path = lambda: None
    cultivation = "greenhouse_soil" if is_protected(crop, country) else "open_ground"
    values, emissions, error, notes, defaults = {}, {}, "", [], None
    try:
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            sequence = ModelsSequence({"crop": crop, "country": country, "cultivation_type": cultivation})
            defaults = sequence.allInputs
            output = sequence.executeSequence()
            for key, label, unit, source in VALUE_KEYS:
                if key in PLANTING_INPUTS and PLANTING_INPUTS[key] != _planting_field(crop)[0]:
                    continue  # one planting row per crop: seeds, seedlings or trees (TREE/SEEDLINGS_BASED_CROPS)
                try:
                    values[key] = _fmt(defaults[key])
                except KeyError:  # the input does not apply to the crop (no planting, no orchard)
                    pass
            yield_ = float(output["yield_main_product_per_crop_cycle"])
            for key, label, unit in EMISSION_KEYS:
                if key in output and isinstance(output[key], (int, float)):
                    per_ha = float(output[key])
                    emissions[key] = [per_ha, per_ha / yield_ if yield_ > 0 else None]
            emissions["_yield"] = yield_
        notes = sorted({str(w.message) for w in caught})
    except Exception as e:  # noqa: BLE001 - report, do not stop the build
        error = f"{type(e).__name__}: {e}"[:300]
    finally:
        config.master_data_path = original
    return values, emissions, error, notes, cultivation, defaults


def build(crops=None, countries=None):
    """(rows of the CSV, {(crop, country): cell}) for the crops and countries given (default: all)."""
    ctx = Context()
    crops = sorted(ctx.crop_types) if crops is None else crops
    if countries is None:
        countries = sorted(r["country"] for r in dataloader.rows("faostat_country_mapping.csv") if r["country"] != "GLO")
    rows, cells = [], {}
    for crop in crops:
        for country in countries:
            values, emissions, error, notes, cultivation, defaults = run_default_dataset(crop, country)
            dims = {}
            original = config.master_data_path
            config.master_data_path = lambda: None
            try:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    for key, label, table in DIMENSIONS:
                        status, detail = FUNCTIONS[key](ctx, crop, country, defaults, notes)
                        dims[key] = {"status": status, "score": SCORES[status], "detail": detail}
                    without_yield(dims, defaults)
            finally:
                config.master_data_path = original
            for key, label, table in DIMENSIONS:
                score = dims[key]["score"]
                rows.append({"crop": crop, "country": country, "cultivation": cultivation, "dimension": key,
                             "status": dims[key]["status"], "score": "" if score is None else score,
                             "detail": dims[key]["detail"]})
            scores = [x["score"] for x in dims.values() if x["score"] is not None]
            cells[(crop, country)] = {"score": round(sum(scores) / len(scores), 3), "dims": dims,
                                      "cultivation": cultivation, "values": values, "emissions": emissions,
                                      "error": error, "notes": notes}
    return rows, cells, crops, countries, ctx


def csv_text(rows):
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=CSV_COLUMNS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue()


def country_names():
    """{tool country code: short name}: faostat_area of faostat_country_mapping.csv before ";" and " (" (China;
    mainland -> China, Netherlands (Kingdom of the) -> Netherlands)."""
    return {row["country"]: row["faostat_area"].split(";")[0].split(" (")[0]
            for row in dataloader.rows("faostat_country_mapping.csv")}


def html_text(cells, crops, countries, ctx):
    payload = {
        "crops": [{"crop": c, "type": ctx.crop_types[c]["crop_type"], "flooded": ctx.crop_types[c]["flooded"]}
                  for c in crops],
        "countries": countries,
        "country_names": country_names(),
        "dimensions": [{"key": k, "label": l, "table": t} for k, l, t in DIMENSIONS],
        "value_keys": [{"key": k, "label": l, "unit": u, "source": src} for k, l, u, src in VALUE_KEYS],
        "emission_keys": [{"key": k, "label": l, "unit": u} for k, l, u in EMISSION_KEYS],
        "scores": {k: v for k, v in SCORES.items() if v is not None},
        "cells": {f"{c}|{g}": v for (c, g), v in cells.items()},
    }
    return HTML.replace("__DATA__", json.dumps(payload, separators=(",", ":")))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--check", action="store_true",
                        help="do not write the CSV; exit 1 when the rebuilt CSV differs from the committed one")
    parser.add_argument("--csv", type=Path, default=OUT_CSV, help="CSV path (default data/data_completeness.csv)")
    parser.add_argument("--html", type=Path, default=OUT_HTML, help="page path (default docs/data_completeness.html)")
    args = parser.parse_args(argv)
    rows, cells, crops, countries, ctx = build()
    text = csv_text(rows)
    args.html.parent.mkdir(parents=True, exist_ok=True)
    args.html.write_text(html_text(cells, crops, countries, ctx), encoding="utf-8", newline="\n")
    mean = sum(v["score"] for v in cells.values()) / len(cells)
    errors = sum(1 for v in cells.values() if v["error"])
    print(f"{len(crops)} crops x {len(countries)} countries = {len(cells)} cells, mean score {mean:.3f}, "
          f"{errors} errors; page {args.html}")
    if args.check:
        committed = args.csv.read_text(encoding="utf-8") if args.csv.is_file() else ""
        if committed == text:
            print(f"{args.csv.name} is up to date ({len(rows)} rows)")
            return 0
        old = set(committed.splitlines()[1:])
        new = set(text.splitlines()[1:])
        print(f"{args.csv.name} differs from the rebuilt view: {len(old - new)} rows removed, {len(new - old)} added; "
              f"run python scripts/build_data_completeness.py and commit the CSV")
        for line in sorted(old - new)[:40]:
            print("-", line)
        for line in sorted(new - old)[:40]:
            print("+", line)
        return 1
    args.csv.write_text(text, encoding="utf-8", newline="\n")
    print(f"wrote {args.csv} ({len(rows)} rows)")
    return 0


HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>AgriToolV.1 - data completeness of the defaults</title>
<style>
  :root { --bg:#fff; --fg:#1d1d1f; --muted:#6e6e73; --line:#e5e5ea; --panel:#f5f5f7; }
  * { box-sizing:border-box; }
  body { margin:0; font:13px/1.4 -apple-system, "Segoe UI", Helvetica, Arial, sans-serif; color:var(--fg); background:var(--bg); }
  header { padding:14px 20px 8px; border-bottom:1px solid var(--line); display:flex; flex-wrap:wrap; gap:10px 24px; align-items:center; }
  header h1 { font-size:16px; margin:0 12px 0 0; font-weight:600; }
  header label { color:var(--muted); }
  select, input { font:inherit; padding:3px 6px; border:1px solid var(--line); border-radius:5px; background:#fff; }
  .legend { display:flex; gap:10px; flex-wrap:wrap; }
  .legend span { display:inline-flex; align-items:center; gap:4px; color:var(--muted); }
  .legend i { width:14px; height:14px; border-radius:3px; display:inline-block; border:1px solid rgba(0,0,0,.08); }
  main { display:grid; grid-template-columns: 1fr 6px var(--panel-w, 420px); height: calc(100vh - 62px); }
  #splitter { cursor:col-resize; background:var(--line); }
  #splitter:hover, body.dragging #splitter { background:#c7c7cc; }
  body.dragging { cursor:col-resize; user-select:none; }
  #grid { overflow:auto; padding:8px 0 20px 8px; }
  table { border-collapse:collapse; }
  th, td { padding:0; }
  th.col { writing-mode: vertical-rl; transform: rotate(180deg); font-weight:500; color:var(--muted); font-size:11px; padding:4px 0; height:120px; white-space:nowrap; text-align:left; cursor:pointer; }
  th.row { text-align:right; padding-right:8px; font-weight:500; color:var(--muted); font-size:11px; white-space:nowrap; cursor:pointer; position:sticky; left:0; background:#fff; }
  th.row small { color:#b0b0b5; }
  td.cell { width:18px; height:18px; border:1px solid #fff; cursor:pointer; }
  td.cell.sel { outline:2px solid #1d1d1f; outline-offset:-2px; }
  td.cell.gh { background-image: repeating-linear-gradient(45deg, rgba(255,255,255,.55) 0 3px, transparent 3px 6px); }
  th.corner { position:sticky; left:0; background:#fff; z-index:2; }
  aside { border-left:1px solid var(--line); background:var(--panel); padding:14px 16px; overflow:auto; }
  aside h2 { font-size:14px; margin:0 0 2px; }
  aside .sub { color:var(--muted); margin-bottom:10px; }
  .dim { display:grid; grid-template-columns: 14px 1fr; gap:8px; padding:6px 0; border-top:1px solid var(--line); align-items:start; }
  .dim i { width:14px; height:14px; border-radius:3px; margin-top:2px; }
  .dim b { font-weight:600; }
  .dim .st { font-size:11px; color:var(--muted); text-transform:uppercase; letter-spacing:.03em; }
  .dim .dt { color:#3a3a3c; }
  .dim .tb { color:#a0a0a5; font-size:11px; }
  .stats { font-size:12px; color:var(--muted); margin-top:12px; }
  aside h3 { font-size:12px; text-transform:uppercase; letter-spacing:.04em; color:var(--muted); margin:16px 0 4px; }
  table.vals { width:100%; border-collapse:collapse; font-size:12px; }
  table.vals td { padding:3px 4px; border-top:1px solid var(--line); vertical-align:top; }
  table.vals td.n { text-align:right; white-space:nowrap; font-variant-numeric:tabular-nums; }
  table.vals td.u { color:var(--muted); text-align:right; width:70px; white-space:nowrap; }
  table.vals td.src { color:var(--muted); font-size:11px; overflow-wrap:anywhere; }
  table.vals th { font-size:11px; color:var(--muted); font-weight:500; text-align:right; padding:2px 4px; }
  table.vals th:first-child, table.vals th.l { text-align:left; }
  table.vals td.src b { color:#3a3a3c; font-weight:600; }
  .err { background:#fde8e4; border:1px solid #e0623d; padding:6px 8px; border-radius:5px; margin:8px 0; }
  .note { color:var(--muted); font-size:11px; margin:2px 0; }
  .tabs { display:flex; gap:4px; margin:10px 0 0; }
  .tabs button { font:inherit; padding:4px 10px; border:1px solid var(--line); background:#fff; border-radius:5px; cursor:pointer; }
  .tabs button.on { background:#1d1d1f; color:#fff; border-color:#1d1d1f; }
  .stats table { width:100%; }
  .stats td { padding:2px 4px; }
  .stats td:last-child { text-align:right; }
</style>
</head>
<body>
<header>
  <h1>AgriToolV.1 - completeness of the defaults</h1>
  <label>Colour by <select id="dim"><option value="__all">overall score</option></select></label>
  <label>Crops <select id="ctype"><option value="">all</option><option value="annual">annual</option><option value="perennial">perennial</option></select></label>
  <label>Sort <select id="sort"><option value="name">by name</option><option value="score">by score</option></select></label>
  <label><input id="q" placeholder="filter crop" size="12"></label>
  <div class="legend" id="legend"></div>
</header>
<main>
  <div id="grid"></div>
  <div id="splitter" title="drag to resize the panel"></div>
  <aside id="panel"><h2>Click a cell</h2><div class="sub">Hover shows the overall score; the panel lists the twelve dimensions with their status and the table they come from.</div><div class="stats" id="stats"></div></aside>
</main>
<script>
const D = __DATA__;
const COL = { sourced:"#1f7a4d", derived:"#5fae6b", fallback:"#c6d96a", proxy:"#f2c94c", legacy:"#f29e4c", warning:"#e0623d", missing:"#b32a2a", "n/a":"#ececef" };
function colorScore(s){ // 0..1 -> red..green
  const stops=[[0,"#b32a2a"],[0.4,"#f29e4c"],[0.6,"#f2c94c"],[0.8,"#5fae6b"],[1,"#1f7a4d"]];
  for(let i=1;i<stops.length;i++){ if(s<=stops[i][0]){ const [a,ca]=stops[i-1],[b,cb]=stops[i]; const t=(s-a)/(b-a); return mix(ca,cb,t);} }
  return stops[stops.length-1][1];
}
function mix(a,b,t){ const p=h=>[1,3,5].map(i=>parseInt(h.substr(i,2),16)); const x=p(a),y=p(b); return "rgb("+x.map((v,i)=>Math.round(v+(y[i]-v)*t)).join(",")+")"; }
const dimSel=document.getElementById("dim"), ctype=document.getElementById("ctype"), sortSel=document.getElementById("sort"), q=document.getElementById("q");
D.dimensions.forEach(d=>{ const o=document.createElement("option"); o.value=d.key; o.textContent=d.label; dimSel.appendChild(o); });
const legend=document.getElementById("legend");
Object.entries(COL).forEach(([k,c])=>{ const s=document.createElement("span"); s.innerHTML='<i style="background:'+c+'"></i>'+k+(D.scores[k]!==undefined?" ("+D.scores[k]+")":""); legend.appendChild(s); });
{ const s=document.createElement("span"); s.innerHTML='<i style="background:#888;background-image:repeating-linear-gradient(45deg, rgba(255,255,255,.55) 0 3px, transparent 3px 6px)"></i>greenhouse dataset'; legend.appendChild(s); }
{ const s=document.createElement("span"); s.textContent='nitrate: warning = written balance negative (default mineral N below U + tree N requirement, DC-4), nitrate 0; not a missing source'; legend.appendChild(s); }
let selected=null, rowSort={}, colSort={};
const cname=g=>(D.country_names[g]||g)+" ("+g+")";
const ctypeText=c=>{ const x=D.crops.find(r=>r.crop===c); return x?x.type+(x.flooded==="yes"?", flooded":""):""; };
function cellScore(c,g,dim){ const cell=D.cells[c+"|"+g]; if(dim==="__all") return cell.score; const s=cell.dims[dim].score; return s===null?null:s; }
function render(){
  const dim=dimSel.value, type=ctype.value, filt=q.value.trim().toLowerCase();
  let crops=D.crops.filter(c=>(!type||c.type===type)&&(!filt||c.crop.includes(filt)));
  let countries=D.countries.slice();
  const avgRow=c=>{ const v=countries.map(g=>cellScore(c.crop,g,dim)).filter(x=>x!==null); return v.length?v.reduce((a,b)=>a+b,0)/v.length:-1; };
  const avgCol=g=>{ const v=crops.map(c=>cellScore(c.crop,g,dim)).filter(x=>x!==null); return v.length?v.reduce((a,b)=>a+b,0)/v.length:-1; };
  if(sortSel.value==="score"){ crops.sort((a,b)=>avgRow(a)-avgRow(b)); countries.sort((a,b)=>avgCol(a)-avgCol(b)); }
  let h='<table><thead><tr><th class="corner"></th>'+countries.map(g=>'<th class="col" title="'+cname(g)+': mean '+avgCol(g).toFixed(2)+'">'+cname(g)+'</th>').join("")+'<th class="col">mean</th></tr></thead><tbody>';
  crops.forEach(c=>{
    h+='<tr><th class="row">'+c.crop+' <small>'+c.type+'</small></th>';
    countries.forEach(g=>{
      const cell=D.cells[c.crop+"|"+g]; const s=cellScore(c.crop,g,dim);
      const col=dim==="__all"?colorScore(s):COL[cell.dims[dim].status];
      const sel=selected&&selected[0]===c.crop&&selected[1]===g?" sel":"";
      const gh=cell.cultivation!=="open_ground"?' gh':'';
      h+='<td class="cell'+sel+gh+'" style="background:'+col+'" data-c="'+c.crop+'" data-g="'+g+'" title="'+c.crop+' - '+cname(g)+': '+(dim==="__all"?cell.score.toFixed(2):cell.dims[dim].status)+(gh?' (greenhouse)':'')+'"></td>';
    });
    const m=avgRow(c); h+='<td class="cell" style="background:'+(m<0?COL["n/a"]:colorScore(m))+'" title="mean '+m.toFixed(2)+'"></td></tr>';
  });
  h+='</tbody></table>';
  document.getElementById("grid").innerHTML=h;
  document.querySelectorAll("td.cell[data-c]").forEach(td=>td.addEventListener("click",()=>{ selected=[td.dataset.c,td.dataset.g]; showPanel(); render(); }));
  showStats(crops,countries,dim);
}
let tab="sources";
function fmtN(v){ if(v===0) return "0"; const a=Math.abs(v); if(a>=1000) return v.toLocaleString("en",{maximumFractionDigits:0}).replace(/,/g," "); if(a>=1) return v.toFixed(a>=100?1:2); return v.toPrecision(3).replace(/\.?0+$/,""); }
function showPanel(){
  if(!selected) return;
  const [c,g]=selected, cell=D.cells[c+"|"+g];
  let h='<h2>'+c+' ('+ctypeText(c)+') - '+cname(g)+'</h2><div class="sub">overall score '+cell.score.toFixed(2)+' - default dataset: '+(cell.cultivation==="open_ground"?"open ground":"<b>greenhouse, soil-based</b> (protected-cultivation yield, L84)")+', every input at its default</div>';
  h+='<div class="tabs">'+[["sources","Sources"],["values","Inputs used"],["emissions","Emissions"]].map(([k,l])=>'<button class="'+(tab===k?"on":"")+'" data-tab="'+k+'">'+l+'</button>').join("")+'</div>';
  if(cell.error) h+='<div class="err">Default dataset not computed: '+cell.error+'</div>';
  if(tab==="sources"){
    D.dimensions.forEach(d=>{ const x=cell.dims[d.key]; h+='<div class="dim"><i style="background:'+COL[x.status]+'"></i><div><b>'+d.label+'</b> <span class="st">'+x.status+'</span><div class="dt">'+(x.detail||"")+'</div><div class="tb">'+d.table+'</div></div></div>'; });
  } else if(tab==="values"){
    h+='<h3>Inputs used by the model (per ha and crop cycle unless stated)</h3><table class="vals"><tr><th>input</th><th>unit</th><th>value</th><th class="l">source</th></tr>';
    D.value_keys.forEach(k=>{ if(cell.values[k.key]!==undefined){ const dim=cell.dims[k.source]; const src=dim?(dim.detail||"")+' [<b>'+dim.status+'</b>]':k.source; h+='<tr><td>'+k.label+'</td><td class="u">'+k.unit+'</td><td class="n">'+cell.values[k.key]+'</td><td class="src">'+src+'</td></tr>'; } });
    h+='</table>';
  } else {
    h+='<h3>Field emissions written (yield '+fmtN(cell.emissions._yield||0)+' kg/ha)</h3><table class="vals"><tr><th>flow</th><th>per ha and cycle</th><th>per kg product</th></tr>';
    D.emission_keys.forEach(k=>{ const v=cell.emissions[k.key]; if(v!==undefined) h+='<tr><td>'+k.label+' <span class="src">'+k.unit+'</span></td><td class="n">'+fmtN(v[0])+'</td><td class="n">'+(v[1]===null?'-':fmtN(v[1]))+'</td></tr>'; });
    h+='</table>';
  }
  if(cell.notes&&cell.notes.length){ h+='<h3>Warnings of the run</h3>'+cell.notes.map(n=>'<div class="note">'+n+'</div>').join(""); }
  const p=document.getElementById("panel"); p.innerHTML=h;
  p.querySelectorAll(".tabs button").forEach(b=>b.addEventListener("click",()=>{ tab=b.dataset.tab; showPanel(); }));
}
function showStats(crops,countries,dim){
  const counts={}; let n=0;
  crops.forEach(c=>countries.forEach(g=>{ const cell=D.cells[c.crop+"|"+g]; if(dim==="__all"){ Object.values(cell.dims).forEach(x=>{counts[x.status]=(counts[x.status]||0)+1; n++;}); } else { const x=cell.dims[dim]; counts[x.status]=(counts[x.status]||0)+1; n++; } }));
  let h='<b>Status counts</b> ('+(dim==="__all"?"all dimensions":D.dimensions.find(d=>d.key===dim).label)+', '+crops.length+' crops x '+countries.length+' countries)<table>';
  Object.keys(COL).forEach(k=>{ if(counts[k]) h+='<tr><td><i style="display:inline-block;width:10px;height:10px;background:'+COL[k]+';border-radius:2px"></i> '+k+'</td><td>'+counts[k]+' ('+(100*counts[k]/n).toFixed(1)+'%)</td></tr>'; });
  h+='</table>';
  const st=document.getElementById("stats"); if(st) st.innerHTML=h; else { const p=document.getElementById("panel"); const d=document.createElement("div"); d.className="stats"; d.id="stats"; d.innerHTML=h; p.appendChild(d); }
}
{ const splitter=document.getElementById("splitter"); let dragging=false;
  splitter.addEventListener("mousedown",e=>{ dragging=true; document.body.classList.add("dragging"); e.preventDefault(); });
  window.addEventListener("mousemove",e=>{ if(!dragging) return; const w=Math.min(Math.max(window.innerWidth-e.clientX,300),window.innerWidth-300); document.querySelector("main").style.setProperty("--panel-w",w+"px"); });
  window.addEventListener("mouseup",()=>{ if(dragging){ dragging=false; document.body.classList.remove("dragging"); } }); }
[dimSel,ctype,sortSel].forEach(e=>e.addEventListener("change",render)); q.addEventListener("input",render);
render();
</script>
</body>
</html>
"""


if __name__ == "__main__":
    sys.exit(main())
