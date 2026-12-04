"""Decision L84: default mineral N and N uptake behind the zero nitrogen balances of the default datasets (FC,
2026-12-04).

- Floor of L82 (DC-7) also for banana, coffee_arabica, coffee_robusta and palmtree (mineral_n_floor = yes in
  data/tree_n_requirement.csv): default mineral N = max(default, N uptake + tree N requirement); SQCB still written
  (L85: balance written for them).
- Protected-cultivation yields (yield_basis = protected in data/default_yield.csv, 30 rows): no open-ground default
  yield (error); greenhouse datasets keep the FAOSTAT yield; an open-ground dataset with its own yield has the
  dataset yield as the level 2 reference, so its default mineral N is the IFA rate.
- Cotton: N in the dry matter of Ludemann et al. 2023 (3.34 %) x dry mass of seed-cotton (0.923) + IPCC residues.
- L57 median (ifa_crop_median) without the countries whose default yield is protected (FC 2026-12-04).
- Sweet corn: where its IFA match is not exact, IFA N rate at most the median N per kg of default yield over the
  countries with an exact match (TH only) x the default yield (column ifa_n_cap of n_uptake_crop_parameters.csv).

Expected values of the brief of FC (2026-12-04), open ground, all other inputs default, at the default yield.
"""
import statistics
import warnings

import pytest

import config
import dataloader
from defaultGeneration import DefaultValuesWrapper, DEFAULTS_VALUES_GENERATORS, \
    MineralNitrogenDefaultGenerator as MN, _ifa_rate, _ifa_n_per_kg_exact_median, _ifa_n_per_kg_crop_median
from defaultMatrixYieldPerCropCycle import YIELD_BASIS_PER_CROP_PER_COUNTRY, default_yield, is_protected
from defaultTables import IFA_MINERAL_FERTILISER_PER_CROP_PER_COUNTRY as IFA, \
    IFA_MATCH_LEVEL_PER_CROP_PER_COUNTRY as IFA_LEVEL, N_UPTAKE_PER_KG_MAIN_PRODUCT_OTHER_CROPS, IFA_N_CAP_PER_CROP
from modelsSequence import ModelsSequence

ABS = 0.001
L84_FLOOR = {"banana", "coffee_arabica", "coffee_robusta", "palmtree"}
PROTECTED = {("tomato_fresh", c) for c in ("BE", "NL", "FI", "DE", "CH", "FR", "NZ", "PL")} \
    | {("tomato_processing", c) for c in ("BE", "NL", "FI", "DE", "CH", "FR", "NZ", "PL")} \
    | {("bellpepper", c) for c in ("BE", "NL", "DE", "FI", "NZ", "PL")} \
    | {("chilli", c) for c in ("BE", "NL", "DE", "FI", "NZ", "PL")} \
    | {("eggplant", c) for c in ("BE", "NL")}


def _defaults(**inputs):
    inputs.setdefault("cultivation_type", "open_ground")
    return DefaultValuesWrapper(inputs, DEFAULTS_VALUES_GENERATORS)


def _mineral_n(crop, country):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return _defaults(crop=crop, country=country)["nitrogen_from_mineral_fert"]


def _nitrate_model(crop, country):
    """N model of a default dataset (without the Master Data seed lookup, as scripts/compare_nitrate_methods.py)."""
    original = config.master_data_path
    config.master_data_path = lambda: None
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            sequence = ModelsSequence({"crop": crop, "country": country, "cultivation_type": "open_ground"})
            sequence.executeSequence()
    finally:
        config.master_data_path = original
    return sequence.nModel


def _no3(nitrate):
    return nitrate["nitrate_to_groundwater"] + nitrate["nitrate_to_surfacewater"]


# --- floor of L82 extended to banana, coffee and oil palm

def test_floor_crops_of_l84():
    # L84: floor, SQCB still written; L85: balance written
    rows = {r["crop"]: r for r in dataloader.rows("tree_n_requirement.csv")}
    for crop in L84_FLOOR:
        assert rows[crop]["mineral_n_floor"] == "yes", crop
        assert rows[crop]["nitrate_written_method"] == "balance", crop
    assert L84_FLOOR < dataloader.mineral_n_floor_crops()


@pytest.mark.parametrize("crop, country, old, new", [
    ("banana", "IN", 88.4168, 185.8249),
    ("banana", "ES", 45.6660, 232.5727),
    ("coffee_robusta", "VN", 10.0341, 171.4549),
    ("coffee_robusta", "ID", 10.0330, 50.7406),
    ("palmtree", "TH", 47.8220, 146.3396)])
def test_floor_raises_the_default(crop, country, old, new):
    defaults = _defaults(crop=crop, country=country)
    assert MN.without_floor(defaults) == pytest.approx(old, abs=ABS)
    with pytest.warns(UserWarning, match=r"default mineral N raised to the N uptake \+ tree N requirement "
                                         r"\(%.1f kg N; decisions L82, L84\)" % new):
        assert defaults["nitrogen_from_mineral_fert"] == pytest.approx(new, abs=ABS)
    assert MN.floor(defaults) == pytest.approx(new, abs=ABS)


def test_floor_below_the_default_of_banana_co():
    defaults = _defaults(crop="banana", country="CO")
    assert MN.floor(defaults) == pytest.approx(122.0, abs=0.5)
    assert _mineral_n("banana", "CO") == pytest.approx(200.0, abs=ABS)


def test_balance_of_banana_in():
    # L84: SQCB written, the balance reported; L85: the balance written
    model = _nitrate_model("banana", "IN")
    assert model.last_written_method == "balance"
    assert model.last_balance_nitrate["balance"] == pytest.approx(60.902, abs=ABS)
    assert _no3(model.last_balance_nitrate) == pytest.approx(179.193, abs=ABS)


# --- cotton: N in the dry matter

def test_cotton_n_content_on_dry_matter():
    row = {r["crop"]: r for r in dataloader.rows("n_uptake_other_crop_parameters.csv")}["cotton"]
    assert row["n_content_basis"] == "dry_matter"
    assert not row["note"].startswith("open")
    assert {r["n_content_basis"] for r in dataloader.rows("n_uptake_other_crop_parameters.csv")
            if r["crop"] != "cotton"} == {"fresh"}
    # 3.34 % N in the DM (Zhang et al. 2021) x 0.923 kg DM/kg seed-cotton = 0.0308282; IPCC residues 0.0068
    assert N_UPTAKE_PER_KG_MAIN_PRODUCT_OTHER_CROPS["cotton"] == pytest.approx(0.0376282)


@pytest.mark.parametrize("country, uptake, balance, written_no3", [
    ("MX", 172.9430, -1.900, 0.0),
    ("TR", 180.6586, 92.339, 261.025),
    ("IL", None, 36.054, 67.396)])
def test_cotton_balance(country, uptake, balance, written_no3):
    if uptake is not None:
        assert _defaults(crop="cotton", country=country)["nitrogen_uptake_by_crop"] == pytest.approx(uptake,
                                                                                                    abs=ABS)
    model = _nitrate_model("cotton", country)
    assert model.last_written_method == "balance"
    assert model.last_balance_nitrate["balance"] == pytest.approx(balance, abs=ABS)
    assert _no3(model.last_balance_nitrate) == pytest.approx(written_no3, abs=ABS)


# --- protected-cultivation yields

def test_protected_yields():
    protected = {(crop, country) for crop, countries in YIELD_BASIS_PER_CROP_PER_COUNTRY.items()
                 for country, basis in countries.items() if basis == "protected"}
    assert protected == PROTECTED
    for row in dataloader.rows("default_yield.csv"):
        if (row["crop"], row["country"]) in PROTECTED:
            assert "FAOSTAT yield of protected cultivation (decision L84)" in row["note"]


def test_open_ground_without_a_yield_raises():
    with pytest.raises(ValueError, match=r"no open-ground default yield for tomato_fresh in NL: the FAOSTAT yield is "
                                         r"a protected-cultivation yield \(decision L84\); give the yield in the "
                                         r"template"):
        _defaults(crop="tomato_fresh", country="NL")["yield_main_product_per_crop_cycle"]


@pytest.mark.parametrize("cultivation_type", ["greenhouse_open_ground_heated", "greenhouse_open_ground_unheated"])
def test_greenhouse_soil_keeps_the_faostat_yield(cultivation_type):
    defaults = _defaults(crop="tomato_fresh", country="NL", cultivation_type=cultivation_type)
    assert defaults["yield_main_product_per_crop_cycle"] == pytest.approx(446953.075)
    assert round(defaults["yield_main_product_per_crop_cycle"] / 1000.0) == 447


def test_open_ground_pairs_are_unchanged():
    assert not is_protected("tomato_fresh", "IT") and not is_protected("bellpepper", "FR")
    assert _defaults(crop="bellpepper", country="FR")["yield_main_product_per_crop_cycle"] == \
        default_yield("bellpepper", "FR")[0]


@pytest.mark.parametrize("crop, country", [("tomato_fresh", "NL"), ("bellpepper", "NL"), ("eggplant", "BE")])
def test_open_ground_with_the_providers_yield_gets_the_ifa_rate(crop, country):
    # level 2 reference at the yield of the dataset (to be confirmed by FC): the default is the IFA rate
    assert IFA[crop][country]["n"] is not None
    for given in (30000.0, 60000.0):
        defaults = _defaults(crop=crop, country=country, yield_main_product_per_crop_cycle=given)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            assert defaults["nitrogen_from_mineral_fert"] == pytest.approx(IFA[crop][country]["n"])
            for nutrient, field in (("p2o5", "p2O5_from_mineral_fert"), ("k2o", "k2O_from_mineral_fert")):
                if IFA[crop][country][nutrient] is not None and field in DEFAULTS_VALUES_GENERATORS:
                    assert defaults[field] == pytest.approx(IFA[crop][country][nutrient]), field


@pytest.mark.parametrize("crop, n_before, n_after, median_before, median_after, au_before, au_after", [
    ("bellpepper", 38, 32, 0.0055134, 0.0066983, 121.6405, 147.7833),
    ("chilli", 38, 32, 0.0055134, 0.0066983, 121.6405, 147.7833),
    ("eggplant", 38, 36, 0.0041696, 0.0041949, 90.7749, 91.3274)])
def test_l57_median_without_protected_yields(crop, n_before, n_after, median_before, median_after, au_before,
                                             au_after):
    # countries with an IFA N rate; the yield falls back to GLO where the country has no row (as since L57)
    ratios = [(rates["n"] / default_yield(crop, c)[0], default_yield(crop, c)[1])
              for c, rates in IFA[crop].items() if rates["n"] is not None and default_yield(crop, c)[0]]
    assert len(ratios) == n_before
    assert statistics.median(r for r, _ in ratios) == pytest.approx(median_before, abs=1e-7)
    assert len([r for r, basis in ratios if basis != "protected"]) == n_after
    assert _ifa_n_per_kg_crop_median(crop) == pytest.approx(median_after, abs=1e-7)
    # AU: no IFA rate, mineral N = median x default yield (L57); before: au_before
    assert IFA[crop].get("AU") is None
    defaults = _defaults(crop=crop, country="AU")
    assert defaults["nitrogen_from_mineral_fert"] == pytest.approx(au_after, abs=ABS)
    assert au_before == pytest.approx(median_before * defaults["yield_main_product_per_crop_cycle"], abs=0.01)


# --- sweet corn cap

def test_sweetcorn_cap_rule():
    assert IFA_N_CAP_PER_CROP == {"sweetcorn": "exact_crop_median"}
    assert {c for c, level in IFA_LEVEL["sweetcorn"].items() if level == "exact"} == {"TH"}
    assert _ifa_n_per_kg_exact_median("sweetcorn") == pytest.approx(
        IFA["sweetcorn"]["TH"]["n"] / default_yield("sweetcorn", "TH")[0])
    # brief: 138.221 / 9654 = 0.0143175 (default yield of TH 9654.3 kg/ha)
    assert _ifa_n_per_kg_exact_median("sweetcorn") == pytest.approx(0.0143175, abs=1e-6)


@pytest.mark.parametrize("country, old, new", [
    ("CI", 212.3130, 34.9932), ("CN", 294.2438, 136.9429), ("CH", 164.0, 26.6660), ("PE", 164.5577, 141.8838),
    ("ID", 133.5787, 75.9391), ("NZ", 113.4491, 82.1173), ("ZA", 212.3130, 152.5822),
    ("TH", 138.2214, 138.2214), ("US", 197.0, 197.0), ("FR", 76.311, 76.311)])
def test_sweetcorn_mineral_n(country, old, new):
    assert IFA["sweetcorn"][country]["n"] == pytest.approx(old, abs=ABS)
    assert _ifa_rate("sweetcorn", country, "n") == pytest.approx(new, abs=ABS)
    assert _mineral_n("sweetcorn", country) == pytest.approx(new, abs=ABS)


@pytest.mark.parametrize("country", ["CI", "CN", "TH"])
def test_sweetcorn_cap_leaves_p_and_k(country):
    # at the default yield and default manure the level 2 P2O5 and K2O are the IFA rates, as before L84
    defaults = _defaults(crop="sweetcorn", country=country)
    for nutrient, field in (("p2o5", "p2O5_from_mineral_fert"), ("k2o", "k2O_from_mineral_fert")):
        assert _ifa_rate("sweetcorn", country, nutrient) == IFA["sweetcorn"][country][nutrient]
        assert IFA["sweetcorn"][country][nutrient] is not None
        assert defaults[field] == pytest.approx(IFA["sweetcorn"][country][nutrient])


def test_no_cap_for_the_other_crops():
    assert _ifa_rate("tomato_fresh", "CI", "n") == IFA["tomato_fresh"]["CI"]["n"]
