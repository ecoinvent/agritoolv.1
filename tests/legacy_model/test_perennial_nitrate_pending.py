"""Decision L85: DC-6 for the perennial crops left on SQCB after L82-L84 (brief of FC, 2026-12-04).

- Balance written (nitrate_written_method = balance, sqcb_reason empty) for banana, coffee_arabica, coffee_robusta,
  palmtree, mango, raspberry and blueberry; their default mineral N keeps the floor of L84 where mineral_n_floor = yes.
- SQCB kept after evaluation (sqcb_reason = evaluated) for pineapple, cocoa, coconut, tea and cashew; pending for
  cranberry, pomegranate and mulberry (tree N requirement 0 without a source).
- DC-9: the negative-balance warning of DC-4 is active for the 7 crops; the warning 'tree N requirement not available'
  stays silent (sourced terms of L83).

Expected values of the brief of FC (2026-12-04), open ground, all other inputs default, at the default yield: written
NO3 [kg NO3/ha] with SQCB written (main b39c768, L84) and with the balance written (L85).
"""
import warnings

import pytest

import config
import dataloader
from models import nitratebalance as nb
from models.atomicmass import N_TO_NO3_FACTOR
from modelsSequence import ModelsSequence
from test_nitrate_balance import _model
from test_nitrate_balance_written import NEGATIVE

ABS = 0.001
L85_BALANCE = ("banana", "coffee_arabica", "coffee_robusta", "palmtree", "mango", "raspberry", "blueberry")
L85_EVALUATED = ("pineapple", "cocoa", "coconut", "tea", "cashew")
PENDING = ("cranberry", "pomegranate", "mulberry")
EF5 = 0.011  # IPCC 2019 Table 11.3, as in the indirect N2O of the model
N2O_PER_N2O_N = 44.013 / 28.0134


def _run(crop, country, written_method=None):
    """(N model, output) of a default dataset without the Master Data seed lookup (as
    scripts/compare_nitrate_methods.py); written_method forces the state before L85."""
    original = config.master_data_path, nb.written_method
    config.master_data_path = lambda: None
    if written_method:
        nb.written_method = lambda c, regime: written_method
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            sequence = ModelsSequence({"crop": crop, "country": country, "cultivation_type": "open_ground"})
            output = sequence.executeSequence()
    finally:
        config.master_data_path, nb.written_method = original
    return sequence.nModel, output


def _written_no3(output):
    return output["nitrate_to_groundwater"] + output["nitrate_to_surfacewater"]


def test_columns_of_l85():
    rows = {r["crop"]: r for r in dataloader.rows("tree_n_requirement.csv")}
    for crop in L85_BALANCE:
        assert rows[crop]["nitrate_written_method"] == "balance" and rows[crop]["sqcb_reason"] == "", crop
    for crop in L85_EVALUATED:
        assert rows[crop]["nitrate_written_method"] == "sqcb" and rows[crop]["sqcb_reason"] == "evaluated", crop
    for crop in PENDING:
        assert rows[crop]["nitrate_written_method"] == "sqcb" and rows[crop]["sqcb_reason"] == "pending", crop
        assert rows[crop]["no_source_warning"] == "yes", crop


@pytest.mark.parametrize("crop", L85_BALANCE)
def test_balance_written(crop):
    assert nb.written_method(crop, None) == "balance"


@pytest.mark.parametrize("crop", L85_EVALUATED + PENDING)
def test_sqcb_kept(crop):
    assert nb.written_method(crop, None) == "sqcb"


@pytest.mark.parametrize("crop, country, sqcb, balance", [
    ("banana", "ES", 276.699, 229.631),
    ("coffee_robusta", "VN", 332.489, 235.909),
    ("palmtree", "ID", 1076.671, 186.435),
    ("mango", "IN", 349.083, 346.521),
    ("blueberry", "US", 287.166, 278.704)])
def test_written_nitrate_of_the_brief(crop, country, sqcb, balance):
    before, output_before = _run(crop, country, written_method="sqcb")
    after, output_after = _run(crop, country)
    assert before.last_written_method == "sqcb" and after.last_written_method == "balance"
    assert _written_no3(output_before) == pytest.approx(sqcb, abs=ABS)
    assert _written_no3(output_after) == pytest.approx(balance, abs=ABS)
    # SQCB stays computed next to the balance
    sqcb_now = after.last_sqcb_nitrate
    assert sqcb_now["nitrate_to_groundwater"] + sqcb_now["nitrate_to_surfacewater"] == pytest.approx(sqcb, abs=ABS)
    # indirect N2O (EF5) follows the written NO3-N; NH3 does not change
    no3_n_change = (balance - sqcb) / N_TO_NO3_FACTOR
    assert output_after["N2o_air"] - output_before["N2o_air"] == pytest.approx(
        no3_n_change * EF5 * N2O_PER_N2O_N, abs=1e-4)
    assert output_after["ammonia_total"] == pytest.approx(output_before["ammonia_total"])


@pytest.mark.parametrize("crop", L85_BALANCE)
def test_negative_balance_warns_for_the_crops_of_l85(crop):
    # DC-9: the warning of DC-4 is active once the balance is written
    with pytest.warns(UserWarning, match="nitrogen balance is negative"):
        model = _model(crop=crop, **NEGATIVE)
        result = model.compute()
    assert model.last_written_method == "balance"
    assert result["m_N_nitrate_to_groundwater"] == 0.0 and result["m_N_nitrate_to_surfacewater"] == 0.0


@pytest.mark.parametrize("crop", L85_BALANCE)
def test_no_missing_tree_term_warning_for_the_crops_of_l85(crop):
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        model = _model(crop=crop, nitrogen_from_mineral_fert=300.0)
        model.compute()
    assert model.last_written_method == "balance"
    assert model.last_balance_nitrate["tree_n_requirement_missing"] is False
    assert not [w for w in caught if "tree N requirement" in str(w.message)]


@pytest.mark.parametrize("crop", L85_EVALUATED)
def test_negative_balance_does_not_warn_for_the_crops_kept_on_sqcb(crop):
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        model = _model(crop=crop, **NEGATIVE)
        model.compute()
    assert model.last_written_method == "sqcb"
    assert not [w for w in caught if "balance is negative" in str(w.message)]
