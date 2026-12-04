"""Data completeness view of the defaults (scripts/build_data_completeness.py, data/data_completeness.csv).

The whole view is built once (all crops x the 39 countries of L58); the tests check the statuses of the three
regression crops on their default dataset, the inputs and emissions of these cells against an independent run of the
model, the greenhouse and missing-yield cases and the invariants of the CSV.
"""
import csv
import importlib.util
import time
import warnings
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


def _load_script():
    spec = importlib.util.spec_from_file_location("build_data_completeness",
                                                  ROOT / "scripts" / "build_data_completeness.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def view():
    module = _load_script()
    start = time.perf_counter()
    rows, cells, crops, countries, ctx = module.build()
    seconds = time.perf_counter() - start
    return module, rows, cells, crops, countries, seconds


def _statuses(cells, crop, country):
    return {key: dim["status"] for key, dim in cells[(crop, country)]["dims"].items()}


EXPECTED_STATUSES = {
    ("wheat", "IT"): (0.964, {
        "yield": "sourced", "planting": "sourced", "n_uptake": "derived", "mineral_n": "sourced",
        "mineral_pk": "sourced", "manure": "derived", "pesticides": "sourced", "water": "sourced",
        "soil_climate": "sourced", "nitrate": "sourced", "md_product": "sourced", "orchard_lifetime": "n/a"}),
    ("rice", "IN"): (0.918, {
        "yield": "sourced", "planting": "sourced", "n_uptake": "derived", "mineral_n": "sourced",
        "mineral_pk": "sourced", "manure": "derived", "pesticides": "sourced", "water": "sourced",
        "soil_climate": "sourced", "nitrate": "proxy", "md_product": "sourced", "orchard_lifetime": "n/a"}),
    ("apple", "FR"): (0.867, {
        "yield": "sourced", "planting": "fallback", "n_uptake": "derived", "mineral_n": "derived",
        "mineral_pk": "derived", "manure": "derived", "pesticides": "sourced", "water": "sourced",
        "soil_climate": "sourced", "nitrate": "sourced", "md_product": "sourced", "orchard_lifetime": "fallback"}),
}


@pytest.mark.parametrize("cell", sorted(EXPECTED_STATUSES))
def test_statuses_of_the_regression_crops(view, cell):
    module, rows, cells, *_ = view
    score, statuses = EXPECTED_STATUSES[cell]
    assert _statuses(cells, *cell) == statuses
    assert cells[cell]["score"] == score
    assert cells[cell]["cultivation"] == "open_ground"


def test_details_of_the_regression_crops(view):
    cells = view[2]
    wheat = cells[("wheat", "IT")]["dims"]
    assert "FAOSTAT 2021-2024, 3824.1 kg/ha" in wheat["yield"]["detail"]
    assert "IFA FUBC Italy Wheat (exact) 99.2 kg N/ha" in wheat["mineral_n"]["detail"]
    assert "Italy Wheat (exact)" in wheat["mineral_pk"]["detail"]
    assert "IFA FUBC India Rice (exact) 151.5 kg N/ha" in cells[("rice", "IN")]["dims"]["mineral_n"]["detail"]
    assert "flooded" in cells[("rice", "IN")]["dims"]["nitrate"]["detail"]
    apple = cells[("apple", "FR")]["dims"]
    assert "(group) 29.8 kg N/ha" in apple["mineral_n"]["detail"]
    assert "tree N requirement 79.0 kg N" in apple["nitrate"]["detail"]
    assert apple["orchard_lifetime"]["detail"].startswith("20 years: GLO")
    # atlas value: 1 702 400 kg a.i. / 51 215.8 ha (atlas2026_pesticides_country.csv), not a unit slip
    assert apple["pesticides"]["detail"].startswith("33239.7 g a.i./ha: Global atlas apple")


# Default dataset {crop, country, open_ground}: yield [kg/ha], N uptake and mineral N [kg N/ha] (inputs, rounded as
# the page shows them), NH3, N2O, nitrate to groundwater [kg/(ha and crop cycle)] (values of the brief, 3 decimals)
EXPECTED_VALUES = {
    ("wheat", "IT"): ("3 824.1", "91.1", "99.2", 24.409, 3.068, 313.466),
    ("rice", "IN"): ("4 267.2", "80.0", "151.5", 43.799, 3.469, 332.481),
    ("apple", "FR"): ("33 904.7", "35.6", "29.8", 6.498, 0.789, 28.012),
}
EMISSIONS = ("ammonia_total", "N2o_air", "nitrate_to_groundwater")


@pytest.mark.parametrize("cell", sorted(EXPECTED_VALUES))
def test_inputs_and_emissions_of_the_regression_crops(view, cell):
    module, rows, cells, *_ = view
    values, emissions = cells[cell]["values"], cells[cell]["emissions"]
    yield_, uptake, mineral_n, *expected = EXPECTED_VALUES[cell]
    assert (values["yield_main_product_per_crop_cycle"], values["nitrogen_uptake_by_crop"],
            values["nitrogen_from_mineral_fert"]) == (yield_, uptake, mineral_n)
    for key, value in zip(EMISSIONS, expected):
        assert emissions[key][0] == pytest.approx(value, abs=5e-4)


@pytest.mark.parametrize("cell", sorted(EXPECTED_VALUES))
def test_emissions_equal_an_independent_run_of_the_default_dataset(view, cell):
    """The view runs the model unchanged: same numbers as ModelsSequence on the default dataset."""
    import config
    from modelsSequence import ModelsSequence
    cells = view[2]
    original = config.master_data_path
    config.master_data_path = lambda: None
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            output = ModelsSequence({"crop": cell[0], "country": cell[1],
                                     "cultivation_type": "open_ground"}).executeSequence()
    finally:
        config.master_data_path = original
    assert cells[cell]["emissions"]["_yield"] == output["yield_main_product_per_crop_cycle"]
    for key, *_ in view[0].EMISSION_KEYS:
        if key in cells[cell]["emissions"]:
            assert cells[cell]["emissions"][key][0] == pytest.approx(output[key], rel=1e-6)


def test_per_kg_is_per_ha_divided_by_the_yield(view):
    cells = view[2]
    emissions = cells[("wheat", "IT")]["emissions"]
    per_ha, per_kg = emissions["nitrate_to_groundwater"]
    assert per_kg == pytest.approx(per_ha / emissions["_yield"], rel=1e-12)


def test_tomato_nl_runs_as_greenhouse_with_nitrate_zero_and_the_l81_warning(view):
    cell = view[2][("tomato_fresh", "NL")]
    assert cell["cultivation"] == "greenhouse_soil"
    assert cell["error"] == ""
    assert cell["emissions"]["nitrate_to_groundwater"][0] == 0.0
    assert any("nitrogen balance is negative" in note and "L81" in note for note in cell["notes"])
    assert cell["dims"]["nitrate"]["status"] == "warning"


def test_guar_in_has_no_yield_and_a_low_score(view):
    cell = view[2][("guar", "IN")]
    assert cell["dims"]["yield"]["status"] == "missing"
    assert cell["score"] < 0.6


def test_protected_pairs_are_greenhouse_datasets(view):
    from defaultMatrixYieldPerCropCycle import is_protected
    cells = view[2]
    greenhouse = {cell for cell, value in cells.items() if value["cultivation"] == "greenhouse_soil"}
    assert greenhouse == {cell for cell in cells if is_protected(*cell)}
    assert len(greenhouse) == 30


def test_no_cell_has_an_error_and_every_status_is_in_the_scale(view):
    module, rows, cells, crops, countries, seconds = view
    assert len(countries) == 39
    assert len(rows) == len(crops) * len(countries) * len(module.DIMENSIONS)
    assert [cell for cell, value in cells.items() if value["error"]] == []
    assert {row["status"] for row in rows} <= set(module.SCORES)
    for row in rows:
        score = module.SCORES[row["status"]]
        assert row["score"] == ("" if score is None else score)


def test_na_only_for_the_orchard_lifetime_of_crops_not_amortised(view):
    module, rows, cells, *_ = view
    amortised = {row["crop"]: row["planting_amortised_over_lifetime"] for row in module.dataloader.rows("crop_types.csv")}
    for row in rows:
        if row["status"] == "n/a":
            assert row["dimension"] == "orchard_lifetime" and amortised[row["crop"]] == "no"
        if row["dimension"] == "orchard_lifetime" and amortised[row["crop"]] == "no":
            assert row["status"] == "n/a"


def test_cell_score_is_the_mean_of_the_applicable_dimensions(view):
    cells = view[2]
    for value in cells.values():
        scores = [dim["score"] for dim in value["dims"].values() if dim["score"] is not None]
        assert value["score"] == round(sum(scores) / len(scores), 3)


def test_the_build_runs_in_under_60_seconds(view):
    assert view[5] < 60


def test_committed_csv_is_the_rebuilt_view(view):
    """The same check as the CI step (build_data_completeness.py --check)."""
    module, rows = view[0], view[1]
    assert (ROOT / "data" / "data_completeness.csv").read_text(encoding="utf-8") == module.csv_text(rows)


def test_csv_columns(view):
    with open(ROOT / "data" / "data_completeness.csv", encoding="utf-8", newline="") as f:
        assert next(csv.reader(f)) == ["crop", "country", "cultivation", "dimension", "status", "score", "detail"]
