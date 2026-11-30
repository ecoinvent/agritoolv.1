"""Build data/salca_mh_soil_climate.csv: annual soil N mineralisation Mh of the nitrogen balance per crop and country
(decision L80, models/soilmineralisation.py).

Sources: Harmonized World Soil Database v2.0 (FAO & IIASA 2023; data/external_data/HWSD2_RASTER.zip and HWSD2_DB.zip,
table HWSD2_LAYERS, layer D1 = 0-20 cm, the soil layer of SALCA-NO3 Table 3) and TerraClimate v1.1 monthly
climatology 1991-2020 (Abatzoglou et al. 2018; TerraClimate_19912020_tmax.nc and _tmin.nc, degC); parameters of
SALCA-NO3 (Richner et al. 2014) and of the Agroscope SALCA code v1.0.1 in data/salca_mh_parameters.csv.

Method:
1. Each HWSD soil unit with clay, organic carbon and bulk density in D1: humus = ORG_CARBON x 1.72 [%], clay = CLAY
   [%], corr_clay_humus(humus, clay), corr_dens(BULK [g/cm3] x 1000); mapping unit = mean of its soil units weighted
   by SHARE (over the units with data); SPAM cell = mean of the HWSD cells with data (build_hwsd_soil.py).
2. TerraClimate cell: T = mean of the 12 monthly (tmax + tmin) / 2 (cells with a missing month left out); SPAM cell
   = mean of the 2 x 2 TerraClimate cells; f_climate(T) per SPAM cell.
3. Mh_yr per SPAM cell = 120 x corr_clay_humus x corr_dens x f_climate (the mean of the cell products, not the
   product of the means), then the weighted mean over the SPAM 2020 physical area of the crop in the country
   (spam_grid.py), with the row all_crops per country. The other columns are the weighted means of the factors and
   of humus, clay and T over the same cells (cells where soil and climate are both defined).

Usage (repository root, build environment):
    .venv-gis\\Scripts\\python scripts\\build_salca_mh.py --workdir DIR [--grid-cache FILE] [--soil-cache FILE]
"""
import argparse
import sys
import zipfile
from pathlib import Path

import numpy as np
import pyodbc

import build_hwsd_soil
import spam_grid
from build_terraclimate_climate import monthly

sys.path.insert(0, str(spam_grid.ROOT / "src" / "legacy_model"))
from models import soilmineralisation as sm  # noqa: E402

OUTPUT = spam_grid.DATA_DIR / "salca_mh_soil_climate.csv"
SOIL_VARIABLES = ["humus_pct", "clay_pct", "corr_clay_humus", "corr_dens"]
G_CM3_TO_KG_M3 = 1000.0


def mapping_unit_table(mdb_path):
    """Array [mapping unit id, SOIL_VARIABLES] of the SHARE-weighted means of the soil units, NaN without data."""
    connection = pyodbc.connect(r"DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};DBQ=" + str(mdb_path))
    sums, weights = {}, {}
    for smu, share, clay, oc, bulk in connection.cursor().execute(
            "SELECT HWSD2_SMU_ID, SHARE, CLAY, ORG_CARBON, BULK FROM HWSD2_LAYERS WHERE LAYER = 'D1'"):
        if not share or any(v is None or v < 0 for v in (clay, oc, bulk)):
            continue
        humus = sm.humus_pct(oc)
        values = np.array([humus, clay, sm.corr_clay_humus(humus, clay), sm.corr_dens(bulk * G_CM3_TO_KG_M3)])
        sums[smu] = sums.get(smu, 0.0) + share * values
        weights[smu] = weights.get(smu, 0.0) + share
    connection.close()
    table = np.full((build_hwsd_soil.NODATA + 1, len(SOIL_VARIABLES)), np.nan)
    for smu in sums:
        table[smu] = sums[smu] / weights[smu]
    return table


def mean_annual_temperature():
    """Mean annual air temperature [degC] per SPAM cell: mean of the 12 monthly (tmax + tmin) / 2, 2 x 2 block mean."""
    total = None
    for tmax, tmin in zip(monthly("tmax"), monthly("tmin")):
        month = (tmax + tmin) / 2.0  # NaN where a value is missing
        total = month if total is None else total + month
    return spam_grid.block_mean(total / 12.0, 2)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--workdir", required=True, help="folder for the extracted HWSD2.mdb")
    parser.add_argument("--grid-cache", help="npy file to store or reuse the country grid")
    parser.add_argument("--soil-cache", help="npy file to store or reuse the soil maps on the SPAM grid")
    args = parser.parse_args()
    grid, countries = spam_grid.country_grid(args.grid_cache)
    if args.soil_cache and Path(args.soil_cache).is_file():
        soil = np.load(args.soil_cache)
    else:
        with zipfile.ZipFile(build_hwsd_soil.DB_ZIP) as zf:
            path = Path(zf.extract("HWSD2.mdb", args.workdir)).resolve()
        try:
            table = mapping_unit_table(path)
        finally:
            path.unlink()
        soil = build_hwsd_soil.spam_cell_means(table)
        if args.soil_cache:
            np.save(args.soil_cache, soil)
    values = dict(zip(SOIL_VARIABLES, soil))
    temperature = mean_annual_temperature()
    values["mean_annual_temperature_c"] = temperature
    values["f_climate"] = sm.f_climate(temperature)
    values["mh_kg_n_ha_yr"] = sm.mh_annual(values["corr_clay_humus"], values["corr_dens"], values["f_climate"])
    rows = spam_grid.weighted_country_means(values, grid, countries, spam_grid.read_csv("spam2020_crop_mapping.csv"))
    columns = ["crop", "country", "weights", "area_ha", "coverage", "humus_pct", "clay_pct", "corr_clay_humus",
               "corr_dens", "mean_annual_temperature_c", "f_climate", "mh_kg_n_ha_yr"]
    digits = {"area_ha": 0, "coverage": 4, "humus_pct": 2, "clay_pct": 1, "corr_clay_humus": 4, "corr_dens": 4,
              "mean_annual_temperature_c": 2, "f_climate": 4, "mh_kg_n_ha_yr": 2}
    spam_grid.write_rows(OUTPUT, rows, columns, digits)
    print("written %s (%d rows)" % (OUTPUT.relative_to(spam_grid.ROOT), len(rows)))


if __name__ == "__main__":
    main()
