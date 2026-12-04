import dateutil.relativedelta as relativedelta
from datetime import date
from functools import lru_cache
import statistics
import warnings

from defaultMatrixEvapoTranspiration import EVAPO_TRANSPI_PER_CROP_PER_COUNTRY
from defaultMatrixSeed import NB_SEEDS_PER_PARTIAL_CROP_PER_COUNTRY, \
    NB_PLANTED_TREES_PER_PARTIAL_CROP_PER_COUNTRY, \
    NB_SEEDLINGS_PER_PARTIAL_CROP_PER_COUNTRY, PLANTING_MAPPING, SEED_MAPPING, legacy_crops
from defaultMatrixTotalPesticides import TOTAL_PESTICIDES_PER_CROP_PER_COUNTRY
from defaultMatrixYieldPerCropCycle import default_yield
from defaultTables import CLAY_CONTENT_PER_CROP_PER_COUNTRY, SOIL_CARBON_CONTENT_PER_CROP_PER_COUNTRY, \
    ROOTING_DEPTH_PER_CROP, FERT_N_RATIO_PER_COUNTRY, FERT_P_RATIO_PER_COUNTRY, FERT_K_RATIO_PER_COUNTRY, \
    MANURE_LIQUID_RATIO_PER_COUNTRY, MANURE_SOLID_RATIO_PER_COUNTRY, MANURE_LIQUID_N_FRACTION_PER_COUNTRY, \
    YEARLY_PRECIPITATION_AS_SNOW_PER_COUNTRY, \
    WATER_CONTENT_FM_RATIO_PER_CROP, IRR_TECH_RATIO_PER_COUNTRY, \
    LAND_USE_CATEGORY_PER_CROP, CROP_FACTOR_PER_CROP, SOIL_ERODIBILITY_FACTOR_PER_CROP_PER_COUNTRY, \
    ENERGY_GROSS_CALORIFIC_VALUE_PER_CROP_PARTIAL, \
    SOIL_WITH_PH_UNDER_OR_7_PER_CROP_PER_COUNTRY, CARBON_CONTENT_PER_CROP, IRR_WATERUSE_RATIO_PER_COUNTRY, \
    ANNUAL_PRECIPITATION_PER_CROP_PER_COUNTRY, DRAINAGE_SEASON_PRECIPITATION_PER_CROP_PER_COUNTRY, \
    SOIL_MINERALISATION_PER_CROP_PER_COUNTRY, EI_IRR_RATIO_TO_RIVER, EI_IRR_RATIO_TO_GROUNDWATER, EI_IRR_RATIO_TO_AIR, \
    N_UPTAKE_PER_KG_MAIN_PRODUCT_PER_CROP, N_UPTAKE_OF_TREE_RESIDUES_PER_CROP, LEGUME_CROPS, \
    N_UPTAKE_PER_KG_MAIN_PRODUCT_OTHER_CROPS, PK_PER_KG_MAIN_PRODUCT_PER_CROP, \
    IFA_MINERAL_FERTILISER_PER_CROP_PER_COUNTRY, IFA_MATCH_LEVEL_PER_CROP_PER_COUNTRY, IFA_N_CAP_PER_CROP, \
    ORCHARD_LIFETIME_PER_CROP_PER_COUNTRY, \
    LEGACY_N_UPTAKE_PER_CROP_PER_COUNTRY, MINERAL_N_RULE_WITHOUT_IFA_RATE, RAINFALL_EROSIVITY_PER_CROP_PER_COUNTRY,     SUPPORT_PRACTICE_FACTOR_PER_CROP_PER_COUNTRY, \
    WET_CLIMATE_SHARE_PER_CROP_PER_COUNTRY, MEDITERRANEAN_CLIMATE_SHARE_PER_CROP_PER_COUNTRY
from directMappingEnums import PlasticDisposal, Plantprotection, Soilcultivation, \
    Sowingplanting, Fertilisation, Harvesting, OtherWorkProcesses, Biowaste
from models.atomicmass import MA_CO2, MA_C
from models.erosionmodel import TillageMethod, AntiErosionPractice
from models.fertilisermodel import CaFertiliserType, ZnFertiliserType
import dataloader
from models.hmmodel import PesticideType, METAL_COLUMNS
from models.irrigationmodel import irrigation_efficiency
from models.manuremodel import ManureModel
from models import nitratebalance
from models.otherorganicfertilisermodel import CompostType, SludgeType
from models.pmodel import LandUseCategory

TREE_BASED_CROPS = ["almond", "apple", "apricot", "banana", "blueberry", "cashew", "cocoa", "coconut", "coffee_arabica",
                    "coffee_robusta", "cranberry", "grape", "lemon", "citruslime", "mandarin", "mango", "mulberry",
                    "olive", "orange_fresh", "orange_processing", "palmtree", "peach", "pear", "pomegranate",
                    "pineapple", "sugarcane", "tea"]

SEEDLINGS_BASED_CROPS = ["asparagus_green", "asparagus_white", "bellpepper", "cabbage_red", "cabbage_white", "chilli",
                         "eggplant", "ginger", "mint", "onion", "strawberry_fresh", "strawberry_processing",
                         "raspberry", "tomato_fresh", "tomato_processing"]


class DefaultValuesWrapper(object):
    def __init__(self, inputMapping, generatorMap):
        self.inputMapping = inputMapping
        self._generatorMap = generatorMap

    # TODO: Cache the generated values
    def __getattr__(self, name):
        try:
            res = self.inputMapping[name]
        except KeyError:
            res = self._generatorMap[name].generateDefault(name, self)
        return res;

    def __getitem__(self, name):
        return self.__getattr__(name)

    def __contains__(self, name):
        return name in self.inputMapping or name in self._generatorMap


class IrrigatedDefaultGenerator(object):
    """'yes' when the crop cycle has irrigation water (water_use_total > 0), else 'no': the rule of the irrigated and
    non-irrigated land use flows in outputMapping.mapLucModel. Selects the aggregated SF_w of the rice methane when
    rice_water_regime is not given (decision L66)."""
    def generateDefault(self, field, generators):
        return "yes" if generators["water_use_total"] > 0 else "no"


class SimpleValueDefaultGenerator(object):
    def __init__(self, value):
        self._value = value

    def generateDefault(self, field, generators):
        return self._value


class ParameterDefaultGenerator(object):
    """Default = scalar parameter of data/model_parameters.csv."""
    def __init__(self, name):
        self._name = name

    def generateDefault(self, field, generators):
        return dataloader.param(self._name)


class TableLookupDefaultGenerator(object):
    def __init__(self, keyField, table):
        self._keyField = keyField
        self._table = table

    def generateDefault(self, field, generators):
        return self._table[generators[self._keyField]]


class CountryMapLookupDefaultGenerator(object):
    def __init__(self, table):
        self._table = table

    def generateDefault(self, field, generators):
        if generators["country"] in self._table:
            return self._table[generators["country"]]
        else:
            return self._table["GLO"]


class ZeroMapDefaultGenerator(object):
    def __init__(self, enumClass):
        self._enumClass = enumClass

    def generateDefault(self, attrName, mapping):
        return {k: 0.0 for k in self._enumClass}


class RatiosToValuesConvertor(object):
    def __init__(self, ratiosField, totalField):
        self._ratiosField = ratiosField
        self._totalField = totalField

    def generateDefault(self, field, generators):
        total = generators[self._totalField]
        return {k: v * total for k, v in generators[self._ratiosField].items()}


class RainfallErosivityDefaultGenerator(object):
    """R of the crop in the country (GloREDa over the SPAM 2020 area of the crop, decision L60); the row "all_crops" of
    the country for a crop outside the table."""
    def generateDefault(self, field, generators):
        table = RAINFALL_EROSIVITY_PER_CROP_PER_COUNTRY.get(generators["crop"],
                                                            RAINFALL_EROSIVITY_PER_CROP_PER_COUNTRY["all_crops"])
        return table[generators["country"]]


class SupportPracticeFactorDefaultGenerator(object):
    """P of the support practices of the crop in the country (Panagos et al. 2015b over the SPAM 2020 area of the crop,
    decision L62), used by the erosion model when the practice has no AH 537 factor; the row "all_crops" of the country
    for a crop outside the table; 1 outside the EU."""
    def generateDefault(self, field, generators):
        table = SUPPORT_PRACTICE_FACTOR_PER_CROP_PER_COUNTRY.get(generators["crop"],
                                                                 SUPPORT_PRACTICE_FACTOR_PER_CROP_PER_COUNTRY["all_crops"])
        return table.get(generators["country"], 1.0)


class AnnualPrecipitationDefaultGenerator(object):
    """Precipitation of the crop in the country (TerraClimate 1991-2020 over the SPAM 2020 area of the crop, decision
    L61); the row "all_crops" of the country for a crop outside the table; 0 if not open ground."""
    def generateDefault(self, field, generators):
        if generators["cultivation_type"] != "open_ground":
            return 0.0
        table = ANNUAL_PRECIPITATION_PER_CROP_PER_COUNTRY.get(generators["crop"],
                                                              ANNUAL_PRECIPITATION_PER_CROP_PER_COUNTRY["all_crops"])
        return table[generators["country"]]


class DrainageSeasonPrecipitationDefaultGenerator(object):
    """Drainage-season precipitation of the crop in the country, mm/yr (TerraClimate 1991-2020, months with precipitation
    above PET, over the SPAM 2020 area of the crop, decision L77); the row "all_crops" of the country for a crop outside
    the table; 0 if not open ground (as the annual precipitation)."""
    def generateDefault(self, field, generators):
        if generators["cultivation_type"] != "open_ground":
            return 0.0
        table = DRAINAGE_SEASON_PRECIPITATION_PER_CROP_PER_COUNTRY.get(
            generators["crop"], DRAINAGE_SEASON_PRECIPITATION_PER_CROP_PER_COUNTRY["all_crops"])
        return table[generators["country"]]


class LeachingSoilSharesDefaultGenerator(object):
    """Shares of the soil classes of the leaching coefficient (HWSD v2.0 over the SPAM 2020 area of the crop,
    data/hwsd2_leaching_soil_shares.csv, decision L77)."""
    def generateDefault(self, field, generators):
        return nitratebalance.soil_shares(generators["crop"], generators["country"])


class SoilMineralisationDefaultGenerator(object):
    """Annual soil N mineralisation Mh of SALCA-NO3 of the crop in the country, kg N/(ha yr)
    (data/salca_mh_soil_climate.csv, decision L80); the row "all_crops" of the country for a crop outside the table.
    Read only by the nitrogen balance, for every cultivation type (without drainage-season rain the balance leaches
    nothing)."""
    def generateDefault(self, field, generators):
        table = SOIL_MINERALISATION_PER_CROP_PER_COUNTRY.get(generators["crop"],
                                                             SOIL_MINERALISATION_PER_CROP_PER_COUNTRY["all_crops"])
        return table[generators["country"]]


class CropCyclePerYearDefaultGenerator(object):
    def generateDefault(self, field, generators):
        try:
            previousHarvestDate = generators["harvest_date_previous_crop"];
            previousHarvestDate = date(previousHarvestDate[0], previousHarvestDate[1], previousHarvestDate[2]);
            harvestDate = generators["harvesting_date_main_crop"];
            harvestDate = date(harvestDate[0], harvestDate[1], harvestDate[2]);
            dateDiff = relativedelta.relativedelta(harvestDate, previousHarvestDate);
            if dateDiff.years < 0 or dateDiff.months < 0 or dateDiff.days < 0 or (
                            dateDiff.years + dateDiff.months + dateDiff.days) == 0:
                return 1.0
            else:
                # If remaining days are more than 4 weeks, consider a month, if more than 2 weeks, consider half a month
                return 1.0 / (dateDiff.years + dateDiff.months / 12.0 + (dateDiff.days // 14.0) / 24.0);
        except KeyError:
            return 1.0


class WaterUseDefaultGenerator(object):
    def generateDefault(self, field, generators):
        default_evapo_transpiration = CropCountryMatrixLookupDefaultGenerator(
            EVAPO_TRANSPI_PER_CROP_PER_COUNTRY).generateDefault("", generators);
        irrigation_efficiency_ratio = irrigation_efficiency(generators["irrigation_types_proportions"])
        return default_evapo_transpiration / irrigation_efficiency_ratio * generators[
            "yield_main_product_per_crop_cycle"] / 1000.0;


class HeavyMetalExportWithHarvestGenerator(object):
    """Heavy metals exported with the harvested products [mg/(ha*crop cycle)], without the
    allocation factor (applied in hmmodel). SALCAheavymetal 2023 (Nemecek et al., Appendix 7)
    Eq. 4, concentrations from Table 1 (decision L10):

    * main product: dry yield x concentration of the product mapped to the crop in
      data/hm_crop_product_mapping_salca2023.csv ("main product, mean" when not in Table 1);
    * co-products (template fields yield_BP1..3_per_crop_cycle, kg fresh matter): fresh mass x
      DM x concentration of the row in data/hm_coproduct_mapping.csv ("co-product, mean");
    * removed co-products of the input ``coproducts`` (decision L75, template v3 T11): fresh mass x Master Data
      3.12 dry mass (data/md312_product_properties.csv, as for their carbon, L74) x concentration of the row of
      data/hm_coproduct_product_mapping.csv for the product and the crop. Co-products left on field export nothing.
    The pesticide term of Eq. 4 is computed in hmmodel.
    """
    def generateDefault(self, field, generators):
        product = dataloader.table("hm_crop_product_mapping_salca2023.csv", numeric=False)[generators["crop"]]["salca2023_main_product"]
        main = dataloader.hm_entry(product)
        dry_yield = generators["yield_main_product_dry_per_crop_cycle"]
        export = {element: dry_yield * main[column] for element, column in METAL_COLUMNS.items()}
        coproduct = dataloader.hm_entry(
            dataloader.table("hm_coproduct_mapping.csv", numeric=False)["any"]["salca2023_product"])
        for field_name in ("yield_BP1_per_crop_cycle", "yield_BP2_per_crop_cycle", "yield_BP3_per_crop_cycle"):
            fresh = generators[field_name]
            if fresh in ("", None):
                continue
            for element, column in METAL_COLUMNS.items():
                export[element] += float(fresh) * coproduct["dm"] * coproduct[column]
        for item in removed_coproducts(generators["coproducts"]):
            dry = float(item["amount"]) * dataloader.product_properties(item["product"])["dry_mass_kg_per_kg"]
            row = dataloader.hm_entry(dataloader.hm_coproduct_product(item["product"], generators["crop"]))
            for element, column in METAL_COLUMNS.items():
                export[element] += dry * row[column]
        return export



class CropCountryMapDefaultGenerator(object):
    """Value of the crop in the country of a map averaged over the SPAM 2020 area of the crop (HWSD soil, decision
    L63; wet climate share of IPCC 2019, L64; Mediterranean climate share of EMEP/EEA 2023, L68); the row "all_crops" of the country for a crop outside the table."""
    def __init__(self, table):
        self._table = table

    def generateDefault(self, field, generators):
        return self._table.get(generators["crop"], self._table["all_crops"])[generators["country"]]


class PerCropCyclePrecipitationDefaultGenerator(object):
    def generateDefault(self, field, generators):  # mm/year -> m3/(ha*crop cycle)
        return generators["average_annual_precipitation"] * 10.0 / generators["crop_cycle_per_year"]


class PerYearYieldDefaultGenerator(object):
    def generateDefault(self, field, generators):
        return generators["yield_main_product_per_crop_cycle"] * generators["crop_cycle_per_year"]


# legacy, undocumented, provisional: default slope 3 % (0 % for rice)
class SlopePerCropGenerator(object):
    def generateDefault(self, field, generators):
        if (generators["crop"] == "rice"):
            return 0.00
        else:
            return 0.03


class KnownSlopePctGenerator(object):
    """Slope in % for the phosphorus run-off rule (Fix F8), None when unknown.

    The template has no slope field: the slope is unknown for every crop except flooded rice,
    whose field is level by definition (0 %), so its run-off is zero (user decision 2026-10-09).
    """
    def generateDefault(self, field, generators):
        if generators["crop"] == "rice":
            return 0.0
        return None


class MainProductPropertyGenerator(object):
    """A Master Data 3.12 property of the reference product of the crop (decision L74): the product of
    data/crop_main_product.csv, its property from data/md312_product_properties.csv.

    Crops without a Master Data product (empty md312_product in crop_main_product.csv: the 8 crops signed
    not_needed by FC, decision L76) keep the legacy table, ``fallback(crop)`` (legacy, undocumented,
    provisional), with a warning.
    """
    def __init__(self, column, fallback):
        self._column = column
        self._fallback = fallback

    def generateDefault(self, field, generators):
        product = dataloader.crop_main_product(generators["crop"])
        if product is None:
            warnings.warn("Crop '%s' has no Master Data 3.12 product in %s: %s from the legacy table (legacy, "
                          "undocumented, provisional; decision L76)"
                          % (generators["crop"], dataloader.MAIN_PRODUCT_TABLE, field))
            return self._fallback(generators["crop"])
        return dataloader.product_properties(product)[self._column]


class DryYieldGenerator(object):
    def generateDefault(self, field, generators):
        return generators["yield_main_product_dry_content"] * generators["yield_main_product_per_crop_cycle"]


COPRODUCT_FATES = ("removed", "left on field")


def check_coproduct_fate(coproduct):
    """Raise ValueError for a fate other than removed or left on field (burned is not supported, template v3 T11)."""
    if coproduct["fate"] not in COPRODUCT_FATES:
        raise ValueError("Co-product '%s': fate '%s' not supported (use one of %s)"
                         % (coproduct["product"], coproduct["fate"], ", ".join(COPRODUCT_FATES)))


def removed_coproducts(coproducts):
    """The co-products of the input ``coproducts`` with fate removed, after checking every fate."""
    for coproduct in coproducts:
        check_coproduct_fate(coproduct)
    return [coproduct for coproduct in coproducts if coproduct["fate"] == "removed"]


def coproduct_carbon_dioxide(coproduct):
    """kg CO2 of the biogenic carbon of one co-product per ha and crop cycle (decision L74, template v3 T23).

    ``coproduct``: {"product": Master Data 3.12 product (data/coproduct_list.csv), "amount": kg fresh mass per
    ha and crop cycle, "fate": "removed" or "left on field"}. A removed co-product carries its carbon out of the
    field: fresh mass x dry mass x carbon content, non-fossil (Master Data 3.12 properties) x 44/12. A co-product
    left on field counts 0: its carbon returns to air and soil. Fate "burned" is not supported (template v3 T11).
    """
    check_coproduct_fate(coproduct)
    properties = dataloader.product_properties(coproduct["product"])
    if coproduct["fate"] != "removed":
        return 0.0
    return float(coproduct["amount"]) * properties["dry_mass_kg_per_kg"] \
        * properties["carbon_content_non_fossil_kg_per_kg_dm"] * MA_CO2 / MA_C


class CO2FromMainProductGenerator(object):
    """kg CO2 of the biogenic carbon of the main product per ha and crop cycle: dry yield x carbon content x 44/12."""
    def generateDefault(self, field, generators):
        return generators["yield_main_product_carbon_content"] * MA_CO2 / MA_C * generators[
            "yield_main_product_dry_per_crop_cycle"]


class CO2FromYieldGenerator(object):
    """CO2 uptake (Carbon dioxide, in air) = carbon of the main product + carbon of the removed co-products of the
    input ``coproducts`` (decision L74). The legacy fields yield_BP1..3_per_crop_cycle (free-text names, no Master
    Data product) give no carbon."""
    def generateDefault(self, field, generators):
        return generators["CO2_from_main_product"] + sum(
            coproduct_carbon_dioxide(coproduct) for coproduct in generators["coproducts"])


class EnergyGrossCalorificValueGenerator(object):
    """Gross energy of the main product only (template v3 T23 (4)): GCV table x dry yield, else the legacy proxy
    11.5 x CO2 of the main product (not of the co-products)."""
    def generateDefault(self, field, generators):
        if (generators["crop"] in ENERGY_GROSS_CALORIFIC_VALUE_PER_CROP_PARTIAL):
            return ENERGY_GROSS_CALORIFIC_VALUE_PER_CROP_PARTIAL[generators["crop"]] * generators[
                "yield_main_product_dry_per_crop_cycle"]
        else:
            return generators["CO2_from_main_product"] * 11.5


class EolPlasticDisposalGenerator(object):
    def generateDefault(self, field, generators):
        return generators["materials_fleece"] \
               + generators["materials_silage_foil"] \
               + generators["materials_covering_sheet"] \
               + generators["materials_bird_net"];


class EolWaterWasteGenerator(object):
    def generateDefault(self, field, generators):
        return generators["utilities_wateruse_ground"] \
               + generators["utilities_wateruse_surface"] \
               + generators["utilities_wateruse_non_conventional_sources"];


class OrchardLifetimeDefaultGenerator(object):
    """Years. Perennial crops: ORCHARD_LIFETIME_PER_CROP_PER_COUNTRY (ecoinvent 3.12 datasets or FC values, decision
    L50), the country value else GLO. Other crops have no orchard lifetime: since decision L51 the model reads it only
    for the crops with planting amortised over the plantation lifetime."""
    def generateDefault(self, field, generators):
        crop = generators["crop"]
        if crop not in ORCHARD_LIFETIME_PER_CROP_PER_COUNTRY:
            raise KeyError("orchard_lifetime: no default for %s (not in orchard_lifetime_crop_mapping.csv)" % crop)
        table = ORCHARD_LIFETIME_PER_CROP_PER_COUNTRY[crop]
        return table.get(generators["country"], table["GLO"])


class SeedQuantitiesDefaultGenerator(object):
    """{crop: amount per ha}: the template field or the default of nb_planted_trees (tree crops), nb_seedlings
    (seedling crops) or seeds (sown crops). No fallback to 0 (decision L79): a crop without any default raises KeyError."""
    def generateDefault(self, field, generators):
        crop = generators["crop"]
        if crop in TREE_BASED_CROPS:
            value_field = "nb_planted_trees"
        elif crop in SEEDLINGS_BASED_CROPS:
            value_field = "nb_seedlings"
        else:
            value_field = "seeds"
        return {crop: generators[value_field]}


class DefaultYieldGenerator(object):
    """Default yield per crop cycle, kg/ha: the FAOSTAT yield of data/default_yield.csv (decisions L23, L24), the GLO
    row when the country has none. Decision L84: where the FAOSTAT yield is a protected-cultivation yield (yield_basis
    = protected), it is the default of the greenhouse datasets only; an open-ground dataset must give its yield in the
    template."""
    def generateDefault(self, field, generators):
        value, basis = default_yield(generators["crop"], generators["country"])
        if basis == "protected" and generators["cultivation_type"] == "open_ground":
            raise ValueError("no open-ground default yield for %s in %s: the FAOSTAT yield is a protected-cultivation "
                             "yield (decision L84); give the yield in the template"
                             % (generators["crop"], generators["country"]))
        return value


class CropCountryMatrixLookupDefaultGenerator(object):
    def __init__(self, table):
        self._table = table

    def generateDefault(self, field, generators):
        currentCropTable = self._table[generators["crop"]]
        if (generators["country"] in currentCropTable):
            return currentCropTable[generators["country"]]
        else:
            return currentCropTable["GLO"]


# template field -> (unit of the default, kind of input in the dataset), for the warning of the crops without source
_SOWING_FIELDS = {"seeds": ("kg per ha", "seed"), "nb_seedlings": ("seedlings per ha", "planting"),
                  "nb_planted_trees": ("trees per ha", "planting")}


@lru_cache(maxsize=None)
def _seed_exchange(crop):
    """Exchange of the seed, seedlings or trees of the crop in seed_exchange_mapping.csv, or None (no_exchange)."""
    for row in dataloader.rows("seed_exchange_mapping.csv"):
        if row["crop_key"] == crop and row["status"] == "confirmed" and row["seed_exchange_name"]:
            return row["seed_exchange_name"]
    return None


class SowingDefaultGenerator(CropCountryMatrixLookupDefaultGenerator):
    """Seed (kg), seedlings or trees per ha (decisions L46, L47, L79): the value of the country in the table, else GLO.

    The crops of the mapping with use 'legacy' have no source: they take the legacy value of the table, 0 when the
    legacy table has none (legacy, undocumented, provisional), and a warning names the crop and the field each time
    this default is used. A crop in no table raises KeyError: the default is never a silent 0.
    """
    def __init__(self, table, mapping):
        super().__init__(table)
        self._mapping = mapping
        self._legacy = legacy_crops(mapping)

    def generateDefault(self, field, generators):
        crop = generators["crop"]
        if crop not in self._table:
            raise KeyError("%s: no default for crop '%s' (not in %s)" % (field, crop, self._mapping))
        if crop in self._legacy:
            values = self._table[crop]
            value = values.get(generators["country"], values.get("GLO", 0.0))
            warnings.warn(self._no_source_message(crop, field, value))
            return value
        return super().generateDefault(field, generators)

    def _no_source_message(self, crop, field, value):
        unit, kind = _SOWING_FIELDS[field]
        message = ("Crop '%s': default %s = %g %s, without source (legacy, undocumented, provisional; %s; decision "
                   "L79); give %s in the template" % (crop, field, value, unit, self._mapping, field))
        exchange = _seed_exchange(crop)
        if value == 0 and exchange:
            message += ("; the dataset has no %s input although the exchange '%s' exists for this crop "
                        "(seed_exchange_mapping.csv)" % (kind, exchange))
        return message


class PlantingDefaultGenerator(SowingDefaultGenerator):
    """Seedlings or trees per ha (decision L47). For the plantings amortised over the plantation lifetime
    (planting_amortised_over_lifetime of crop_types.csv: trees, asparagus) the table holds the ecoinvent 3.12 plantings
    per ha and year, multiplied here by the orchard lifetime in use, so that the yearly planting of outputMapping.py
    (number / orchard_lifetime) equals the ecoinvent input; for the other crops the table holds the number per ha and
    crop cycle. The legacy values of the crops without source (decision L79) are used as they are."""
    def generateDefault(self, field, generators):
        value = super().generateDefault(field, generators)
        if generators["crop"] not in self._legacy and dataloader.table("crop_types.csv", numeric=False)[
                generators["crop"]]["planting_amortised_over_lifetime"] == "yes":
            value *= generators["orchard_lifetime"]
        return value


class NitrogenUptakeGenerator(object):
    """kg N/(ha and crop cycle). Crops of n_uptake_crop_parameters.csv: yield per crop cycle x N per kg of main
    product incl. residues (WFLDB 2017 / GRUDAF 2009, decision L28); tree crops: yield per crop cycle x N per kg of
    main product + N of a fixed amount of residues per ha (decision L32). Crops of
    n_uptake_other_crop_parameters.csv: yield per crop cycle x N per kg of main product (Ludemann et al. 2023 or
    GRUDAF 2009, residues of the field crops from IPCC 2019; decision L41). Other crops (mulberry):
    data/legacy_n_uptake.csv (legacy, undocumented, provisional; decision L55). Legumes (column legume of data/crop_types.csv):
    only legume_uptake_share of this uptake, the rest is fixed from the air (WFLDB Guidelines v3.0 section 3.9.7.2,
    decision L30); the default mineral N and manure follow from it."""
    def generateDefault(self, field, generators):
        uptake = self._uptake(generators)
        if generators["crop"] in LEGUME_CROPS:
            return dataloader.param("legume_uptake_share") * uptake
        return uptake

    @staticmethod
    def _uptake(generators):
        if generators["crop"] in N_UPTAKE_PER_KG_MAIN_PRODUCT_PER_CROP:
            return (generators["yield_main_product_per_crop_cycle"] * N_UPTAKE_PER_KG_MAIN_PRODUCT_PER_CROP[generators["crop"]]
                    + N_UPTAKE_OF_TREE_RESIDUES_PER_CROP.get(generators["crop"], 0.0))
        if generators["crop"] in N_UPTAKE_PER_KG_MAIN_PRODUCT_OTHER_CROPS:
            return (generators["yield_main_product_per_crop_cycle"]
                    * N_UPTAKE_PER_KG_MAIN_PRODUCT_OTHER_CROPS[generators["crop"]])
        return CropCountryMatrixLookupDefaultGenerator(LEGACY_N_UPTAKE_PER_CROP_PER_COUNTRY).generateDefault(
            "", generators)


@lru_cache(maxsize=None)
def _level2_reference(crop, country, nutrient, reference_yield):
    """Nutrient need and manure of the crop and country at the reference yield with the default manure, the reference
    of the level 2 factors (decisions L33, L34): (N need, organic N) for "n", (P2O5 or K2O need, P2O5 or K2O of the
    manure) for "p2o5" and "k2o", kg/(ha and crop cycle); see MineralNitrogenDefaultGenerator.need and
    MineralPhosphorusPotassiumDefaultGenerator.balance. One reference per nutrient: the default manure of the crops
    without level 1 coefficients follows their level 2 mineral N (decision L40). Reference yield: see
    _level2_reference_yield."""
    reference = DefaultValuesWrapper({"crop": crop, "country": country,
                                      "yield_main_product_per_crop_cycle": reference_yield}, DEFAULTS_VALUES_GENERATORS)
    if nutrient == "n":
        return MineralNitrogenDefaultGenerator.need(reference)
    return MineralPhosphorusPotassiumDefaultGenerator.balance(reference, nutrient)


def _level2_reference_yield(generators):
    """Yield of the level 2 reference, kg/(ha and crop cycle): the FAOSTAT default yield of the crop and country
    (decisions L33, L34); the yield of the dataset for an open-ground dataset where the FAOSTAT yield is a
    protected-cultivation yield (decision L84), so that its default mineral fertiliser is the IFA rate (with the
    default manure)."""
    value, basis = default_yield(generators["crop"], generators["country"])
    if basis == "protected" and generators["cultivation_type"] == "open_ground":
        return generators["yield_main_product_per_crop_cycle"]
    return value


def _ifa_rate(crop, country, nutrient):
    """IFA rate of the crop and country, kg/(ha and crop cycle), None without one (decisions L33, L34, L37, L53).
    Decision L84: for the crops with ifa_n_cap = exact_crop_median in n_uptake_crop_parameters.csv (sweetcorn), the N
    rate of a country whose IFA match is not exact is at most the median N per kg of default yield over the countries
    with an exact match (_ifa_n_per_kg_exact_median) x the default yield of the country; P2O5 and K2O unchanged."""
    ifa = IFA_MINERAL_FERTILISER_PER_CROP_PER_COUNTRY.get(crop, {}).get(country, {}).get(nutrient)
    if ifa is None or nutrient != "n" or IFA_N_CAP_PER_CROP.get(crop) != "exact_crop_median" \
            or IFA_MATCH_LEVEL_PER_CROP_PER_COUNTRY[crop][country] == "exact":
        return ifa
    n_per_kg = _ifa_n_per_kg_exact_median(crop)
    if n_per_kg is None:
        return ifa
    return min(ifa, n_per_kg * default_yield(crop, country)[0])


def _level2(generators, nutrient, need, manure):
    """Level 2 mineral fertiliser (WFLDB Guidelines v3.0 section 3.6.1, decisions L33, L34), None without an IFA rate:
    the level 1 nutrient input is corrected with k = (IFA rate + manure) / need at the reference (reference yield and
    default manure), mineral fertiliser = max(0, k x need - manure). At the reference it equals the IFA rate."""
    crop, country = generators["crop"], generators["country"]
    ifa = _ifa_rate(crop, country, nutrient)
    if ifa is None:
        return None
    need_reference, manure_reference = _level2_reference(crop, country, nutrient, _level2_reference_yield(generators))
    if not need_reference:
        return None
    k = (ifa + manure_reference) / need_reference
    return max(0.0, k * need - manure)


@lru_cache(maxsize=None)
def _ifa_n_per_kg_crop_median(crop):
    """Median over the countries where IFA gives an N rate for the crop of the rate / default yield, kg N per kg of
    main product (decision L57); None without such a country. Decision L84: the countries whose default yield is a
    protected-cultivation yield (yield_basis = protected) are left out: a field IFA rate over a greenhouse yield is not
    a field reference."""
    ratios = []
    for country, rates in IFA_MINERAL_FERTILISER_PER_CROP_PER_COUNTRY.get(crop, {}).items():
        reference_yield, basis = default_yield(crop, country)
        if rates.get("n") is not None and reference_yield and basis != "protected":
            ratios.append(rates["n"] / reference_yield)
    return statistics.median(ratios) if ratios else None


@lru_cache(maxsize=None)
def _ifa_n_per_kg_exact_median(crop):
    """Median over the countries whose IFA N rate of the crop is an exact match (IFA_MATCH_LEVEL_PER_CROP_PER_COUNTRY)
    of the rate / default yield, kg N per kg of main product (decision L84); None without such a country."""
    ratios = []
    for country, rates in IFA_MINERAL_FERTILISER_PER_CROP_PER_COUNTRY.get(crop, {}).items():
        reference_yield = default_yield(crop, country)[0]
        if IFA_MATCH_LEVEL_PER_CROP_PER_COUNTRY[crop][country] == "exact" and rates.get("n") is not None \
                and reference_yield:
            ratios.append(rates["n"] / reference_yield)
    return statistics.median(ratios) if ratios else None


class MineralNitrogenDefaultGenerator(object):
    """kg N/(ha and crop cycle). Crops with a computed N uptake, level 1: mineral share of the N input (WFLDB
    Guidelines v3.0 section 3.6.2, total N input = N uptake) x N uptake (decision L28); level 2 where IFA gives a
    rate for the crop and country (decision L33): k x N uptake - organic N, which is the IFA rate x N uptake / N
    uptake at the default yield. Other crops: the IFA rate x yield / default yield where IFA gives a rate (decision
    L34), else the rule of MINERAL_N_RULE_WITHOUT_IFA_RATE (decision L57, see without_ifa_rate).

    Floor (decision L82, DC-7): for the crops with mineral_n_floor = yes in data/tree_n_requirement.csv (the five citrus
    crops; decision L84: banana, coffee_arabica, coffee_robusta, palmtree) the default is max(that value, N uptake +
    tree N requirement), see floor. Only the default: a mineral N
    given in the template is never changed."""
    def generateDefault(self, field, generators):
        value = self.without_floor(generators)
        floor = self.floor(generators)
        if floor is not None and floor > value:
            warnings.warn("Crop '%s': default mineral N raised to the N uptake + tree N requirement (%.1f kg N; "
                          "decisions L82, L84)" % (generators["crop"], floor))
            return floor
        return value

    @classmethod
    def without_floor(cls, generators):
        """Default mineral N of decisions L28, L33, L34, L57 and L84, before the floor of decisions L82 and L84."""
        need, organic_n = cls.need(generators)
        level2 = _level2(generators, "n", need, organic_n)
        if level2 is not None:
            return level2
        if generators["crop"] in N_UPTAKE_PER_KG_MAIN_PRODUCT_PER_CROP:
            return cls.level1(generators)
        return cls.without_ifa_rate(generators)

    @staticmethod
    def floor(generators):
        """N uptake + tree N requirement [kg N/(ha and crop cycle)] for the crops with mineral_n_floor = yes in
        data/tree_n_requirement.csv (decision L82, DC-7), else None. N uptake: nitrogen_uptake_by_crop of the dataset
        (default: the rule of decision L32, with the N of the tree residues); tree N requirement: decision L81, DC-3
        (nitratebalance.tree_n_requirement); both at the yield of the dataset, per crop cycle. The manure is not
        subtracted. Reason: the generic IFA rate of the citrus crops leaves the nitrogen balance of most default
        citrus datasets negative (WFLDB Guidelines v3.0 section 3.6.1, level 1: the N input covers the N need); the
        same for banana, coffee and oil palm (decision L84, SQCB still written for them)."""
        crop = generators["crop"]
        if crop not in dataloader.mineral_n_floor_crops():
            return None
        tree_n, _ = nitratebalance.tree_n_requirement(crop, generators["yield_main_product_per_crop_cycle"],
                                                      generators["crop_cycle_per_year"])
        return generators["nitrogen_uptake_by_crop"] + tree_n

    @classmethod
    def without_ifa_rate(cls, generators):
        """Crops without level 1 coefficients where IFA gives no rate for the country (decision L57): ifa_crop_median,
        the median IFA rate per kg of default yield of the crop over the countries with a rate x yield; n_uptake, the
        WFLDB level 1 split of the N input (Guidelines v3.0 section 3.6.2) on the N uptake of decision L41; crops not
        listed (mulberry, N uptake without source) and crops without an IFA rate in any country: 0 (decision L55)."""
        rule = MINERAL_N_RULE_WITHOUT_IFA_RATE.get(generators["crop"])
        if rule == "n_uptake":
            return cls.level1(generators)
        if rule == "ifa_crop_median":
            n_per_kg = _ifa_n_per_kg_crop_median(generators["crop"])
            if n_per_kg is not None:
                return n_per_kg * generators["yield_main_product_per_crop_cycle"]
        return 0.0

    @staticmethod
    def need(generators):
        """(N need, organic N), kg/(ha and crop cycle): (N uptake, organic share of the N uptake) for the crops with a
        computed N uptake; for the other crops (yield, 0), the need being taken proportional to the yield with an
        unknown N content, which cancels in the level 2 factor (decision L34); their default manure is proportional
        to the yield as well, so it cancels too (decision L40)."""
        if generators["crop"] in N_UPTAKE_PER_KG_MAIN_PRODUCT_PER_CROP:
            uptake = generators["nitrogen_uptake_by_crop"]
            return uptake, (1.0 - dataloader.param("mineral_n_share_of_n_uptake")) * uptake
        return generators["yield_main_product_per_crop_cycle"], 0.0

    @staticmethod
    def level1(generators):
        return dataloader.param("mineral_n_share_of_n_uptake") * generators["nitrogen_uptake_by_crop"]


class ManureDefaultGenerator(object):
    """Total liquid manure [m3/ha] or solid manure [kg/ha] (decision L29). The available N (GRUDAF Nverf) of the
    manure is the organic share of the N input (WFLDB Guidelines v3.0 section 3.6.2), split with the country's share
    of manure N applied as liquid manure and divided by the available N per m3 (diluted) or per kg of the manure mix
    in use. Crops with a computed N uptake: (1 - mineral share) x N uptake. Crops without level 1 coefficients:
    (1 - mineral share) / mineral share x the level 2 mineral N (IFA rate x yield / default yield, decisions L34,
    L40) or, without an IFA rate for the country, x the mineral N of decision L57."""
    def __init__(self, liquid):
        self._liquid = liquid

    def generateDefault(self, field, generators):
        organic_n = self.organic_n(generators)
        liquid_fraction = MANURE_LIQUID_N_FRACTION_PER_COUNTRY[generators["country"]]
        if self._liquid:
            n_per_unit = generators["liquid_manure_part_before_dilution"] * ManureModel.mix_content(
                generators["liquid_manure_proportions"], "n_available")
            n_manure = organic_n * liquid_fraction
        else:
            n_per_unit = ManureModel.mix_content(generators["solid_manure_proportions"], "n_available") / 1000.0
            n_manure = organic_n * (1.0 - liquid_fraction)
        return n_manure / n_per_unit if n_per_unit else 0.0

    @staticmethod
    def organic_n(generators):
        """Available N of the default manure, kg N/(ha and crop cycle). Not the mineral N of the template: the default
        manure follows the default mineral N."""
        mineral_share = dataloader.param("mineral_n_share_of_n_uptake")
        if generators["crop"] in N_UPTAKE_PER_KG_MAIN_PRODUCT_PER_CROP:
            return (1.0 - mineral_share) * generators["nitrogen_uptake_by_crop"]
        mineral_n = _level2(generators, "n", *MineralNitrogenDefaultGenerator.need(generators))
        if mineral_n is None:
            mineral_n = MineralNitrogenDefaultGenerator.without_ifa_rate(generators)
        return (1.0 - mineral_share) / mineral_share * mineral_n


class MineralPhosphorusPotassiumDefaultGenerator(object):
    """kg P2O5 or kg K2O/(ha and crop cycle). Crops of PK_PER_KG_MAIN_PRODUCT_PER_CROP, level 1 (decision L31): the
    P2O5 (K2O) taken off the field with the main product, yield per crop cycle x content (WFLDB Guidelines v3.0
    section 3.6.1), minus the P2O5 (K2O) of the manure in use (template or default; GRUDAF 2009 Table 39), 0 when the
    manure brings more (Guidelines section 3.6.2); level 2 where IFA gives a rate for the crop and country (decision
    L33): max(0, k x P2O5 (K2O) taken off - manure in use). Other crops: max(0, k x yield - manure in use) where IFA
    gives a rate (decision L34), which is the IFA rate at the default yield and default manure, else 0."""
    def __init__(self, nutrient):
        self._nutrient = nutrient

    def generateDefault(self, field, generators):
        need, manure = self.balance(generators, self._nutrient)
        level2 = _level2(generators, self._nutrient, need, manure)
        if level2 is not None:
            return level2
        if generators["crop"] in PK_PER_KG_MAIN_PRODUCT_PER_CROP:
            return max(0.0, need - manure)
        return 0.0

    @staticmethod
    def balance(generators, nutrient):
        """(P2O5 or K2O need, P2O5 or K2O of the manure in use), kg/(ha and crop cycle). Need: taken off with the main
        product for the crops of PK_PER_KG_MAIN_PRODUCT_PER_CROP; for the other crops the yield, the need being taken
        proportional to it with an unknown content, which cancels in the level 2 factor (decision L34)."""
        need = generators["yield_main_product_per_crop_cycle"]
        if generators["crop"] in PK_PER_KG_MAIN_PRODUCT_PER_CROP:
            need *= PK_PER_KG_MAIN_PRODUCT_PER_CROP[generators["crop"]][nutrient]
        # mix_content of the quantities: kg per m3 of undiluted liquid manure x m3, kg per t x kg of solid manure
        manure = (generators["liquid_manure_part_before_dilution"]
                  * ManureModel.mix_content(generators["liquid_manure_quantities"], nutrient)
                  + ManureModel.mix_content(generators["solid_manure_quantities"], nutrient) / 1000.0)
        return need, manure

    @classmethod
    def level1(cls, generators, nutrient):
        """Level 1 of the crops of PK_PER_KG_MAIN_PRODUCT_PER_CROP: P2O5 (K2O) taken off minus manure in use."""
        taken_off, manure = cls.balance(generators, nutrient)
        return max(0.0, taken_off - manure)


class FlatRatioRepartitionGenerator(object):
    def __init__(self, enumClass):
        self._enumClass = enumClass

    def generateDefault(self, field, generators):
        return {k: 1.0 / len(self._enumClass) for k in self._enumClass}


# Castor bean: Tree, estimated to be 0 (see ALCIG engine)
# Chickpea: Not much crop residues (https://www.saskatchewan.ca/business/agriculture-natural-resources-and-industry/agribusiness-farmers-and-ranchers/crops-and-irrigation/pulse-crop-bean-chickpea-faba-bean-lentils/chickpea/adaptation-and-varieties)
# Coriander: pdf Coriander_1 in documentation file (juste take the straw which is the main crop residue: https://books.google.ch/books?id=gR22BgAAQBAJ&pg=PA155&lpg=PA155&dq=crop+residue+coriander&source=bl&ots=NyhFs8bbXZ&sig=xUQcF__tZ61vf3pWtNgib9kKcbc&hl=en&sa=X&ved=0ahUKEwiFkIG7rrzYAhUDuRQKHbiiADIQ6AEILDAA#v=onepage&q=crop%20residue%20coriander&f=false)
# Ginger: root, estimated to be the same as cassava, turmenic, potato ? (see ALCIG engine)
# Millet: residue = straw/stover ; pdf Millet_2 in documentation file in google drive.
# Sesame seed: http://www.arccjournals.com/uploads/articles/D33414.pdf
# Turmenic: root, estimated to be the same as cassava, ginger, potato ? (see ALCIG engine)
# Pomegranate: Tree, estimated to be 0 (see ALCIG engine)
# legacy, undocumented, provisional: crop-residue N coefficients and fixed values
class NitrogenFromCropResiduesDefaultGenerator(object):
    def generateDefault(self, field, generators):
        crop = generators["crop"]
        if (crop == "carrot"):  # (YieldDM * slope + intercept*1000) * (Nag*(1-FracRemove)+Rbg-bio*Nbg)
            return (generators["yield_main_product_dry_per_crop_cycle"] * 1.07 + 1540.0) * (0.016 + 0.2 * 0.014)
        elif (crop == "linseed"):
            return (generators["yield_main_product_dry_per_crop_cycle"] * 1.13 + 850.0) * (0.008 + 0.19 * 0.008)
        elif (crop == "maizegrain"):
            return (generators["yield_main_product_dry_per_crop_cycle"] * 1.03 + 610.0) * (0.006 + 0.22 * 0.007)
        elif (crop == "oat"):
            return (generators["yield_main_product_dry_per_crop_cycle"] * 0.91 + 890.0) * (0.007 * 0.8 + 0.25 * 0.008)
        elif (crop == "peanut"):
            return (generators["yield_main_product_dry_per_crop_cycle"] * 1.07 + 1540.0) * (0.016 + 0.2 * 0.014)
        elif (crop == "potato"):
            return (generators["yield_main_product_dry_per_crop_cycle"] * 0.1 + 1060.0) * (0.019 + 0.2 * 0.014)
        elif (crop == "rapeseed"):
            return (generators["yield_main_product_dry_per_crop_cycle"] * 1.5) * (0.011 + 0.19 * 0.017)
        elif (crop == "rice"):
            return (generators["yield_main_product_dry_per_crop_cycle"] * 0.95 + 2460.0) * (0.007)
        elif (crop == "soybean"):
            return (generators["yield_main_product_dry_per_crop_cycle"] * 0.93 + 1350.0) * (0.008 + 0.19 * 0.008)
        elif (crop == "sweetcorn"):
            return (generators["yield_main_product_dry_per_crop_cycle"] * 1.03 + 610.0) * (0.006 + 0.22 * 0.007)
        elif (crop == "wheat"):
            return (generators["yield_main_product_dry_per_crop_cycle"] * 1.61 + 400.0) * (0.006 * 0.8 + 0.23 * 0.009)
        # Other formula
        elif (crop == "sugarbeet"):
            return generators["yield_main_product_dry_per_crop_cycle"] * (0.5 * 0.016 + 0.2 * 0.014)
        elif (crop == "sugarcane"):
            return generators["yield_main_product_dry_per_crop_cycle"] / 6.0 * 0.43 * 0.004
        elif (crop == "bellpepper"):
            return 52.33
        elif (crop == "cabbage_red"):
            return 180.0
        elif (crop == "cabbage_white"):
            return 180.0
        elif (crop == "chilli"):
            return 37.20
        elif (crop == "coconut"):
            return 44.0
        elif (crop == "coriander"):
            return 18.732
        elif (crop == "eggplant"):
            return 81.20
        elif (crop == "guar"):
            return 35.0
        elif (crop == "lentil"):
            return 76.87
        elif (crop == "palmtree"):
            return 159.0
        elif (crop == "pearl_millet"):
            return 18.0
        elif (crop == "sesame_seed"):
            return 12.6
        else:
            return 0.0


# legacy, undocumented, provisional: scalar default values of this table (e.g. slope length 50 m, 0.5 undiluted slurry, plastic EoL 50/50)
DEFAULTS_VALUES_GENERATORS = {
    "yield_BP1_per_crop_cycle": SimpleValueDefaultGenerator(""),
    "yield_BP2_per_crop_cycle": SimpleValueDefaultGenerator(""),
    "yield_BP3_per_crop_cycle": SimpleValueDefaultGenerator(""),
    # Cross-models defaults
    "average_annual_precipitation": AnnualPrecipitationDefaultGenerator(),
    "rainfall_erosivity": RainfallErosivityDefaultGenerator(),
    "clay_content": CropCountryMapDefaultGenerator(CLAY_CONTENT_PER_CROP_PER_COUNTRY),
    "crop_cycle_per_year": CropCyclePerYearDefaultGenerator(),
    "precipitation_per_crop_cycle": PerCropCyclePrecipitationDefaultGenerator(),
    "water_use_total": WaterUseDefaultGenerator(),
    # FAOSTAT yield is per area harvested, i.e. per crop cycle (decision L24)
    "yield_main_product_per_crop_cycle": DefaultYieldGenerator(),
    "yield_main_product_per_year": PerYearYieldDefaultGenerator(),
    "yield_main_product_dry_per_crop_cycle": DryYieldGenerator(),
    "pest_horticultural_oil": SimpleValueDefaultGenerator(0.0),
    # Fertiliser defaults
    "nitrogen_from_mineral_fert": MineralNitrogenDefaultGenerator(),
    "p2O5_from_mineral_fert": MineralPhosphorusPotassiumDefaultGenerator("p2o5"),
    "k2O_from_mineral_fert": MineralPhosphorusPotassiumDefaultGenerator("k2o"),
    "n_fertiliser_proportions": TableLookupDefaultGenerator("country", FERT_N_RATIO_PER_COUNTRY),
    "p_fertiliser_proportions": TableLookupDefaultGenerator("country", FERT_P_RATIO_PER_COUNTRY),
    "k_fertiliser_proportions": TableLookupDefaultGenerator("country", FERT_K_RATIO_PER_COUNTRY),
    "n_fertiliser_quantities": RatiosToValuesConvertor("n_fertiliser_proportions", "nitrogen_from_mineral_fert"),
    "p_fertiliser_quantities": RatiosToValuesConvertor("p_fertiliser_proportions", "p2O5_from_mineral_fert"),
    "k_fertiliser_quantities": RatiosToValuesConvertor("k_fertiliser_proportions", "k2O_from_mineral_fert"),
    "ca_from_mineral_fert": SimpleValueDefaultGenerator(0.0),
    "ca_fertiliser_proportions": FlatRatioRepartitionGenerator(CaFertiliserType),
    "ca_fertiliser_quantities": RatiosToValuesConvertor("ca_fertiliser_proportions", "ca_from_mineral_fert"),
    "zn_from_mineral_fert": SimpleValueDefaultGenerator(0.0),
    "zn_fertiliser_proportions": FlatRatioRepartitionGenerator(ZnFertiliserType),
    "zn_fertiliser_quantities": RatiosToValuesConvertor("zn_fertiliser_proportions", "zn_from_mineral_fert"),
    "soil_with_ph_under_or_7": CropCountryMapDefaultGenerator(SOIL_WITH_PH_UNDER_OR_7_PER_CROP_PER_COUNTRY),
    # Manure defaults
    "liquid_manure_part_before_dilution": SimpleValueDefaultGenerator(0.5),
    "total_manureliquid": ManureDefaultGenerator(True),
    "total_manuresolid": ManureDefaultGenerator(False),
    "liquid_manure_proportions": TableLookupDefaultGenerator("country", MANURE_LIQUID_RATIO_PER_COUNTRY),
    "solid_manure_proportions": TableLookupDefaultGenerator("country", MANURE_SOLID_RATIO_PER_COUNTRY),
    "liquid_manure_quantities": RatiosToValuesConvertor("liquid_manure_proportions", "total_manureliquid"),
    "solid_manure_quantities": RatiosToValuesConvertor("solid_manure_proportions", "total_manuresolid"),
    # Other organic fertilisers defaults
    "total_composttype": SimpleValueDefaultGenerator(0.0),
    "total_sewagesludge": SimpleValueDefaultGenerator(0.0),
    "compost_proportions": FlatRatioRepartitionGenerator(CompostType),
    "sludge_proportions": FlatRatioRepartitionGenerator(SludgeType),
    "compost_quantities": RatiosToValuesConvertor("compost_proportions", "total_composttype"),
    "sludge_quantities": RatiosToValuesConvertor("sludge_proportions", "total_sewagesludge"),
    # Seed defaults
    # L79: explicit lookup; crops without source -> legacy value or 0 with a warning; unknown crop -> KeyError
    "seeds": SowingDefaultGenerator(NB_SEEDS_PER_PARTIAL_CROP_PER_COUNTRY, SEED_MAPPING),
    "nb_seedlings": PlantingDefaultGenerator(NB_SEEDLINGS_PER_PARTIAL_CROP_PER_COUNTRY, PLANTING_MAPPING),
    "nb_planted_trees": PlantingDefaultGenerator(NB_PLANTED_TREES_PER_PARTIAL_CROP_PER_COUNTRY, PLANTING_MAPPING),
    "orchard_lifetime": OrchardLifetimeDefaultGenerator(),
    "seed_quantities": SeedQuantitiesDefaultGenerator(),
    # lu_defaults
    "organic_certified": SimpleValueDefaultGenerator("no"),
    "cultivation_type": SimpleValueDefaultGenerator("open_ground"),
    # Erosion defaults
    # DEPRECATED
    "yearly_precipitation_as_snow": TableLookupDefaultGenerator("country", YEARLY_PRECIPITATION_AS_SNOW_PER_COUNTRY),
    "slope": SlopePerCropGenerator(),
    "known_slope_pct": KnownSlopePctGenerator(),
    "slope_length": SimpleValueDefaultGenerator(50.0),
    "tillage_method": SimpleValueDefaultGenerator(TillageMethod.unknown),
    "anti_erosion_practice": SimpleValueDefaultGenerator(AntiErosionPractice.unknown),
    "support_practice_factor": SupportPracticeFactorDefaultGenerator(),
    "soil_erodibility_factor": CropCountryMapDefaultGenerator(SOIL_ERODIBILITY_FACTOR_PER_CROP_PER_COUNTRY),
    "crop_factor": TableLookupDefaultGenerator("crop", CROP_FACTOR_PER_CROP),
    # CO2 model defaults
    # L67: urea share of UAN 1.0 (IPCC 2006 p. 11.32) instead of the legacy 0.5; dolomite in kg of product
    "part_of_urea_in_UAN": ParameterDefaultGenerator("part_of_urea_in_UAN_default"),
    "magnesium_from_fertilizer": SimpleValueDefaultGenerator(0.0),
    "dolomite_applied": SimpleValueDefaultGenerator(0.0),
    "quicklime_applied": SimpleValueDefaultGenerator(0.0),
    "hydrated_lime_applied": SimpleValueDefaultGenerator(0.0),
    # Irrigation defaults
    "irrigation_types_proportions": TableLookupDefaultGenerator("country", IRR_TECH_RATIO_PER_COUNTRY),
    "irrigation_types_quantities": RatiosToValuesConvertor("irrigation_types_proportions", "water_use_total"),
    "irrigation_water_use_proportions": TableLookupDefaultGenerator("country", IRR_WATERUSE_RATIO_PER_COUNTRY),
    "irrigation_water_use_quantities": RatiosToValuesConvertor("irrigation_water_use_proportions", "water_use_total"),
    "ecoinvent_water_ratio_to_air": CountryMapLookupDefaultGenerator(EI_IRR_RATIO_TO_AIR),
    "ecoinvent_water_ratio_to_water_river": CountryMapLookupDefaultGenerator(EI_IRR_RATIO_TO_RIVER),
    "ecoinvent_water_ratio_to_water_groundwater": CountryMapLookupDefaultGenerator(EI_IRR_RATIO_TO_GROUNDWATER),
    # N model defaults
    "bulk_density_of_soil": ParameterDefaultGenerator("bulk_density_kg_m3"),
    "c_per_n_ratio": ParameterDefaultGenerator("soil_cn_ratio"),
    "considered_soil_volume": ParameterDefaultGenerator("soil_volume_m3"),
    "drained_part": SimpleValueDefaultGenerator(0.0),
    "organic_carbon_content": CropCountryMapDefaultGenerator(SOIL_CARBON_CONTENT_PER_CROP_PER_COUNTRY),
    "wet_climate_share": CropCountryMapDefaultGenerator(WET_CLIMATE_SHARE_PER_CROP_PER_COUNTRY),
    # Decision L68: dry (Mediterranean) share of the PM factors of field operations, EMEP/EEA 2023 3.D Tier 2
    "mediterranean_climate_share": CropCountryMapDefaultGenerator(MEDITERRANEAN_CLIMATE_SHARE_PER_CROP_PER_COUNTRY),
    "nitrogen_uptake_by_crop": NitrogenUptakeGenerator(),
    "norg_per_ntotal_ratio": ParameterDefaultGenerator("norg_ntot_ratio"),
    "rooting_depth": TableLookupDefaultGenerator("crop", ROOTING_DEPTH_PER_CROP),
    "nitrogen_from_crop_residues": NitrogenFromCropResiduesDefaultGenerator(),
    # Fix F2: SOC change of the land-use / land-management block (kg C/ha per cycle,
    # negative = loss) and whether the land came from forest or grassland (C:N 15 vs 11).
    # The legacy template and LUC module do not provide them: 0 and "no" unless supplied.
    "soc_change_kg_c": SimpleValueDefaultGenerator(0.0),
    "luc_from_forest_or_grassland": SimpleValueDefaultGenerator("no"),
    # Methane of flooded rice (decision L66, IPCC 2019 Vol. 4 ch. 5.5): optional inputs, None = N/A (aggregated
    # SF_w by irrigated, aggregated SF_p 1.22, cultivation period of the IPCC rice region); the water regime also
    # selects EF1FR of the N model.
    "irrigated": IrrigatedDefaultGenerator(),
    "rice_water_regime": SimpleValueDefaultGenerator(None),
    "rice_preseason_water_regime": SimpleValueDefaultGenerator(None),
    "rice_cultivation_period_days": SimpleValueDefaultGenerator(None),
    # Nitrate of the nitrogen balance (decision L77): nitrate of the irrigation water, optional template field (T18),
    # None = N/A -> no N; drainage-season rain and soil classes of the leaching coefficient
    "irrigation_water_nitrate": SimpleValueDefaultGenerator(None),
    "irrigation_water_nitrate_unit": SimpleValueDefaultGenerator(None),
    "drainage_season_precipitation": DrainageSeasonPrecipitationDefaultGenerator(),
    "leaching_soil_shares": LeachingSoilSharesDefaultGenerator(),
    "soil_mineralisation_n": SoilMineralisationDefaultGenerator(),
    # P defaults (topsoil P content, enrichment factor and delivery ratio are read by the
    # P model from data/model_parameters.csv since Fix F8)
    "land_use_category": TableLookupDefaultGenerator("crop", LAND_USE_CATEGORY_PER_CROP),
    # HM defaults
    "hm_export_with_harvest": HeavyMetalExportWithHarvestGenerator(),
    "pest_total": CropCountryMatrixLookupDefaultGenerator(TOTAL_PESTICIDES_PER_CROP_PER_COUNTRY),
    "hm_pesticides_quantities": ZeroMapDefaultGenerator(PesticideType),
    # Packaging rules
    # Pesticides rules
    "specified_pesticides": SimpleValueDefaultGenerator({}),
    # Direct outputs
    # Decision L74: dry mass and carbon content of the Master Data 3.12 product of the crop
    "yield_main_product_dry_content": MainProductPropertyGenerator(
        "dry_mass_kg_per_kg", lambda crop: 1 - WATER_CONTENT_FM_RATIO_PER_CROP[crop]),
    "yield_main_product_carbon_content": MainProductPropertyGenerator(
        "carbon_content_non_fossil_kg_per_kg_dm", lambda crop: CARBON_CONTENT_PER_CROP[crop]),
    # Co-products of template v3 (T23): [{"product", "amount" (kg FM per ha and crop cycle), "fate"}]
    "coproducts": SimpleValueDefaultGenerator([]),
    "CO2_from_main_product": CO2FromMainProductGenerator(),
    "CO2_from_yield": CO2FromYieldGenerator(),
    "energy_gross_calorific_value": EnergyGrossCalorificValueGenerator(),
    "total_plantprotection": SimpleValueDefaultGenerator(0.0),
    "total_soilcultivation": SimpleValueDefaultGenerator(0.0),
    "total_sowingplanting": SimpleValueDefaultGenerator(0.0),
    "total_fertilisation": SimpleValueDefaultGenerator(0.0),
    "total_harvesting": SimpleValueDefaultGenerator(0.0),
    "total_otherworkprocesses": SimpleValueDefaultGenerator(0.0),
    "total_machinery_gazoline": SimpleValueDefaultGenerator(0.0),
    "plantprotection_proportions": SimpleValueDefaultGenerator({Plantprotection.other: 1.0}),
    "soilcultivation_proportions": SimpleValueDefaultGenerator({Soilcultivation.other: 1.0}),
    "sowingplanting_proportions": SimpleValueDefaultGenerator({Sowingplanting.other: 1.0}),
    "fertilisation_proportions": SimpleValueDefaultGenerator({Fertilisation.other: 1.0}),
    "harvesting_proportions": SimpleValueDefaultGenerator({Harvesting.other: 1.0}),
    "otherworkprocesses_proportions": SimpleValueDefaultGenerator({OtherWorkProcesses.other: 1.0}),
    "plantprotection_quantities": RatiosToValuesConvertor("plantprotection_proportions", "total_plantprotection"),
    "soilcultivation_quantities": RatiosToValuesConvertor("soilcultivation_proportions", "total_soilcultivation"),
    "sowingplanting_quantities": RatiosToValuesConvertor("sowingplanting_proportions", "total_sowingplanting"),
    "fertilisation_quantities": RatiosToValuesConvertor("fertilisation_proportions", "total_fertilisation"),
    "harvesting_quantities": RatiosToValuesConvertor("harvesting_proportions", "total_harvesting"),
    "otherworkprocesses_quantities": RatiosToValuesConvertor("otherworkprocesses_proportions",
                                                             "total_otherworkprocesses"),
    "utilities_wateruse_ground": SimpleValueDefaultGenerator(0.0),
    "utilities_wateruse_surface": SimpleValueDefaultGenerator(0.0),
    "utilities_wateruse_non_conventional_sources": SimpleValueDefaultGenerator(0.0),
    "materials_fleece": SimpleValueDefaultGenerator(0.0),
    "materials_silage_foil": SimpleValueDefaultGenerator(0.0),
    "materials_covering_sheet": SimpleValueDefaultGenerator(0.0),
    "materials_bird_net": SimpleValueDefaultGenerator(0.0),
    "greenhouse_plastic_tunnel": SimpleValueDefaultGenerator(0.0),
    "greenhouse_glass_roof": SimpleValueDefaultGenerator(0.0),
    "greenhouse_plastic_roof": SimpleValueDefaultGenerator(0.0),
    "total_eol_plastic_disposal_fleece_and_other": EolPlasticDisposalGenerator(),
    "plastic_disposal_proportions": SimpleValueDefaultGenerator(
        {PlasticDisposal.landfill: 0.5, PlasticDisposal.incineration: 0.5}),
    "plastic_disposal_quantities": RatiosToValuesConvertor("plastic_disposal_proportions",
                                                           "total_eol_plastic_disposal_fleece_and_other"),
    "total_biowaste": SimpleValueDefaultGenerator(0.0),
    "biowaste_proportions": SimpleValueDefaultGenerator({Biowaste.other: 1.0}),
    "biowaste_quantities": RatiosToValuesConvertor("biowaste_proportions", "total_biowaste"),
    "eol_waste_water_to_treatment_facility": SimpleValueDefaultGenerator(0.0),
    "eol_waste_water_to_nature": EolWaterWasteGenerator(),
    "cod_in_waste_water": SimpleValueDefaultGenerator(0.0)
}
