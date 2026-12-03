"""Soil N mineralisation Mh of the nitrogen balance (decision L80), after SALCA-NO3.

Richner W., Oberholzer H.-R., Freiermuth Knuchel R., Huguenin O., Ott S., Nemecek T., Walther U. (2014) Modell zur
Beurteilung der Nitratauswaschung in Oekobilanzen - SALCA-NO3. Agroscope Science Nr. 5: Table 3 (p. 11) gives the
monthly mineralisation of a soil with 2 % humus and 15 % clay (0-20 cm) and 1 LU/ha, 120 kg N/(ha yr) in the valley,
110 in the hill and 92 in the mountain region (Annex 1 Table 14: 91.7); the regions differ by their mean temperature
(Annex 1 section 4, Fig. 5: valley - hill 0.8 degC, valley - mountain 4.7 degC). The correction factors for clay and
humus and for the bulk density are those of the Agroscope SALCA code v1.0.1 (commit 2cf3c75, 2026-10-14;
SALCAnitrate/SALCAnitrate_field.py lines 648-651 and 659; Nemecek et al. 2024, Int J LCA 29: 433-455):

    Mh_yr           = Mh_valley x corr_clay_humus x corr_dens x f_climate                  [kg N/(ha yr)]
    corr_clay_humus = 1 + (humus - 2) x (0.04 - 0.001 x (clay - 15)) - 0.01 x (clay - 15),
                      humus and clay in %, humus capped at 15 and clay at 50
    corr_dens       = bulk density [kg/m3] / 1350
    f_climate       = min(1, max(0.5, (Mh_valley - slope x (T_valley - T)) / Mh_valley)),
                      slope = (Mh_valley - Mh_mountain) / 4.7 = 6.02 kg N per degC, T_valley = 10.16 degC
                      (mean of the 12 monthly valley temperatures of Fig. 5, read from the vector coordinates of the
                      PDF figure), T = mean annual air temperature

humus = organic carbon x 1.72 (COMIFER 2013 p. 33). Mh_yr is the default soil_mineralisation_n (data/salca_mh_soil_climate.csv,
built by scripts/build_salca_mh.py); the nitrogen balance applies the two corrections that depend on the dataset
(decision L81):

    corr_LU         = 1 + 0.10 x (LU - 1), LU = annual manure N applied / 110 kg N per DGVE, LU >= 0, no upper bound
                      (Richner et al. 2014 section 5.2.3, p. 14: 10 % per DGVE/ha of deviation from 1 DGVE/ha;
                      DGVE = 110 kg N excreted per year, list of abbreviations p. 24; SALCA code line 654, min_incr_LU;
                      DC-5, replaces corr_LU = 1 of L80)
    perennial crops: Mh / 1.2, factor of intensive permanent grassland (Richner et al. 2014 section 5.2.5, p. 15): Table 3
                      is derived for tilled arable land, there is no tillage under an orchard sward (DC-2)

All values in data/salca_mh_parameters.csv. The functions accept numbers and numpy arrays (scripts/build_salca_mh.py).

Mh is a net field mineralisation: Annex 1 ch. 3 derives it as N uptake - N fertiliser + (Nmin autumn - Nmin spring)
on fertilised fields whose residues are returned, so the N of the residues incorporated every year is already inside
the 120 kg N/ha of the reference soil; the nitrogen balance therefore has no crop residue term (decision L80).

Limits (decisions L80, L81): calibration on Swiss arable soils; no tillage, meadow, catch crop, fertiliser-month or
winter-rain term of SALCA-NO3; humus = OC x 1.72 assumed; the whole annual mineralisation counts (no monthly split),
times the occupation period of the crop cycle; f_climate is capped at 1 above 10.16 degC (no extrapolation of the
slope to warmer climates) and floored at 0.5; the manure N of corr_LU is the N applied, after the storage and
application losses, not the N excreted.
"""
import dataloader

PARAMETERS = "salca_mh_parameters.csv"
MONTHLY = "salca2014_mineralisation_monthly.csv"


def par(name):
    """One parameter of data/salca_mh_parameters.csv."""
    return dataloader.table(PARAMETERS, "parameter")[name]["value"]


def _clip(x, low, high):
    if hasattr(x, "clip"):
        return x.clip(low, high)
    return min(max(x, low), high)


def corr_clay_humus(humus_pct, clay_pct):
    """Correction of the mineralisation for humus and clay content [%] (SALCA code line 650)."""
    humus = _clip(humus_pct, float("-inf"), par("humus_cap"))
    clay = _clip(clay_pct, float("-inf"), par("clay_cap"))
    d_clay = clay - par("clay_reference")
    humus_factor = par("humus_coefficient") - par("humus_clay_coefficient") * d_clay
    return 1.0 + (humus - par("humus_reference")) * humus_factor - par("clay_coefficient") * d_clay


def corr_dens(bulk_density_kg_m3):
    """Correction of the mineralisation for the bulk density (SALCA code line 659)."""
    return bulk_density_kg_m3 / par("reference_bulk_density")


def humus_pct(organic_carbon_pct):
    """Humus (organic matter) content [%] from organic carbon [%] (COMIFER 2013 p. 33)."""
    return organic_carbon_pct * par("humus_per_organic_carbon")


def temperature_slope():
    """kg N/(ha yr) per degC between the valley and the mountain region: (120 - 91.7) / 4.7 = 6.02."""
    return (par("mh_reference_valley") - par("mh_reference_mountain")) / par("valley_mountain_temperature_difference")


def f_climate(mean_annual_temperature_c):
    """Temperature factor of the mineralisation: 1 at and above the valley temperature, linear below, never below
    f_climate_min."""
    reference = par("mh_reference_valley")
    f = (reference - temperature_slope() * (par("valley_mean_annual_temperature") - mean_annual_temperature_c)) \
        / reference
    return _clip(f, par("f_climate_min"), 1.0)


def mh_annual(corr_clay_humus_value, corr_dens_value, f_climate_value):
    """Annual soil mineralisation Mh_yr [kg N/(ha yr)] from the three soil and climate factors (corr_LU and the
    perennial divisor are applied in the nitrogen balance, decision L81)."""
    return par("mh_reference_valley") * corr_clay_humus_value * corr_dens_value * f_climate_value


def livestock_units(manure_n_per_year):
    """Livestock units LU [DGVE/ha] of the manure N applied in the year [kg N/(ha yr)]: manure N / 110, never negative
    (decision L81, DC-5)."""
    return max(manure_n_per_year, 0.0) / par("n_excretion_per_lu_kg_n_per_year")


def corr_lu(manure_n_per_year):
    """Correction of the mineralisation for the livestock units: 1 + 0.10 x (LU - 1), no upper bound (Richner et al.
    2014 section 5.2.3, p. 14; decision L81, DC-5). No manure: 0.90."""
    return 1.0 + par("mineralisation_change_per_lu") * (livestock_units(manure_n_per_year) - 1.0)


def perennial_divisor():
    """Divisor of Mh for the perennial crops, 1.2 (intensive permanent grassland, Richner et al. 2014 section 5.2.5,
    p. 15; decision L81, DC-2)."""
    return par("perennial_mineralisation_divisor")
