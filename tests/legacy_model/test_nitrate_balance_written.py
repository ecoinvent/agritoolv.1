"""Decision L81: nitrate of the nitrogen balance written for the annual crops (DC-1), Mh / 1.2 (DC-2) and the tree N
requirement (DC-3) for the perennial crops, zeros with a warning (DC-4), livestock-unit correction of Mh (DC-5).
Decision L82: balance written for 13 perennial crops, chosen in column nitrate_written_method of
data/tree_n_requirement.csv (DC-6, DC-8); DC-4 warning active for them (DC-9). The citrus floor (DC-7) is tested in
test_citrus_mineral_n_floor.py. Decision L83: sourced tree N requirement for 11 crops (12 rows signed by FC 2026-12-04, SQCB still
written; expected values at the default yields of data/default_yield.csv from the brief of FC, 2026-12-04, banana
3.0 kg N/t chosen by FC). Decision L85: balance written for 7 of them (banana, coffee arabica and robusta, oil palm,
mango, raspberry, blueberry; 20 perennial crops with the balance); pineapple, cocoa, coconut, tea and cashew stay on SQCB
with sqcb_reason evaluated, cranberry, pomegranate and mulberry with sqcb_reason pending (test_perennial_nitrate_pending.py).

Expected values computed independently from the brief of FC (2026-12-03). The brief rounded the leaching coefficient of
wheat_IT to 0.5238 (NO3-N 43.6250, NO3 193.12, 135.18 / 57.94 / 3.4830); the exact coefficient 0.523756 gives NO3-N 43.6214,
NO3 193.10 and the values confirmed by FC: 135.172 / 57.931 / 3.48295.
"""
import csv
import warnings

import pytest

import dataloader
import regression_support as rs
from models import nitratebalance as nb
from models import soilmineralisation as sm
from models.atomicmass import N_TO_NO3_FACTOR
from test_nitrate_balance import BALANCE_TERMS, _model, _sequence

REL = 1e-3


# --- DC-1: written method -----------------------------------------------------------------------------------------

# Decision L82 (DC-6): the balance is written for these 13 perennial crops; L85: and for 7 more; SQCB for the other 10
L85_BALANCE = ("banana", "coffee_arabica", "coffee_robusta", "palmtree", "mango", "raspberry", "blueberry")
PERENNIAL_BALANCE = ("apple", "pear", "apricot", "peach", "almond", "orange_fresh", "orange_processing", "mandarin",
                     "lemon", "citruslime", "asparagus_green", "asparagus_white", "sugarcane") + L85_BALANCE
SQCB_EVALUATED = ("olive", "grape", "pineapple", "cocoa", "coconut", "tea", "cashew")
SQCB_PENDING = ("cranberry", "pomegranate", "mulberry")


@pytest.mark.parametrize("crop", PERENNIAL_BALANCE + ("wheat", "maizegrain", "potato"))
def test_written_method_balance(crop):
    assert nb.written_method(crop, None) == "balance"


@pytest.mark.parametrize("crop", SQCB_EVALUATED + SQCB_PENDING)
def test_written_method_sqcb(crop):
    assert nb.written_method(crop, None) == "sqcb"


@pytest.mark.parametrize("regime, expected", [
    (None, "sqcb"), ("N/A", "sqcb"), ("continuously_flooded", "sqcb"), ("multiple_drainage", "sqcb"),
    ("upland", "balance")])
def test_written_method_of_rice(regime, expected):
    assert nb.written_method("rice", regime) == expected


def test_written_method_follows_crop_types_and_the_tree_table():
    tree = {r["crop"]: r for r in dataloader.rows("tree_n_requirement.csv")}
    for crop, row in dataloader.table("crop_types.csv", numeric=False).items():
        if row["flooded"] == "yes":
            continue
        if row["planting_amortised_over_lifetime"] == "yes":
            expected = tree[crop]["nitrate_written_method"]
        else:
            expected = "balance"
        assert nb.written_method(crop, None) == expected, crop
    assert {c for c, r in tree.items() if r["nitrate_written_method"] == "balance"} == set(PERENNIAL_BALANCE)


def test_no_perennial_crop_without_a_tree_term_source_is_written_with_the_balance():
    # DC-9: the warning "tree N requirement not available" stays silent
    for row in dataloader.rows("tree_n_requirement.csv"):
        if row["no_source_warning"] == "yes":
            assert row["nitrate_written_method"] == "sqcb", row["crop"]


# --- DC-5: livestock units ----------------------------------------------------------------------------------------

@pytest.mark.parametrize("manure_n_per_year, expected", [
    (0.0, 0.90), (110.0, 1.00), (220.0, 1.10), (440.0, 1.30), (46.0 * 1.26316, 0.95282), (25.5, 0.92318)])
def test_corr_lu(manure_n_per_year, expected):
    assert sm.corr_lu(manure_n_per_year) == pytest.approx(expected, abs=1e-5)


def test_livestock_units_of_wheat_it():
    assert sm.livestock_units(46.0 * 1.26316) == pytest.approx(0.52823, abs=1e-5)


def test_corr_lu_uses_the_manure_n_of_the_year_only():
    # nitrogen_from_all_manure x crop_cycle_per_year; other organic fertilisers are not livestock manure
    base = dict(soil_mineralisation_n=100.0, crop_cycle_per_year=2.0)
    model = _model(nitrogen_from_all_manure=55.0, **base)
    model.compute()
    assert model.last_balance_nitrate["corr_lu"] == pytest.approx(1.0)
    assert model.last_balance_nitrate["soil_mineralisation_n"] == pytest.approx(50.0)
    model = _model(nitrogen_from_other_orga_fert=110.0, **base)
    model.compute()
    assert model.last_balance_nitrate["corr_lu"] == pytest.approx(0.90)


# --- DC-2: perennial Mh -------------------------------------------------------------------------------------------

def test_perennial_mineralisation_is_divided_by_1_2():
    assert sm.perennial_divisor() == pytest.approx(1.2)
    annual = _model(soil_mineralisation_n=120.0, nitrogen_from_all_manure=110.0)
    perennial = _model(crop="apple", soil_mineralisation_n=120.0, nitrogen_from_all_manure=110.0)
    annual.compute()
    perennial.compute()
    assert annual.last_balance_nitrate["soil_mineralisation_n"] == pytest.approx(120.0)
    assert perennial.last_balance_nitrate["soil_mineralisation_n"] == pytest.approx(100.0)


# --- DC-3: tree N requirement -------------------------------------------------------------------------------------

@pytest.mark.parametrize("crop, yield_kg, cycles, expected, no_source", [
    ("apple", 35000.0, 1.0, 79.0, False),
    ("pear", 20000.0, 1.0, 79.0, False),
    ("orange_fresh", 30000.0, 1.0, 138.6, False),
    ("mandarin", 30000.0, 1.0, 156.6, False),
    ("olive", 2600.0, 1.0, 13.26, False),
    ("grape", 8000.0, 1.0, 30.0, False),
    ("grape", 8000.0, 2.0, 15.0, False),         # per_ha x t, t = 1 / crop_cycle_per_year
    ("wheat", 8000.0, 1.0, 0.0, False),
    ("cranberry", 8000.0, 1.0, 0.0, True),
    ("pomegranate", 8000.0, 1.0, 0.0, True),
    ("mulberry", 8000.0, 1.0, 0.0, True),
    ("asparagus_green", 5000.0, 1.0, 0.0, False),
    ("sugarcane", 70000.0, 1.0, 0.0, False)])
def test_tree_n_requirement(crop, yield_kg, cycles, expected, no_source):
    assert nb.tree_n_requirement(crop, yield_kg, cycles) == (pytest.approx(expected), no_source)


# Decision L83: default yields of data/default_yield.csv (kg/ha and crop cycle, 1 cycle per year)
L83_CASES = [
    ("tea", "KE", 2493.939, 321.7),             # 129 kg N/t made tea
    ("banana", "EC", 38960.95, 116.9),          # 3.0 kg N/t
    ("pineapple", "CR", 66568.1, 346.2),        # 5.2 kg N/t
    ("coffee_arabica", "BR", 1708.0, 63.2),     # 37 kg N/t green beans
    ("coffee_robusta", "BR", 1708.0, 63.2),
    ("cashew", "VN", 1195.0, 104.0),            # 87 kg N/t nuts
    ("mango", "IN", 9757.775, 17.6),            # 1.8 kg N/t
    ("palmtree", "ID", 17353.55, 34.7),         # 2.0 kg N/t FFB
    ("cocoa", "CI", 501.9, 88.0),               # per_ha
    ("coconut", "ID", 6440.075, 41.3),
    ("blueberry", "US", 7046.075, 45.0),
    ("raspberry", "RU", 6737.2, 30.0)]


@pytest.mark.parametrize("crop, country, yield_kg, expected", L83_CASES)
def test_l83_tree_n_requirement_at_the_default_yield(crop, country, yield_kg, expected):
    rows = {(r["crop"], r["country"]): r for r in dataloader.rows("default_yield.csv")}
    assert float(rows[(crop, country)]["yield_kg_per_ha_crop_cycle"]) == pytest.approx(yield_kg)
    assert nb.tree_n_requirement(crop, yield_kg, 1.0) == (pytest.approx(expected, abs=0.05), False)


def test_l83_crops_written_method_of_l85():
    # L83: balance check only; L85: balance written for 7 of the 11 crops, SQCB after evaluation for the other 5
    for crop, *_ in L83_CASES:
        assert nb.written_method(crop, None) == ("balance" if crop in L85_BALANCE else "sqcb"), crop


def test_sqcb_reason_follows_the_written_method():
    # L83: report groups (c) evaluated and (d) pending; L85: evaluated olive, grape, pineapple, cocoa, coconut, tea and
    # cashew, pending cranberry, pomegranate and mulberry (0 without a source)
    for row in dataloader.rows("tree_n_requirement.csv"):
        if row["nitrate_written_method"] == "balance":
            assert row["sqcb_reason"] == "", row["crop"]
        else:
            assert row["sqcb_reason"] == ("evaluated" if row["crop"] in SQCB_EVALUATED else "pending"), row["crop"]
    pending = {r["crop"] for r in dataloader.rows("tree_n_requirement.csv") if r["sqcb_reason"] == "pending"}
    assert pending == set(SQCB_PENDING)


def test_tree_table_covers_the_perennial_crops_and_is_signed():
    perennials = {c for c, r in dataloader.table("crop_types.csv", numeric=False).items()
                  if r["planting_amortised_over_lifetime"] == "yes"}
    rows = dataloader.rows("tree_n_requirement.csv")
    assert {r["crop"] for r in rows} == perennials and len(rows) == 30
    proposed = set(L85_BALANCE) | set(SQCB_EVALUATED) - {"olive", "grape"}   # L85: until FC signs them in the PR
    for row in rows:
        if row["crop"] in proposed:
            assert row["status"] == "proposed" and row["reviewed_by"] == "", row["crop"]
        else:
            assert row["status"] == "signed" and row["reviewed_by"] == "FC", row["crop"]
        if float(row["tree_n_requirement"]) > 0.0:
            assert row["source"] and row["no_source_warning"] == "no", row["crop"]
        else:
            assert not row["source"], row["crop"]
    warned = {r["crop"] for r in rows if r["no_source_warning"] == "yes"}
    assert warned == {"pomegranate", "mulberry", "cranberry"}


def test_tree_term_is_in_the_balance_only():
    model = _model(crop="apple", nitrogen_from_mineral_fert=200.0, nitrogen_uptake_by_crop=20.0)
    model.compute()
    assert model.nitrogen_uptake_by_crop == 20.0
    assert model.last_balance_nitrate["n_uptake"] == -20.0
    assert model.last_balance_nitrate["tree_n_requirement_n"] == pytest.approx(-79.0)


def test_missing_tree_term_warns_only_when_the_balance_is_written(monkeypatch):
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        model = _model(crop="cranberry", nitrogen_from_mineral_fert=300.0)
        model.compute()
    assert model.last_written_method == "sqcb"
    assert model.last_balance_nitrate["tree_n_requirement_missing"] is True
    assert not [w for w in caught if "tree N requirement" in str(w.message)]
    monkeypatch.setattr(nb, "written_method", lambda crop, regime: "balance")
    with pytest.warns(UserWarning, match="tree N requirement not available for cranberry: 0 in the nitrogen balance"):
        _model(crop="cranberry", nitrogen_from_mineral_fert=300.0).compute()


@pytest.mark.parametrize("crop", ("tea", "banana", "pineapple", "coffee_arabica", "coffee_robusta", "cashew", "mango",
                                  "palmtree", "cocoa", "coconut", "blueberry", "raspberry"))
def test_l83_crops_do_not_warn_when_the_balance_is_written(crop, monkeypatch):
    monkeypatch.setattr(nb, "written_method", lambda c, regime: "balance")
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        model = _model(crop=crop, nitrogen_from_mineral_fert=300.0)
        model.compute()
    assert model.last_balance_nitrate["tree_n_requirement_missing"] is False
    assert model.last_balance_nitrate["tree_n_requirement_n"] < 0.0
    assert not [w for w in caught if "tree N requirement" in str(w.message)]


# --- DC-4: negative balance ---------------------------------------------------------------------------------------

NEGATIVE = dict(nitrogen_from_mineral_fert=50.0, nitrogen_uptake_by_crop=150.0, drainage_season_precipitation=400.0)


def test_negative_balance_warns_for_an_annual_crop():
    # 50 - 150 - NOx-N 50 x 0.012174 - direct N2O-N 50 x 0.016 (EF1 wet) = -101.4
    with pytest.warns(UserWarning, match=r"nitrogen balance is negative \(-101\.4 kg N\), nitrate leaching 0"):
        model = _model(**NEGATIVE)
        result = model.compute()
    assert model.last_balance_nitrate["balance"] < 0.0
    assert result["m_N_nitrate_to_groundwater"] == 0.0 and result["m_N_nitrate_to_surfacewater"] == 0.0


def test_negative_balance_does_not_warn_for_a_perennial_crop_with_sqcb_written():
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        model = _model(crop="olive", **NEGATIVE)
        model.compute()
    assert model.last_written_method == "sqcb"
    assert model.last_balance_nitrate["balance"] < 0.0
    assert not [w for w in caught if "balance is negative" in str(w.message)]


def test_negative_balance_warns_for_a_perennial_crop_with_the_balance_written():
    # DC-9: the warning of DC-4 is active for the crops of DC-6
    with pytest.warns(UserWarning, match="nitrogen balance is negative"):
        model = _model(crop="apple", **NEGATIVE)
        result = model.compute()
    assert model.last_written_method == "balance"
    assert result["m_N_nitrate_to_groundwater"] == 0.0 and result["m_N_nitrate_to_surfacewater"] == 0.0


# --- written outputs of the regression cases ----------------------------------------------------------------------

def test_wheat_it_writes_the_balance():
    sequence, output = _sequence("wheat_IT")
    model = sequence.nModel
    assert model.last_written_method == "balance"
    result = model.last_balance_nitrate
    assert result["soil_mineralisation_n"] == pytest.approx(118.02 * 0.95282 * 0.791667, rel=REL)  # 89.0246
    assert result["balance"] == pytest.approx(83.2857, rel=REL)
    assert result["no3_as_n"] == pytest.approx(43.6214, rel=REL)
    assert output["nitrate_to_groundwater"] == pytest.approx(135.172, rel=REL)
    assert output["nitrate_to_surfacewater"] == pytest.approx(57.931, rel=REL)
    # 3.2364 + (43.6214 - 29.3579) x 0.011 x 44.013 / 28.0134
    assert output["N2o_air"] == pytest.approx(3.48295, rel=REL)
    expected = rs.load_expected("wheat_IT")
    assert output["Nox_as_n2o_air"] == pytest.approx(expected["Nox_as_n2o_air"])
    # SQCB stays computed
    assert model.last_sqcb_nitrate["no3_as_n"] == pytest.approx(29.3579, rel=REL)
    assert (model.last_sqcb_nitrate["nitrate_to_groundwater"]
            == pytest.approx(90.9731, rel=REL))


def test_apple_fr_writes_the_balance():
    # Decision L82: 157.418 / 17.4909 / 2.39456 (SQCB, 86f479b) -> balance NO3-N 43.3844 (SQCB 39.512);
    # N2O = 2.39456 + (43.3844 - 39.512) x 0.011 x 44.013 / 28.0134 = 2.4615; mineral N given (80): no floor
    sequence, output = _sequence("apple_FR")
    model = sequence.nModel
    assert model.last_written_method == "balance"
    assert model.nitrogen_from_mineral_fert == 80.0
    result = model.last_balance_nitrate
    for term, expected in BALANCE_TERMS["apple_FR"].items():
        assert result[term] == pytest.approx(expected, abs=1e-4), term
    assert result["no3_as_n"] == pytest.approx(43.3844, rel=REL)
    assert model.last_sqcb_nitrate["no3_as_n"] == pytest.approx(39.512, rel=REL)
    assert output["nitrate_to_groundwater"] == pytest.approx(172.849, rel=REL)
    assert output["nitrate_to_surfacewater"] == pytest.approx(19.2054, rel=REL)
    assert output["nitrate_to_groundwater"] == pytest.approx(9.0 * output["nitrate_to_surfacewater"])
    assert output["N2o_air"] == pytest.approx(2.39456 + 3.8724 * 0.011 * 44.013 / 28.0134, rel=REL)
    assert output["N2o_air"] == pytest.approx(2.4615, rel=REL)
    nitrate = result["nitrate_to_groundwater"] + result["nitrate_to_surfacewater"]
    assert nitrate == pytest.approx(result["no3_as_n"] * N_TO_NO3_FACTOR)


def test_rice_in_is_unchanged():
    sequence, output = _sequence("rice_IN")
    assert sequence.nModel.last_written_method == "sqcb"
    assert sequence.nModel.last_balance_nitrate is None
    assert output["nitrate_to_groundwater"] == pytest.approx(161.81, rel=REL)
    assert output["nitrate_to_surfacewater"] == 0.0
    assert output["N2o_air"] == pytest.approx(2.6373, rel=REL)
