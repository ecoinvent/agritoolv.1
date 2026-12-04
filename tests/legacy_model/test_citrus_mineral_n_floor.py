"""Decision L82 (DC-7): default mineral N of the citrus crops = max(default of L33 / L34 / level 1, N uptake + tree N
requirement), only when the provider gives no mineral N (N/A). N uptake: rule of L32 (with the 18.6 kg N of the tree
residues); tree N requirement: DC-3 (data/tree_n_requirement.csv); both at the yield of the dataset, per crop cycle.

Expected values of the brief of FC (2026-12-03), open ground, all inputs default.
"""
import warnings

import pytest

import config
import dataloader
from defaultGeneration import DefaultValuesWrapper, DEFAULTS_VALUES_GENERATORS, MineralNitrogenDefaultGenerator as MN
from modelsSequence import ModelsSequence

CITRUS = {"orange_fresh", "orange_processing", "mandarin", "lemon", "citruslime"}
ABS = 0.01


def _defaults(**inputs):
    return DefaultValuesWrapper(dict(inputs, cultivation_type="open_ground"), DEFAULTS_VALUES_GENERATORS)


def _written_nitrate(crop, country):
    """Written NO3 [kg/ha] of a default dataset (without the Master Data seed lookup, as
    scripts/compare_nitrate_methods.py)."""
    original = config.master_data_path
    config.master_data_path = lambda: None
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            sequence = ModelsSequence({"crop": crop, "country": country, "cultivation_type": "open_ground"})
            sequence.executeSequence()
    finally:
        config.master_data_path = original
    model = sequence.nModel
    written = model.last_balance_nitrate if model.last_written_method == "balance" else model.last_sqcb_nitrate
    return model.last_written_method, written["nitrate_to_groundwater"] + written["nitrate_to_surfacewater"]


def test_floor_crops_are_the_citrus_crops_and_the_crops_of_l84():
    # L84: banana, coffee and oil palm also have the floor, SQCB still written for them (test_zero_balance_doses.py)
    assert dataloader.mineral_n_floor_crops() == CITRUS | {"banana", "coffee_arabica", "coffee_robusta", "palmtree"}
    rows = {r["crop"]: r for r in dataloader.rows("tree_n_requirement.csv")}
    assert all(rows[c]["nitrate_written_method"] == "balance" for c in CITRUS)


@pytest.mark.parametrize("crop, country, old, new, uptake, tree", [
    ("orange_fresh", "ES", 45.67, 150.09, 53.10, 96.99),
    ("mandarin", "ES", 45.67, 149.11, None, None),
    ("lemon", "ES", 45.67, 101.14, None, None)])
def test_floor_raises_the_default(crop, country, old, new, uptake, tree):
    defaults = _defaults(crop=crop, country=country)
    assert MN.without_floor(defaults) == pytest.approx(old, abs=ABS)
    with pytest.warns(UserWarning, match=r"default mineral N raised to the N uptake \+ tree N requirement "
                                         r"\(%.1f kg N; decisions L82, L84\)" % new):
        assert defaults["nitrogen_from_mineral_fert"] == pytest.approx(new, abs=ABS)
    if uptake is not None:
        assert defaults["nitrogen_uptake_by_crop"] == pytest.approx(uptake, abs=ABS)
        assert MN.floor(defaults) - defaults["nitrogen_uptake_by_crop"] == pytest.approx(tree, abs=ABS)


def test_floor_below_the_default_leaves_it_unchanged():
    defaults = _defaults(crop="orange_fresh", country="MX")
    assert MN.floor(defaults) == pytest.approx(107.76, abs=ABS)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        assert defaults["nitrogen_from_mineral_fert"] == pytest.approx(116.66, abs=ABS)
    assert not [w for w in caught if "L82" in str(w.message)]


def test_floor_follows_the_yield_and_crop_cycles():
    defaults = _defaults(crop="orange_fresh", country="ES", yield_main_product_per_crop_cycle=20000.0,
                         crop_cycle_per_year=1.0)
    assert MN.floor(defaults) == pytest.approx(defaults["nitrogen_uptake_by_crop"] + 4.62 * 20.0)


def test_floor_never_changes_a_given_mineral_n():
    defaults = _defaults(crop="orange_fresh", country="ES", nitrogen_from_mineral_fert=10.0)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        assert defaults["nitrogen_from_mineral_fert"] == 10.0
    assert not caught


@pytest.mark.parametrize("crop", ["apple", "pear", "olive", "wheat", "cocoa", "tea"])
def test_no_floor_outside_the_floor_crops(crop):
    assert MN.floor(_defaults(crop=crop, country="ES")) is None


def test_floor_does_not_change_the_default_manure():
    # the manure is not subtracted and does not follow the floor: organic share of the N uptake (L29)
    defaults = _defaults(crop="orange_fresh", country="ES")
    raised = _defaults(crop="orange_fresh", country="ES", nitrogen_from_mineral_fert=MN.without_floor(defaults))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        for field in ("liquid_manure_quantities", "solid_manure_quantities"):
            assert defaults[field] == raised[field], field


@pytest.mark.parametrize("crop, country, method, nitrate", [
    ("orange_fresh", "ES", "balance", 126.56),
    ("mandarin", "ES", "balance", 126.00),
    ("lemon", "ES", "balance", 136.78),
    ("orange_fresh", "MX", "balance", 278.36)])
def test_written_nitrate_of_the_default_citrus_datasets(crop, country, method, nitrate):
    written_method, value = _written_nitrate(crop, country)
    assert written_method == method
    assert value == pytest.approx(nitrate, abs=ABS)
