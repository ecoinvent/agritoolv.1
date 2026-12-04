"""Compare the nitrate leaching of the SQCB regression with the nitrate of the nitrogen balance x the leaching
coefficient of Sio et al. (2008) Taula 6 (decision L77), with the soil mineralisation Mh of SALCA-NO3 in the balance and
without the crop residue N (decision L80). Decision L81: the balance is written for the annual crops that are not
flooded (DC-1); for the perennial crops the balance has Mh / 1.2 (DC-2) and the tree N requirement (DC-3); Mh x corr_LU
for all crops (DC-5). Decision L82: the balance is also written for the 13 perennial crops with nitrate_written_method =
balance in data/tree_n_requirement.csv (DC-6, DC-8), SQCB for the other 17 and flooded rice; the default mineral N of the
citrus crops (mineral_n_floor = yes) is at least the N uptake + tree N requirement (DC-7). Decision L84: the floor also
for banana, coffee (arabica, robusta) and oil palm; the crop x country pairs whose FAOSTAT yield is
a protected-cultivation yield (yield_basis = protected in data/default_yield.csv) have no open-ground default yield and
are skipped (counted in section 3). Decision L85: the balance is also written for banana, coffee (arabica, robusta), oil
palm, mango, raspberry and blueberry (20 perennial crops with the balance written); the report groups follow the
columns of data/tree_n_requirement.csv, so the floor crops of L84 are in group (b) with the citrus crops. Both methods
are computed for every dataset.

Sections of the report (Markdown on stdout):
1. Inputs of the coefficient for the regression cases: drainage-season rain and soil class shares.
2. Regression cases: SQCB NO3 (ground + surface water) against the balance NO3, with the balance terms and the written
   method.
3. Default datasets (crop x country of data/default_yield.csv, without GLO, the flooded crops and the
   protected-cultivation pairs (L84), open ground, all other inputs default): median and range of balance NO3 / SQCB NO3, share of zero leaching, the largest differences;
   split by group (annual crops; perennial crops with the balance written: (a) sourced tree term, (b) default mineral
   N with the floor (mineral_n_floor = yes: citrus L82, banana, coffee and oil palm L84), asparagus and sugarcane
   (no tree term); perennial crops with SQCB written, by column sqcb_reason (L83): (c) evaluated, (d) pending; flooded
   rice, not run; groups taken from data/tree_n_requirement.csv, no crop list in the code) with ratio statistics, the
   datasets whose SQCB NO3-N is above the N surplus (balance), the written nitrate and zeros by cause; split by
   temperature factor f_climate = 1 and < 1 and at 0.95; distributions of the inputs of Mh
   (data/salca_mh_soil_climate.csv), countries with f_climate < 1 and datasets with corr_clay_humus > 1.4.
   The 30 perennial crops: per crop the written method, the median ratio, zeros, median tree N requirement and corr_LU,
   and the datasets whose tree N requirement is 0 without a source (warning when written). Perennial crops with the
   balance written: written NO3 at 86f479b (SQCB, group (b) without the floor) and now, per crop with the SQCB NO3
   of now (the written NO3 before L85 for the crops of L85), and the zeros. Floor of the default mineral N (L82 DC-7,
   L84): datasets raised, mineral N, ratio, NH3, N2O and written NO3 without and with the floor.
4. Moisture check of the N contents of the default N uptake (L28, L41) against the dry mass of the Master Data product
   of the yield (T24, L74): report only.

Usage (repository root, model environment):
    .venv\\Scripts\\python scripts\\compare_nitrate_methods.py [--top 20] [--csv FILE]
"""
import argparse
import csv
import functools
import statistics
import sys
import warnings
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "legacy_model"))
sys.path.insert(0, str(ROOT / "tests" / "legacy_model"))

import config  # noqa: E402
import dataloader  # noqa: E402
import regression_support as rs  # noqa: E402
from models import nitratebalance as nb  # noqa: E402
from models import ricech4model  # noqa: E402
from models.atomicmass import N_TO_NO3_FACTOR  # noqa: E402
from modelsSequence import ModelsSequence  # noqa: E402
from defaultGeneration import DefaultValuesWrapper, DEFAULTS_VALUES_GENERATORS  # noqa: E402
from defaultGeneration import MineralNitrogenDefaultGenerator, _ifa_n_per_kg_crop_median  # noqa: E402
from defaultMatrixYieldPerCropCycle import is_protected  # noqa: E402
from defaultTables import IFA_MINERAL_FERTILISER_PER_CROP_PER_COUNTRY, MINERAL_N_RULE_WITHOUT_IFA_RATE  # noqa: E402
from defaultTables import N_UPTAKE_PER_KG_MAIN_PRODUCT_PER_CROP  # noqa: E402

GROUPS = (("annual", "annual crops, balance written"),
          ("a", "(a) perennial crops with a sourced tree N requirement, balance written"),
          ("b", "(b) perennial crops with the default mineral N floor (mineral_n_floor = yes; L82, L84), balance "
                "written"),
          ("no_tree_term", "perennial crops without a tree term (residues or whole plant in the N uptake), "
                           "balance written"),
          ("c", "(c) perennial crops kept on SQCB after evaluation (sqcb_reason evaluated), SQCB written"),
          ("d", "(d) perennial crops on SQCB pending evaluation (sqcb_reason pending), SQCB written"))
INPUT_TERMS = ("mineral_n", "available_organic_n", "n_som", "irrigation_water_n", "soil_mineralisation_n")
LOSS_TERMS = ("nh3_n", "nox_n", "direct_n2o_n")
MINERAL_N_SOURCES = {
    "ifa_rate": "IFA rate of the crop in the country (level 2, L33, L34)",
    "level1": "0.8 x default N uptake, no IFA rate (level 1, L28, L57)",
    "ifa_crop_median": "median IFA rate per kg of yield of the crop x yield (L57)",
    "zero": "0, no IFA rate and no rule (L55)",
}
UPTAKE_TERMS = ("n_uptake", "tree_n_requirement_n")
FLOOR_COLUMNS = ("mineral_n_without_floor", "floor", "raised", "sqcb_no3_without_floor", "balance_without_floor",
                  "balance_no3_without_floor",
                  "written_no3_86f479b", "nh3_without_floor", "nh3_floor", "n2o_86f479b", "n2o_floor")
TERMS = ("mineral_n", "available_organic_n", "n_som", "irrigation_water_n", "soil_mineralisation_n", "n_uptake",
         "tree_n_requirement_n", "nh3_n", "nox_n", "direct_n2o_n", "balance")
MH_TABLE = "salca_mh_soil_climate.csv"
MH_COLUMNS = ("humus_pct", "clay_pct", "corr_clay_humus", "corr_dens", "mean_annual_temperature_c", "f_climate",
              "mh_kg_n_ha_yr")
CORR_WARNING = 1.4  # corr_clay_humus above this value is listed (brief of FC 2026-11-30)
F_MATERIAL = 0.95  # split of the report: most datasets with f_climate < 1 are at 0.99x (a few cold cells in the area)
MOISTURE_TOLERANCE = 0.02  # kg dry mass per kg: difference reported as "differs"


def run(inputs, written_method=None):
    """(SQCB NO3 [kg], NModel.last_balance_nitrate, NModel, outputs) of one dataset, without the Master Data seed
    lookup. written_method: force "sqcb" or "balance" (state of an earlier decision), else nb.written_method."""
    original = config.master_data_path, nb.written_method
    config.master_data_path = lambda: None
    if written_method:
        nb.written_method = lambda crop, regime: written_method
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            sequence = ModelsSequence(inputs)
            output = sequence.executeSequence()
    finally:
        config.master_data_path, nb.written_method = original
    model = sequence.nModel
    sqcb = model.last_sqcb_nitrate
    return sqcb["nitrate_to_groundwater"] + sqcb["nitrate_to_surfacewater"], model.last_balance_nitrate, model, output


@functools.lru_cache(maxsize=None)
def _tree_rows():
    return {r["crop"]: r for r in dataloader.rows(dataloader.TREE_N_REQUIREMENT_TABLE)}


def group(crop):
    """Group of a crop in the report, from data/tree_n_requirement.csv (decisions L82, L83: column sqcb_reason; L85:
    (b) is every crop with the balance written and mineral_n_floor = yes, not only the citrus crops)."""
    if not nb.is_perennial(crop):
        return "annual"
    row = _tree_rows()[crop]
    if row["nitrate_written_method"] == "balance":
        if row["mineral_n_floor"] == "yes":
            return "b"
        return "a" if float(row["tree_n_requirement"]) > 0.0 else "no_tree_term"
    if row["sqcb_reason"] not in ("evaluated", "pending"):
        raise ValueError("sqcb_reason of %s must be evaluated or pending, got %r" % (crop, row["sqcb_reason"]))
    return "c" if row["sqcb_reason"] == "evaluated" else "d"


def mineral_n_without_floor(crop, country):
    """(default mineral N before the floor of L82, floor or None) of a default dataset [kg N/(ha and crop cycle)]."""
    defaults = DefaultValuesWrapper({"crop": crop, "country": country, "cultivation_type": "open_ground"},
                                    DEFAULTS_VALUES_GENERATORS)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return (MineralNitrogenDefaultGenerator.without_floor(defaults),
                MineralNitrogenDefaultGenerator.floor(defaults))


def fmt(value, digits=2):
    return "" if value is None else ("%.*f" % (digits, value))


def section_inputs(cases):
    print("## 1. Inputs of the leaching coefficient\n")
    print("| case | crop | country | drainage-season rain mm/yr | crop cycles per year | rain of the cycle mm |")
    print("|---|---|---|---|---|---|")
    for name, (inputs, model, balance) in cases.items():
        rain = balance["drainage_rain_mm"] if balance else None
        print("| %s | %s | %s | %s | %s | %s |" % (name, inputs["crop"], inputs["country"],
                                                fmt(model.drainage_season_precipitation, 0),
                                                fmt(model.crop_cycle_per_year, 3), fmt(rain, 0)))
    print("\nSoil class shares (classes with a share above 0.5 %; depth cm, texture, drainage group) and leached "
          "fraction at the rain of the cycle:\n")
    for name, (inputs, model, balance) in cases.items():
        rain = balance["drainage_rain_mm"] if balance else model.drainage_season_precipitation
        print("**%s** (%s)\n" % (name, "coefficient %.4f" % balance["coefficient"] if balance
                                 else "flooded rice: SQCB only"))
        print("| depth | texture | drainage | share | leached fraction |")
        print("|---|---|---|---|---|")
        for (depth, texture, group), share in sorted(model.leaching_soil_shares.items(), key=lambda x: -x[1]):
            if share > 0.005:
                print("| %d | %s | %s | %.3f | %.3f |" % (depth, texture, group, share,
                                                          nb.leached_fraction(depth, texture, group, rain)))
        print()


def section_cases(cases):
    print("## 2. Regression cases\n")
    print("| term (kg N) | " + " | ".join(cases) + " |")
    print("|---|" + "---|" * len(cases))
    print("| written method (L81, L82) | %s |" % " | ".join(m.last_written_method for _, m, _, _ in cases.values()))
    for term in TERMS + ("corr_lu", "coefficient", "no3_as_n"):
        values = [cases[c][2][term] if cases[c][2] else None for c in cases]
        print("| %s | %s |" % (term, " | ".join(fmt(v, 4) for v in values)))
    print("| crop_residue_n (not in the balance, L80) | %s |" % " | ".join(
        fmt(m.nitrogen_from_crop_residues, 4) for _, m, _, _ in cases.values()))
    print("| Mh_yr (kg N/(ha yr)) | %s |" % " | ".join(
        fmt(m.soil_mineralisation_n, 2) for _, m, _, _ in cases.values()))
    print("| **balance NO3 (kg NO3)** | %s |" % " | ".join(
        fmt(b["nitrate_to_groundwater"] + b["nitrate_to_surfacewater"], 2) if b else "-"
        for _, _, b, _ in cases.values()))
    print("| **SQCB NO3 (kg NO3)** | %s |\n" % " | ".join(fmt(cases[c][3], 2) for c in cases))


def mineral_n_source(crop, country):
    """Origin of the default mineral N of a dataset (MineralNitrogenDefaultGenerator)."""
    if IFA_MINERAL_FERTILISER_PER_CROP_PER_COUNTRY.get(crop, {}).get(country, {}).get("n") is not None:
        return "ifa_rate"
    if crop in N_UPTAKE_PER_KG_MAIN_PRODUCT_PER_CROP or MINERAL_N_RULE_WITHOUT_IFA_RATE.get(crop) == "n_uptake":
        return "level1"
    if MINERAL_N_RULE_WITHOUT_IFA_RATE.get(crop) == "ifa_crop_median" and _ifa_n_per_kg_crop_median(crop) is not None:
        return "ifa_crop_median"
    return "zero"


def uptake(r):
    """N uptake of the balance: crop N uptake + tree N requirement (L81) [kg N]."""
    return -sum(r[t] for t in UPTAKE_TERMS)


def zero_cause(r):
    """Why the balance nitrate of a dataset is zero."""
    if r["balance"] < 0.0:
        inputs = sum(r[t] for t in INPUT_TERMS)
        if inputs < uptake(r):
            return "balance < 0: N inputs below the N uptake (incl. tree N requirement)"
        return "balance < 0: N inputs above the N uptake, negative after the gaseous losses"
    if r["coefficient"] == 0.0 and r["drainage_rain_mm"] == 0.0:
        return "coefficient 0 (drainage-season rain 0: no month with precipitation above PET)"
    if r["coefficient"] == 0.0:
        return "coefficient 0"
    return "balance 0"


@functools.lru_cache(maxsize=None)
def _mh_table():
    return {(r["crop"], r["country"]): r for r in dataloader.rows(MH_TABLE)}


def mh_row(crop, country):
    """Row of salca_mh_soil_climate.csv used for a dataset: the crop row, else the row all_crops of the country."""
    table = _mh_table()
    row = table.get((crop, country))
    if row is None or row["mh_kg_n_ha_yr"] == "":
        row = table[("all_crops", country)]
    return {c: float(row[c]) for c in MH_COLUMNS}


def default_datasets():
    countries = {r["country"] for r in dataloader.rows("faostat_country_mapping.csv")} - {"GLO"}
    pairs = sorted({(r["crop"], r["country"]) for r in dataloader.rows("default_yield.csv")
                    if r["country"] in countries and not ricech4model.is_flooded(r["crop"])
                    and not is_protected(r["crop"], r["country"])})
    out = []
    for crop, country in pairs:
        inputs = {"crop": crop, "country": country, "cultivation_type": "open_ground"}
        try:
            sqcb, balance, model, output = run(dict(inputs))
            row = {"crop": crop, "country": country, "group": group(crop)}
            if row["group"] == "b":
                row.update(without_floor(inputs, output))
        except Exception as error:  # report, do not stop the comparison
            out.append({"crop": crop, "country": country, "error": "%s: %s" % (type(error).__name__, error)})
            continue
        new = balance["nitrate_to_groundwater"] + balance["nitrate_to_surfacewater"]
        out.append(dict(row, written_method=model.last_written_method, sqcb_no3=sqcb, balance_no3=new,
                        written_no3=new if model.last_written_method == "balance" else sqcb,
                        ratio=new / sqcb if sqcb > 0 else None, mineral_n_source=mineral_n_source(crop, country),
                        **{k: balance[k] for k in TERMS + ("corr_lu", "tree_n_requirement_missing",
                                                           "drainage_rain_mm", "coefficient")},
                        **mh_row(crop, country)))
    return out


def without_floor(inputs, output):
    """Floor of L82 (DC-7) and L84 of a dataset of group (b): mineral N, NH3, N2O and nitrate without the floor and
    with SQCB written (the state of 86f479b), next to the NH3 and N2O with the floor."""
    without, floor = mineral_n_without_floor(inputs["crop"], inputs["country"])
    out = {"mineral_n_without_floor": without, "floor": floor, "raised": floor > without,
           "nh3_floor": output["ammonia_total"], "n2o_floor": output["N2o_air"]}
    sqcb, balance, _, old = run(dict(inputs, total_fertnmin=without), written_method="sqcb")
    return dict(out, sqcb_no3_without_floor=sqcb, balance_without_floor=balance["balance"],
                balance_no3_without_floor=balance["nitrate_to_groundwater"] + balance["nitrate_to_surfacewater"],
                nh3_without_floor=old["ammonia_total"], n2o_86f479b=old["N2o_air"])


def protected_datasets():
    """Crop x country pairs of the default datasets whose FAOSTAT yield is a protected-cultivation yield (decision L84):
    no open-ground default yield, not run."""
    countries = {r["country"] for r in dataloader.rows("faostat_country_mapping.csv")} - {"GLO"}
    return sorted({(r["crop"], r["country"]) for r in dataloader.rows("default_yield.csv")
                   if r["country"] in countries and not ricech4model.is_flooded(r["crop"])
                   and is_protected(r["crop"], r["country"])})


def flooded_datasets():
    """Number of default datasets of the flooded crops (rice): SQCB written, no balance (not run)."""
    countries = {r["country"] for r in dataloader.rows("faostat_country_mapping.csv")} - {"GLO"}
    return len({(r["crop"], r["country"]) for r in dataloader.rows("default_yield.csv")
                if r["country"] in countries and ricech4model.is_flooded(r["crop"])})


def summary(ok, label):
    """Ratio, zero leaching and medians of a group of datasets."""
    ratios = sorted(r["ratio"] for r in ok if r["ratio"] is not None)
    print("- %s: %d datasets" % (label, len(ok)))
    if not ok:
        return
    if len(ratios) > 1:
        q = statistics.quantiles(ratios, n=4)
        print("  - balance NO3 / SQCB NO3: median %.2f, quartiles %.2f-%.2f" % (statistics.median(ratios), q[0], q[2]))
    zero_new = sum(1 for r in ok if r["balance_no3"] == 0.0)
    print("  - zero leaching: balance %d (%.0f %%), SQCB %d" % (zero_new, 100.0 * zero_new / len(ok),
                                                             sum(1 for r in ok if r["sqcb_no3"] == 0.0)))
    print("  - median kg NO3/ha: balance %.1f, SQCB %.1f" % (statistics.median(r["balance_no3"] for r in ok),
                                                          statistics.median(r["sqcb_no3"] for r in ok)))
    above = sum(1 for r in ok if sqcb_above_surplus(r))
    print("  - SQCB NO3-N above the N surplus (balance): %d (%.0f %%)" % (above, 100.0 * above / len(ok)))
    if "written_no3" in ok[0]:
        print("  - written: %s; median written kg NO3/ha %.1f, zero %d"
              % (", ".join("%s %d" % (m, sum(1 for r in ok if r["written_method"] == m))
                           for m in ("balance", "sqcb") if any(r["written_method"] == m for r in ok)),
                 statistics.median(r["written_no3"] for r in ok), sum(1 for r in ok if r["written_no3"] == 0.0)))


def sqcb_above_surplus(r):
    """SQCB NO3-N of a dataset above its N surplus (the nitrogen balance before the leaching coefficient, 0 when
    negative)."""
    return r["sqcb_no3"] / N_TO_NO3_FACTOR > max(r["balance"], 0.0)


def zero_causes(ok):
    """Table of the zero balance nitrate by cause."""
    zero = [r for r in ok if r["balance_no3"] == 0.0]
    if not zero:
        return
    print("\n| cause | datasets | median N inputs | median N uptake (incl. tree term) | median gaseous losses | "
          "median balance |")
    print("|---|---|---|---|---|---|")
    causes = {}
    for r in zero:
        causes.setdefault(zero_cause(r), []).append(r)
    for cause, rows in sorted(causes.items(), key=lambda x: -len(x[1])):
        print("| %s | %d | %.1f | %.1f | %.1f | %.1f |" % (
            cause, len(rows), statistics.median(sum(r[t] for t in INPUT_TERMS) for r in rows),
            statistics.median(uptake(r) for r in rows),
            statistics.median(-sum(r[t] for t in LOSS_TERMS) for r in rows),
            statistics.median(r["balance"] for r in rows)))


def section_groups(ok):
    """Split of the default datasets by written method and group (L81 DC-1, L82 DC-6; data/tree_n_requirement.csv)."""
    print("\nSplit by group (decisions L81, L82, L85):\n")
    perennial = [r for r in ok if r["group"] != "annual"]
    for method in ("balance", "sqcb"):
        rows = [r for r in perennial if r["written_method"] == method]
        print("- perennial crops, %s written: %d datasets (%s)" % (
            method, len(rows), ", ".join("%s %d" % (key, sum(1 for r in rows if r["group"] == key))
                                         for key, _ in GROUPS if any(r["group"] == key for r in rows))))
    print()
    for key, label in GROUPS:
        rows = [r for r in ok if r["group"] == key]
        summary(rows, label)
        if key != "annual" and rows:
            print("  - crops: %s" % ", ".join(sorted({r["crop"] for r in rows})))
        zero_causes(rows)
        print()
    print("- flooded rice, SQCB written, no balance: %d datasets (not run)" % flooded_datasets())


def ratio_at_corr_lu_one(r):
    """Balance NO3 / SQCB NO3 of a dataset with corr_LU = 1 (Mh without the livestock-unit correction, DC-5), for the
    comparison with the expected values of the brief of FC (2026-12-03), computed at corr_LU = 1."""
    if r["sqcb_no3"] <= 0.0:
        return None
    mh = r["soil_mineralisation_n"]
    balance = r["balance"] + mh / r["corr_lu"] - mh
    return max(balance, 0.0) * r["coefficient"] * N_TO_NO3_FACTOR / r["sqcb_no3"]


def section_perennials(ok):
    """The 30 perennial crops: balance against SQCB per crop, with the written method (L81, L82)."""
    rows = [r for r in ok if r["group"] != "annual"]
    if not rows:
        return
    print("\n### Perennial crops (written method of data/tree_n_requirement.csv; L81, L82)\n")
    print("Tree N requirement per ha and crop cycle (data/tree_n_requirement.csv) and corr_LU of the default datasets.\n")
    print("| crop | group | written | datasets | ratio median | ratio median at corr_LU = 1 | zero balance | "
          "median tree N kg N/ha | median corr_LU | median Mh kg N/ha | tree term without source |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    for crop in sorted({r["crop"] for r in rows}):
        sub = [r for r in rows if r["crop"] == crop]
        ratios = [r["ratio"] for r in sub if r["ratio"] is not None]
        ratios_one = [x for x in (ratio_at_corr_lu_one(r) for r in sub) if x is not None]
        print("| %s | %s | %s | %d | %s | %s | %d | %.1f | %.3f | %.1f | %s |" % (
            crop, sub[0]["group"], sub[0]["written_method"], len(sub),
            fmt(statistics.median(ratios)) if ratios else "-",
            fmt(statistics.median(ratios_one)) if ratios_one else "-",
            sum(1 for r in sub if r["balance_no3"] == 0.0),
            statistics.median(-r["tree_n_requirement_n"] for r in sub),
            statistics.median(r["corr_lu"] for r in sub),
            statistics.median(r["soil_mineralisation_n"] for r in sub),
            "%d (warning when written)" % len(sub) if sub[0]["tree_n_requirement_missing"] else "-"))
    missing = [r for r in rows if r["tree_n_requirement_missing"]]
    print("\n- datasets whose tree N requirement is 0 without a source: %d of %d, written with the balance (warning): %d"
          % (len(missing), len(rows), sum(1 for r in missing if r["written_method"] == "balance")))
    section_written_perennials(rows)
    section_floor([r for r in rows if r["group"] == "b"])


def written_no3_86f479b(r):
    """Written NO3 of a dataset at 86f479b (L81): SQCB for every perennial crop, the crops of group (b) without the
    floor of L82 and L84."""
    return r["sqcb_no3_without_floor"] if r["group"] == "b" else r["sqcb_no3"]


def section_written_perennials(rows):
    """Perennial crops with the balance written (L82 DC-6, DC-8; L85): written nitrate at 86f479b and now, per crop
    with the SQCB nitrate of now (written before L85 for the crops of L85), zeros."""
    written = [r for r in rows if r["written_method"] == "balance"]
    if not written:
        return
    print("\n### Perennial crops with the balance written (L82, L85)\n")
    print("- datasets: %d; median written kg NO3/ha: 86f479b (SQCB, group (b) without the floor) %.1f, now %.1f"
          % (len(written), statistics.median(written_no3_86f479b(r) for r in written),
             statistics.median(r["written_no3"] for r in written)))
    zeros = sorted((r["crop"], r["country"]) for r in written if r["written_no3"] == 0.0)
    print("- zero written nitrate: %d (%s)" % (len(zeros), ", ".join("%s %s" % z for z in zeros) or "-"))
    for key, label in GROUPS:
        sub = [r for r in written if r["group"] == key]
        if sub:
            print("  - %s: %d zeros of %d" % (label, sum(1 for r in sub if r["written_no3"] == 0.0), len(sub)))
    print("\n| crop | group | datasets | median written NO3 86f479b | median SQCB NO3 now | median written NO3 now | "
          "zero written |")
    print("|---|---|---|---|---|---|---|")
    for crop in sorted({r["crop"] for r in written}):
        sub = [r for r in written if r["crop"] == crop]
        print("| %s | %s | %d | %.1f | %.1f | %.1f | %d |" % (
            crop, sub[0]["group"], len(sub), statistics.median(written_no3_86f479b(r) for r in sub),
            statistics.median(r["sqcb_no3"] for r in sub), statistics.median(r["written_no3"] for r in sub),
            sum(1 for r in sub if r["written_no3"] == 0.0)))


def _change(rows, old, new):
    """'median (min to max)' of new - old over the rows."""
    diffs = sorted(r[new] - r[old] for r in rows)
    return "%+.2f (%+.2f to %+.2f)" % (statistics.median(diffs), diffs[0], diffs[-1])


def section_floor(rows):
    """Floor of the default mineral N of the crops of group (b) (L82 DC-7, L84)."""
    if not rows:
        return
    raised = [r for r in rows if r["raised"]]
    print("\n### Floor of the default mineral N (L82 DC-7, L84; crops: %s)\n" % ", ".join(sorted({r["crop"] for r in rows})))
    print("Default mineral N = max(default of L33 / L34 / level 1, N uptake + tree N requirement); manure not "
          "subtracted. Values without the floor: mineral N of 86f479b given in the template, SQCB written.\n")
    print("- datasets raised: %d of %d" % (len(raised), len(rows)))
    if not raised:
        return
    print("- mineral N raised by (kg N/ha): median %.1f, range %.1f-%.1f" % (
        statistics.median(r["floor"] - r["mineral_n_without_floor"] for r in raised),
        min(r["floor"] - r["mineral_n_without_floor"] for r in raised),
        max(r["floor"] - r["mineral_n_without_floor"] for r in raised)))
    before = [r["balance_no3_without_floor"] / r["sqcb_no3_without_floor"] for r in rows
              if r["sqcb_no3_without_floor"] > 0]
    after = [r["ratio"] for r in rows if r["ratio"] is not None]
    for label, ratios in (("without the floor", before), ("with the floor", after)):
        q = statistics.quantiles(ratios, n=4)
        print("- balance NO3 / SQCB NO3 of the %d datasets of group (b) %s: median %.2f, quartiles %.2f-%.2f"
              % (len(rows), label, statistics.median(ratios), q[0], q[2]))
    above = sum(1 for r in rows if r["sqcb_no3_without_floor"] / N_TO_NO3_FACTOR > max(r["balance_without_floor"], 0.0))
    print("- SQCB NO3-N above the N surplus (balance): without the floor %d, with the floor %d" % (
        above, sum(1 for r in rows if sqcb_above_surplus(r))))
    zero_before = sum(1 for r in rows if r["balance_no3_without_floor"] == 0.0)
    print("- zero balance nitrate: without the floor %d, with the floor %d" % (
        zero_before, sum(1 for r in rows if r["balance_no3"] == 0.0)))
    print("- change of the raised datasets (with the floor - 86f479b), median (min to max):")
    print("  - NH3 (kg NH3/ha): %s" % _change(raised, "nh3_without_floor", "nh3_floor"))
    print("  - N2O (kg N2O/ha): %s" % _change(raised, "n2o_86f479b", "n2o_floor"))
    for r in rows:
        r["written_no3_86f479b"] = written_no3_86f479b(r)
    print("  - written NO3 (kg NO3/ha): %s" % _change(raised, "written_no3_86f479b", "written_no3"))
    print("\n| crop | datasets | raised | median mineral N 86f479b | median mineral N now | median N2O 86f479b | "
          "median N2O now | median NH3 86f479b | median NH3 now |")
    print("|---|---|---|---|---|---|---|---|---|")
    for crop in sorted({r["crop"] for r in rows}):
        sub = [r for r in rows if r["crop"] == crop]
        up = [r for r in sub if r["raised"]]
        if not up:
            print("| %s | %d | 0 | | | | | | |" % (crop, len(sub)))
            continue
        print("| %s | %d | %d | %.1f | %.1f | %.3f | %.3f | %.2f | %.2f |" % (
            crop, len(sub), len(up), statistics.median(r["mineral_n_without_floor"] for r in up),
            statistics.median(r["floor"] for r in up), statistics.median(r["n2o_86f479b"] for r in up),
            statistics.median(r["n2o_floor"] for r in up), statistics.median(r["nh3_without_floor"] for r in up),
            statistics.median(r["nh3_floor"] for r in up)))


def section_mh(ok):
    """Distributions of the inputs of Mh over the default datasets (L80)."""
    print("\n### Soil mineralisation Mh of the default datasets (L80)\n")
    print("Values of data/salca_mh_soil_climate.csv used by each dataset (crop row, else all_crops of the country).\n")
    print("| variable | min | 5 % | 25 % | median | 75 % | 95 % | max |")
    print("|---|---|---|---|---|---|---|---|")
    for column in MH_COLUMNS:
        values = sorted(r[column] for r in ok)
        q = statistics.quantiles(values, n=20)
        print("| %s | %.3f | %.3f | %.3f | %.3f | %.3f | %.3f | %.3f |" % (
            column, values[0], q[0], q[4], statistics.median(values), q[14], q[18], values[-1]))
    below = [r for r in ok if r["f_climate"] < 1.0]
    high = [r for r in ok if r["corr_clay_humus"] > CORR_WARNING]
    print("\n- datasets with f_climate < 1: %d of %d (%.0f %%); with corr_clay_humus > %.1f: %d (%.1f %%, warning)"
          % (len(below), len(ok), 100.0 * len(below) / len(ok), CORR_WARNING, len(high), 100.0 * len(high) / len(ok)))
    print("\nCountries with datasets at f_climate < 1:\n")
    print("| country | datasets | with f < 1 | median T degC | median f | min f |")
    print("|---|---|---|---|---|---|")
    for country in sorted({r["country"] for r in below}):
        rows = [r for r in ok if r["country"] == country]
        sub = [r for r in rows if r["f_climate"] < 1.0]
        print("| %s | %d | %d | %.2f | %.3f | %.3f |" % (
            country, len(rows), len(sub), statistics.median(r["mean_annual_temperature_c"] for r in rows),
            statistics.median(r["f_climate"] for r in rows), min(r["f_climate"] for r in rows)))
    if high:
        print("\nDatasets with corr_clay_humus > %.1f:\n" % CORR_WARNING)
        print("| crop | country | humus % | clay % | corr_clay_humus | Mh_yr |")
        print("|---|---|---|---|---|---|")
        for r in sorted(high, key=lambda r: -r["corr_clay_humus"]):
            print("| %s | %s | %.2f | %.1f | %.3f | %.1f |" % (r["crop"], r["country"], r["humus_pct"], r["clay_pct"],
                                                              r["corr_clay_humus"], r["mh_kg_n_ha_yr"]))


def section_defaults(rows, top):
    ok = [r for r in rows if "error" not in r]
    errors = [r for r in rows if "error" in r]
    ratios = sorted(r["ratio"] for r in ok if r["ratio"] is not None)
    print("## 3. Default datasets\n")
    print("- datasets: %d (errors: %d)" % (len(rows), len(errors)))
    protected = protected_datasets()
    print("- skipped, protected-cultivation yield (L84; open ground needs the yield in the template): %d (%s)"
          % (len(protected), ", ".join("%s %s" % pair for pair in protected)))
    if ratios:
        q = statistics.quantiles(ratios, n=4)
        print("- balance NO3 / SQCB NO3: median %.2f, quartiles %.2f-%.2f, range %.2f-%.2f (%d datasets with SQCB > 0)"
              % (statistics.median(ratios), q[0], q[2], ratios[0], ratios[-1], len(ratios)))
    zero_new = sum(1 for r in ok if r["balance_no3"] == 0.0)
    zero_sqcb = sum(1 for r in ok if r["sqcb_no3"] == 0.0)
    negative = sum(1 for r in ok if r["balance"] < 0.0)
    print("- zero leaching: balance %d of %d (%.0f %%; negative balance %d), SQCB %d (%.0f %%)"
          % (zero_new, len(ok), 100.0 * zero_new / len(ok), negative, zero_sqcb, 100.0 * zero_sqcb / len(ok)))
    print("- median kg NO3/ha: balance %.1f, SQCB %.1f\n" % (statistics.median(r["balance_no3"] for r in ok),
                                                          statistics.median(r["sqcb_no3"] for r in ok)))
    print("The %d largest absolute differences (balance - SQCB, kg NO3/ha and crop cycle):\n" % top)
    print("| crop | country | SQCB NO3 | balance NO3 | difference | balance kg N | rain mm | coefficient |")
    print("|---|---|---|---|---|---|---|---|")
    for r in sorted(ok, key=lambda r: -abs(r["balance_no3"] - r["sqcb_no3"]))[:top]:
        print("| %s | %s | %.1f | %.1f | %+.1f | %.1f | %.0f | %.3f |" % (
            r["crop"], r["country"], r["sqcb_no3"], r["balance_no3"], r["balance_no3"] - r["sqcb_no3"],
            r["balance"], r["drainage_rain_mm"], r["coefficient"]))
    section_groups(ok)
    print("\nSplit by the temperature factor of Mh:\n")
    summary([r for r in ok if r["f_climate"] >= 1.0], "f_climate = 1")
    summary([r for r in ok if r["f_climate"] < 1.0], "f_climate < 1")
    summary([r for r in ok if r["f_climate"] >= F_MATERIAL], "f_climate >= %.2f" % F_MATERIAL)
    summary([r for r in ok if r["f_climate"] < F_MATERIAL], "f_climate < %.2f" % F_MATERIAL)
    section_mh(ok)
    section_zero(ok)
    section_perennials(ok)
    if errors:
        print("\nDatasets that could not be run:\n")
        for r in errors:
            print("- %s %s: %s" % (r["crop"], r["country"], r["error"]))
    print()


def section_zero(ok):
    """Breakdown of the datasets with zero balance nitrate: by cause, by origin of the default N and by crop."""
    zero = [r for r in ok if r["balance_no3"] == 0.0]
    if not zero:
        return
    print("\n### Datasets with zero balance nitrate (%d of %d)\n" % (len(zero), len(ok)))
    print("All the datasets run with default N inputs (mineral N, manure, N uptake, soil mineralisation Mh).\n")
    zero_causes(ok)
    print("\nOrigin of the default mineral N (all datasets):\n")
    print("| mineral N | datasets | zero balance nitrate | share zero |")
    print("|---|---|---|---|")
    for key, label in MINERAL_N_SOURCES.items():
        n = sum(1 for r in ok if r["mineral_n_source"] == key)
        z = sum(1 for r in zero if r["mineral_n_source"] == key)
        if n:
            print("| %s | %d (%.0f %%) | %d | %.0f %% |" % (label, n, 100.0 * n / len(ok), z, 100.0 * z / n))
    print("\nBy crop (crops with at least one zero dataset):\n")
    print("| crop | datasets | zero | share zero | main origin of the mineral N |")
    print("|---|---|---|---|---|")
    rows = []
    for crop in sorted({r["crop"] for r in zero}):
        all_rows = [r for r in ok if r["crop"] == crop]
        z = sum(1 for r in zero if r["crop"] == crop)
        sources = [r["mineral_n_source"] for r in all_rows]
        rows.append((crop, len(all_rows), z, max(set(sources), key=sources.count)))
    for crop, n, z, source in sorted(rows, key=lambda x: (-x[2] / x[1], -x[2])):
        print("| %s | %d | %d | %.0f %% | %s |" % (crop, n, z, 100.0 * z / n, source))


def section_moisture():
    """N contents of the default N uptake: moisture basis of the source against the Master Data dry mass."""
    print("## 4. Moisture of the N contents of the default N uptake (report only)\n")
    props = dataloader.table("md312_product_properties.csv")
    ludemann = dataloader.table("ludemann2023_world_crop_coefficients.csv")
    print("| crop | source of the N content | dry mass of the source | Master Data product | dry mass MD | check |")
    print("|---|---|---|---|---|---|")
    for row in dataloader.rows("n_uptake_crop_parameters.csv"):
        product = dataloader.crop_main_product(row["crop"])
        md = props[product]["dry_mass_kg_per_kg"] if product else None
        print("| %s | WFLDB 2017 sheet 4 '%s' (g/kg FM) | not stated | %s | %s | basis not stated in the source |"
              % (row["crop"], row["wfldb_crop"], product or "-", fmt(md, 3)))
    for row in dataloader.rows("n_uptake_other_crop_parameters.csv"):
        product = dataloader.crop_main_product(row["crop"])
        md = props[product]["dry_mass_kg_per_kg"] if product else None
        if row["ludemann_item_code"]:
            entry = ludemann[row["ludemann_item_code"]]
            dm = entry["dm_pc"] / 100.0 if entry["dm_pc"] is not None else None
            source = "Ludemann 2023 '%s'" % row["ludemann_item"]
        else:
            dm, source = None, "GRUDAF 2009 Tab. 1 '%s'" % row["grudaf_crop"]
        if row["n_content_basis"] == "dry_matter":
            source += " (N in the dry matter x dry mass MD, L84)"
            dm = md
        if dm is None or md is None:
            check = "no dry mass in the extracted table" if dm is None else "no Master Data product"
        else:
            check = "differs (%+.3f)" % (dm - md) if abs(dm - md) > MOISTURE_TOLERANCE else "same"
        print("| %s | %s | %s | %s | %s | %s |" % (row["crop"], source, fmt(dm, 3), product or "-", fmt(md, 3),
                                                   check))
    print()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--top", type=int, default=20, help="number of largest differences to list")
    parser.add_argument("--csv", help="write the default datasets to this CSV file")
    args = parser.parse_args(argv)
    cases = {}
    for name in rs.case_names():
        inputs = rs.load_inputs(name)
        sqcb, balance, model, _ = run(dict(inputs))
        cases[name] = (inputs, model, balance, sqcb)
    print("# Nitrate leaching: SQCB regression against the nitrogen balance (decisions L77, L80 to L85)\n")
    section_inputs({k: v[:3] for k, v in cases.items()})
    section_cases(cases)
    rows = default_datasets()
    section_defaults(rows, args.top)
    section_moisture()
    if args.csv:
        columns = ["crop", "country", "group", "written_method", "sqcb_no3", "balance_no3", "written_no3", "ratio",
                   "mineral_n_source", "drainage_rain_mm", "coefficient", "corr_lu", "tree_n_requirement_missing"] \
            + list(TERMS) + list(MH_COLUMNS) + list(FLOOR_COLUMNS) + ["error"]
        with open(args.csv, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=columns, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)


if __name__ == "__main__":
    main()
