"""Decision L80: soil N mineralisation Mh of the nitrogen balance after SALCA-NO3 (Richner et al. 2014 Table 3 and
Annex 1; correction factors of the Agroscope SALCA code v1.0.1, SALCAnitrate_field.py lines 648-651 and 659).

Expected values computed independently from the formulas of the brief (FC 2026-11-30), tolerance 1e-3 relative.
"""
import pytest

import dataloader
from defaultGeneration import DefaultValuesWrapper, DEFAULTS_VALUES_GENERATORS
from models import soilmineralisation as sm
from models.atomicmass import N_TO_NO3_FACTOR
from test_nitrate_balance import BALANCE_TERMS, _model, _sequence

REL = 1e-3
MONTHS = ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec")


@pytest.mark.parametrize("humus, clay, expected", [
    (2.0, 15.0, 1.0),
    (2.2, 25.6, 0.8999),
    (2.7, 20.7, 0.9670),
    (15.0, 10.0, 1.635),
    (20.0, 60.0, 0.715),    # humus capped at 15, clay at 50
    (1.0, 45.0, 0.690),
])
def test_corr_clay_humus(humus, clay, expected):
    assert sm.corr_clay_humus(humus, clay) == pytest.approx(expected, rel=REL)


@pytest.mark.parametrize("bulk, expected", [(1350.0, 1.0), (1300.0, 0.96296)])
def test_corr_dens(bulk, expected):
    assert sm.corr_dens(bulk) == pytest.approx(expected, rel=REL)


def test_temperature_slope_is_derived():
    assert sm.temperature_slope() == pytest.approx((120.0 - 91.7) / 4.7)
    assert sm.temperature_slope() == pytest.approx(6.02, rel=REL)


# T_valley = 10.16 degC (FC 2026-11-30; the brief computed these values with 10.1: 9.3 -> 0.9599, 5.4 -> 0.7642)
@pytest.mark.parametrize("temperature, expected", [
    (12.0, 1.0), (10.16, 1.0), (10.1, 0.99699), (9.3, 0.95685), (5.4, 0.76116), (0.1, 0.5), (-2.0, 0.5),
])
def test_f_climate(temperature, expected):
    assert sm.f_climate(temperature) == pytest.approx(expected, rel=REL)


def test_humus_from_organic_carbon():
    assert sm.humus_pct(1.0) == pytest.approx(1.72)


def test_functions_accept_arrays():
    np = pytest.importorskip("numpy")
    assert list(sm.f_climate(np.array([12.0, 5.4, -2.0]))) == pytest.approx([1.0, 0.76116, 0.5], rel=REL)
    assert list(sm.corr_clay_humus(np.array([2.0, 20.0]), np.array([15.0, 60.0]))) == pytest.approx([1.0, 0.715])


# --- Table 3 and Table 14 of the report --------------------------------------------------------------------------

def _monthly(table):
    return {r["region"]: r for r in dataloader.rows(sm.MONTHLY) if r["table"] == table}


def test_table3_annual_values():
    rows = _monthly("Table 3")
    assert {k: float(r["year_kg_n_ha_yr"]) for k, r in rows.items()} == {"valley": 120.0, "hill": 110.0,
                                                                          "mountain": 92.0}
    # the printed integers sum to 121, 114 and 92 (rounding; hill March and April differ from Table 14)
    sums = {k: sum(float(r[m + "_kg_n_ha"]) for m in MONTHS) for k, r in rows.items()}
    assert sums == {"valley": 121.0, "hill": 114.0, "mountain": 92.0}


def test_table14_decimals_sum_to_the_annual_values():
    rows = _monthly("Table 14")
    assert {k: float(r["year_kg_n_ha_yr"]) for k, r in rows.items()} == {"valley": 120.0, "hill": 110.0,
                                                                          "mountain": 91.7}
    for row in rows.values():
        assert sum(float(row[m + "_kg_n_ha"]) for m in MONTHS) == pytest.approx(float(row["year_kg_n_ha_yr"]),
                                                                                abs=0.15)


def test_parameters_match_the_table():
    rows = _monthly("Table 14")
    assert sm.par("mh_reference_valley") == float(rows["valley"]["year_kg_n_ha_yr"])
    assert sm.par("mh_reference_mountain") == float(rows["mountain"]["year_kg_n_ha_yr"])


# --- Mh and the balance --------------------------------------------------------------------------------------------

def _mh(humus, clay, bulk, temperature=12.0):
    return sm.mh_annual(sm.corr_clay_humus(humus, clay), sm.corr_dens(bulk), sm.f_climate(temperature))


def test_mh_annual_and_per_cycle():
    mh = _mh(2.2, 25.6, 1300.0)
    assert mh == pytest.approx(103.99, rel=REL)
    model = _model(soil_mineralisation_n=mh, crop_cycle_per_year=1.0 / 0.792)
    model.compute()
    # no manure: corr_LU 0.90 (decision L81, DC-5); 103.99 x 0.90 x 0.792 = 74.12 (L80: 82.36)
    assert model.last_balance_nitrate["soil_mineralisation_n"] == pytest.approx(74.12, rel=REL)


def test_crop_residue_n_is_not_in_the_balance():
    with_residues = _model(nitrogen_from_crop_residues=60.0, nitrogen_from_mineral_fert=200.0)
    without = _model(nitrogen_from_crop_residues=0.0, nitrogen_from_mineral_fert=200.0)
    with_residues.compute()
    without.compute()
    assert "crop_residue_n" not in with_residues.last_balance_nitrate
    assert with_residues.last_balance_nitrate["balance"] == pytest.approx(without.last_balance_nitrate["balance"])


# Regression cases with Da 1300 and f 1 as fixed test inputs (brief of FC, 2026-11-30), not the table values.
# Decision L81: x corr_LU (wheat_IT 0.95282, apple_FR 0.92318), apple_FR / 1.2 and tree N requirement -79.0:
# wheat_IT 103.99 x 0.95282 x 0.791667 = 78.44, balance 72.70, NO3 168.57 (L80: 82.36, 76.62, 177.7);
# apple_FR 111.74 x 0.92318 / 1.2 = 85.96, balance 51.52, NO3 167.78 (L80: 111.74, 156.30, 509.0).
CASES = {
    "wheat_IT": {"humus": 2.2, "clay": 25.6, "mh": 103.99, "mh_cycle": 78.44, "balance": 72.70,
                 "coefficient": 0.5238, "no3": 168.57},
    "apple_FR": {"humus": 2.7, "clay": 20.7, "mh": 111.74, "mh_cycle": 85.96, "balance": 51.52,
                 "coefficient": 0.7356, "no3": 167.78},
}


@pytest.mark.parametrize("name", sorted(CASES))
def test_balance_of_the_regression_cases_with_mh(name):
    case = CASES[name]
    mh = _mh(case["humus"], case["clay"], 1300.0)
    assert mh == pytest.approx(case["mh"], rel=REL)
    sequence, _ = _sequence(name, soil_mineralisation_n=mh)
    result = sequence.nModel.last_balance_nitrate
    assert result["soil_mineralisation_n"] == pytest.approx(case["mh_cycle"], rel=REL)
    terms = {k: v for k, v in BALANCE_TERMS[name].items() if k not in ("soil_mineralisation_n", "balance", "corr_lu")}
    for term, expected in terms.items():
        assert result[term] == pytest.approx(expected, abs=1e-4), term
    assert result["balance"] == pytest.approx(case["balance"], rel=REL)
    assert result["coefficient"] == pytest.approx(case["coefficient"], rel=REL)
    nitrate = result["nitrate_to_groundwater"] + result["nitrate_to_surfacewater"]
    assert nitrate == pytest.approx(case["no3"], rel=REL)
    assert nitrate == pytest.approx(result["no3_as_n"] * N_TO_NO3_FACTOR)


def test_default_is_the_crop_row():
    row = next(r for r in dataloader.rows("salca_mh_soil_climate.csv") if r["crop"] == "wheat" and r["country"] == "IT")
    values = DefaultValuesWrapper({"crop": "wheat", "country": "IT", "cultivation_type": "open_ground"},
                                  DEFAULTS_VALUES_GENERATORS)
    assert values["soil_mineralisation_n"] == float(row["mh_kg_n_ha_yr"])


def test_default_table_is_consistent():
    for row in dataloader.rows("salca_mh_soil_climate.csv"):
        if row["mh_kg_n_ha_yr"] == "":
            continue
        assert 0.0 < float(row["mh_kg_n_ha_yr"]) < 300.0, (row["crop"], row["country"])
        assert 0.5 <= float(row["f_climate"]) <= 1.0, (row["crop"], row["country"])
