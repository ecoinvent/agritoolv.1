# Legacy fixes F1-F9: report

> Moved on 2026-10-09 (decision M1, docs/DECISIONS.md): the code, data, tests and scripts
> described here now live in AgriToolV.1 (`src/legacy_model`, `data`, `tests/legacy_model`,
> `scripts`). Commit hashes below refer to the former local branch `legacy-fixes` of
> sri-crop-tool. Paths `src/main/python/...` correspond to `src/legacy_model/...`.

Branch `legacy-fixes` of `C:\python\sri-crop-tool` (13 commits on top of tag `v1-legacy` =
master `a0a434a`). Specification: `C:\python\AgriToolV.1\legacy_fixes` (unchanged, hash verified).
Python only; the Java edits are listed in `java_changes_pending.md`. All tests run with
`C:\python\AgriToolV.1\.venv` (22 specification tests, 65 branch tests, all green).

How to run:

```
cd C:\python\sri-crop-tool
C:\python\AgriToolV.1\.venv\Scripts\python -m pytest src/test/python --import-mode=importlib -q
C:\python\AgriToolV.1\.venv\Scripts\python scripts/compare_regression.py --markdown
```

## 1. Commits

| Commit | Fix | Files | Numerical effect on the 3 cases |
|---|---|---|---|
| `9dbf8cc` | setup | `data/` (spec CSVs + `sources.csv`), `dataloader.py`, `config.py` | none |
| `0e9d655` | regression baseline | `src/test/python/regression_*`, `scripts/compare_regression.py` | none |
| `8559058` | F5 NH3 compost/sludge x 17/14 | `otherorganicfertilisermodel.py`, `data/organic_fertiliser_nh3.csv` | apple_FR NH3 +3.4 % |
| `041717b` | F1 NOx 0.04 kg NO2/kg net N | `nmodel.py` | NOx x 0.54-0.62 |
| `8947bb3` | F3 NO3 supply S, clay check | `nmodel.py`, `manuremodel.py`, `otherorganicfertilisermodel.py`, `modelsSequence.py`, `data/manure_nh3.csv` | NO3 -3 to -7 % |
| `74b271f` | D1 NO3 per cycle | `nmodel.py` | NO3 -4 % (wheat, t = 0.79), +5 % (rice, t = 0.42) |
| `c81b138` | F2 N2O terms, N_som, EF1FR | `nmodel.py`, `defaultGeneration.py` | rice N2O x 0.48 |
| `c03a981` | F8 phosphorus | `pmodel.py`, `defaultGeneration.py`, `data/p_landuse_classes.csv`, `model_parameters.csv` | none |
| `5705e70` | F4a+b HM balance, 1.86, Tab. 5 export | `hmmodel.py`, `defaultGeneration.py`, `data/hm_crop_product_mapping.csv`, `hm_pesticide_fungicides.csv` | all HM keys |
| `6e1c83f` | F4c mineral fertilisers Tab. 6 | `fertilisermodel.py`, `data/hm_fertiliser_row_mapping.csv` | Hg only |
| `3a52072` | F4d manure in mg | `manuremodel.py`, `outputMapping.py`, `data/hm_manure_class_mapping.csv` | all HM keys |
| `12a254d` | F7 rice occupation | `lucmodel.py`, `outputMapping.py`, `nmodel.py`, `data/crop_types.csv` | rice gains 3 land flows |
| `df6b665` | F6 seeds (Python side) | `seedexchanges.py`, `outputMapping.py`, `data/crop_key_aliases.csv` | status key only |

## 2. Checks requested in the prompt

- **F2, LUC block**: the legacy LUC module (`lucmodel.py`) reports only area-expansion ratios;
  it has no SOC change and no N2O, so nothing had to be removed. `N_som` is 0 unless the new
  input `soc_change_kg_c` is supplied (the template has no such field).
- **F3, clay**: the country tables give clay as a fraction (e.g. IT 0.301); the regression
  multiplies by 100 as documented; a value >= 1 now raises `ValueError`.
- **F4, allocation factor "applied twice?"**: the legacy code applied `A` once to leaching and
  erosion (`m_leach x A`, `c_soil x Ser x 0.86 x 0.2 x A`) but its soil balance was
  `M_agro x A - leaching - erosion`: compared with the Freiermuth form
  `(inputs + deposition - raw outputs) x A = M_agro - allocated outputs` it dropped the
  deposition term `dep x t x A`, and the harvest export was subtracted without `A`. Now `A` is
  applied exactly once to each output (test `test_balance_equals_freiermuth_form`).
- **F8, legacy split**: `PO4 x (1 - drained)` to ground water, `PO4 x drained x 6` to surface
  water, i.e. kd already acted on the drained share only; run-off was zero only for rice
  (default slope 0 vs threshold `< 0.03`). No numerical change.
- **F6, crops that were losing seeds** (Java variable names not matching the Python keys):
  asparagus_green, asparagus_white, cabbage_red, cabbage_white, coffee_arabica, coffee_robusta,
  lemon, citruslime, orange_fresh, orange_processing, strawberry_fresh, strawberry_processing,
  tomato_fresh, tomato_processing, sesame_seed (15 of 67). With F6 the exchange name comes
  from the mapping, so the Java static names are no longer needed.

## Update 2026-10-09: Master Data 3.12 available

`C:\python\external_data\MasterData (3.12, undef).xlsx` (since 2026-10-13 in `data/external_data/`, O10) is configured in the git-ignored
`sri-crop-tool\agritool.cfg`. Results (commits `056c0f4`, `6a6bcc9`):

- Seed mapping: all 29 exchange names exist in the Master Data with the mapped unit.
- Elementary flows: 402 checked, 364 exact, 23 renamed to the Master Data spelling, 15 open
  (Chromium III/VI, 8 pesticide proposals, Cyfluthrin, Pyrethrine, Pyrethrum, Metiram).
- Intermediate exchanges: 587 checked, 543 exact, 44 open (mineral fertilisers, lime,
  ammonia, transport, triazine-compound, cotton seed); LUC exchange unit is ha, not kg.
- Review tables and the review procedure: `data/*_alignment.csv`, `scripts/review_status.py`.
  Sections 3 and 4 below describe the state before the Master Data was available.

## 3. F6: rows of `seed_exchange_mapping.csv` to confirm

No row has status `confirmed` yet, so with the Master Data configured every run would stop
until the rows are reviewed. Grouped by what is needed:

| Group | Rows | Action |
|---|---|---|
| `proposed`, direct exchange | wheat, barley, rye, oat, rice (CPC note), maize_grain, sugar_beet, potato ("for setting"), rapeseed, sunflower, soybean, cotton, linseed, lentil, peanut, faba_beans, protein_peas, carrot, onion, tomato_fresh_grade, tomato_processing_grade, strawberry_fresh_grade, strawberry_processing_grade, mint | set `confirmed` (and `reviewed_by`) |
| `to_decide`, proxy or amortisation | sweet_corn (maize seed proxy), flax (linseed), green/white asparagus, mango (perennial seedlings), grass, sesame_seed | decide exchange or `no_exchange` |
| `to_decide`, tree crops | almond, apple, apricot, peach, pear, lemon, citrus_lime, mandarin, orange_*_grade, pomegranate (candidate "fruit tree seedling, for planting"); cashew, olive, cocoa, coconut, palm_tree, coffee_*, tea (candidate "tree seedling, for planting"); banana, grape, blueberry, cranberry, raspberry, mulberry, pineapple (no specific exchange) | decide; note that the legacy writer also added "planting tree" and "establishing orchard" per tree, which the mapping does not cover |
| `no_exchange` | chick_pea, sugar_cane, cassava, bell_pepper, chilli, eggplant, cabbage_red/white, coriander, ginger, turmeric, guar, hemp, castor_bean, pearl_millet | already usable (no seed input) |

Legacy crops not in the mapping: none (16 spelling aliases in `crop_key_aliases.csv`;
barley, rye, faba_beans, protein_peas, grass exist only in the mapping).

Still to run when `C:\python\external_data\MasterData_3_12.xlsx` is available (set
`AGRITOOL_MASTER_DATA_PATH` or `agritool.cfg`): `seedexchanges.validate_seed_mapping` against
the real sheet (column names `id`, `name`, `unitName` assumed in `dataloader.load_intermediate_exchanges`;
adjust if the sheet differs), and the UUID comparison of section 4.

## 4. F9: elementary flows written by the ecoSpold writer vs Master Data v3.12

Source: `EcospoldTemplateSubstanceUsages.java` (+ pesticide substances from
`ecospold_pesticides_substance_mapping.properties`) vs `data/ecoinvent_flows_md312.csv`. The
writer resolves UUIDs at runtime from `ElementaryExchanges.xml` (version unknown); UUIDs can
only be compared once the Master Data file is available.

| Tool flow | Legacy name (writer) | Compartment (writer) | MD v3.12 name(s) | Status |
|---|---|---|---|---|
| NH3 | Ammonia | air / non-urban | Ammonia `0f440cc0-...` | name identical |
| N2O | Dinitrogen monoxide | air / non-urban | Dinitrogen monoxide `afd6d670-...` | identical |
| NOx | Nitrogen oxides | air / non-urban | Nitrogen oxides `77357947-...` | identical |
| CO2 urea/lime | Carbon dioxide, fossil | air / non-urban | Carbon dioxide, fossil `aa7cac3a-...` | identical |
| NO3 | Nitrate | water / ground-; surface | Nitrate `b9291c72-...`, `7ce56135-...` | identical |
| PO4 | Phosphate | water / ground-; surface | Phosphate `329fc7d8-...`, `1727b41d-...` | identical |
| P erosion | Phosphorus | water / surface | Phosphorus `b2631209-...` | identical |
| Cd | Cadmium, ion (water); Cadmium (soil) | water ground-/surface; soil agricultural | Cadmium II | **rename** |
| Cr | Chromium, ion (water); Chromium (soil) | idem | Chromium III **or** Chromium VI (both exist in all three compartments) | **user decision** |
| Cu | Copper, ion (water); Copper (soil) | idem | ground water: only "Copper ion"; surface water and soil: "Copper ion" and "Copper" both exist | **user decision** |
| Pb | Lead | idem | Lead II | **rename** |
| Hg | Mercury | idem | Mercury II | **rename** |
| Ni | Nickel, ion (water); Nickel (soil) | idem | Nickel II | **rename** |
| Zn | Zinc, ion (water); Zinc (soil) | idem | Zinc II | **rename** |
| rice land use | (none) | natural resource / land | Occupation / Transformation, annual crop, flooded crop | added on the Python side (F7), Java pending |
| not in the CSV | Carbon dioxide, in air; Energy, gross calorific value, in biomass; Water, river; Occupation / Transformation (irrigated, non-irrigated, greenhouse, permanent); Water (air, surface, ground); COD, DOC, TOC, BOD5 (ground water); Mineral oil (soil); pesticide active ingredients (soil) | | | not verifiable with the current CSV |

Legacy names for the metals are the ecoinvent 3.4-era names; the writer would silently drop
these flows against a 3.12 master data file (lookup by name returns null).

## 5. Assumptions and open items

- Stoichiometric conversions use the exact atomic masses of `atomicmass.py` (17.0306/14.0067 =
  1.2159) while the reference uses 17/14 (1.2143): +0.13 % on NH3, similar on NO2, NO3, N2O.
- F3 soluble organic N: manure TAN taken from the legacy "TAN x EF" products split into
  `manure_nh3.csv` (unsourced legacy values); the "other" manure categories cannot be split and
  fall back to total N; compost and sludge TAN from the Agribalyse values in the legacy code.
- F2 `N_som` needs a SOC change that the legacy tool does not compute (`soc_change_kg_c` = 0).
- F4c drops the legacy Agribalyse Hg contents of mineral fertilisers (Tab. 6 has no Hg).
- F4 manure: liquid manure converted with the legacy density 1006 kg/m3 and the 50 %
  "undiluted share" default; Tab. 7 class shares are legacy assumptions.
- F4 harvest export: main product only, Tab. 5 product mapping for 8 crops, generic mean for the
  other 59 (plausibility flags of `SOURCES.md` apply, e.g. rape seed Cd 1.6).
- F8 extra land-use classes (vegetables, viticulture, fruit trees, alpine pastures) keep the
  legacy values, flagged unsourced in `p_landuse_classes.csv`.
- Java writer not rebuilt; see `java_changes_pending.md`.

## 6. Cumulative old vs new on the reference cases (legacy baseline `0e9d655` -> `df6b665`)

Heavy-metal keys are listed in full in the per-commit tables printed during the work; here the
complete diff of the three snapshots.

### apple_FR (33 changed keys)

| key | legacy | fixed | ratio |
|---|---|---|---|
| `N2o_air` | 2.429 | 2.389 | 0.984 |
| `Nox_as_n2o_air` | 7.329 | 4.521 | 0.617 |
| `ammonia_total` | 7.583 | 7.838 | 1.034 |
| `heavymetal_to_ground_water_cd` | 3.349e-05 | 3.412e-05 | 1.019 |
| `heavymetal_to_ground_water_cr` | 0.01726 | 0.01742 | 1.010 |
| `heavymetal_to_ground_water_cu` | 0.003237 | 0.003237 | 1.000 |
| `heavymetal_to_ground_water_hg` | 9.448e-07 | 1.072e-06 | 1.135 |
| `heavymetal_to_ground_water_pb` | 0.0004235 | 0.0004277 | 1.010 |
| `heavymetal_to_ground_water_zn` | 0.02189 | 0.0237 | 1.083 |
| `heavymetal_to_soil_cd` | 0.001471 | 0.002142 | 1.456 |
| `heavymetal_to_soil_cr` | 0.01128 | 0.01736 | 1.540 |
| `heavymetal_to_soil_cu` | 2.911 | 2.935 | 1.008 |
| `heavymetal_to_soil_hg` | 0.0001664 | 0.0005431 | 3.264 |
| `heavymetal_to_soil_minus_uptake_cd` | 0.0009344 | 0.001741 | 1.863 |
| `heavymetal_to_soil_minus_uptake_cr` | 0.008396 | 0.01471 | 1.752 |
| `heavymetal_to_soil_minus_uptake_cu` | 2.876 | 2.9 | 1.008 |
| `heavymetal_to_soil_minus_uptake_hg` | -4.796e-05 | 0.0003494 | -7.285 |
| `heavymetal_to_soil_minus_uptake_ni` | 0.01353 | 0.02241 | 1.656 |
| `heavymetal_to_soil_minus_uptake_pb` | 0.04936 | 0.06714 | 1.360 |
| `heavymetal_to_soil_minus_uptake_zn` | -0.008368 | 0.192 | -22.938 |
| `heavymetal_to_soil_ni` | 0.01905 | 0.02702 | 1.418 |
| `heavymetal_to_soil_pb` | 0.05222 | 0.0694 | 1.329 |
| `heavymetal_to_soil_zn` | 0.1609 | 0.3269 | 2.032 |
| `heavymetal_to_surface_water_cd` | 1.103e-05 | 1.991e-05 | 1.804 |
| `heavymetal_to_surface_water_cr` | 0.002699 | 0.003643 | 1.350 |
| `heavymetal_to_surface_water_cu` | 0.001613 | 0.003071 | 1.904 |
| `heavymetal_to_surface_water_hg` | 2.095e-06 | 5.005e-06 | 2.389 |
| `heavymetal_to_surface_water_ni` | 0.0006472 | 0.00144 | 2.225 |
| `heavymetal_to_surface_water_pb` | 0.0006721 | 0.001413 | 2.102 |
| `heavymetal_to_surface_water_zn` | 0.004086 | 0.006506 | 1.592 |
| `nitrate_to_groundwater` | 141.4 | 131.5 | 0.930 |
| `nitrate_to_surfacewater` | 15.71 | 14.61 | 0.930 |
| `seed_exchange_status` | None | 'master data not configured: legacy seed lookup' |  |

### rice_IN (35 changed keys)

| key | legacy | fixed | ratio |
|---|---|---|---|
| `N2o_air` | 4.019 | 1.917 | 0.477 |
| `Nox_as_n2o_air` | 8.874 | 4.782 | 0.539 |
| `heavymetal_to_ground_water_cd` | 1.826e-05 | 1.839e-05 | 1.007 |
| `heavymetal_to_ground_water_cr` | 0.008309 | 0.00837 | 1.007 |
| `heavymetal_to_ground_water_cu` | 0.001302 | 0.001455 | 1.118 |
| `heavymetal_to_ground_water_hg` | 4.185e-07 | 5.025e-07 | 1.201 |
| `heavymetal_to_ground_water_pb` | 5.647e-05 | 8.671e-05 | 1.535 |
| `heavymetal_to_ground_water_zn` | 0.007408 | 0.01168 | 1.577 |
| `heavymetal_to_soil_cd` | 0.001756 | 0.002084 | 1.187 |
| `heavymetal_to_soil_cr` | 0.009616 | 0.00871 | 0.906 |
| `heavymetal_to_soil_cu` | 0.0007388 | 0.02209 | 29.898 |
| `heavymetal_to_soil_hg` | 4.241e-05 | 0.0002357 | 5.558 |
| `heavymetal_to_soil_minus_uptake_cd` | 0.001314 | 0.002007 | 1.527 |
| `heavymetal_to_soil_minus_uptake_cr` | 0.007248 | 0.006693 | 0.923 |
| `heavymetal_to_soil_minus_uptake_cu` | -0.02806 | -0.000123 | 0.004 |
| `heavymetal_to_soil_minus_uptake_hg` | -0.0001338 | 0.0002357 | -1.762 |
| `heavymetal_to_soil_minus_uptake_ni` | -0.004719 | -0.001104 | 0.234 |
| `heavymetal_to_soil_minus_uptake_pb` | -0.002818 | -0.0004694 | 0.167 |
| `heavymetal_to_soil_minus_uptake_zn` | -0.1285 | 0.02 | -0.156 |
| `heavymetal_to_soil_ni` | -0.0001805 | 0.002389 | -13.239 |
| `heavymetal_to_soil_pb` | -0.0004684 | 0.0009772 | -2.086 |
| `heavymetal_to_soil_zn` | 0.01068 | 0.1821 | 17.047 |
| `heavymetal_to_surface_water_cd` | 4.421e-05 | 9.629e-05 | 2.178 |
| `heavymetal_to_surface_water_cr` | 0.004763 | 0.01038 | 2.178 |
| `heavymetal_to_surface_water_cu` | 0.003666 | 0.00886 | 2.417 |
| `heavymetal_to_surface_water_hg` | 1.185e-05 | 3.077e-05 | 2.597 |
| `heavymetal_to_surface_water_ni` | 0.003221 | 0.008664 | 2.689 |
| `heavymetal_to_surface_water_pb` | 0.0009255 | 0.003073 | 3.321 |
| `heavymetal_to_surface_water_zn` | 0.005615 | 0.01915 | 3.411 |
| `luc_crop_type` | 'Paddy rice' | 'annual' |  |
| `nitrate_to_groundwater` | 219.7 | 225.5 | 1.026 |
| `occupation_annual_flooded` | None | 4167 |  |
| `seed_exchange_status` | None | 'master data not configured: legacy seed lookup' |  |
| `transformation_from_annual_flooded` | None | 1e+04 |  |
| `transformation_to_annual_flooded` | None | 1e+04 |  |

### wheat_IT (32 changed keys)

| key | legacy | fixed | ratio |
|---|---|---|---|
| `N2o_air` | 5.067 | 4.995 | 0.986 |
| `Nox_as_n2o_air` | 12.02 | 6.795 | 0.565 |
| `heavymetal_to_ground_water_cd` | 2.563e-05 | 2.567e-05 | 1.002 |
| `heavymetal_to_ground_water_cr` | 0.01087 | 0.01092 | 1.005 |
| `heavymetal_to_ground_water_cu` | 0.001682 | 0.00189 | 1.124 |
| `heavymetal_to_ground_water_hg` | 4.881e-07 | 6.568e-07 | 1.346 |
| `heavymetal_to_ground_water_pb` | 3.808e-05 | 8.039e-05 | 2.111 |
| `heavymetal_to_ground_water_zn` | 0.01181 | 0.01422 | 1.204 |
| `heavymetal_to_soil_cd` | 0.006256 | 0.006876 | 1.099 |
| `heavymetal_to_soil_cr` | 0.01459 | 0.01623 | 1.113 |
| `heavymetal_to_soil_cu` | 0.003938 | 0.02597 | 6.596 |
| `heavymetal_to_soil_hg` | 4.904e-05 | 0.0003887 | 7.927 |
| `heavymetal_to_soil_minus_uptake_cd` | 0.005695 | 0.006364 | 1.117 |
| `heavymetal_to_soil_minus_uptake_cr` | 0.01158 | 0.01521 | 1.314 |
| `heavymetal_to_soil_minus_uptake_cu` | -0.03268 | 0.008701 | -0.266 |
| `heavymetal_to_soil_minus_uptake_hg` | -0.000175 | 0.0003384 | -1.933 |
| `heavymetal_to_soil_minus_uptake_ni` | -0.0009949 | 0.007222 | -7.259 |
| `heavymetal_to_soil_minus_uptake_pb` | -0.003122 | 0.002973 | -0.952 |
| `heavymetal_to_soil_minus_uptake_zn` | -0.1139 | 0.128 | -1.124 |
| `heavymetal_to_soil_ni` | 0.004777 | 0.008052 | 1.686 |
| `heavymetal_to_soil_pb` | -0.0001342 | 0.00324 | -24.150 |
| `heavymetal_to_soil_zn` | 0.063 | 0.2187 | 3.471 |
| `heavymetal_to_surface_water_cd` | 4.071e-05 | 7.54e-05 | 1.852 |
| `heavymetal_to_surface_water_cr` | 0.007645 | 0.01117 | 1.461 |
| `heavymetal_to_surface_water_cu` | 0.00299 | 0.006325 | 2.115 |
| `heavymetal_to_surface_water_hg` | 6.833e-06 | 1.956e-05 | 2.862 |
| `heavymetal_to_surface_water_ni` | 0.002145 | 0.005001 | 2.332 |
| `heavymetal_to_surface_water_pb` | 0.0003154 | 0.0014 | 4.438 |
| `heavymetal_to_surface_water_zn` | 0.009348 | 0.01726 | 1.847 |
| `nitrate_to_groundwater` | 135.9 | 123.6 | 0.910 |
| `nitrate_to_surfacewater` | 58.24 | 52.99 | 0.910 |
| `seed_exchange_status` | None | 'master data not configured: legacy seed lookup' |  |

## 7. Heavy metals on SALCAheavymetal 2023 (decision L10, 2026-10-10)

Old vs new outputs of the three reference cases after each of the commits that switched the
heavy-metal model from Quantis 2019 / Freiermuth 2006 to SALCAheavymetal V1.0 (Nemecek et al.
2023, Appendix 7, Table 1). Values in kg per ha and crop cycle; ratio = new / old. Step 8
(b5e3568, removal of the old tables) changed no output.

### Step 1: Deposition, leaching and soil contents (commit ef0d259)

**apple_FR** (25 changed keys)

| key | old | new | ratio new/old |
|---|---|---|---|
| `heavymetal_to_ground_water_cd` | 3.41222e-05 | 3.54823e-05 | 1.0399 |
| `heavymetal_to_ground_water_cu` | 0.00323736 | 0.003214 | 0.9928 |
| `heavymetal_to_ground_water_pb` | 0.000427727 | 0.000468914 | 1.0963 |
| `heavymetal_to_ground_water_zn` | 0.0237005 | 0.0257488 | 1.0864 |
| `heavymetal_to_soil_cd` | 0.00214177 | 0.00213945 | 0.9989 |
| `heavymetal_to_soil_cr` | 0.0173607 | 0.0173733 | 1.0007 |
| `heavymetal_to_soil_cu` | 2.93518 | 2.92926 | 0.9980 |
| `heavymetal_to_soil_hg` | 0.000543123 | 0.000541663 | 0.9973 |
| `heavymetal_to_soil_minus_uptake_cd` | 0.00174102 | 0.00172273 | 0.9895 |
| `heavymetal_to_soil_minus_uptake_cr` | 0.0147061 | 0.0147187 | 1.0009 |
| `heavymetal_to_soil_minus_uptake_cu` | 2.90033 | 2.89466 | 0.9980 |
| `heavymetal_to_soil_minus_uptake_hg` | 0.000349363 | 0.000347903 | 0.9958 |
| `heavymetal_to_soil_minus_uptake_ni` | 0.0224092 | 0.0225096 | 1.0045 |
| `heavymetal_to_soil_minus_uptake_pb` | 0.0671403 | 0.0667514 | 0.9942 |
| `heavymetal_to_soil_minus_uptake_zn` | 0.191956 | 0.177363 | 0.9240 |
| `heavymetal_to_soil_ni` | 0.0270187 | 0.0269573 | 0.9977 |
| `heavymetal_to_soil_pb` | 0.0694009 | 0.0692296 | 0.9975 |
| `heavymetal_to_soil_zn` | 0.326913 | 0.323984 | 0.9910 |
| `heavymetal_to_surface_water_cd` | 1.9907e-05 | 2.08642e-05 | 1.0481 |
| `heavymetal_to_surface_water_cr` | 0.00364314 | 0.00363049 | 0.9965 |
| `heavymetal_to_surface_water_cu` | 0.00307125 | 0.00900988 | 2.9336 |
| `heavymetal_to_surface_water_hg` | 5.00493e-06 | 6.46432e-06 | 1.2916 |
| `heavymetal_to_surface_water_ni` | 0.00143986 | 0.00150134 | 1.0427 |
| `heavymetal_to_surface_water_pb` | 0.00141292 | 0.00154296 | 1.0920 |
| `heavymetal_to_surface_water_zn` | 0.00650601 | 0.00738638 | 1.1353 |

**rice_IN** (25 changed keys)

| key | old | new | ratio new/old |
|---|---|---|---|
| `heavymetal_to_ground_water_cd` | 1.83933e-05 | 1.87413e-05 | 1.0189 |
| `heavymetal_to_ground_water_cu` | 0.0014551 | 0.00114853 | 0.7893 |
| `heavymetal_to_ground_water_pb` | 8.67059e-05 | 0.00011975 | 1.3811 |
| `heavymetal_to_ground_water_zn` | 0.0116831 | 0.0124182 | 1.0629 |
| `heavymetal_to_soil_cd` | 0.00208389 | 0.00206946 | 0.9931 |
| `heavymetal_to_soil_cr` | 0.00871013 | 0.00681561 | 0.7825 |
| `heavymetal_to_soil_cu` | 0.0220897 | 0.0230104 | 1.0417 |
| `heavymetal_to_soil_hg` | 0.000235708 | 0.000228542 | 0.9696 |
| `heavymetal_to_soil_minus_uptake_cd` | 0.00200717 | 0.00199129 | 0.9921 |
| `heavymetal_to_soil_minus_uptake_cr` | 0.00669282 | 0.0047983 | 0.7169 |
| `heavymetal_to_soil_minus_uptake_cu` | -0.000122996 | 0.00547768 | -44.5355 |
| `heavymetal_to_soil_minus_uptake_hg` | 0.000235708 | 0.000228542 | 0.9696 |
| `heavymetal_to_soil_minus_uptake_ni` | -0.00110416 | -0.00271972 | 2.4632 |
| `heavymetal_to_soil_minus_uptake_pb` | -0.000469432 | -0.00296511 | 6.3164 |
| `heavymetal_to_soil_minus_uptake_zn` | 0.019999 | 0.00441336 | 0.2207 |
| `heavymetal_to_soil_ni` | 0.00238944 | 0.00064407 | 0.2695 |
| `heavymetal_to_soil_pb` | 0.000977239 | -0.000967107 | -0.9896 |
| `heavymetal_to_soil_zn` | 0.182071 | 0.176683 | 0.9704 |
| `heavymetal_to_surface_water_cd` | 9.62873e-05 | 0.000110373 | 1.1463 |
| `heavymetal_to_surface_water_cr` | 0.0103768 | 0.0122713 | 1.1826 |
| `heavymetal_to_surface_water_cu` | 0.00886043 | 0.00824625 | 0.9307 |
| `heavymetal_to_surface_water_hg` | 3.07715e-05 | 3.79375e-05 | 1.2329 |
| `heavymetal_to_surface_water_ni` | 0.00866359 | 0.010409 | 1.2015 |
| `heavymetal_to_surface_water_pb` | 0.00307328 | 0.00498458 | 1.6219 |
| `heavymetal_to_surface_water_zn` | 0.0191511 | 0.0238036 | 1.2429 |

**wheat_IT** (25 changed keys)

| key | old | new | ratio new/old |
|---|---|---|---|
| `heavymetal_to_ground_water_cd` | 2.56695e-05 | 2.59725e-05 | 1.0118 |
| `heavymetal_to_ground_water_cu` | 0.00188997 | 0.00128618 | 0.6805 |
| `heavymetal_to_ground_water_pb` | 8.0388e-05 | 0.000118274 | 1.4713 |
| `heavymetal_to_ground_water_zn` | 0.0142197 | 0.0155849 | 1.0960 |
| `heavymetal_to_soil_cd` | 0.00687588 | 0.00686654 | 0.9986 |
| `heavymetal_to_soil_cr` | 0.0162334 | 0.0150484 | 0.9270 |
| `heavymetal_to_soil_cu` | 0.0259736 | 0.0279259 | 1.0752 |
| `heavymetal_to_soil_hg` | 0.000388745 | 0.000384255 | 0.9885 |
| `heavymetal_to_soil_minus_uptake_cd` | 0.00636403 | 0.00634865 | 0.9976 |
| `heavymetal_to_soil_minus_uptake_cr` | 0.0152059 | 0.0140208 | 0.9221 |
| `heavymetal_to_soil_minus_uptake_cu` | 0.00870101 | 0.0161714 | 1.8586 |
| `heavymetal_to_soil_minus_uptake_hg` | 0.00033837 | 0.000333881 | 0.9867 |
| `heavymetal_to_soil_minus_uptake_ni` | 0.00722213 | 0.00635918 | 0.8805 |
| `heavymetal_to_soil_minus_uptake_pb` | 0.00297299 | 0.00179916 | 0.6052 |
| `heavymetal_to_soil_minus_uptake_zn` | 0.128046 | 0.114248 | 0.8922 |
| `heavymetal_to_soil_ni` | 0.00805166 | 0.00714455 | 0.8873 |
| `heavymetal_to_soil_pb` | 0.00324014 | 0.00219222 | 0.6766 |
| `heavymetal_to_soil_zn` | 0.218693 | 0.213597 | 0.9767 |
| `heavymetal_to_surface_water_cd` | 7.53972e-05 | 8.44319e-05 | 1.1198 |
| `heavymetal_to_surface_water_cr` | 0.0111728 | 0.0123578 | 1.1061 |
| `heavymetal_to_surface_water_cu` | 0.00632503 | 0.00497657 | 0.7868 |
| `heavymetal_to_surface_water_hg` | 1.95586e-05 | 2.40477e-05 | 1.2295 |
| `heavymetal_to_surface_water_ni` | 0.00500082 | 0.00590794 | 1.1814 |
| `heavymetal_to_surface_water_pb` | 0.0013999 | 0.00240994 | 1.7215 |
| `heavymetal_to_surface_water_zn` | 0.0172644 | 0.0209952 | 1.2161 |

### Step 2: Harvest export with Table 1 plant contents, co-products and pesticide term (5f1701f)

**apple_FR** (7 changed keys)

| key | old | new | ratio new/old |
|---|---|---|---|
| `heavymetal_to_soil_minus_uptake_cd` | 0.00172273 | 0.00168106 | 0.9758 |
| `heavymetal_to_soil_minus_uptake_cr` | 0.0147187 | 0.0145739 | 0.9902 |
| `heavymetal_to_soil_minus_uptake_cu` | 2.89466 | 2.75279 | 0.9510 |
| `heavymetal_to_soil_minus_uptake_hg` | 0.000347903 | 0.000251024 | 0.7215 |
| `heavymetal_to_soil_minus_uptake_ni` | 0.0225096 | 0.0230655 | 1.0247 |
| `heavymetal_to_soil_minus_uptake_pb` | 0.0667514 | 0.0665678 | 0.9972 |
| `heavymetal_to_soil_minus_uptake_zn` | 0.177363 | 0.190651 | 1.0749 |

**rice_IN** (0 changed keys)


**wheat_IT** (6 changed keys)

| key | old | new | ratio new/old |
|---|---|---|---|
| `heavymetal_to_soil_minus_uptake_cd` | 0.00634865 | 0.00661796 | 1.0424 |
| `heavymetal_to_soil_minus_uptake_cu` | 0.0161714 | 0.0145329 | 0.8987 |
| `heavymetal_to_soil_minus_uptake_hg` | 0.000333881 | 0.000323806 | 0.9698 |
| `heavymetal_to_soil_minus_uptake_ni` | 0.00635918 | 0.00651625 | 1.0247 |
| `heavymetal_to_soil_minus_uptake_pb` | 0.00179916 | 0.00193673 | 1.0765 |
| `heavymetal_to_soil_minus_uptake_zn` | 0.114248 | 0.12974 | 1.1356 |

### Step 3: Metal contents of pesticides (3c98a67)

**apple_FR** (0 changed keys)


**rice_IN** (0 changed keys)


**wheat_IT** (4 changed keys)

| key | old | new | ratio new/old |
|---|---|---|---|
| `heavymetal_to_ground_water_zn` | 0.0155849 | 0.0150888 | 0.9682 |
| `heavymetal_to_soil_minus_uptake_zn` | 0.12974 | 0.0902292 | 0.6955 |
| `heavymetal_to_soil_zn` | 0.213597 | 0.169231 | 0.7923 |
| `heavymetal_to_surface_water_zn` | 0.0209952 | 0.0203268 | 0.9682 |

### Step 4: Mineral-fertiliser heavy metals, Hg, Ca per kg Ca, Mg (0a315b6)

**apple_FR** (27 changed keys)

| key | old | new | ratio new/old |
|---|---|---|---|
| `heavymetal_to_ground_water_cd` | 3.54823e-05 | 3.54797e-05 | 0.9999 |
| `heavymetal_to_ground_water_cr` | 0.017425 | 0.0174247 | 1.0000 |
| `heavymetal_to_ground_water_cu` | 0.003214 | 0.003214 | 1.0000 |
| `heavymetal_to_ground_water_hg` | 1.07237e-06 | 1.08132e-06 | 1.0083 |
| `heavymetal_to_ground_water_pb` | 0.000468914 | 0.000468915 | 1.0000 |
| `heavymetal_to_ground_water_zn` | 0.0257488 | 0.0257491 | 1.0000 |
| `heavymetal_to_soil_cd` | 0.00213945 | 0.00213872 | 0.9997 |
| `heavymetal_to_soil_cr` | 0.0173733 | 0.0173664 | 0.9996 |
| `heavymetal_to_soil_cu` | 2.92926 | 2.92927 | 1.0000 |
| `heavymetal_to_soil_hg` | 0.000541663 | 0.00060209 | 1.1116 |
| `heavymetal_to_soil_minus_uptake_cd` | 0.00168106 | 0.00168036 | 0.9996 |
| `heavymetal_to_soil_minus_uptake_cr` | 0.0145739 | 0.014567 | 0.9995 |
| `heavymetal_to_soil_minus_uptake_cu` | 2.75279 | 2.75279 | 1.0000 |
| `heavymetal_to_soil_minus_uptake_hg` | 0.000251024 | 0.000309024 | 1.2311 |
| `heavymetal_to_soil_minus_uptake_ni` | 0.0230655 | 0.0230603 | 0.9998 |
| `heavymetal_to_soil_minus_uptake_pb` | 0.0665678 | 0.0665693 | 1.0000 |
| `heavymetal_to_soil_minus_uptake_zn` | 0.190651 | 0.190675 | 1.0001 |
| `heavymetal_to_soil_ni` | 0.0269573 | 0.0269519 | 0.9998 |
| `heavymetal_to_soil_pb` | 0.0692296 | 0.0692311 | 1.0000 |
| `heavymetal_to_soil_zn` | 0.323984 | 0.324009 | 1.0001 |
| `heavymetal_to_surface_water_cd` | 2.08642e-05 | 2.08627e-05 | 0.9999 |
| `heavymetal_to_surface_water_cr` | 0.00363049 | 0.00363044 | 1.0000 |
| `heavymetal_to_surface_water_cu` | 0.00900988 | 0.00900988 | 1.0000 |
| `heavymetal_to_surface_water_hg` | 6.46432e-06 | 6.51829e-06 | 1.0083 |
| `heavymetal_to_surface_water_ni` | 0.00150134 | 0.00150128 | 1.0000 |
| `heavymetal_to_surface_water_pb` | 0.00154296 | 0.00154296 | 1.0000 |
| `heavymetal_to_surface_water_zn` | 0.00738638 | 0.00738645 | 1.0000 |

**rice_IN** (27 changed keys)

| key | old | new | ratio new/old |
|---|---|---|---|
| `heavymetal_to_ground_water_cd` | 1.87413e-05 | 1.87405e-05 | 1.0000 |
| `heavymetal_to_ground_water_cr` | 0.00836973 | 0.00836944 | 1.0000 |
| `heavymetal_to_ground_water_cu` | 0.00114853 | 0.00114841 | 0.9999 |
| `heavymetal_to_ground_water_hg` | 5.02458e-07 | 5.10182e-07 | 1.0154 |
| `heavymetal_to_ground_water_pb` | 0.00011975 | 0.000119738 | 0.9999 |
| `heavymetal_to_ground_water_zn` | 0.0124182 | 0.0124182 | 1.0000 |
| `heavymetal_to_soil_cd` | 0.00206946 | 0.00206855 | 0.9996 |
| `heavymetal_to_soil_cr` | 0.00681561 | 0.00679794 | 0.9974 |
| `heavymetal_to_soil_cu` | 0.0230104 | 0.0229978 | 0.9994 |
| `heavymetal_to_soil_hg` | 0.000228542 | 0.000298551 | 1.3063 |
| `heavymetal_to_soil_minus_uptake_cd` | 0.00199129 | 0.00199037 | 0.9995 |
| `heavymetal_to_soil_minus_uptake_cr` | 0.0047983 | 0.0047807 | 0.9963 |
| `heavymetal_to_soil_minus_uptake_cu` | 0.00547768 | 0.00546673 | 0.9980 |
| `heavymetal_to_soil_minus_uptake_hg` | 0.000228542 | 0.000298551 | 1.3063 |
| `heavymetal_to_soil_minus_uptake_ni` | -0.00271972 | -0.00273348 | 1.0051 |
| `heavymetal_to_soil_minus_uptake_pb` | -0.00296511 | -0.00296519 | 1.0000 |
| `heavymetal_to_soil_minus_uptake_zn` | 0.00441336 | 0.0044072 | 0.9986 |
| `heavymetal_to_soil_ni` | 0.00064407 | 0.000629173 | 0.9769 |
| `heavymetal_to_soil_pb` | -0.000967107 | -0.000967392 | 1.0003 |
| `heavymetal_to_soil_zn` | 0.176683 | 0.176677 | 1.0000 |
| `heavymetal_to_surface_water_cd` | 0.000110373 | 0.000110369 | 1.0000 |
| `heavymetal_to_surface_water_cr` | 0.0122713 | 0.0122708 | 1.0000 |
| `heavymetal_to_surface_water_cu` | 0.00824625 | 0.00824544 | 0.9999 |
| `heavymetal_to_surface_water_hg` | 3.79375e-05 | 3.85206e-05 | 1.0154 |
| `heavymetal_to_surface_water_ni` | 0.010409 | 0.0104055 | 0.9997 |
| `heavymetal_to_surface_water_pb` | 0.00498458 | 0.00498407 | 0.9999 |
| `heavymetal_to_surface_water_zn` | 0.0238036 | 0.0238035 | 1.0000 |

**wheat_IT** (23 changed keys)

| key | old | new | ratio new/old |
|---|---|---|---|
| `heavymetal_to_ground_water_cd` | 2.59725e-05 | 2.5972e-05 | 1.0000 |
| `heavymetal_to_ground_water_cr` | 0.0109248 | 0.0109242 | 1.0000 |
| `heavymetal_to_ground_water_cu` | 0.00128618 | 0.00128616 | 1.0000 |
| `heavymetal_to_ground_water_hg` | 6.56841e-07 | 6.66692e-07 | 1.0150 |
| `heavymetal_to_ground_water_zn` | 0.0150888 | 0.0150891 | 1.0000 |
| `heavymetal_to_soil_cd` | 0.00686654 | 0.00686422 | 0.9997 |
| `heavymetal_to_soil_cr` | 0.0150484 | 0.0150224 | 0.9983 |
| `heavymetal_to_soil_cu` | 0.0279259 | 0.0279249 | 1.0000 |
| `heavymetal_to_soil_hg` | 0.000384255 | 0.000466134 | 1.2131 |
| `heavymetal_to_soil_minus_uptake_cd` | 0.00661796 | 0.00661564 | 0.9996 |
| `heavymetal_to_soil_minus_uptake_cr` | 0.0140208 | 0.0139949 | 0.9981 |
| `heavymetal_to_soil_minus_uptake_cu` | 0.0145329 | 0.014532 | 0.9999 |
| `heavymetal_to_soil_minus_uptake_hg` | 0.000323806 | 0.000404778 | 1.2501 |
| `heavymetal_to_soil_minus_uptake_ni` | 0.00651625 | 0.00652074 | 1.0007 |
| `heavymetal_to_soil_minus_uptake_zn` | 0.0902292 | 0.0902469 | 1.0002 |
| `heavymetal_to_soil_ni` | 0.00714455 | 0.00714911 | 1.0006 |
| `heavymetal_to_soil_zn` | 0.169231 | 0.16925 | 1.0001 |
| `heavymetal_to_surface_water_cd` | 8.44319e-05 | 8.44301e-05 | 1.0000 |
| `heavymetal_to_surface_water_cr` | 0.0123578 | 0.0123572 | 1.0000 |
| `heavymetal_to_surface_water_cu` | 0.00497657 | 0.00497651 | 1.0000 |
| `heavymetal_to_surface_water_hg` | 2.40477e-05 | 2.44084e-05 | 1.0150 |
| `heavymetal_to_surface_water_ni` | 0.00590794 | 0.00590863 | 1.0001 |
| `heavymetal_to_surface_water_zn` | 0.0203268 | 0.0203272 | 1.0000 |

### Step 5: Farmyard manure (89defa7)

**apple_FR** (12 changed keys)

| key | old | new | ratio new/old |
|---|---|---|---|
| `heavymetal_to_ground_water_cd` | 3.54797e-05 | 3.55139e-05 | 1.0010 |
| `heavymetal_to_ground_water_cu` | 0.003214 | 0.003214 | 1.0000 |
| `heavymetal_to_ground_water_zn` | 0.0257491 | 0.0258043 | 1.0021 |
| `heavymetal_to_soil_cd` | 0.00213872 | 0.00214869 | 1.0047 |
| `heavymetal_to_soil_cu` | 2.92927 | 2.93036 | 1.0004 |
| `heavymetal_to_soil_minus_uptake_cd` | 0.00168036 | 0.00168989 | 1.0057 |
| `heavymetal_to_soil_minus_uptake_cu` | 2.75279 | 2.75389 | 1.0004 |
| `heavymetal_to_soil_minus_uptake_zn` | 0.190675 | 0.19616 | 1.0288 |
| `heavymetal_to_soil_zn` | 0.324009 | 0.329781 | 1.0178 |
| `heavymetal_to_surface_water_cd` | 2.08627e-05 | 2.08828e-05 | 1.0010 |
| `heavymetal_to_surface_water_cu` | 0.00900988 | 0.00900991 | 1.0000 |
| `heavymetal_to_surface_water_zn` | 0.00738645 | 0.0074023 | 1.0021 |

**rice_IN** (27 changed keys)

| key | old | new | ratio new/old |
|---|---|---|---|
| `heavymetal_to_ground_water_cd` | 1.87405e-05 | 1.87521e-05 | 1.0006 |
| `heavymetal_to_ground_water_cr` | 0.00836944 | 0.00837823 | 1.0011 |
| `heavymetal_to_ground_water_cu` | 0.00114841 | 0.00121815 | 1.0607 |
| `heavymetal_to_ground_water_hg` | 5.10182e-07 | 5.13978e-07 | 1.0074 |
| `heavymetal_to_ground_water_pb` | 0.000119738 | 0.000123434 | 1.0309 |
| `heavymetal_to_ground_water_zn` | 0.0124182 | 0.012818 | 1.0322 |
| `heavymetal_to_soil_cd` | 0.00206855 | 0.00208205 | 1.0065 |
| `heavymetal_to_soil_cr` | 0.00679794 | 0.00733554 | 1.0791 |
| `heavymetal_to_soil_cu` | 0.0229978 | 0.0328959 | 1.4304 |
| `heavymetal_to_soil_hg` | 0.000298551 | 0.000347399 | 1.1636 |
| `heavymetal_to_soil_minus_uptake_cd` | 0.00199037 | 0.00200383 | 1.0068 |
| `heavymetal_to_soil_minus_uptake_cr` | 0.0047807 | 0.00531618 | 1.1120 |
| `heavymetal_to_soil_minus_uptake_cu` | 0.00546673 | 0.0143003 | 2.6159 |
| `heavymetal_to_soil_minus_uptake_hg` | 0.000298551 | 0.000347399 | 1.1636 |
| `heavymetal_to_soil_minus_uptake_ni` | -0.00273348 | -0.00143712 | 0.5257 |
| `heavymetal_to_soil_minus_uptake_pb` | -0.00296519 | -0.0029322 | 0.9889 |
| `heavymetal_to_soil_minus_uptake_zn` | 0.0044072 | 0.0988321 | 22.4251 |
| `heavymetal_to_soil_ni` | 0.000629173 | 0.00201746 | 3.2065 |
| `heavymetal_to_soil_pb` | -0.000967392 | -0.000872733 | 0.9021 |
| `heavymetal_to_soil_zn` | 0.176677 | 0.276649 | 1.5658 |
| `heavymetal_to_surface_water_cd` | 0.000110369 | 0.000110437 | 1.0006 |
| `heavymetal_to_surface_water_cr` | 0.0122708 | 0.0122837 | 1.0011 |
| `heavymetal_to_surface_water_cu` | 0.00824544 | 0.00874615 | 1.0607 |
| `heavymetal_to_surface_water_hg` | 3.85206e-05 | 3.88073e-05 | 1.0074 |
| `heavymetal_to_surface_water_ni` | 0.0104055 | 0.0106899 | 1.0273 |
| `heavymetal_to_surface_water_pb` | 0.00498407 | 0.00513792 | 1.0309 |
| `heavymetal_to_surface_water_zn` | 0.0238035 | 0.0245699 | 1.0322 |

**wheat_IT** (8 changed keys)

| key | old | new | ratio new/old |
|---|---|---|---|
| `heavymetal_to_ground_water_cd` | 2.5972e-05 | 2.59718e-05 | 1.0000 |
| `heavymetal_to_ground_water_zn` | 0.0150891 | 0.0150864 | 0.9998 |
| `heavymetal_to_soil_cd` | 0.00686422 | 0.00686331 | 0.9999 |
| `heavymetal_to_soil_minus_uptake_cd` | 0.00661564 | 0.00661474 | 0.9999 |
| `heavymetal_to_soil_minus_uptake_zn` | 0.0902469 | 0.090063 | 0.9980 |
| `heavymetal_to_soil_zn` | 0.16925 | 0.169053 | 0.9988 |
| `heavymetal_to_surface_water_cd` | 8.44301e-05 | 8.44294e-05 | 1.0000 |
| `heavymetal_to_surface_water_zn` | 0.0203272 | 0.0203236 | 0.9998 |

### Step 6: Compost and sewage sludge (b13918a)

**apple_FR** (27 changed keys)

| key | old | new | ratio new/old |
|---|---|---|---|
| `heavymetal_to_ground_water_cd` | 3.55139e-05 | 3.55679e-05 | 1.0015 |
| `heavymetal_to_ground_water_cr` | 0.0174247 | 0.0174669 | 1.0024 |
| `heavymetal_to_ground_water_cu` | 0.003214 | 0.00321403 | 1.0000 |
| `heavymetal_to_ground_water_hg` | 1.08132e-06 | 1.08207e-06 | 1.0007 |
| `heavymetal_to_ground_water_pb` | 0.000468915 | 0.000471099 | 1.0047 |
| `heavymetal_to_ground_water_zn` | 0.0258043 | 0.025882 | 1.0030 |
| `heavymetal_to_soil_cd` | 0.00214869 | 0.0021646 | 1.0074 |
| `heavymetal_to_soil_cr` | 0.0173664 | 0.0184154 | 1.0604 |
| `heavymetal_to_soil_cu` | 2.93036 | 2.93306 | 1.0009 |
| `heavymetal_to_soil_hg` | 0.00060209 | 0.000607685 | 1.0093 |
| `heavymetal_to_soil_minus_uptake_cd` | 0.00168989 | 0.0017051 | 1.0090 |
| `heavymetal_to_soil_minus_uptake_cr` | 0.014567 | 0.0156093 | 1.0715 |
| `heavymetal_to_soil_minus_uptake_cu` | 2.75389 | 2.75659 | 1.0010 |
| `heavymetal_to_soil_minus_uptake_hg` | 0.000309024 | 0.000314417 | 1.0174 |
| `heavymetal_to_soil_minus_uptake_ni` | 0.0230603 | 0.0237741 | 1.0310 |
| `heavymetal_to_soil_minus_uptake_pb` | 0.0665693 | 0.0691476 | 1.0387 |
| `heavymetal_to_soil_minus_uptake_zn` | 0.19616 | 0.204158 | 1.0408 |
| `heavymetal_to_soil_ni` | 0.0269519 | 0.0276846 | 1.0272 |
| `heavymetal_to_soil_pb` | 0.0692311 | 0.0718218 | 1.0374 |
| `heavymetal_to_soil_zn` | 0.329781 | 0.338181 | 1.0255 |
| `heavymetal_to_surface_water_cd` | 2.08828e-05 | 2.09146e-05 | 1.0015 |
| `heavymetal_to_surface_water_cr` | 0.00363044 | 0.00363922 | 1.0024 |
| `heavymetal_to_surface_water_cu` | 0.00900991 | 0.00900998 | 1.0000 |
| `heavymetal_to_surface_water_hg` | 6.51829e-06 | 6.52279e-06 | 1.0007 |
| `heavymetal_to_surface_water_ni` | 0.00150128 | 0.00150858 | 1.0049 |
| `heavymetal_to_surface_water_pb` | 0.00154296 | 0.00155015 | 1.0047 |
| `heavymetal_to_surface_water_zn` | 0.0074023 | 0.00742459 | 1.0030 |

**rice_IN** (0 changed keys)


**wheat_IT** (0 changed keys)


### Step 7: Seed (0536e59)

**apple_FR** (27 changed keys)

| key | old | new | ratio new/old |
|---|---|---|---|
| `heavymetal_to_ground_water_cd` | 3.55679e-05 | 3.53163e-05 | 0.9929 |
| `heavymetal_to_ground_water_cr` | 0.0174669 | 0.0174517 | 0.9991 |
| `heavymetal_to_ground_water_cu` | 0.00321403 | 0.00321399 | 1.0000 |
| `heavymetal_to_ground_water_hg` | 1.08207e-06 | 1.07803e-06 | 0.9963 |
| `heavymetal_to_ground_water_pb` | 0.000471099 | 0.000470776 | 0.9993 |
| `heavymetal_to_ground_water_zn` | 0.025882 | 0.0256607 | 0.9914 |
| `heavymetal_to_soil_cd` | 0.0021646 | 0.002092 | 0.9665 |
| `heavymetal_to_soil_cr` | 0.0184154 | 0.0180322 | 0.9792 |
| `heavymetal_to_soil_cu` | 2.93306 | 2.92824 | 0.9984 |
| `heavymetal_to_soil_hg` | 0.000607685 | 0.000578514 | 0.9520 |
| `heavymetal_to_soil_minus_uptake_cd` | 0.0017051 | 0.00163575 | 0.9593 |
| `heavymetal_to_soil_minus_uptake_cr` | 0.0156093 | 0.0152285 | 0.9756 |
| `heavymetal_to_soil_minus_uptake_cu` | 2.75659 | 2.75177 | 0.9983 |
| `heavymetal_to_soil_minus_uptake_hg` | 0.000314417 | 0.000286339 | 0.9107 |
| `heavymetal_to_soil_minus_uptake_ni` | 0.0237741 | 0.0230418 | 0.9692 |
| `heavymetal_to_soil_minus_uptake_pb` | 0.0691476 | 0.0687566 | 0.9943 |
| `heavymetal_to_soil_minus_uptake_zn` | 0.204158 | 0.182229 | 0.8926 |
| `heavymetal_to_soil_ni` | 0.0276846 | 0.0269329 | 0.9728 |
| `heavymetal_to_soil_pb` | 0.0718218 | 0.0714289 | 0.9945 |
| `heavymetal_to_soil_zn` | 0.338181 | 0.315106 | 0.9318 |
| `heavymetal_to_surface_water_cd` | 2.09146e-05 | 2.07667e-05 | 0.9929 |
| `heavymetal_to_surface_water_cr` | 0.00363922 | 0.00363607 | 0.9991 |
| `heavymetal_to_surface_water_cu` | 0.00900998 | 0.00900986 | 1.0000 |
| `heavymetal_to_surface_water_hg` | 6.52279e-06 | 6.49845e-06 | 0.9963 |
| `heavymetal_to_surface_water_ni` | 0.00150858 | 0.00150109 | 0.9950 |
| `heavymetal_to_surface_water_pb` | 0.00155015 | 0.00154909 | 0.9993 |
| `heavymetal_to_surface_water_zn` | 0.00742459 | 0.00736109 | 0.9914 |

**rice_IN** (27 changed keys)

| key | old | new | ratio new/old |
|---|---|---|---|
| `heavymetal_to_ground_water_cd` | 1.87521e-05 | 1.87465e-05 | 0.9997 |
| `heavymetal_to_ground_water_cr` | 0.00837823 | 0.00837838 | 1.0000 |
| `heavymetal_to_ground_water_cu` | 0.00121815 | 0.00121826 | 1.0001 |
| `heavymetal_to_ground_water_hg` | 5.13978e-07 | 5.13943e-07 | 0.9999 |
| `heavymetal_to_ground_water_pb` | 0.000123434 | 0.000124028 | 1.0048 |
| `heavymetal_to_ground_water_zn` | 0.012818 | 0.012818 | 1.0000 |
| `heavymetal_to_soil_cd` | 0.00208205 | 0.00207548 | 0.9968 |
| `heavymetal_to_soil_cr` | 0.00733554 | 0.00734543 | 1.0013 |
| `heavymetal_to_soil_cu` | 0.0328959 | 0.0329151 | 1.0006 |
| `heavymetal_to_soil_hg` | 0.000347399 | 0.000346892 | 0.9985 |
| `heavymetal_to_soil_minus_uptake_cd` | 0.00200383 | 0.00199728 | 0.9967 |
| `heavymetal_to_soil_minus_uptake_cr` | 0.00531618 | 0.00532603 | 1.0019 |
| `heavymetal_to_soil_minus_uptake_cu` | 0.0143003 | 0.0143178 | 1.0012 |
| `heavymetal_to_soil_minus_uptake_hg` | 0.000347399 | 0.000346892 | 0.9985 |
| `heavymetal_to_soil_minus_uptake_ni` | -0.00143712 | -0.00140886 | 0.9803 |
| `heavymetal_to_soil_minus_uptake_pb` | -0.0029322 | -0.00292551 | 0.9977 |
| `heavymetal_to_soil_minus_uptake_zn` | 0.0988321 | 0.0988288 | 1.0000 |
| `heavymetal_to_soil_ni` | 0.00201746 | 0.00204745 | 1.0149 |
| `heavymetal_to_soil_pb` | -0.000872733 | -0.000856124 | 0.9810 |
| `heavymetal_to_soil_zn` | 0.276649 | 0.276645 | 1.0000 |
| `heavymetal_to_surface_water_cd` | 0.000110437 | 0.000110404 | 0.9997 |
| `heavymetal_to_surface_water_cr` | 0.0122837 | 0.012284 | 1.0000 |
| `heavymetal_to_surface_water_cu` | 0.00874615 | 0.00874692 | 1.0001 |
| `heavymetal_to_surface_water_hg` | 3.88073e-05 | 3.88046e-05 | 0.9999 |
| `heavymetal_to_surface_water_ni` | 0.0106899 | 0.0106953 | 1.0005 |
| `heavymetal_to_surface_water_pb` | 0.00513792 | 0.00516267 | 1.0048 |
| `heavymetal_to_surface_water_zn` | 0.0245699 | 0.0245699 | 1.0000 |

**wheat_IT** (27 changed keys)

| key | old | new | ratio new/old |
|---|---|---|---|
| `heavymetal_to_ground_water_cd` | 2.59718e-05 | 2.59681e-05 | 0.9999 |
| `heavymetal_to_ground_water_cr` | 0.0109242 | 0.0109239 | 1.0000 |
| `heavymetal_to_ground_water_cu` | 0.00128616 | 0.00128362 | 0.9980 |
| `heavymetal_to_ground_water_hg` | 6.66692e-07 | 6.66723e-07 | 1.0000 |
| `heavymetal_to_ground_water_pb` | 0.000118274 | 0.0001182 | 0.9994 |
| `heavymetal_to_ground_water_zn` | 0.0150864 | 0.0150305 | 0.9963 |
| `heavymetal_to_soil_cd` | 0.00686331 | 0.00684772 | 0.9977 |
| `heavymetal_to_soil_cr` | 0.0150224 | 0.0150077 | 0.9990 |
| `heavymetal_to_soil_cu` | 0.0279249 | 0.0277475 | 0.9936 |
| `heavymetal_to_soil_hg` | 0.000466134 | 0.000466439 | 1.0007 |
| `heavymetal_to_soil_minus_uptake_cd` | 0.00661474 | 0.00659918 | 0.9976 |
| `heavymetal_to_soil_minus_uptake_cr` | 0.0139949 | 0.0139803 | 0.9990 |
| `heavymetal_to_soil_minus_uptake_cu` | 0.014532 | 0.0143812 | 0.9896 |
| `heavymetal_to_soil_minus_uptake_hg` | 0.000404778 | 0.00040508 | 1.0007 |
| `heavymetal_to_soil_minus_uptake_ni` | 0.00652074 | 0.00650242 | 0.9972 |
| `heavymetal_to_soil_minus_uptake_pb` | 0.00193673 | 0.00193388 | 0.9985 |
| `heavymetal_to_soil_minus_uptake_zn` | 0.090063 | 0.0862313 | 0.9575 |
| `heavymetal_to_soil_ni` | 0.00714911 | 0.00713049 | 0.9974 |
| `heavymetal_to_soil_pb` | 0.00219222 | 0.00218921 | 0.9986 |
| `heavymetal_to_soil_zn` | 0.169053 | 0.16493 | 0.9756 |
| `heavymetal_to_surface_water_cd` | 8.44294e-05 | 8.44176e-05 | 0.9999 |
| `heavymetal_to_surface_water_cr` | 0.0123572 | 0.0123569 | 1.0000 |
| `heavymetal_to_surface_water_cu` | 0.00497651 | 0.00496666 | 0.9980 |
| `heavymetal_to_surface_water_hg` | 2.44084e-05 | 2.44096e-05 | 1.0000 |
| `heavymetal_to_surface_water_ni` | 0.00590863 | 0.00590582 | 0.9995 |
| `heavymetal_to_surface_water_pb` | 0.00240994 | 0.00240843 | 0.9994 |
| `heavymetal_to_surface_water_zn` | 0.0203236 | 0.0202484 | 0.9963 |


## 8. Manure contents and NH3 on GRUDAF 2009 Table 39 and EMEP/EEA 2023 3.B (decision L12, 2026-10-11)

N, P2O5 and TAN (soluble N, Nlös) per m3 of undiluted slurry or per t of solid manure come from
GRUDAF 2009 Table 39 (`grudaf2009_table39.csv`). NH3-N after spreading is TAN x EF application
of EMEP/EEA 2023 3.B Table 3-9 (`emep2023_3b_table3_9.csv`). The combination per legacy input
type is in `manure_type_composition.csv` (status proposed). The legacy constants were already
the Table 39 values, so N and P2O5 do not change; only the EFs change.

| Manure type | Table 39 rows (weight) | EMEP 3-9 row, EF | TAN | NH3-N old | NH3-N new |
|---|---|---|---|---|---|
| liquid cattle (kg/m3) | complete slurry, low-dung slurry (0.5 each) | dairy cattle slurry, 0.55 | 2.75 | 1.5125 | 1.5125 |
| liquid pig (kg/m3) | fattening, breeding slurry (0.5 each) | finishing pigs 0.40, sows 0.29 | 3.75 | 1.29375 | 1.3185 |
| liquid laying hen (kg/m3) | hen droppings, belt | laying hens slurry, 0.69 | 6.3 | 4.347 | 4.347 |
| solid cattle (kg/t) | stackable, deep litter (0.5 each) | dairy cattle solid, 0.68 | 1.05 | 0.8295 | 0.714 |
| solid horses (kg/t) | horse manure (stored) | horses solid, 0.90 | 0.7 | 0.63 | 0.63 |
| solid laying hen + broiler (kg/t) | hen manure pit/floor, broiler manure (0.5 each) | laying hens solid 0.45, broilers 0.38 | 8.5 | 5.7375 | 3.475 |
| solid pig (kg/t) | pig manure | finishing pigs solid, 0.45 | 2.3 | 1.863 | 1.035 |
| solid sheep / goat (kg/t) | sheep / goat manure | sheep solid, 0.90 | 2.3 | 2.07 | 2.07 |
| liquid other (kg/m3) | FAOSTAT world mix (L13) | - | 3.174 | 1.7765461 | 1.5568 |
| solid other (kg/t) | FAOSTAT world mix (L13) | - | 1.902 | 2.00410305 | 1.0619 |

Reference cases (wheat_IT has only liquid cattle manure and does not change):

| Case | Key | Old | New | New/old |
|---|---|---|---|---|
| apple_FR | `ammonia_total` | 7.8377 | 7.13553 | 0.9104 |
| apple_FR | `N2o_air` | 2.38936 | 2.38088 | 0.9965 |
| apple_FR | `Nox_as_n2o_air` | 4.52052 | 4.54362 | 1.0051 |
| apple_FR | `nitrate_to_groundwater` | 131.509 | 131.675 | 1.0013 |
| apple_FR | `nitrate_to_surfacewater` | 14.6121 | 14.6305 | 1.0013 |
| rice_IN | `ammonia_total` | 30.514 | 30.3304 | 0.9940 |
| rice_IN | `N2o_air` | 1.91678 | 1.91538 | 0.9993 |
| rice_IN | `Nox_as_n2o_air` | 4.78204 | 4.78808 | 1.0013 |
| rice_IN | `nitrate_to_groundwater` | 225.51 | 225.865 | 1.0016 |

The reference-case table above is for L12 alone (commit f53c846). The 12 rows of
`manure_type_composition.csv` were signed by FC on 2026-10-12.

### "Other" manure as FAOSTAT world mix (decision L13, 2026-10-12)

World manure N applied to soils, mean 2021-2023 (`faostat_manure_n_applied_world.csv`), grouped
by `manure_other_faostat_mapping.csv`; N shares converted to volume (liquid) or mass (solid)
shares with the N content of each type.

| Mix | Type | N share | Volume / mass share |
|---|---|---|---|
| liquid | cattle (incl. buffalo) | 0.5672 | 0.6673 |
| liquid | pig | 0.2934 | 0.2967 |
| liquid | laying hen | 0.1394 | 0.0359 |
| solid | cattle (incl. buffalo) | 0.4320 | 0.6422 |
| solid | horses, asses, mules | 0.0035 | 0.0039 |
| solid | hen, broiler, turkey, duck litter | 0.2668 | 0.0663 |
| solid | pig | 0.2234 | 0.2172 |
| solid | sheep / goat | 0.0742 | 0.0703 |

| Mix | N old | N new | P2O5 old | P2O5 new | TAN new | NH3-N old | NH3-N new |
|---|---|---|---|---|---|---|---|
| liquid other (kg/m3) | 6.33529 | 5.4119 | 3.40798 | 2.6505 | 3.1743 | 1.7765 | 1.5568 |
| solid other (kg/t) | 10.40797 | 7.5819 | 7.40504 | 5.1644 | 1.9022 | 2.0041 | 1.0619 |

The TAN of the "other" types is now known; before, the total N was used as soluble N (F3).

| Case | Key | Old | New | New/old |
|---|---|---|---|---|
| rice_IN | `ammonia_total` | 30.3304 | 28.7146 | 0.9467 |
| rice_IN | `N2o_air` | 1.91538 | 1.80799 | 0.9439 |
| rice_IN | `Nox_as_n2o_air` | 4.78808 | 4.68184 | 0.9778 |
| rice_IN | `nitrate_to_groundwater` | 225.865 | 200.614 | 0.8882 |

apple_FR and wheat_IT have no "other" manure and do not change.

## 9. Pesticide metals reaching the field from OLCA-Pest (decision L14, 2026-10-12)

SALCAheavymetal 2023 Eq. 2 multiplies the metals of the pesticides by 1 - f_air - f_OFS, the
share of the applied pesticide staying on the field in the OLCA-Pest primary distribution
(Nemecek et al. 2022, no buffer zone). It replaces the legacy constant 0.95. The values come from
sheet OLCA CALC of the OLCApest mapping tool (`olca_pest_default_fractions.csv`), the crop
archetypes from sheets crop-class_C and CLASSIFICATION (`pesticide_crop_archetype_mapping.csv`).
All metal-containing pesticides of the model are fungicides.

| Crop archetype (examples) | Field fraction, fungicide | Old |
|---|---|---|
| Grapes/ Vines (grape) | 0.8017 | 0.95 |
| Berries (strawberry, blueberry) | 0.8648 | 0.95 |
| Vegetables fruit / leafy (tomato, cabbage) | 0.8852 | 0.95 |
| Fruit trees temperate / tropical, Citrus, Oil-Bearing trees | 0.8865 | 0.95 |
| Average annual crops (cotton, flax, tea) | 0.8882 | 0.95 |
| Roots and tubers, Bulbs | 0.8885 / 0.8880 | 0.95 |
| Pooideae, Panicoideae, Paddy rice (wheat, maize, rice) | 0.8895 | 0.95 |
| Pulses (soybean, lentil) | 0.9295 | 0.95 |

| Case | Key | Old | New | New/old |
|---|---|---|---|---|
| apple_FR | `heavymetal_to_soil_cu` | 2.92824 | 2.7379 | 0.9350 |
| apple_FR | `heavymetal_to_soil_minus_uptake_cu` | 2.75177 | 2.57096 | 0.9343 |
| apple_FR | `heavymetal_to_ground_water_cu` | 0.00321399 | 0.0032122 | 0.9994 |
| apple_FR | `heavymetal_to_surface_water_cu` | 0.00900986 | 0.00900485 | 0.9994 |
| wheat_IT | `heavymetal_to_soil_zn` | 0.16493 | 0.164198 | 0.9956 |
| wheat_IT | `heavymetal_to_soil_minus_uptake_zn` | 0.0862313 | 0.085589 | 0.9926 |
| wheat_IT | `heavymetal_to_ground_water_zn` | 0.0150305 | 0.0150204 | 0.9993 |
| wheat_IT | `heavymetal_to_surface_water_zn` | 0.0202484 | 0.0202347 | 0.9993 |

rice_IN has no metal-containing pesticides and does not change.


## 10. NH3 from compost and sewage sludge with EMEP/EEA 2023 3.D (decision L15, 2026-10-12)

The legacy NH3 of compost and sewage sludge was TAN x emission fraction from Agribalyse v1.1
Tab. 67 and Tab. 154, values only cited in the legacy code (`organic_fertiliser_nh3.csv`, O7).
EMEP/EEA 2023 3.D Tier 1, Eq. (1), multiplies the total N applied by an EF in kg NH3 per kg N
(Table 3-1, `emep2023_3d_table3_1.csv`): 0.13 for sewage sludge (3Da2b; Annex 1 assumes one third
of the N ammoniacal and one third of that lost) and 0.08 for other organic wastes including
compost (3Da2c). Dried poultry manure is assigned to 3Da2c, because the 3.B method needs the TAN
at spreading, which is not available for the dried product.

The N, TAN and P2O5 contents moved from the code to `organic_fertiliser_composition.csv`. The values
are unchanged except two TAN values:
- compost: Nlös 0.3 kg/t FM from GRUDAF 2009 Table 42 (median), instead of 0.83; the same table
  documents the compost N of 7.0 kg/t FM;
- stone meal: 0, because the product has no N (the legacy code gave it the TAN of feather meal).

The TAN enters only the N supply of the nitrate model (Fix F3). The other N, TAN and P2O5 values
are still legacy, undocumented, provisional.

| Type | NFR | N (kg/t FM) | Old NH3 (kg/t FM) | EF (kg NH3/kg N) | New NH3 (kg/t FM) | TAN old -> new |
|---|---|---|---|---|---|---|
| `composttype_compost` | 3Da2c | 7.0 | 0.72 | 0.08 | 0.56 | 0.83 -> 0.3 |
| `composttype_meat_and_bone_meal` | 3Da2c | 85.5 | 5.61 | 0.08 | 6.84 | 6.50 |
| `composttype_castor_oil_shell_coarse` | 3Da2c | 10.0 | 0.72 | 0.08 | 0.80 | 0.83 |
| `composttype_vinasse` | 3Da2c | 3.5 | 0.95 | 0.08 | 0.28 | 0.96 |
| `composttype_dried_poultry_manure` | 3Da2c | 45.0 | 0.70 | 0.08 | 3.60 | 0.83 |
| `composttype_stone_meal` | 3Da2c | 0.0 | 5.61 | 0.08 | 0.00 | 6.50 -> 0.0 |
| `composttype_feather_meal`, `horn_meal`, `horn_shavings_fine` | 3Da2c | 130.15 | 5.61 | 0.08 | 10.41 | 6.50 |
| `sewagesludge_liquid` | 3Da2b | 2.5 | 1.04 | 0.13 | 0.33 | 2.13 |
| `sewagesludge_dehydrated` | 3Da2b | 9.7 | 1.56 | 0.13 | 1.26 | 3.20 |
| `sewagesludge_dried` | 3Da2b | 8.4 | 0.88 | 0.13 | 1.09 | 1.80 |

Only apple_FR (2 t of green-waste compost) changes. The NH3 of the compost falls from 1.43 to
1.12 kg. Less NH3-N raises the NOx base (N applied minus NH3-N) and the N supply S. The lower
compost TAN (-1.06 kg N) more than compensates for that, so S falls by 0.80 kg N and the nitrate
falls slightly.

| Case | Key | Old | New | New/old |
|---|---|---|---|---|
| apple_FR | `ammonia_total` | 7.13553 | 6.82249 | 0.9561 |
| apple_FR | `Nox_as_n2o_air` | 4.54362 | 4.55391 | 1.0023 |
| apple_FR | `N2o_air` | 2.38088 | 2.3762 | 0.9980 |
| apple_FR | `nitrate_to_groundwater` | 131.675 | 131.441 | 0.9982 |
| apple_FR | `nitrate_to_surfacewater` | 14.6305 | 14.6045 | 0.9982 |

wheat_IT and rice_IN use neither compost nor sewage sludge and do not change.

## 11. Land use change from the WFLDB-adapted Blonk tool, in ha (decision L16, 2026-10-12)

The tool does not compute LUC emissions. It writes an input of the ecoinvent product
"land use change, annual crop / perennial crop / paddy rice" whose amount is the formula
`<REC_CS> * LUC_crop_specific + <REC_SR> * (1-LUC_crop_specific)` per ha and crop cycle (REC / crop
cycles), divided by the yield of the cycle. The dataset parameter LUC_crop_specific = 1 selects the
crop-specific approach.

Source of the ratios. The two tables of the legacy `lucmodel.py` were compared with the
WFLDB-adapted Blonk direct land use change assessment tool 2016-06-09a supplied by FC:

| Table | Workbook | Values | Identical to the legacy code (1e-12) |
|---|---|---|---|
| `luc_blonk_country_expansion.csv` (REC_SR) | sheet "5. Country averages", column AD | 39 countries | 38; MA corrected |
| `luc_blonk_crop_expansion.csv` (REC_CS) | sheet "6. Crop data", column AE | 1583 crop-country pairs | 1583 |

The legacy value for Morocco, 0.032242306728212, has lost one digit of the workbook value
0.03322423067282125. Turmeric uses the FAOSTAT item Ginger and pomegranate the item "Fruit,
tropical fresh nes" as proxies, as in the legacy code (legacy, undocumented, provisional).

Unit. The Blonk tool gives the element to insert in the crop process as
`(0.4016*LUC_crop_specific+0.1999*(1-LUC_crop_specific))` in ha (apples, Brazil; the same REC values
as the legacy code). Its land use change process "is described for 1 ha of LUC" and already contains
the 20-year amortisation: transformation of 500 m2 per ha of LUC and emissions (CSR - CA) x 3.664 x
1/20. The amount is therefore not divided by 20. The legacy Java template declared the exchange in
kg, while the Master Data has ha; the writer will use ha.

Rice. The Blonk tool has three crop types (annual, perennial, paddy rice), and Master Data 3.12 has
the product "land use change, paddy rice". The legacy Java writer built the name "land use change,
Paddy rice crop", which does not exist, so rice had no LUC exchange. Flooded rice now gets
"land use change, paddy rice" (`luc_product_mapping.csv`).

Regression: new key `luc_product` in all cases; in rice_IN the last digit of the ratios changes
(full precision instead of 15 significant digits). No other output changes.

The statistical LUC method of Quantis (2024), used by WFLDB 3.8, is not adopted. It distributes the
LUC over time on the crop side (linear discounting) and puts the full emissions per ha in the LUC
dataset, gives no values per crop and country, and the Master Data 3.12 products still follow the
Blonk structure (five former land uses, land tenure products).

## 12. Seaweed lime CO2, liquid manure density, P land-use classes (decisions L17-L19, 2026-10-12)

CO2 from seaweed lime (L17). Master Data 3.12 gives "limestone, from algae" carbon content, fossil 0
and carbon content, non-fossil 0.107040 (CaCO3 from algae). The legacy `co2model.py` added the Ca of
seaweed lime to limestone and carbonation lime and wrote all of it as "Carbon dioxide, fossil".
Seaweed lime now has its own output `CO2_non_fossil_from_fertilisers`, aligned with "Carbon dioxide,
non-fossil" (air, non-urban air or from high stacks, `d6235194-e4e6-4548-bfa3-ac095131aef4`) in
`elementary_flow_alignment.csv`. The amount keeps the stoichiometry of the other limes,
44.0095 / 40.078 = 1.0981 kg CO2 per kg Ca; the Master Data C/Ca ratio would give 1.1005 (+0.2 %).
The sum of fossil and non-fossil CO2 is the legacy total.

Liquid manure density (L18). FC set `liquid_manure_density_kg_per_m3` to 1020 kg/m3, from the general
comment of the ecoinvent v3.12 dataset "manure, liquid, cattle" (Recycled Content cut-off, 7.5 %
dry matter), instead of the unsourced legacy 1006 kg/m3. The density converts m3 of undiluted liquid
manure to kg of fresh matter for the manure product exchange and for the heavy metals of manure.

P land-use classes (L19). The 7 rows of `p_landuse_classes.csv` were checked against Prasuhn (2006)
SALCA-Phosphor, Tab. 1 (leaching, p. 5) and Tab. 2 (run-off, p. 9):

| Class in the tool | Prasuhn category | Leaching kg P/ha | Run-off kg P/ha |
|---|---|---|---|
| Arable land | Ackerland / offenes Ackerland | 0.07 | 0.175 |
| Grassland intensive | Dauerwiesen | 0.06 | 0.25 |
| Grassland extensive | Dauerwiesen (Tab. 1) / extensive und wenig intensive Wiesen und Weiden (Tab. 2) | 0.06 | 0.15 |
| Fruit trees | Obstbau | 0.06 | 0.25 |
| Summer alpine pastures | Alpwirtschaftliche Nutzfläche | 0.055 | 0.25 |
| Vegetables | Gartenbau | 0.07 | 0.175 |
| Viticulture | Rebbau | 0.07 | 0.175 |

All values equal the table; the four classes taken from the legacy code (fruit trees, summer alpine
pastures, vegetables, viticulture) lose the tag "legacy, undocumented, provisional". Prasuhn states
that the values apply to Switzerland.

Regression (1020 / 1006 = 1.0139):

| Case | Key | Old | New |
|---|---|---|---|
| wheat_IT | liquid_manure_cattle (kg) | 20120 | 20400 |
| rice_IN | liquid_manure_cattle (kg) | 1615.21 | 1637.69 |
| rice_IN | liquid_manure_laying_hen (kg) | 34.767 | 35.2509 |
| rice_IN | liquid_manure_pig (kg) | 39.3942 | 39.9424 |

The heavy-metal outputs of wheat_IT and rice_IN change by -0.2 % to +1.9 % (the decreases are negative
soil balances that become less negative). New key `CO2_non_fossil_from_fertilisers` = 0 in all three
cases (no seaweed lime); `CO2_from_fertilisers` unchanged. apple_FR has no liquid manure.

## 13. Contents of compost-type products and sewage sludge from Agribalyse 3.1 (decision L20, 2026-10-12)

FC supplied the Agribalyse 3.1 methodology report (agricultural stage). Two tables give the
contents of the organic fertilisers that are not farmyard manure:

- Table 59 (p. 130), TAN of organic fertilizers from outside the farm, kg TAN per t or m3: liquid
  sewage sludge 2.13, semi-solid 3.20, dried 1.80 (printed "1.,80"), green waste compost 0.83,
  feather meal 6.50, concentrated sugar beet vinasse and distillery vinasse 0.96. These are the
  values the legacy code cited from Agribalyse v1.1 Tab. 67.
- Table 142 (Appendix G, p. 230-231), composition per t of fresh matter: liquid sewage sludge N 3,
  P2O5 2.5; semi-solid N 10, P2O5 7.5; dried N 40, P2O5 60 (source 6, Arvalis); feather meal N 130
  (source 7, Arvalis); dry poultry droppings N 38.2, N-NH4 4.0, P2O5 37.9 (source 11, ITAVI 2003).

The text was extracted with `pdftotext -table` and each value assigned to its column by character
position. In the vinasse row of Table 142 the total N column is empty in the extracted text, so the
vinasse N stays legacy.

| Type | N old -> new (kg/t FM) | TAN old -> new | NH3 old -> new (kg NH3/t FM) | Source |
|---|---|---|---|---|
| `sewagesludge_liquid` | 2.5 -> 3 | 2.13 | 0.33 -> 0.39 | Agribalyse 3.1; P2O5 3.5 -> 2.5 |
| `sewagesludge_dehydrated` | 9.7 -> 10 | 3.20 | 1.26 -> 1.30 | Agribalyse 3.1 (semi-solid) |
| `sewagesludge_dried` | 8.4 -> 40 | 1.80 | 1.09 -> 5.20 | Agribalyse 3.1 |
| `composttype_feather_meal` | 130.15 -> 130 | 6.50 | 10.41 -> 10.40 | Agribalyse 3.1 |
| `composttype_horn_meal`, `horn_shavings_fine` | 130.15 -> 130 | 6.50 | 10.41 -> 10.40 | proxy feather meal (FC) |
| `composttype_dried_poultry_manure` | 45.0 -> 38.2 | 0.83 -> 4.0 | 3.60 -> 2.19 (L21) | Agribalyse 3.1 (dry poultry droppings) |
| `composttype_meat_and_bone_meal` | 85.5 (legacy) | 6.50 | 6.84 | TAN: proxy feather meal (FC) |
| `composttype_castor_oil_shell_coarse` | 10.0 (legacy) | 0.83 | 0.80 | TAN: proxy green waste compost (FC) |
| `composttype_vinasse` | 3.5 (legacy) | 0.96 | 0.28 | TAN: Agribalyse 3.1 |
| `composttype_stone_meal` | 0 | 0 | 0 | no N (confirmed by FC) |

NH3 = N x EF of EMEP/EEA 2023 3.D Table 3-1 (0.13 sewage sludge, 0.08 other organic wastes), except
dried poultry manure (see below). The
TAN enters the N supply of the nitrate model (Fix F3). Three values remain legacy, undocumented,
provisional: the N of meat and bone meal, castor oil shell and vinasse.

Dried poultry manure (decision L21). L15 placed it in 3Da2c because no TAN at spreading was
available. With the TAN of Agribalyse 3.1 it is now treated as livestock manure, as the manure
model does (L12): NH3-N = TAN x EF application of EMEP/EEA 2023 3.B Table 3-9, laying hens,
"Solid, can be stacked", 0.45 (Agribalyse 3.1 Table 140 maps dry layer droppings to dry poultry
droppings). Per t FM: 4.0 x 0.45 x 17.0306/14.0067 = 2.19 kg NH3, instead of 38.2 x 0.08 = 3.06
with the 3.D EF. NFR 3B4gi; the row gets the new columns emep_livestock and emep_manure_type.

Regression: unchanged (the three cases use only green-waste compost).

## 14. Country default tables from the WFLDB 2017 background parameters (decision L22, 2026-10-13)

The Quantis workbook "GD_crop", from which `defaultTables.py` and `defaultMatrix*.py` were
generated, was not found in the ecoinvent archives. Its L0/L1 terminology and its sheet names are
those of the World Food LCA Database (WFLDB), whose generic data are published as ecoinvent 3
reports: WFLDB Guidelines v3.0 (2016) for the method, WFLDB 3.1 Documentation and Background
Parameters (04 May 2017) for the country parameters.

| Table | Workbook (Background Parameters 2017) | Values | Identical to the legacy code (15 digits) |
|---|---|---|---|
| `wfldb2017_agr_system_parameters.csv` | sheet 1, rows 17, 12, 7, 13, 14, 18 | 39 x 6 | 37 countries; CN humus changed |
| `wfldb2017_irrigation_water_sources.csv` | sheet 2, rows 4-6 | 39 x 3 | 37 countries |
| `wfldb2017_manure_animal_shares.csv` (removed by L29, section 19) | sheet 3, rows 5-9 and 11-17 | 39 x 10 | 37 countries |

The nine dictionaries of `defaultTables.py` (precipitation, clay, sand, soil carbon, pH <= 7, snow,
irrigation water sources, liquid and solid manure shares) are now built from these files, with
the same names and enum keys. Clay content is the soil-type mix of rows 5-10 times the clay
content per soil type of the Documentation, Tab. 6 (p. 14); this was recalculated for all 37
countries. The soil carbon of China is 0.02, the estimate given in the Documentation, p. 14,
note 3; the workbook cell is 0 and the legacy code used 0.0229, the mean of the other countries.
Morocco and Serbia (CS) are not in WFLDB; their values were added by Quantis in 2017 and stay
legacy, undocumented, provisional.

Regression: unchanged (no case in China; the other values differ only in the last digit).

## 15. Default yield from FAOSTAT 2021-2024 (decision L23, 2026-10-13)

When the template gives no yield, the tool takes `yield_main_product_per_year` from a crop x
country table. The legacy table was the GD_crop sheet Yield_2009_2012_L1: FAOSTAT yields
2009-2012 of an older FAOSTAT vintage (the current FAOSTAT 2009-2012 means match it for only part
of the countries), with GLO as the simple mean of the countries and GLO = 0 for 23 crops
(bell pepper, cabbage, cashew, cassava, cotton, grape, mango, sesame and others).

The new table `default_yield.csv` is built by `scripts/build_default_yield.py` from the FAOSTAT
QCL bulk download of 2026-10-13, with the method of the WFLDB Guidelines v3.0 (section 3.2.1):

| Element | Rule |
|---|---|
| Value | FAOSTAT yield (element 5412, kg/ha), mean of 2021-2024 over the years with a value |
| Countries | the 39 countries of the tool (`faostat_country_mapping.csv`; CN = China; mainland) |
| GLO | FAOSTAT World; flax: World production / area harvested (no World yield in FAOSTAT) |
| Items | `faostat_crop_item_mapping.csv`, signed by FC: 43 exact, 16 shared, 4 group, 1 proxy, 3 none |
| Tea | FAOSTAT green leaf / 4.5 = made tea (Thevathasan & Thevadasan 1987, p. 87) |
| No item | guar, mulberry, pomegranate: GLO 0 as in the legacy table (legacy, undocumented, provisional) |

Checks: wheat FR 6775.05 (legacy 6916.7), rice IN 4267.2 (3444.3), coffee GLO 892.1 (863.5), tea
GLO 1348 (1883); after the conversion, the tea values of the main producers are within 0.9-1.3
of the legacy values. 581 crop-country pairs are new, 37 legacy pairs have no FAOSTAT value in
2021-2024 and use GLO, and 77 values differ from the legacy by more than a factor 2 (mostly small
producers, e.g. peach NZ, pineapple GH). The full comparison is in
`Literature/review_default_yield_faostat_2021_2024.csv`.

Regression: unchanged (all three cases give the yield in the template).

Yield per crop cycle (decision L24). FAOSTAT divides production by the area harvested, and the
area harvested counts every harvest, so the FAOSTAT yield is a yield per harvest. The table is
therefore read as `yield_main_product_per_crop_cycle` (the template field), and the yearly yield
is the yield per cycle times `crop_cycle_per_year`. The legacy code read the table as a yearly
yield and divided it by the crop cycles, which halved the default for crops with two harvests a
year (rice IN with two cycles: 2134 instead of 4267 kg/ha). Regression unchanged.

## 16. Potato pesticides from the WFLDB Documentation 2017 (decision L25, 2026-10-13)

The default total of pesticide active ingredients now comes from `default_pesticides.csv`. For
potato the legacy values (GD_crop Pesticides_L1) were about 27.2 times the values of the WFLDB
3.1 Documentation (Excel annex, sheet "2a) Main inputs_Arable", row 19) in all four documented
countries. They are replaced:

| Country | Legacy (kg a.i./ha) | WFLDB 2017 (kg a.i./ha) | Data level |
|---|---|---|---|
| CN | 75.23 | 2.76 | L1 |
| IN | 27.22 | 1.00 | L3 |
| RU | 23.73 | 0.87 | L1 |
| UA | 51.92 | 1.91 | L1 |
| US | 74.04 | - (uses GLO) | - |
| GLO | 50.43 | 1.635 (mean of the four) | - |

The other crops keep the legacy values, marked legacy, undocumented, provisional. Regression:
unchanged (no potato case). The other crops covered by WFLDB 2017 followed with decision L43 (section 31).

## 17. Soil erodibility from the WFLDB 2017 soil types (decision L27, 2026-10-13)

The default K factor was looked up by soil texture, classified from the clay content and a "sand
content" that was in fact the WFLDB share of sandy soils (a WRB soil type, mostly below 15 %). Almost
every country therefore fell into "medium_fine" (K 0.0438) or "fine" (0.0339). The default is now
the national average of the WFLDB Documentation 2017 (Tab. 6, p. 14): the shares of the six soil
types (Background Parameters sheet 1, rows 5-10) times the K-factor ** recalculated from Panagos et
al. (2014).

| Soil type | HAC | LAC | Sandy | Spodic | Volcanic | Wetland |
|---|---|---|---|---|---|---|
| K ** (t h/(MJ mm)) | 0.0347 | 0.01325 | 0.0122 | 0.02735 | 0.0385 | 0.0032 |

New K: IT 0.0346 (was 0.0438), IN 0.0285 (0.0438), FR 0.0335 (0.0438), BR 0.0169 (0.0339); range
0.43-0.86 x legacy. Morocco and Serbia have no WFLDB soil types and keep the texture lookup.

Regression (22 keys per case): P_surfacewater_erosion wheat_IT 0.275 -> 0.217, rice_IN 0.432 ->
0.281, apple_FR 0.066 -> 0.050 kg P/ha; heavy metals to surface water change by the same factor,
heavy metals to soil rise accordingly (less is eroded).

## 18. N uptake and mineral N computed from the yield (decision L28, 2026-10-13)

The default N uptake and mineral N were crop x country matrices (GD_crop Nuptake_L1 and
NMineral_L1). Analysis showed that they are the WFLDB L1 formula applied to the 2009-2012 yields:
N uptake = yield x (N main product + k x N residues), with the contents of the WFLDB Background
Parameters 2017 (sheet 4) and k = by-product / main product reference yield of GRUDAF 2009 (Tab. 1,
supplied by FC), and mineral N = 0.8 x N uptake (WFLDB Guidelines v3.0, 3.6.2). The formula is now
evaluated with the yield per crop cycle of the dataset, so N uptake no longer stays at the value of
an unrelated yield.

| Crop | GRUDAF 2009 Tab. 1 (dt/ha, main / by-product) | k | kg N per t main product |
|---|---|---|---|
| wheat | 60 / 70 | 1.167 | 23.82 |
| oat | 55 / 70 | 1.273 | 22.36 |
| grain maize | 95 / 105 | 1.105 | 21.07 |
| potato | 450 / 200 | 0.444 | 3.62 |
| sugar beet | 750 / 500 | 0.667 | 3.40 |
| rapeseed | 35 / 65 | 1.857 | 39.10 |
| sunflower | 30 / 60 | 2.000 | 49.50 |
| linseed | 20 / 25 | 1.250 | 62.00 |
| soybean | 30 / 30 | 1.000 | 95.00 |

Palm, sugar cane and sweet corn have no residue N in sheet 4. Asparagus, banana, carrot, onion,
peanut, rice, strawberry and tomato use the k of the legacy matrix (legacy, undocumented,
provisional). Tree crops and the crops outside sheet 4 keep the legacy matrices.

Regression: wheat_IT N uptake 56.0 (legacy GLO, no IT value) -> 154.8 kg N/ha with the template
yield 6500 kg/ha; nitrate to groundwater 123.6 -> 81.6, to surface water 53.0 -> 35.0, N2O 4.995 ->
4.835 kg/ha. rice_IN 64.5 -> 93.7 kg N/ha; nitrate to groundwater 200.6 -> 132.8, N2O 1.808 -> 1.628.
apple_FR unchanged. Mineral N is given in all three templates.

## 19. Default manure computed from the N uptake (decision L29, 2026-10-13)

The default liquid and solid manure were crop x country matrices (GD_crop ManureLiquid_L1 and
ManureSolid_L1). They follow the WFLDB L1 method (Guidelines v3.0, 3.6.2; Documentation 2017, 2.3):
the organic N is 0.2 x the N input (= N uptake), split between liquid and solid manure with the
country's FAOSTAT manure N (2009-2012; cattle, pigs and laying hens half liquid and half solid,
other animals solid), and divided by the country's mean available N (Nav, GRUDAF Nverf) per m3 of
liquid manure diluted 50 % and per t of solid manure. In every country, m3 and kg per kg N uptake
are constant across the L1 crops, and the Nav of the default manure is 0.20 x N uptake (AR 0.1995,
DE 0.1992, FR 0.2007, HU 0.2000 with the mean of the GRUDAF Nverf range). The WFLDB 2017 animal
shares are volume and mass shares (FAOSTAT N / GRUDAF total N per m3 or t).

For the 23 crops whose N uptake is computed from the yield (L28) the default manure is now:

- organic N = (1 - mineral_n_share_of_n_uptake) x N uptake, counted as available N;
- share of N applied as liquid manure and manure shares per country from FAOSTAT GLE, element
  72381 (manure applied to soils, N content), mean 2021-2023 (`faostat_manure_n_applied_country.csv`),
  items grouped by `manure_other_faostat_mapping.csv` (L13) with the WFLDB split;
- liquid m3 = organic N x liquid share / (undiluted part x Nav per m3 of the liquid mix in use),
  solid kg = 1000 x organic N x (1 - liquid share) / Nav per t of the solid mix in use.

The manure shares of all crops (`MANURE_LIQUID_RATIO_PER_COUNTRY`, `MANURE_SOLID_RATIO_PER_COUNTRY`)
now come from the same FAOSTAT data and replace the WFLDB 2017 sheet 3 shares; "other" is 0 (buffalo
with cattle, turkeys and ducks with hen and broiler litter, horses with asses and mules). The other
44 crops keep the legacy totals.

| Country | Liquid N share | m3 per kg N uptake (legacy) | kg solid per kg N uptake (legacy) |
|---|---|---|---|
| DE | 0.46 | 0.0559 (0.0563) | 39.0 (39.9) |
| FR | 0.43 | 0.0523 (0.0530) | 40.6 (42.1) |
| IN | 0.43 | 0.0522 (0.0260) | 48.0 (35.1) |
| IT | 0.48 | 0.0604 (0.0446) | 47.7 (33.6) |
| US | 0.36 | 0.0421 (0.0315) | 30.7 (26.5) |
| TR | 0.34 | 0.0360 (0.0438) | 27.3 (43.1) |
| MA | 0.16 | 0.0179 (0) | 28.4 (148.2) |
| CS | 0.45 | 0.0543 (0) | 37.5 (2220.1) |

Full table for the 39 countries, confirmed by FC: `Literature/review_manure_defaults_faostat_2021_2023.csv`.

Regression: rice_IN (default manure, N uptake 93.7 kg N/ha) liquid manure 1.68 -> 4.89 m3/ha, solid
manure 2.26 -> 4.50 t/ha (solid "other" 1.41 t -> 0); NH3 28.71 -> 34.12, N2O 1.628 -> 1.803, NOx as
N2O 4.68 -> 5.26, nitrate to groundwater 132.8 -> 137.8 kg/ha; heavy metals to soil from x0.63 (Zn)
to x2.1 (Pb), because the manure classes of the mix change. wheat_IT and apple_FR give their manure
and are unchanged.

## 20. Legume N uptake (decision L30, 2026-10-13)

The WFLDB Guidelines v3.0 (section 3.9.7.2, after Schmid et al. 2000) count only 40 % of the N
uptake of legumes: the other 60 % is fixed from the air and is not directly relevant to the balance
of N supplied by fertilisers and the soil. The legacy tool documentation (Quantis 2019, section 2.4)
has the same rule for the nitrate model, and `legume_uptake_share` = 0.4 was already in
`model_parameters.csv`, but the legacy code never used it.

The default N uptake of the legumes (column `legume` of `crop_types.csv`: soybean, peanut,
chick_pea, lentil, guar) is now `legume_uptake_share` x the uptake. With the WFLDB L1 rule N input =
N uptake, the default mineral N (L28) and manure (L29) of soybean and peanut follow, and the same
value is U of the SQCB nitrate model. Chick_pea, lentil and guar keep the legacy matrices: their
uptake is reduced, their default fertilisers are already 0.

| Crop | Country | Yield (kg/ha) | N uptake | Mineral N | Liquid manure (m3) | Solid manure (t) |
|---|---|---|---|---|---|---|
| soybean | AR | 2565 | 243.7 -> 97.5 | 194.9 -> 78.0 | 12.99 -> 5.20 | 7.92 -> 3.17 |
| soybean | BR | 3243 | 308.1 -> 123.2 | 246.5 -> 98.6 | 15.37 -> 6.15 | 9.66 -> 3.87 |
| soybean | US | 3406 | 323.6 -> 129.4 | 258.9 -> 103.6 | 13.62 -> 5.45 | 9.95 -> 3.98 |
| soybean | IN | 1092 | 103.8 -> 41.5 | 83.0 -> 33.2 | 5.42 -> 2.17 | 4.98 -> 1.99 |
| soybean | CN | 1980 | 188.1 -> 75.2 | 150.5 -> 60.2 | 7.75 -> 3.10 | 5.41 -> 2.16 |
| peanut | IN | 2024 | 152.0 -> 60.8 | 121.6 -> 48.6 | 7.94 -> 3.18 | 7.30 -> 2.92 |
| peanut | CN | 3943 | 296.1 -> 118.4 | 236.8 -> 94.7 | 12.20 -> 4.88 | 8.51 -> 3.40 |
| peanut | US | 4368 | 328.0 -> 131.2 | 262.4 -> 105.0 | 13.80 -> 5.52 | 10.08 -> 4.03 |
| chick_pea | all | - | 37.0 -> 14.8 | 0 | 0 | 0 |
| guar | all | - | 45.0 -> 18.0 | 0 | 0 | 0 |
| lentil | all | - | 0 | 0 | 0 | 0 |

N uptake and mineral N in kg N/ha and crop cycle, defaults of the default yield. Full table (5
crops, 39 countries), confirmed by FC: `Literature/review_legume_n_uptake.csv`. For comparison,
the WFLDB 3.1 L3 datasets (Documentation 2017, sheet 2a) apply 4 kg N to soybean AR and 0, 80 and
60 kg N to peanut AR, CN and IN, without manure.

Regression: no case is a legume, snapshots unchanged. In a test run of soybean BR with the default
fertilisers (rain-fed, 1400 mm), NH3 falls from 54.3 to 21.7 kg/ha and N2O from 7.25 to 3.38 kg/ha,
while nitrate to groundwater rises from 40.8 to 61.0 kg/ha: S and U of the SQCB regression fall
together, the intercept and the soil organic N term stay.

## 21. Mineral P and K from the crop offtake (decision L31, 2026-10-13)

The legacy tool had no default for mineral P and K: `p2O5_from_mineral_fert` and
`k2O_from_mineral_fert` were 0 for every crop ("No default for now, maybe in fertistat"). The
WFLDB L1 method (Guidelines v3.0 sections 3.6.1-3.6.2, Documentation 2017 sections 2.2-2.3)
derives them from the same nutrient balance as N and manure (L28, L29):

- total P2O5 (K2O) = yield per crop cycle x content of the main product (WFLDB Background
  Parameters 2017 sheet 4); for P and K only the products taken off the field count, not the
  residues;
- P2O5 (K2O) of the manure = m3 of liquid manure x undiluted part x content per m3 + t of solid
  manure x content per t (GRUDAF 2009 Table 39), for the manure in use (template or default);
- mineral P2O5 (K2O) = total - manure, 0 when the manure brings more.

The rule applies to 39 crops: the 23 of `n_uptake_crop_parameters.csv` and 16 crops with a sheet-4
content that keep the legacy N uptake and manure matrices (`pk_crop_parameters.csv`). The other 28
crops keep 0. With the yield of the L1 fertilisers the rule reproduces the WFLDB 3.1 datasets with
P and K at L1 within 4 kg (potato RU 5.6 / 42.6 against 6 / 41 kg P2O5 / K2O; carrot IL 0 / 163.8
against 0 / 167; lemon MX 0 / 11.1 against 0 / 10; tea KE and LK 0 / 0).

| Crop | Country | Yield (kg/ha) | P2O5 total | P2O5 manure | P2O5 mineral | K2O total | K2O manure | K2O mineral |
|---|---|---|---|---|---|---|---|---|
| wheat | FR | 6775 | 55.6 | 37.9 | **17.7** | 29.1 | 102.3 | **0.0** |
| wheat | IN | 3534 | 29.0 | 17.5 | **11.5** | 15.2 | 62.4 | **0.0** |
| maizegrain | US | 11091 | 65.4 | 61.5 | **3.9** | 44.4 | 122.6 | **0.0** |
| rice | IN | 4267 | 27.6 | 16.6 | **11.0** | 12.2 | 59.3 | **0.0** |
| potato | IN | 24930 | 32.4 | 18.7 | **13.7** | 134.6 | 67.0 | **67.7** |
| sugarbeet | FR | 80555 | 48.3 | 64.3 | **0.0** | 161.1 | 173.7 | **0.0** |
| soybean | BR | 3243 | 37.9 | 32.3 | **5.6** | 62.6 | 60.9 | **1.7** |
| sugarcane | BR | 74672 | 42.6 | 34.9 | **7.7** | 414.8 | 65.7 | **349.1** |
| palmtree | ID | 17354 | 39.8 | 29.8 | **10.0** | 167.3 | 44.2 | **123.1** |
| tomato_fresh | IT | 61832 | 31.2 | 29.0 | **2.2** | 180.3 | 90.6 | **89.7** |
| apple | IT | 42366 | 10.7 | 6.0 | **4.7** | 62.3 | 18.9 | **43.4** |
| orange_fresh | ES | 20994 | 15.2 | 11.0 | **4.2** | 41.7 | 23.5 | **18.2** |
| coffee_arabica | BR | 1708 | 5.0 | 11.3 | **0.0** | 24.5 | 20.9 | **3.6** |
| tea | KE | 2494 | 18.0 | 23.2 | **0.0** | 49.3 | 74.8 | **0.0** |

kg P2O5 and K2O per ha and crop cycle, defaults of the default yield and manure. Full table (39
crops, 39 countries), confirmed by FC: `Literature/review_mineral_pk_defaults.csv`. The default
manure carries 0.2 x the N uptake as available N and often more P and K than the crop takes off:
K2O is 0 for the cereals, rice, the oil crops and peanut in all countries, P2O5 for sugar beet,
linseed, asparagus and most tree crops. The WFLDB 3.1 L3 datasets apply much more, e.g. potato IN
230 kg P2O5 and 150 kg K2O, sugar beet FR 68 and 146, sunflower FR 25 and 22 (open point).

Regression: the three cases give mineral P and K in the template, snapshots unchanged. In a test
run of rice_IN without them, the default (12.9 kg P2O5, 0 K2O, against 40 and 0 in the template)
changes the P fertiliser exchanges (IN shares), the packaging of the fertilisers (320 -> 266 kg)
and the heavy metals from fertilisers (e.g. Cd to soil 0.0022 -> 0.0008 kg/ha); P run-off stays 0
(slope below 3 %).

## 22. N uptake of the tree crops computed from the yield (decision L32, 2026-10-14)

L28 kept the tree crops on the legacy matrices because their N uptake is not proportional to the
yield. It is affine: in every country of the 15 tree crops with a WFLDB sheet-4 content (46
crop-country rows), GD_crop Nuptake_L1 = yield (2009-2012) x N of the main product + 18.6 kg N/ha.
18.6 kg N = 6000 kg FM of residues per ha x 3.1 g N/kg FM, the N of haulm or stem that sheet 4 gives
for all tree crops. The amount of residues is not stated in the WFLDB reports (parameter tagged
"legacy, undocumented, provisional" by FC), but the rule reproduces the WFLDB 3.1 datasets with N
mineral at L1 (Documentation 2017 Excel annex, sheet 2c), mineral N = 0.8 x N uptake: coconut PH
43.5 against 44 kg N/ha, lemon MX 33.0 against 33, tea KE 82.1 against 82, tea LK 61.8 against 62,
pear BE 36.3 against 36 (at the GD_crop yield).

New: the 16 tree crops are in `n_uptake_crop_parameters.csv` (column `tree_residues` = yes; moved
from `pk_crop_parameters.csv`, which keeps only mint):

- N uptake = yield per crop cycle x N of the main product + `tree_crop_residues_kg_fm_per_ha`
  (6000, `model_parameters.csv`) x N of haulm or stem (`defaultTables.py`
  N_UPTAKE_OF_TREE_RESIDUES_PER_CROP);
- mineral N = 0.8 x N uptake (L28), manure from the N uptake (L29), mineral P and K = offtake minus
  manure (L31), as for the 23 crops of L28;
- citruslime -> Lemon of sheet 4 (proxy: every legacy value of citruslime equals lemon); it now
  also gets the P and K defaults (40 crops).

| Crop | Country | Yield (kg/ha) | N uptake | Mineral N | Liquid manure (m3) | Solid manure (t) | P2O5 mineral | K2O mineral |
|---|---|---|---|---|---|---|---|---|
| almond | CN | 4393 | 78.1 -> 108.1 | 62.5 -> 86.5 | 2.92 -> 4.45 | 2.32 -> 3.11 | 6.2 -> 0.0 | 17.3 -> 2.4 |
| apple | IT | 42366 | 38.2 -> 39.8 | 30.5 -> 31.8 | 1.70 -> 2.40 | 1.28 -> 1.90 | 4.7 -> 1.9 | 43.4 -> 34.8 |
| apricot | TR | 6274 | 34.1 -> 27.4 | 27.2 -> 21.9 | 1.49 -> 0.99 | 1.47 -> 0.75 | 0.0 -> 0.0 | 0.0 -> 7.1 |
| citruslime | MX | 15344 | 41.2 -> 43.8 | 33.0 -> 35.1 | 1.67 -> 2.06 | 1.07 -> 1.13 | 0.0 -> 0.0 | 0.0 -> 12.4 |
| cocoa | CI | 502 | 29.5 -> 27.6 | 23.6 -> 22.1 | 1.19 -> 0.83 | 0.75 -> 0.68 | 0.0 -> 0.0 | 8.4 -> 10.4 |
| coconut | IN | 6425 | 61.9 -> 70.7 | 49.5 -> 56.6 | 1.61 -> 3.70 | 2.17 -> 3.40 | 13.2 -> 7.2 | 86.3 -> 63.7 |
| coffee_arabica | VN | 2927 | 52.3 -> 63.2 | 41.8 -> 50.5 | 1.87 -> 2.45 | 1.43 -> 1.68 | 0.0 -> 0.0 | 18.2 -> 13.0 |
| lemon | TR | 31656 | 79.5 -> 70.6 | 63.6 -> 56.5 | 3.49 -> 2.54 | 3.43 -> 1.93 | 0.0 -> 4.4 | 3.9 -> 26.8 |
| orange_fresh | US | 16706 | 69.6 -> 46.1 | 55.7 -> 36.8 | 2.20 -> 1.94 | 1.85 -> 1.42 | 0.0 -> 0.0 | 3.1 -> 9.1 |
| orange_fresh | ZA | 45029 | 75.6 -> 92.6 | 60.5 -> 74.1 | 3.07 -> 3.76 | 2.14 -> 2.82 | 14.1 -> 8.6 | 54.2 -> 43.8 |
| pear | BE | 31914 | 45.4 -> 44.1 | 36.3 -> 35.3 | 2.56 -> 2.43 | 1.71 -> 1.59 | 0.0 -> 0.0 | 18.5 -> 20.2 |
| tea | KE | 2494 | 102.6 -> 120.1 | 82.1 -> 96.1 | 5.26 -> 5.43 | 4.67 -> 5.22 | 0.0 -> 0.0 | 0.0 -> 0.0 |

kg N, P2O5 and K2O per ha and crop cycle, legacy matrices (P and K: L31 with the legacy manure) ->
new, at the default yield (FAOSTAT 2021-2024, L23) and default manure mix. Full table (16 crops, 39
countries): `Literature/review_tree_crop_n_uptake_manure.csv`. In the 49 rows of the legacy
matrices the new N uptake is 0.66-1.38 x the legacy (median 1.07), the change coming from the
yield; the manure also takes the FAOSTAT 2021-2023 country factors of L29 (e.g. coconut IN liquid
x 2.3). In the other countries the legacy default was the GLO mean of the matrix; the new N uptake
follows the FAOSTAT yield of the country, 0.28-5.8 x the legacy GLO (tea RU 96 kg/ha: 80.7 -> 22.5;
almond IL 22712 kg/ha: 82.7 -> 481 kg N/ha, a FAOSTAT yield to check).

Unchanged (legacy, undocumented, provisional): the berries (blueberry, cranberry, raspberry, added
by Quantis in 2017: N uptake = yield x 1.58 g N/kg, the strawberry row; mineral N and manure flat
values not linked to it) and the 25 crops without default mineral N and manure (their legacy N
uptake, partly with web sources, is used by the nitrate model only; mint included).

Regression: apple_FR gives mineral N, P, K and manure in the template, so only its N uptake
changes: 34.9 (legacy GLO) -> 36.1 kg N/ha (35000 kg/ha x 0.5 g/kg + 18.6); nitrate to
groundwater 131.44 -> 131.10 kg/ha and to surface water 14.60 -> 14.57 (x 0.9974), N2O 2.3762 ->
2.3752 (x 0.9996, indirect N2O of the leached N). wheat_IT and rice_IN unchanged.

## 23. Mineral N, P and K at WFLDB level 2 with the IFA fertiliser use by crop (decision L33, 2026-10-14)

L28-L32 compute the default mineral fertilisers at WFLDB level 1, a nutrient balance: mineral N =
0.8 x N uptake, mineral P2O5 and K2O = offtake minus manure. The WFLDB Guidelines v3.0 (section
3.6.1) define level 2 as correction factors on these values from national fertiliser statistics,
naming IFA, but WFLDB never computed them (Documentation 2017 section 2.4: L2 = an L1 value
adapted by hand). L1 is far below the practice for P and K (L31: the default manure often covers
the offtake) and differs in both directions for N.

Data (supplied by FC, `data/external_data/`, read from the zip files by
`scripts/build_ifa_fertiliser_use.py`):

- IFA Fertilizer Use by Crop, Ludemann, Gruere, Heffer, Dobermann (2022), Dryad
  doi:10.5061/dryad.2rbnzs7qh, version of February 2025 (CC0): mean rate of mineral N, P2O5 and
  K2O over the total crop area per country and crop (`ifa_fubc_rates.csv`). 30 countries of the
  tool are in the 9th survey (FUBC 9, 2017-18); CH, CO, CR, EC, KE, LK have FUBC 5 (1995-2000), CI
  FUBC 4 (1994); GH and CS are not in FUBC and take the FUBC 9 countries of their IFA region.
- FAOSTAT Fertilizers by Nutrient, use per area of cropland (`faostat_fertiliser_use_country.csv`):
  the FUBC 9 and region rates are multiplied by the ratio 2021-2023 / FUBC year of the country
  (median 0.95; from 0.38 for P2O5 ID to 3.34 for P2O5 PH, a single base year). The earlier
  reports are used without it: over 20-30 years the national trend gave factors up to 6 (banana EC
  1686 kg K2O/ha).
- FUBC crop names -> crops of the tool (`ifa_fubc_crop_mapping.csv`, 96 names): exact crop,
  subgroup (e.g. citrus for oranges, lemons and mandarins) or group (fruits and tree nuts,
  vegetables, other cereals, other oil crops, roots and tubers); per country the best level, the
  rows of that level combined by area (e.g. irrigated and rainfed rice KE).

Method (`defaultGeneration.py` _level2), for N, P2O5 and K2O of the 40 crops with L1 coefficients:

- k = (IFA rate + L1 manure) / L1 need, at the default yield of the crop and country with the
  default manure; need = N uptake (N) or offtake (P2O5, K2O), manure = organic N share of the N
  uptake (N) or P2O5 and K2O of the default manure;
- mineral fertiliser = max(0, k x need - manure), with the yield of the dataset and the manure in
  use (P, K); for N this is the IFA rate x N uptake / N uptake at the default yield;
- at the default yield the default equals the IFA rate; without an IFA rate the default stays L1.

| Crop | Country | Yield (kg/ha) | IFA data | Mineral N | P2O5 | K2O | WFLDB L3 N / P2O5 / K2O |
|---|---|---|---|---|---|---|---|
| wheat | FR | 6775 | FUBC 9, Wheat | 129.1 -> **149.5** | 17.7 -> **15.0** | 0.0 -> **13.0** | |
| wheat | IN | 3534 | FUBC 9, Wheat | 67.3 -> **128.1** | 11.5 -> **38.5** | 0.0 -> **4.2** | |
| maizegrain | US | 11091 | FUBC 9, Maize, Total (group) | 186.9 -> **157.5** | 3.9 -> **51.8** | 0.0 -> **57.5** | |
| rice | IN | 4267 | FUBC 9, Rice | 64.0 -> **154.3** | 11.0 -> **59.6** | 0.0 -> **16.2** | 120 / 60 / 60 |
| potato | IN | 24930 | FUBC 9, Roots & Tubers (group) | 72.2 -> **99.0** | 13.7 -> **59.9** | 67.6 -> **31.4** | 250 / 230 / 150 |
| sugarbeet | FR | 80555 | FUBC 9, Sugar beet | 219.1 -> **90.6** | 0.0 -> **39.5** | 0.0 -> **60.7** | 103 / 68 / 146 |
| soybean | BR | 3243 | FUBC 9, Soybeans | 98.6 -> **22.6** | 5.6 -> **101.4** | 1.7 -> **107.7** | |
| soybean | AR | 2565 | FUBC 9, Soybeans | 78.0 -> **0.0** | 4.6 -> **9.7** | 0.4 -> **0.0** | 4 / 12 / 0 |
| sugarcane | BR | 74672 | FUBC 9, Sugar Cane | 106.3 -> **109.8** | 7.7 -> **22.3** | 349.1 -> **79.2** | 52 / 48 / 110 |
| palmtree | ID | 17354 | FUBC 9, Oil palm fruit | 83.3 -> **96.8** | 10.0 -> **18.6** | 123.1 -> **125.3** | - / - / 345 |
| tomato_fresh | IT | 61832 | FUBC 9, Vegetables (group) | 105.0 -> **88.9** | 2.2 -> **38.5** | 89.7 -> **80.6** | |
| apple | IT | 42366 | FUBC 9, Fruits & Treenuts (group) | 31.8 -> **52.8** | 1.9 -> **7.3** | 34.8 -> **16.7** | 50 / 35 / 58 |
| lemon | ES | 19181 | FUBC 9, Fruits & Treenuts (group) | 40.1 -> **49.6** | 1.5 -> **17.3** | 11.5 -> **18.1** | 230 / 90 / 300 |
| coffee_arabica | BR | 1708 | FUBC 9, Coffee | 35.7 -> **232.5** | 0.0 -> **45.9** | 2.5 -> **136.8** | |
| tea | KE | 2494 | FUBC 5 1997, Tea | 96.1 -> **50.0** | 0.0 -> **10.0** | 0.0 -> **10.0** | |
| banana | EC | 38961 | FUBC 5 1995, Banana | 62.9 -> **210.0** | 0.0 -> **14.0** | 168.7 -> **280.0** | 265 / 3 / 131 |

kg per ha and crop cycle, L1 -> L2 at the default yield and default manure. Full table (40 crops,
39 countries, with the FUBC rows, the time factors and k), confirmed by FC:
`Literature/review_ifa_l2_defaults.csv`. Of the 1018 crop-country pairs, 238 have an exact FUBC
crop, 36 a subgroup, 581 a group and 163 no rate (L1 kept). Mean over the pairs with a rate:
mineral N 68 -> 99, P2O5 3 -> 51, K2O 42 -> 58 kg/ha. Against the 57 WFLDB 3.1 datasets with L3 or
L4 data, L2 is closer than L1 for P2O5 in 42 (median deviation 50 -> 33 kg), for N in 35 and for
K2O in 28. A group rate averages different crops: in Europe "Fruits & Treenuts" includes vineyards
and nuts, so intensive crops get less than the WFLDB L3 data (lemon ES 50 against 230 kg N).

Regression: the three cases give the mineral fertilisers in the template, snapshots unchanged.

## 24. Mineral N, P and K of the crops without level 1 coefficients from the IFA rates (decision L34, 2026-10-14)

L28-L33 cover the 40 crops with a nutrient content in the WFLDB Background Parameters 2017 (sheet
4). The other 28 crops had no default mineral fertilisers (25 crops: 0 kg N, P2O5 and K2O, 0
manure) or flat legacy values (blueberry, cranberry, raspberry: mineral N of the Quantis 2017
matrix, e.g. 87 kg N/ha, no P and K). Mint has P and K contents (L31, L33) but no N default.

New: the IFA Fertilizer Use by Crop rates of L33 (`ifa_fubc_rates.csv`, same time scaling and
region fallback) give these crops a default where FUBC has a matching category.

- `ifa_fubc_crop_mapping.csv` (96 -> 110 rows, confirmed by FC):
  - exact: Cotton and Seed cotton -> cotton, Cassava, Pineapple (CR), Vineyards (ZA) and
    Vineyards + Raisins (AR) -> grape, Ginger and Sesame (NG and SN, for GH);
  - subgroup: Millet -> pearl millet (for GH), the three Pulses names -> chick pea, lentil, guar,
    fresh herbs (IL) -> coriander, mint, and the TH fruit and vegetable subgroups (pineapple,
    mango, cashew; bell pepper, chilli);
  - group: the fruit groups of L33 -> berries, grape, mango, cashew, pineapple, pomegranate (in
    Europe 'Fruits & Treenuts' is 'nuts, herbs, bushes, vineyards'); the vegetable groups -> bell
    pepper, chilli, eggplant, red and white cabbage; Roots & Tubers -> cassava; other oil crops ->
    sesame, castor beans; other cereals and Mil - Sorghum (ML) -> pearl millet;
  - not used: rows mixing cereals and pulses (NZ 'Grain and other crops', UA 'Other cereal and
    leguminous crops') for the pulses, UA 'Other industrial crops' for flax and hemp, and the
    residual categories 'Other crops' and 'Residual'.
- Method (`defaultGeneration.py` MineralNitrogenDefaultGenerator.need,
  MineralPhosphorusPotassiumDefaultGenerator.balance): the L33 correction with the nutrient need
  taken proportional to the yield, the content being unknown and cancelling in k:
  - N = IFA rate x yield / default yield (the template manure is not used, as in L28 and L33);
  - P2O5 and K2O = max(0, k x yield - manure in use), k = (IFA rate + P2O5 (K2O) of the default
    manure) / default yield;
  - at the default yield and default manure the default equals the IFA rate; without an IFA rate
    the defaults are unchanged.
- Unchanged: the manure (0 for the 25 crops, legacy matrices for the berries) and the legacy N
  uptake used by the nitrate model.

| Crop | Country | Yield (kg/ha) | IFA data | Mineral N | P2O5 | K2O |
|---|---|---|---|---|---|---|
| cotton | IN | 1265 | FUBC 9, Cotton | 0.0 -> **139.2** | 0.0 -> **56.7** | 0.0 -> **12.1** |
| cotton | US | 2818 | FUBC 9, Cotton | 0.0 -> **81.9** | 0.0 -> **27.6** | 0.0 -> **38.7** |
| cassava | TH | 20837 | FUBC 9, Cassava | 0.0 -> **93.0** | 0.0 -> **44.6** | 0.0 -> **82.7** |
| cassava | VN | 20250 | FUBC 9, Roots and Tubers, Total (group) | 0.0 -> **50.2** | 0.0 -> **10.7** | 0.0 -> **10.3** |
| cassava | BR | 15233 | FUBC 9, Roots & Tubers (group, potato only) | 0.0 -> **212.3** | 0.0 -> **452.8** | 0.0 -> **364.0** |
| chick_pea | IN | 1194 | FUBC 9, Pulses | 0.0 -> **32.4** | 0.0 -> **16.6** | 0.0 -> **1.7** |
| lentil | TR | 1331 | FUBC 9, Pulses | 0.0 -> **56.5** | 0.0 -> **61.5** | 0.0 -> **0.0** |
| pearl_millet | IN | 1416 | FUBC 9, Other Cereals (group) | 0.0 -> **74.7** | 0.0 -> **19.8** | 0.0 -> **2.5** |
| sesame_seed | IN | 490 | FUBC 9, Other Oil Crops (group) | 0.0 -> **56.6** | 0.0 -> **27.0** | 0.0 -> **6.3** |
| grape | ZA | 17795 | FUBC 9, Vineyards | 0.0 -> **58.4** | 0.0 -> **48.5** | 0.0 -> **22.8** |
| grape | FR | 7380 | FUBC 9, Fruits & Treenuts (group) | 0.0 -> **31.9** | 0.0 -> **15.8** | 0.0 -> **16.3** |
| mango | IN | 9758 | FUBC 9, Fruits & Treenuts (group) | 0.0 -> **90.1** | 0.0 -> **33.3** | 0.0 -> **31.4** |
| pineapple | CR | 66568 | FUBC 5 1997, Pineapple | 0.0 -> **160.0** | 0.0 -> **80.0** | 0.0 -> **280.0** |
| bellpepper | ES | 66401 | FUBC 9, Vegetables (group) | 0.0 -> **161.3** | 0.0 -> **55.3** | 0.0 -> **69.9** |
| blueberry | US | 7046 | FUBC 9, Fruits & Treenuts (group) | 87.0 -> **83.6** | 0.0 -> **15.5** | 0.0 -> **50.8** |
| raspberry | DE | 7529 | FUBC 9, Fruits & Treenuts (group) | 99.7 -> **30.8** | 0.0 -> **5.0** | 0.0 -> **35.4** |

kg per ha and crop cycle, current -> new at the default yield (FAOSTAT 2021-2024, L23) and default
manure. Full table (28 crops, 39 countries, with the FUBC rows and the match level), confirmed by
FC: `Literature/review_ifa_other_crops.csv`. Of the 489 crop-country pairs, 23 have an exact FUBC
crop, 18 a subgroup, 281 a group and 167 no rate (all of coriander, turmeric, flax, hemp and mint;
most of ginger, lentil, sesame and chick pea). Mean over the 322 pairs with a rate: mineral N
11.8 -> 101.9, P2O5 0 -> 56.4, K2O 0 -> 59.8 kg/ha; berries N median 87 -> 70 (6-168). No WFLDB 3.1
dataset of these crops to compare with.

Limits: the Roots & Tubers row of BR covers potato only (IFA area 125.5 kha against FAOSTAT 2018
potato 119.6 kha and cassava 1216 kha), so cassava BR gets a potato rate; the vegetable groups
are open-field rates, also for greenhouse yields (bell pepper NL 265 t/ha); a need proportional to
the yield overstates the yield response of tree crops (affine in L32); guar, mulberry and
pomegranate have no default yield, hence no reference, and keep their defaults (guar has the
pulses rate). Open: default manure of the 25 crops.

Regression: the three cases are other crops, snapshots unchanged; the defaults of the 40 crops of
L33 are unchanged.

## 25. Three-year base of the FAOSTAT time factor; soybean mineral N (decisions L35, L36, 2026-10-14)

L33 brings the FUBC 9 and region rates to 2021-2023 with the ratio of the FAOSTAT use per area of
cropland, 2021-2023 mean over the FUBC 9 reference year of the country. One base year is sensitive
to the year-to-year variation of the FAOSTAT series (CS N: 77.5, 41.7, 46.8 kg/ha in 2017, 2018,
2019).

New (L35): the base is the mean over the reference year with the year before and after (e.g.
2017-2019), as the target is a 3-year mean (`scripts/build_ifa_fertiliser_use.py` BASE_WINDOW,
`faostat_fertiliser_use_country.csv` rebuilt; `ifa_fubc_rates.csv` unchanged).

| Country | Nutrient | Base years | Factor, one year | Factor, three years |
|---|---|---|---|---|
| CS | N | 2017-2019 | 1.71 | **1.29** |
| CS | P2O5 | 2017-2019 | 2.80 | **1.74** |
| PH | P2O5 | 2017-2019 | 3.34 | **2.57** |
| PH | K2O | 2017-2019 | 1.67 | **1.38** |
| TH | P2O5 | 2017-2019 | 2.16 | **1.87** |
| TH | K2O | 2017-2019 | 1.53 | **1.73** |
| GH | P2O5 | 2017-2019 | 1.41 | **0.97** |
| PE | N | 2017-2019 | 1.04 | **0.83** |
| CA | K2O | 2018-2020 | 1.93 | **1.57** |
| TR | P2O5 | 2017-2019 | 1.23 | **0.99** |
| ZA | K2O | 2017-2019 | 0.95 | **1.15** |

The 11 largest of the 17 changes above 10 % (of 96 factors). Range of the factors 0.38-3.34 ->
0.44-2.57, median 0.95 -> 0.93. The defaults of the 1033 crop-country pairs with a FUBC 9 or region
rate change, 518 by more than 10 %, all in CA, CL, CS, GH, ID, PE, PH, TH, TR, VN, ZA (e.g. wheat CS
N 225 -> 170 kg/ha, vegetables CS P2O5 145 -> 90). Against the WFLDB 3.1 datasets with L3/L4 data
the change is neutral (median deviation N 42.0 -> 41.9, P2O5 33.0 -> 35.2, K2O 61.2 -> 67.0 kg/ha):
these datasets are older than 2021-2023.

L36: point 5 of the queue (soybean mineral N, about 100 kg N/ha at level 1 after L30) is closed by
L33 without code change: the soybean default is the IFA rate in 27 of 32 countries, median 72 -> 23
kg N/ha (AR 0 against 4 in the WFLDB L3 dataset). Still at level 1: soybean CI, KE, PE, PH, LK and
peanut AR, BR, CN, which have no IFA rate for the crop (region rates since L37, section 26).

Regression: snapshots unchanged.

## 26. IFA region rate for the crops missing in the FUBC data of a country (decision L37, 2026-10-14)

L33 and L34 take the IFA rate from the FUBC data of the country only (GH and CS: their IFA region).
A crop missing there stayed at level 1 (crops with L1 coefficients) or without default (other
crops): e.g. soybean in PE and PH (not in FUBC 9 of these countries) and in CI, KE, LK (earlier
reports without soybean), peanut in AR, BR, CN, the fruits other than apples and citrus in CN.

New (`defaultTables.py` _ifa_region_median):

- the FUBC data of the country first, at any match level and from any report, as before;
- otherwise the FUBC 9 countries of the IFA region of the country: per country the rate at the best
  match level (rows of that level combined by area), then the median over the countries at the best
  level found in the region, with at least 2 countries;
- brought to 2021-2023 with the FAOSTAT factor of the country (L35). The countries with an earlier
  report only (CH, CI, CO, CR, EC, KE, LK) get a factor (base 2017-2019, 21 new rows of
  `faostat_fertiliser_use_country.csv`), used only for these region rates;
- GH and CS follow the same rule (before: area-weighted mean of all the region rows).

| Crop | Country | Region rate from | Current | New | WFLDB L3 |
|---|---|---|---|---|---|
| soybean | PE | Latin America, Soybeans (6 countries) | 66.9 / 2.6 / 5.7 | **1.7 / 21.2 / 15.9** | |
| soybean | CI | Africa, Soybeans (3 countries) | 44.5 / 1.6 / 4.9 | **16.6 / 15.2 / 2.5** | |
| soybean | LK | South Asia, Soybeans (2 countries) | 59.7 / 4.7 / 0.0 | **46.4 / 16.3 / 6.4** | |
| peanut | AR | Latin America, Other Oil Crops (3 countries) | 75.0 / 0.0 / 0.0 | **5.5 / 4.6 / 1.0** | 0 / 0 / 0 |
| peanut | CN | East Asia, Other Oil Crops (3 countries) | 94.7 / 0.0 / 0.0 | **6.1 / 3.5 / 1.8** | 80 / 27 / 28 |
| peach | CN | East Asia, fruit groups (6 countries) | 33.8 / 0.0 / 25.5 | **116.2 / 48.0 / 51.8** | 160 / 40 / 40 |
| cotton | AR | Latin America, Cotton (5 countries) | 0.0 / 0.0 / 0.0 | **63.7 / 35.6 / 43.9** | |
| maizegrain | LK | South Asia, Maize (3 countries) | 56.8 / 2.5 / 0.0 | **113.3 / 22.4 / 23.4** | |
| cassava | CO | Latin America, Roots & Tubers (7 countries) | 0.0 / 0.0 / 0.0 | **97.5 / 49.2 / 68.2** | |
| wheat | CS | Western and Central Europe, Wheat (23 countries) | 169.6 / 42.4 / 16.6 | **158.5 / 40.1 / 12.7** | |
| maizegrain | GH | Africa, Maize (8 countries) | 43.0 / 12.0 / 4.3 | **40.0 / 15.0 / 8.4** | |

kg N / P2O5 / K2O per ha and crop cycle at the default yield, current (after L35) -> new. Full
table (233 changed pairs), confirmed by FC: `Literature/review_ifa_region_fallback.csv`.

- 179 pairs get a rate (exact 35, subgroup 9, group 135): mean N 29.4 -> 72.8, P2O5 1.0 -> 31.8,
  K2O 14.5 -> 32.0 kg/ha.
- 49 pairs of GH and CS change with the median (mean N 105 -> 88 kg/ha); 5 pairs of GH lose a rate
  that came from Nigeria alone (cassava, coffee arabica and robusta, ginger, processing tomato).
- 1351 of the 1504 pairs with a default yield now have an IFA rate.

Rejected: the area-weighted mean over the region rows, dominated by China in East Asia (cotton PH
282 / 477 / 65, vegetables TH 360 / 339 / 242); region rates from one country (tea of Latin America
0, coriander TR 313 / 149 / 354 from the fresh herbs of IL, citrus TH 445 / 505 / 418 from CN).

Limits: the factor of the country multiplies the region rate, so marginal crops in countries with
a high factor get high values (TH P2O5 1.87: wheat TH 202 / 234 / 127, tea TH 533 / 215 / 206).

Regression: snapshots unchanged.

## 27. NH3 of mineral N fertilisers and NO from EMEP/EEA 2023 (decisions L38, L39, 2026-10-14)

The NH3 after mineral N fertiliser application used the factors of EMEP/EEA 2016 3.D Table 3-2,
written in `fertilisermodel.py` without a source comment: 10 fertiliser types x 3 climates
(cool, temperate, warm) x 2 pH classes, in kg NH3-N per kg N, times 17/14.

New: EMEP/EEA 2023 3.D Tier 2, Table 3-2 (p. 17), in `data/emep2023_3d_table3_2.csv`:

- g NH3 per kg N applied, on soils of normal pH (<= 7.0) and high pH (> 7.0); the 2023 table has
  no climate classes (the meta-analysis of Annex 1 A1.1.2 found no significant effect of the
  temperature);
- NH3 = sum over the types of kg N x (p x EF normal pH + (1 - p) x EF high pH), with p =
  `soil_with_ph_under_or_7`; hydroponic greenhouses keep p = 1 as in the legacy code;
- legacy types to Table 3-2 rows in `data/emep2023_fertiliser_type_mapping.csv`, signed by FC.

| Legacy type | Table 3-2 row | Legacy, temperate (normal / high pH) | 2023 (normal / high pH) |
|---|---|---|---|
| ammonium nitrate | AN | 0.012 / 0.036 | **0.024 / 0.052** |
| urea | Urea | 0.158 / 0.170 | **0.195 / 0.206** |
| urea AN | N solutions (note e) | 0.097 / 0.097 | **0.087 / 0.161** |
| MAP, DAP | AP (note c) | 0.049 / 0.097 | **0.084 / 0.187** |
| ammonium nitrate phosphate | NP mixtures | 0.073 / 0.097 | **0.084 / 0.187** |
| calcium ammonium nitrate | CAN | 0.012 / 0.012 | **0.024 / 0.052** |
| ammonium sulphate | AS | 0.097 / 0.170 | **0.084 / 0.187** |
| potassium nitrate | NK mixtures | 0.073 / 0.097 | **0.024 / 0.052** |
| liquid ammonia | Anhydrous ammonia (AH) | 0.024 / 0.036 | **0.020 / 0.020** |

kg NH3 per kg N. The legacy warm-climate factors were higher than the temperate ones (urea 0.194 /
0.206). Ammonium nitrate phosphate and potassium nitrate were both "other complex NK, NPK" in the
2016 table; in 2023 they follow the IFA categories of Annex Table A1.1 (Other NP, N K compound).

Transcription: the `-layout` text of the PDF shifts the rows; `-table` and `-raw` agree with each
other and with Annex Table A1.1 (pp. 32-33), where each factor is the NH3-N % of the base model
category x 17/14. Exception: Other straight N compounds prints 24 g for normal pH, the Annex gives
84 (its weighted average agrees only with 84). The row is transcribed as printed with a note; no
legacy type uses it.

With the default N fertiliser mix and pH share of the 39 countries, the mean factor per kg N changes
by x0.93 (FI) to x1.49 (NL), median x1.23 (`Literature/review_emep2023_fertiliser_nh3.csv`).

Not applied: the 22 % for urea and AS on rice paddies cited in Annex 1 (Yan et al. 2003, guidance
kept from the 2019 Guidebook, not a Table 3-2 factor). Open.

Regression (kg/ha and crop cycle):

| Case | ammonia_total | N2o_air | Nox_as_n2o_air | nitrate_to_groundwater |
|---|---|---|---|---|
| apple_FR | 6.822 -> 7.829 | 2.375 -> 2.387 | 4.554 -> 4.521 | 131.10 -> 130.86 |
| wheat_IT | 31.704 -> 35.400 | 4.835 -> 4.877 | 6.795 -> 6.673 | 81.58 -> 80.27 |
| rice_IN | 34.118 -> 34.104 | 1.8027 -> 1.8026 | 5.2608 -> 5.2613 | 137.85 -> 137.88 |

`nitrate_to_surfacewater` follows the groundwater change (apple_FR 14.567 -> 14.540, wheat_IT
34.961 -> 34.401). No other output changes.

NO (decision L39): the NO emission factor of fix F1 (L3) cited EMEP/EEA 2016 3.D Table 3-1. The
2023 Table 3-1 (p. 14) keeps 0.04 kg NO2 per kg fertiliser and manure N applied (note a: NO reported
as NO2; Skiba et al. 2021, 95 % CI 0.005-0.104), so `ef_nox_n` stays 0.012174 kg NOx-N/kg N; only
the citations change. No numerical change.

## 28. Default manure of the crops without level 1 coefficients (decision L40, 2026-10-15)

L29 and L32 compute the default manure of the 40 crops with WFLDB level 1 coefficients from the N
uptake: available N of the manure = 0.2 x N uptake. The other 28 crops (L34) had no default manure
(25 crops: 0) or flat legacy values (blueberry, cranberry, raspberry: Quantis 2017, without source;
available N 1.5-2.4 x the legacy N uptake, so not the WFLDB rule). L34 gave them a mineral N from the
IFA rates where FUBC has a matching category.

New (`defaultGeneration.py` ManureDefaultGenerator.organic_n):

- available N of the manure (GRUDAF 2009 Table 39 Nverf) = (1 - s) / s x level 2 mineral N, with s =
  `mineral_n_share_of_n_uptake` = 0.8: the WFLDB L1 split of the N input (Guidelines v3.0 section
  3.6.2, 20 % organic and 80 % mineral) applied to the IFA-based mineral N, i.e. 0.25 x IFA rate x
  yield / default yield;
- split into liquid and solid manure and converted to m3 and kg as in L29 (FAOSTAT 2021-2023 share of
  manure N applied as liquid manure, manure mix in use, dilution of the liquid manure);
- the default manure follows the default mineral N, not the mineral N of the template;
- the mineral N, P2O5 and K2O at the default yield stay the IFA rates: the L33 factor k includes the
  default manure, which comes on top of the IFA rate (IFA counts mineral fertilisers only); the
  reference of the factor is now computed per nutrient, since the default manure of these crops
  depends on the N factor;
- no IFA N rate or no default yield: the legacy matrix stays (0 for these pairs).

| Crop | Country | Yield (kg/ha) | Mineral N | Manure (m3 + t) | Available N | Total N | P2O5 | K2O |
|---|---|---|---|---|---|---|---|---|
| cotton | IN | 1265 | 137.8 | 0.00 + 0.00 -> **9.00 + 8.26** | 0.0 -> **34.4** | 0.0 -> **72.8** | 0.0 -> **35.7** | 0.0 -> **127.7** |
| cotton | BR | 4170 | 337.4 | 0.00 + 0.00 -> **21.04 + 13.23** | 0.0 -> **84.3** | 0.0 -> **166.0** | 0.0 -> **110.6** | 0.0 -> **208.5** |
| cassava | TH | 20837 | 90.1 | 0.00 + 0.00 -> **4.59 + 3.14** | 0.0 -> **22.5** | 0.0 -> **44.9** | 0.0 -> **29.8** | 0.0 -> **55.5** |
| chick_pea | IN | 1194 | 32.1 | 0.00 + 0.00 -> **2.09 + 1.92** | 0.0 -> **8.0** | 0.0 -> **17.0** | 0.0 -> **8.3** | 0.0 -> **29.7** |
| pearl_millet | IN | 1416 | 73.9 | 0.00 + 0.00 -> **4.83 + 4.43** | 0.0 -> **18.5** | 0.0 -> **39.1** | 0.0 -> **19.2** | 0.0 -> **68.5** |
| grape | FR | 7380 | 31.8 | 0.00 + 0.00 -> **2.08 + 1.62** | 0.0 -> **8.0** | 0.0 -> **16.4** | 0.0 -> **9.3** | 0.0 -> **25.2** |
| grape | ZA | 17795 | 58.8 | 0.00 + 0.00 -> **2.98 + 2.24** | 0.0 -> **14.7** | 0.0 -> **28.7** | 0.0 -> **19.1** | 0.0 -> **36.3** |
| mango | IN | 9758 | 89.1 | 0.00 + 0.00 -> **5.82 + 5.35** | 0.0 -> **22.3** | 0.0 -> **47.1** | 0.0 -> **23.1** | 0.0 -> **82.6** |
| pineapple | CR | 66568 | 160.0 | 0.00 + 0.00 -> **10.90 + 8.24** | 0.0 -> **40.0** | 0.0 -> **82.6** | 0.0 -> **47.4** | 0.0 -> **126.1** |
| chilli | CN | 22458 | 248.5 | 0.00 + 0.00 -> **12.80 + 8.93** | 0.0 -> **62.1** | 0.0 -> **121.9** | 0.0 -> **80.8** | 0.0 -> **151.2** |
| bellpepper | ES | 66401 | 160.7 | 0.00 + 0.00 -> **11.83 + 7.41** | 0.0 -> **40.2** | 0.0 -> **78.2** | 0.0 -> **49.7** | 0.0 -> **106.6** |
| blueberry | US | 7046 | 82.9 | 2.81 + 2.36 -> **4.36 + 3.19** | 14.6 -> **20.7** | 29.9 -> **41.9** | 19.7 -> **27.3** | 38.5 -> **54.4** |
| raspberry | DE | 7529 | 29.5 | 1.87 + 8.70 -> **2.06 + 1.44** | 27.3 -> **7.4** | 64.0 -> **14.9** | 42.2 -> **8.9** | 89.1 -> **21.8** |
| raspberry | CS | 5361 | 55.7 | 0.00 + 20.00 -> **3.78 + 2.61** | 58.4 -> **13.9** | 137.7 -> **27.8** | 92.1 -> **16.8** | 194.6 -> **40.0** |

kg per ha and crop cycle at the default yield (FAOSTAT 2021-2024, L23), current -> new; mineral N
unchanged (IFA rate); the nutrients are those of the default manure (GRUDAF 2009 Table 39, liquid
manure x undiluted part). Full table (28 crops, 39 countries): `Literature/review_manure_other_crops.csv`.
Of the 489 crop-country pairs of `default_yield.csv`, 389 get the new manure; 279 more pairs with the
GLO default yield follow the same rule; 424 pairs keep the legacy manure, which is 0 (all of flax,
ginger, hemp and turmeric; guar, mulberry and pomegranate without default yield; the pairs of other
crops without IFA N rate). Mean over the 389 pairs: available N 2.5 -> 23.3 kg/ha, total N 5.4 ->
46.6, P2O5 3.6 -> 30.2, K2O 7.1 -> 60.8.

WFLDB check (Documentation 2017 Excel annex, sheets 2a-2c, WFLDB 3.0 datasets): the 20 datasets with
manure at L1 all have about 20 % organic N (median 0.19 of available plus mineral N); of the 71
datasets with manure at L3, 42 have none and the mean organic share is 6 % (strawberry and mint 0).
The L1 rule is the WFLDB default but likely overstates the manure of horticultural and perennial
crops. Mint (IN, US) is the only one of the 28 crops in WFLDB 3.0, without manure.

Rejected: 0.2 x the legacy N uptake of these crops (undocumented, already rejected in L32; it would
give manure to mint and coriander without mineral N and none to lentil); keeping 0.

Regression: the three cases are other crops, snapshots unchanged; the defaults of the 40 crops of
L28-L33 are unchanged.

## 29. N uptake of the crops without level 1 coefficients (decision L41, 2026-10-15)

The SQCB nitrate model uses the N uptake of the crop (U, kg N/ha): more uptake, less leaching. For the 40 crops with
WFLDB level 1 coefficients U follows the yield (L28, L32). The other 28 crops kept the legacy GD_crop matrix: flat
values per crop, mostly the IN value copied to GLO, independent of the yield, without source; pineapple had a rule
in the code (2 % of the dry yield). At the GLO default yield some legacy values give implausible contents (cashew 155,
sesame 65, pearl millet 60, coriander 52 g N/kg); lentil had 0. Only the nitrate model uses this uptake: the mineral
N (L34) and the manure (L40) of these crops follow the IFA rates.

New (`defaultTables.py` N_UPTAKE_PER_KG_MAIN_PRODUCT_OTHER_CROPS, `n_uptake_other_crop_parameters.csv`, signed by
FC): U = yield per crop cycle x N per kg of main product, legumes x 0.4 (L30).

- N of the crop product: Ludemann et al. 2023, Global data on crop nutrient concentration and harvest indices
  (Dryad doi:10.5061/dryad.n2z34tn0x, CC0, zip supplied by FC), Tier 1 world coefficients of the 2023 FAO Cropland
  Nutrient Budget (`ludemann2023_world_crop_coefficients.csv`, all 158 items, built by
  `scripts/build_ludemann_crop_coefficients.py`); FAO item as for the default yield (L23); turmeric -> Ginger, guar ->
  Pulses nes, pomegranate -> Fruit, fresh nes. Tier 2 (countries) is almost empty for these crops.
- Fibre flax and fibre hemp: GRUDAF 2009 Tab. 1, main and by-product (Faserlein: 45 dt fibres 45 kg N, 15 dt seeds
  82 kg N; Faserhanf: 100 dt stems 30 kg N, 40 dt seeds and leaves 110 kg N); the Ludemann items are fibre and tow
  and 'Hemp tow waste' with generic fibre contents.
- Field crops: plus the above-ground residues of IPCC 2019 Refinement Vol. 4 Table 11.1a, DRY x R_AG x N_AG
  (`ipcc2019_table11_1a.csv`, 21 rows transcribed): Beans and Pulses 15.3 g N/kg (chick pea, lentil, guar), Millet
  8.8 (pearl millet), Potatoes and Tubers 1.7 (cassava), generic row 6.8 (cotton, sesame, castor beans, coriander).
  Vegetables, fruit, berries and spices: product only (no source for their residues).
- Mulberry keeps the legacy matrix (no source).

| Crop | Country | Yield (kg/ha) | Source | U (kg N/ha) |
|---|---|---|---|---|
| cotton | IN | 1265 | Seed cotton + IPCC generic | 41.0 -> **82.6** |
| cassava | TH | 20837 | Cassava + IPCC Potatoes and Tubers | 100.0 -> **86.3** |
| chick_pea | IN | 1194 | Chick peas + IPCC Beans and Pulses, x 0.4 | 14.8 -> **20.4** |
| lentil | TR | 1331 | Lentils + IPCC Beans and Pulses, x 0.4 | 0.0 -> **27.2** |
| pearl_millet | IN | 1416 | Millet + IPCC Millet | 84.3 -> **44.9** |
| grape | FR | 7380 | Grapes | 30.0 -> **23.4** |
| mango | IN | 9758 | Mangoes, mangosteens, guavas | 120.0 -> **39.4** |
| pineapple | CR | 66568 | Pineapples | 173.1 -> **68.6** |
| chilli | CN | 22458 | Chillies and peppers, green | 150.0 -> **48.6** |
| cabbage_white | IN | 23306 | Cabbages and other brassicas | 247.0 -> **89.6** |
| ginger | IN | 11577 | Ginger | 92.3 -> **145.8** |
| turmeric | IN | 11577 | Ginger | 42.5 -> **145.8** |
| flax | FR | 5438 | GRUDAF Faserlein | 20.0 -> **153.5** |
| hemp | CN | 5653 | GRUDAF Faserhanf | 100.0 -> **79.1** |
| blueberry | US | 7046 | Blueberries | 11.4 -> **7.3** |
| mint | IN | 21510 | Peppermint | 160.0 -> **245.8** |

At the default yield (FAOSTAT 2021-2024, L23), legacy -> new. Full table (28 crops, 39 countries):
`Literature/review_n_uptake_other_crops.csv`, confirmed by FC. Over the 489 crop-country pairs of
`default_yield.csv`, mean U 102.8 -> 80.5 kg N/ha, lower in 334 pairs (vegetables, tropical fruit), higher in 155
(cotton, ginger, turmeric, flax, mint, lentil). Guar and pomegranate have no default yield: U is 0 at the default and
follows the yield of the template.

Cross-check of Ludemann Tier 1 against WFLDB sheet 4 for the crops of L28: wheat 1.02, maize 0.95, rice 1.00, potato
0.91, soybean 0.93, tomato 0.88, banana 0.94; carrot and onion 1.3; tree fruit and strawberry 2-5 x (apple 4.8, pear
2.9, peach 2.2, strawberry 5.4). For grape Tier 1 gives 3.2 kg N/t, Tier 2 Europe 0.42. Other local sources checked:
PRIC 2024 chapter 14 (berries: N fertilisation norms, which include the soil mineralisation, not an uptake),
Agribalyse 3.1 Table 114 (U of grape only, per t DM), IPCC 2019 Table 11.1a (residues only).

Open: seed cotton 58.5 kg N/t (mean of 4.75 % and 6.4 % N in fresh seed cotton; Zhang et al. 2021 give 3.34 % in the
dry matter) and castor beans 14.4 kg N/t (the mean includes the row 'Oil of Castor Beans' with 0 N; the seed row of the
same source is 28.8), both kept as published; no residues for vegetables, fruit, berries and spices, so their U is
underestimated (vegetables especially); fruit contents above WFLDB sheet 4.

Regression: the three cases are other crops, snapshots unchanged.

## 30. Liquid and solid manure split from the IPCC 2019 manure management systems (decision L42, 2026-10-15)

The FAOSTAT manure N applied to soils (L13, L29) is given per livestock item, not per manure form. Until now the N
of the items that exist in both forms (cattle, buffalo, pigs, laying hens) was split 50/50 for the country defaults
(WFLDB Guidelines v3.0 section 3.6.2, no regional source) and counted in full in both world 'other' mixes (L13).

New: the share of each item's N managed in liquid systems comes from the animal waste management systems (AWMS) of
IPCC 2019 Refinement Vol. 4 Annex 10A.2, Tables 10A.6-10A.9 (file `Literature/19R_V4_Ch10_Livestock.pdf`), in the IPCC
region of the country (`models/manuremodel.py` ManureModel._ipcc_liquid_share):

- Transcription: `ipcc2019_table10a_awms.csv`, all 116 rows (cattle and buffalo, swine, sheep and goats, poultry);
  checked cell by cell against the PyMuPDF table extraction of the PDF (0 differences); every row sums to 100 %.
- Forms (`ipcc2019_awms_forms.csv`, Table 10A.10, IPCC vs EMEP/EEA systems): liquid = lagoon, liquid/slurry, pits
  (laying hens: poultry manure without litter, EMEP 'laying hens - slurry'), digester (digestate as uncovered slurry,
  Table 10.22 note 3); solid = solid storage, poultry manure with litter, dry lot, daily spread (the last two have no
  EMEP equivalent: FC choice); not applied = pasture/range/paddock, burned for fuel. Share = liquid / (liquid + solid).
- Productivity class: IPCC Tier 1 rule (Table 10.14 note 1, Table 10.16A note 1), high productivity rows in North
  America, Europe and Oceania, low productivity rows elsewhere (swine, laying hens; `ipcc2019_regions.csv`).
- FAOSTAT items -> IPCC categories (`ipcc2019_faostat_item_awms_mapping.csv`): buffalo = mean of the dairy and non-dairy
  buffalo rows, non-dairy cattle where the region has none (Table 10.14 note 6); Russian Federation: own rows for
  swine and laying hens, Eastern Europe rows for cattle and buffalo. No managed system in the tables (non-dairy
  cattle and buffalo of Oceania): WFLDB 50/50.
- Regions: UNSD M49 sub-regions with country exceptions (`ipcc2019_m49_region_mapping.csv`, signed by FC) for the 198 FAOSTAT
  areas (`ipcc2019_country_region.csv`), built with the N per region (`faostat_manure_n_applied_ipcc_region.csv`) by
  `scripts/build_faostat_manure_ipcc_region.py` from the FAOSTAT download and the M49 table supplied by FC.
- Sheep, goats (also the proxy of horses, asses and mules, Table 10A.9 note 1) and broilers have no liquid system in
  the tables and stay solid only, as before.

| Region | Dairy cattle | Non-dairy cattle | Buffalo | Pigs (market) | Pigs (breeding) | Laying hens |
|---|---|---|---|---|---|---|
| North America | 0.59 | 0.02 | 0.52 | 0.93 | 0.93 | 0.30 |
| Western Europe | 0.58 | 0.42 | 0.35 | 0.85 | 0.84 | 0.44 |
| Eastern Europe | 0.06 | 0.93 | 0.17 | 0.44 | 0.44 | 0.34 |
| Russian Federation | 0.06 | 0.93 | 0.17 | 0.24 | 0.24 | 1.00 |
| Oceania | 0.83 | 50/50 | 50/50 | 0.91 | 0.91 | 1.00 |
| East Asia and South-East Asia | 0.02 | 0 | 0 | 0.60 | 0.56 | 0 |
| South Asia, Latin America, Near East and North Africa, Sub-Saharan Africa | 0 | 0 | 0 | 0.63 | 0.63 | 0 |

Liquid share of the manure N per item and IPCC region (low productivity outside North America, Europe and Oceania).

| Country | Liquid N share before | after | Default manure per kg N uptake, before | after |
|---|---|---|---|---|
| IN | 0.43 | **0.01** | 0.0522 m3 + 48.0 kg | **0.0009 m3 + 91.7 kg** |
| CN | 0.38 | **0.17** | 0.0412 m3 + 28.8 kg | **0.0214 m3 + 42.3 kg** |
| BR | 0.41 | **0.24** | 0.0499 m3 + 31.4 kg | **0.0293 m3 + 49.8 kg** |
| US | 0.36 | **0.33** | 0.0421 m3 + 30.7 kg | **0.0400 m3 + 35.1 kg** |
| FR | 0.43 | **0.45** | 0.0523 m3 + 40.6 kg | **0.0553 m3 + 40.5 kg** |
| ES | 0.47 | **0.65** | 0.0589 m3 + 36.9 kg | **0.0807 m3 + 29.6 kg** |
| NZ | 0.44 | **0.66** | 0.0552 m3 + 46.2 kg | **0.0821 m3 + 24.0 kg** |

Full table (39 countries and the two 'other' mixes), confirmed by FC: `Literature/review_manure_ipcc_mms.csv`. The available N of the
default manure stays 0.2 x N uptake (L29); only its split between liquid and solid manure and the mix of each form
change. The world 'other' mixes: liquid N 5.41 -> 5.18 kg/m3 (pig share 0.30 -> 0.55), solid N 7.58 -> 7.70 kg/t
(pig share 0.22 -> 0.09).

Data fix: `faostat_manure_n_applied_world.csv` summed the FAOSTAT aggregate 'China' (M49 159) together with its parts
(China, mainland; Taiwan; Hong Kong; Macao); rebuilt by the script without it (pigs, market 6.54 -> 5.13 Tg N,
laying hens 3.48 -> 2.51, buffalo 2.31 -> 1.92).

Open: FAOSTAT applied N is not always consistent with the IPCC regional systems (AU non-dairy cattle, 81 Gg N applied
with 100 % pasture in IPCC: WFLDB 50/50 kept); dry lot and daily spread solid and the M49 exceptions are judgment.

Regression (`scripts/compare_regression.py`): wheat_IT and apple_FR unchanged (manure from the template); rice_IN:

| Key | Before | After |
|---|---|---|
| liquid manure, cattle / laying hens / pig (kg) | 4824 / 105 / 62 | 0 / 0 / 87 |
| solid manure, cattle / laying hens / sheep-goat (kg) | 3676 / 98 / 684 | 7679 / 166 / 714 |
| ammonia_total | 34.10 | 33.33 |
| N2o_air | 1.803 | 1.836 |
| Nox_as_n2o_air | 5.261 | 5.718 |
| nitrate_to_groundwater | 137.9 | 134.3 |
| heavymetal_to_soil_zn / cu | 0.180 / 0.0327 | 0.245 / 0.0472 |

## 31. Default total pesticides from the WFLDB 3.1 Documentation 2017 (decision L43, 2026-10-16)

The default total of pesticide active ingredients (`pest_total`) came from the legacy GD_crop sheet Pesticides_L1. The
WFLDB 3.1 Documentation 2017 (Excel annex, sheets 2a-2c, row 19 "Total amount of active ingredient (a.i.), any kind of
pesticides") gives the same quantity for 104 datasets. Of the 102 crop-country pairs both tables have, 52 agreed within
1 %, 50 differed, 30 of them by a factor of 2 or more. Within a crop the ratio is the same for every country (almond CN
and US x2.29, apple CL, CN and US x1.54, mandarin CN and ES x2.43): the L1 values are MEXALCA extrapolations from an
origin country (Guidelines v3.0 section 3.7, X_t = X_o x sqrt(ind_t / ind_o)), whose country ratios stayed while the
value of the origin country changed. GD_crop was probably built from an earlier WFLDB version.

New (`defaultMatrixTotalPesticides.py`):

- Transcription: `wfldb2017_pesticides_total_ai.csv`, all 104 datasets with their data level (L0-L4), checked by the
  tests against the workbook.
- Mapping: `wfldb2017_pesticides_crop_mapping.csv` (signed by FC). Each tool crop takes the datasets of its crop; tomato, orange and
  coffee take the dataset of their grade or species and, where WFLDB has only one grade or species in a country, that
  one for both (tomato IT, NL, MX; orange ES, ZA, BR; coffee CO, ID, VN). Strawberry CH takes the heated greenhouse, as
  the legacy table. Not used: strawberry CH non-heated greenhouse, vanilla MG.
- GLO = simple mean of the direct datasets of the crop, also of countries outside the tool (palm MY, coffee HN).
- Strawberry MX and MA, which repeated the legacy GLO, take the new GLO. Tomato CH, raspberry, blueberry, cranberry and
  the 24 crops with GLO 0 keep the legacy rows of `default_pesticides.csv` (legacy, undocumented, provisional).
- 18 new rows: maize AR, rapeseed CA, soybean AR, sugar beet DE and RU, onion IN, coconut ID, IN and PH, coffee CO and
  IN, palm ID and MY, sugarcane BR and IN, coffee Arabica HN.

| Crop, country | Legacy (kg a.i./ha) | WFLDB 2017 (kg a.i./ha) | Data level |
|---|---|---|---|
| pear AR | 0.87 | 13.78 | L0 |
| coffee ID / VN | 8.07 / 9.63 | 0.23 / 0.50 | L3 |
| strawberry ES | 217.8 | 26.3 | L3 |
| sugar beet FR / US | 4.08 / 2.55 | 0.67 / 6.53 | L3 / L1 |
| peanut AR / IN | 12.29 / 4.07 | 2.56 / 0.81 | L3 |
| wheat CA | 2.15 | 0.50 | L3 |
| cocoa CI / GH / ID | 2.16 / 2.16 / 16.59 | 9.59 / 7.14 / 7.71 | L3 |
| banana CO / CR | 29.1 / 21.9 | 9.67 / 64.8 | L3 |
| almond CN / US | 4.84 / 4.76 | 11.10 / 10.92 | L1 / L3 |
| sunflower HU / RU | 1.72 / 0.80 | 4.50 / 2.05 | L1 |
| tomato fresh ES / tomato IT | 19.3 / 37.9 | 32.3 / 21.8 | L3 |
| sugarcane GLO / maize GLO | 2.48 / 0.05 | 8.91 / 0.13 | - |

Full table (200 rows, legacy and new value with the source cell), confirmed by FC: `Literature/review_wfldb_pesticides.csv`.

The default only sets the pesticide packaging (`models/packmodel.py`); the pesticide emissions come from the active
ingredients of the template. Regression (`scripts/compare_regression.py`): apple_FR and wheat_IT unchanged (total from
the template); rice_IN 1498.06 -> 1500 g/ha, `wfldb_packaging_liquid` 2.996 -> 3.000 and
`ecoinvent_packaging_liquid` 4.494 -> 4.500 kg/ha.

Open: the values are to be replaced by the Global atlas of pesticide use (Zhang et al., Research Square preprint 2026,
doi 10.21203/rs.3.rs-10665000/v1; 2016-2020, 131 crops, 167 countries, annual load in kg/ha/year; data on Zenodo,
doi 10.5281/zenodo.15282367, files restricted) once its data are accessible, with Eurostat aei_pestuse and USDA NASS
Chemical Use as checks for the EU and the US (FC, 2026-10-16). The 24 crops with GLO 0 (e.g. grape, cotton, mango,
pineapple) have no default pesticides; blueberry and cranberry (97.4 kg/ha) and raspberry (33.9 kg/ha) stay legacy. Done by decision L48 (section 36).

## 32. Default irrigation water from Pfister & Bayer (2014) and AQUASTAT irrigation techniques (decision L44, 2026-10-19)

The default irrigation water (`water_use_total`, used when the template gives no water) is the withdrawal

    withdrawal [m3/ha and crop cycle] = ETirr [m3/t] x yield [kg/ha and crop cycle] / 1000 / EFirr

(WFLDB Guidelines v3.0 section 3.5.2). The irrigation model puts ETirr x yield / 1000 to air and splits the rest
between river and groundwater. Units: ETirr is m3 of irrigation water consumed per t of harvested crop (FAOSTAT item
of the year 2000); the yield is per crop cycle (L24); tea is made tea in both (Pfister production 2000: 2.86 Mt,
1/4.4 of the green leaf of the current FAOSTAT item), so no conversion.

ETirr (`defaultMatrixEvapoTranspiration.py`):

- Source: Pfister & Bayer (2014), Appendix B, sheet 'Blue water consumption (m3_ton)': expected value = geometric
  mean of deficit irrigation (CROPWAT x reported irrigated proportion) and full irrigation, production-weighted per
  country (`pfister2014_blue_water_country.csv`). GLO = world value of the sheet 'Global Averages'. A country with
  'No production' takes GLO.
- The legacy matrix GD_crop ETirr_m3t_L1 is this table for 859 of its 955 country values. Sweet corn took the maize
  grain values; mandarin, 19 values of India and 4 others differed; 32 pairs have no production in Pfister.
- Range: minimum (deficit) and maximum (full irrigation), production-weighted from the watershed file of the same
  study, in the same table. Partitions per watershed (WaterGAP basin) and month in
  `pfister2014_blue_water_watershed.csv`. Neither is used by the model yet.
- Flax, hemp, mint and mulberry keep the legacy values (Pfister has fibre or no crop).

EFirr: technique shares x 0.45 surface, 0.75 sprinkler, 0.90 localized (Guidelines v3.0 Tab. 3,
`model_parameters.csv`). The shares per country are the AQUASTAT 2020 area equipped for full control irrigation per
technique (`aquastat_irrigation_technique_area.csv`, `irrigation_technique_source.csv`) instead of the legacy ICID 2012
or level 0 shares; NL keeps the legacy shares.

| Crop, country | ETirr legacy -> new (m3/t) | Pfister min-max (m3/t) | EFirr legacy -> new | Withdrawal legacy -> new (m3/t) |
|---|---|---|---|---|
| wheat FR | 111.2 -> 111.2 | 36.1-454.5 | 0.61 -> 0.75 | 183 -> 148 |
| wheat AR | 361.7 -> 361.7 | 22.0-1541.2 | 0.46 -> 0.59 | 780 -> 608 |
| rice IN | 446.6 -> 446.6 | 262.8-806.2 | 0.48 -> 0.46 | 932 -> 969 |
| maize US | 170.1 -> 170.1 | 41.1-413.7 | 0.63 -> 0.62 | 270 -> 272 |
| cotton IN | 1526.5 -> 2990.9 | 1518.4-6318.9 | 0.48 -> 0.46 | 3187 -> 6490 |
| potato US | 85.4 -> 85.4 | 55.1-127.1 | 0.63 -> 0.62 | 136 -> 137 |
| almond US | 3221.3 -> 3221.3 | 2843.4-3676.5 | 0.63 -> 0.62 | 5114 -> 5156 |
| sweet corn FR | 127.2 -> 53.2 | 18.9-191.8 | 0.61 -> 0.75 | 209 -> 71 |
| mandarin CN | 195.1 -> 151.2 | 62.9-356.7 | 0.48 -> 0.47 | 409 -> 322 |
| cranberry US | 13.0 -> 22.8 (GLO) | - | 0.63 -> 0.62 | 21 -> 36 |

Cross-check with Mialyk et al. (2024, national blue water footprint from irrigation 2010-2019,
`mialyk2024_*.csv`, `scripts/compare_mialyk_pfister.py`): of 1151 crop-country pairs, 383 inside the Pfister range
(24 % of the production), 731 below the minimum (74 %), 37 above the maximum (2 %, mostly rice ID, VN, PH). The gap
stays with the Mialyk values of 1999-2001 including capillary rise (58 % below), so it is a model difference; Mialyk
also has zero for crops whose irrigated area its input does not resolve (potato US, olive IT, citrus CN).

Regression (`scripts/compare_regression.py`): no change (the three cases give water and irrigation techniques).

Open: uncertainty and regionalised water flows in the ecoSpold writer (range and partitions are ready); input data of
the year 2000; legacy electricity / diesel split, NL techniques, river / groundwater split 20/80 and EI_IRR ratios.

## 33. Mineral fertiliser mixes from IFASTAT (decision L45, 2026-10-19)

The default mixes of mineral fertiliser types per country (`n_fertiliser_proportions`, `p_fertiliser_proportions`,
`k_fertiliser_proportions`, used when the template gives no mix) are the shares of the N, P2O5 and K2O consumed in
2021-2023 according to IFA, IFASTAT, indicator 'Fertilizer consumption' by product and nutrient (export of 2026-10-19
downloaded by FC). The IFASTAT values are IFA member data: the repository holds only the derived shares
(`ifastat_fertiliser_mix.csv`), `scripts/build_ifastat_fertiliser_mix.py` rebuilds them from the export in
`data/external_data/`.

Products -> tool types (`ifastat_product_type_mapping.csv`, signed by FC):

| IFASTAT product | N | P2O5 | K2O |
|---|---|---|---|
| ammonia, AN, AS, CAN, urea, UAN, MAP, DAP, KNO3, TSP, SSP, KCl, K2SO4 | same type | same type | same type |
| phosphate rock | - | raw phosphate | - |
| NK | potassium nitrate | - | potassium nitrate |
| NP | ammonium nitrate phosphate | ammonium nitrate phosphate | - |
| NPK | 1/3 each MAP, DAP, ammonium nitrate phosphate (FC, option B) | 1/3 each MAP, DAP, ammonium nitrate phosphate | left out (FC, option B) |
| PK | - | 1/3 each MAP, DAP, ammonium nitrate phosphate | left out (FC, option B) |
| Other | left out | 1/2 raw phosphate, 1/2 basic slag | patent potassium |

Left out = the shares of the other products are scaled to 1; FI, whose K2O is only in NPK, takes the world mix of the
export. All other rules are those of the legacy mixes.

The legacy mixes (GD_crop; WFLDB 3.1 Documentation 2017 Appendix 2, IFA 2009-2012) are reproduced from IFASTAT
2009-2012 with these rules plus five more: IFA urea split 50/50 between urea and urea AN, urea AN (N solutions) as liquid
ammonia, MAP + DAP split 50/50, NPK N as 1/2 potassium nitrate + 1/6 each MAP, DAP, ammonium nitrate phosphate, and NPK
and PK K2O as potassium nitrate (FI, mean 2009-2012: CAN 46.0, NPK 99.25, urea 0.75 kt N give CAN 0.31507, MAP = DAP =
ammonium nitrate phosphate 0.11330, potassium nitrate 0.33990, urea = urea AN 0.0025685, the legacy values). The new
mixes drop these rules:

- Urea and urea AN, MAP and DAP are separate products in IFASTAT.
- NPK N with the legacy rule had the NH3 factors 54 and 120 g NH3/kg N (pH <= 7 and > 7) instead of 84 and 187 of
  EMEP/EEA 2023 Table 3-2 'NPK mixtures'; 1/3 each MAP, DAP, ammonium nitrate phosphate gives exactly 84 and 187.
- NPK and PK K2O as potassium nitrate made potassium nitrate the main K2O type in many countries (CN 80 %, GH 64 % with
  the 2021-2023 data), while potassium nitrate is 0-17 % of the K2O as a product.

| Country | urea | urea AN | liquid ammonia | NH3 factor pH <= 7 (g NH3/kg N) | KCl (% K2O) | potassium nitrate (% K2O) |
|---|---|---|---|---|---|---|
| FR | 8 -> 27 | 8 -> 29 | 29 -> 0 | 46 -> 93 | 42 -> 74 | 51 -> 1 |
| DE | 14 -> 21 | 14 -> 14 | 15 -> 0 | 62 -> 78 | 63 -> 90 | 29 -> 0 |
| US | 12 -> 26 | 12 -> 29 | 56 -> 25 | 57 -> 96 | 71 -> 91 | 24 -> 4 |
| IN | 40 -> 81 | 40 -> 0 | 0 -> 0 | 128 -> 174 | 70 -> 100 | 29 -> 0 |
| CN | 38 -> 40 | 38 -> 0 | 5 -> 0 | 120 -> 128 | 72 -> 60 | 22 -> 6 |
| BR | 26 -> 56 | 26 -> 0 | 0 -> 0 | 101 -> 141 | 97 -> 99 | 2 -> 0 |
| TH | 36 -> 77 | 36 -> 0 | 0 -> 0 | 122 -> 170 | 0 -> 98 | 100 -> 1 |
| FI | 0 -> 0 | 0 -> 0 | 0 -> 0 | 45 -> 60 | 0 -> 90 | 100 -> 3 |

(% of kg N unless stated.) P2O5: MAP and DAP are no longer equal (IN 37/37 -> 5/63, AR 38/38 -> 64/20); other P2O5 goes
half to raw phosphate and half to basic slag (CA 12 + 12 %, BE 10 + 10 %); raw phosphate LK 20 -> 71 %. MA and CS get
mixes with a source.

Not adopted: Menegat et al. (2022) Sci Rep 12:14490, supplementary table 2 (IFASTAT N shares of 2018, CC BY 4.0; consistent
with IFASTAT, N only); FAOSTAT Fertilizers by Product (t of product): no data 2021-2023 for 13 of the 39 countries, the
straight products explain 0.9-1.1 of the FAOSTAT nutrient total in only 5-8 countries per nutrient, no nutrient contents
for compounds.

Regression (`scripts/compare_regression.py`): no change (the three cases give the N, P and K mixes).

Open: a real NPK (NP, NK, PK) type in the tool (Master Data "NPK (15-15-15) fertiliser", EMEP "NPK mixtures"; input
template, product, NH3 and heavy-metal mappings; P and K contents of the Master Data product); the shares need a new
IFASTAT export to be updated.

## 34. Default seed of the sown crops from FAOSTAT SUA and the FAO Technical Conversion Factors (decision L46, 2026-10-19)

The default seed (`seeds`, `seed_quantities`, kg per ha and crop cycle, used when the template gives no seed) of the 16
crops with use `sua_tcf` in `seed_rate_crop_mapping.csv` (signed by FC 2026-10-20) comes from `default_seed.csv`, built
by `scripts/build_default_seed.py` from two FAO sources:

- FAOSTAT Supply Utilization Accounts, element 5525 Seed (t), bulk download supplied by FC, divided by the FAOSTAT QCL
  area harvested of the next year (the seed of year t is the seeding rate x the area sown in year t + 1, FAOSTAT New
  Food Balances, section V Seed); mean of the seed years 2021-2023; GLO = FAOSTAT World;
- FAO Technical Conversion Factors for Agricultural Commodities, column 'Seeding rates' (kg/ha, national averages
  1992-1996), extracted from the PDF for the 39 countries (`fao_tcf_seed_rates.csv`, 354 rates, confirmed by FC).

Rule (FC, option 1): a country takes its SUA rate when it lies within a factor 2 (`seed_rate_max_ratio`) of its TCF
rate, otherwise the TCF rate; without a TCF rate, the SUA rate when within a factor 2 of GLO, otherwise GLO. The
column `source` of `default_seed.csv` gives the origin of each value.

| Crop | Legacy GLO | New GLO (SUA World) | Countries SUA / TCF / GLO |
|---|---|---|---|
| wheat | none (0) | 156.4 | 29 / 3 / 7 |
| maize grain | 25 | 37.8 | 28 / 10 / 1 |
| oat | 190 | 264.7 | 22 / 6 / 11 |
| rice | 141 | 111.1 | 22 / 7 / 10 |
| potato | 2500 | 1706.5 | 32 / 5 / 2 |
| soybean | 110 | 62.6 | 21 / 3 / 15 |
| sunflower | 3.75 | 28.9 | 15 / 8 / 16 |
| rapeseed | 5.6 | 14.7 | 9 / 9 / 21 |
| linseed | 40 | 52.0 | 11 / 9 / 19 |
| lentil | 0 | 48.4 | 12 / 7 / 20 |
| chick pea | 0 | 41.0 | 9 / 3 / 27 |
| peanut | 100 | 81.5 | 17 / 8 / 14 |
| pearl millet | 100 | 19.2 | 6 / 10 / 23 |
| castor beans | 0 | 9.0 | 5 / 6 / 28 |
| cotton (seed 329 / area 328) | 0 | 35.5 | 20 / 3 / 16 |
| sesame | 100 | 15.4 | 9 / 4 / 26 |

(kg/ha.) The legacy values (GD_crop Seeds_L0) were one GLO value per crop without source, the same for all countries.

| Crop, country | SUA | TCF | Default (source) |
|---|---|---|---|
| wheat FR | 149.3 | 162 | 149.3 (SUA) |
| wheat IN | 95.9 | 185 | 95.9 (SUA) |
| wheat IT | 314.0 | 284 | 314.0 (SUA) |
| rice IN | 69.4 | 163 | 163 (TCF) |
| rice CN | 226.1 | 140 | 226.1 (SUA) |
| maize grain NL | 908.3 | 25 | 25 (TCF; seed of silage maize) |
| sunflower DE | 805.0 | 11 | 11 (TCF) |
| potato PH | 25.3 | 2250 | 2250 (TCF) |
| soybean ZA | 9.7 | 75 | 75 (TCF) |
| chick pea CO | 3576 | - | 41.0 (GLO) |
| castor beans MX | 2248 | - | 9.0 (GLO) |

Of the 1110 SUA seed values of the 39 countries in 2021-2023, 841 (76 %) are FAO estimates or imputations; 243 of the
328 SUA-TCF pairs of the same country agree within a factor 2. The SUA rate divides by the area harvested (QCL has no
sown area) and includes the seed of crops harvested green or for fodder.

Flagged for review (FC: rule kept as is):

- the TCF rates of UA oat (450, SUA 144.6), UA sunflower (65, SUA 11.2) and PL rapeseed (100, SUA 7.7) win over plausible
  SUA rates; the three values are printed so in the PDF;
- CH sunflower and rapeseed (SUA 4.5 and 5.0, no TCF rate) take the GLO 28.9 and 14.7;
- the TCF linseed rate of BE (150) is probably fibre flax.

The 9 sown crops without usable data keep the legacy GLO values (`_LEGACY_SEEDS` in `defaultMatrixSeed.py`, legacy,
undocumented, provisional): carrot 4.2, sugar beet 2.1, sweet corn 25, turmeric 100, cassava, coriander, flax, guar and
hemp 0; the reason per crop is in the note column of the mapping.

Effect: wheat gets a default seed for the first time (seed exchange and heavy metals of the seed); castor beans, chick
pea, cotton and lentil from 0 to 9-48 kg/ha.

Regression (`scripts/compare_regression.py`): no change (the three cases give the seed).

Open: the factor 2 and the flagged cases above; the 9 legacy crops; seedlings and trees (part B, ecoinvent 3.12: done in
section 35, which also corrects the statement first written here that the legacy onion (3.30) and tomato (3.125) values
are seedlings per kg of product).

## 35. Default seedlings and trees from ecoinvent 3.12 (decision L47, 2026-10-20)

The default number of seedlings (`nb_seedlings`) and trees (`nb_planted_trees`) per ha, used when the template gives no
planting, comes from the ecoinvent 3.12 cut-off datasets of the crops. `scripts/build_ecoinvent_planting_rates.py`
reads the release file 'exchanges (3.12, cut-off).xlsx' (copied to `data/external_data/`) and stores only values per ha
(`ecoinvent312_planting_rates.csv`, 133 datasets):

- per ha and year = inputs '..., for planting' (unit per kg) x 10000 / occupation (m2a per kg);
- per ha and crop cycle = the same / transformation from (m2 per kg; the land is transformed once per planting);
- lifetime = occupation / transformation.

Crops -> activities, excluded geographies, quantity and proxies are in `ecoinvent312_planting_crop_mapping.csv` (signed
by FC; review table `Literature/review_planting_defaults.csv` confirmed by FC):

| Crops | Quantity | Default in the tool |
|---|---|---|
| trees, asparagus (planting amortised over the lifetime, `crop_types.csv`) | per ha and year | x orchard lifetime in use (default 20 years): the yearly planting of the tool (number / lifetime) equals ecoinvent |
| onion, tomato, strawberry, cabbages, bell pepper | per ha and crop cycle | as is |
| mint (perennial in ecoinvent, 20 years; annual in the tool) | per ha and year | as is (one crop cycle per year) |

Country value = mean of the datasets of the country and its regions (BR-SP, BR-MG -> BR; IN-HP, IN-MH -> IN; Swiss
regional and organic variants; the production systems of strawberry and fresh tomato). GLO = mean of the RoW datasets,
or the mean of the country values when there is no RoW dataset with a planting input (grape: IN and CH; palm: ID;
white cabbage: CH). Not used, because they have no planting input: grape RoW, palm CO, MY, RoW, fresh tomato open field
IN-MH, IN-UP, bell pepper IN-UP. Excluded by FC: onion IN (the legacy default, see below), IN takes GLO. Proxies:
lime -> lemon, green asparagus -> white asparagus, red cabbage -> white cabbage. No ecoinvent dataset with a planting
input, legacy values kept (0): blueberry, cranberry, pineapple, sugarcane, chilli, eggplant, ginger, raspberry.

| Crop | Legacy | New GLO | Countries (new) |
|---|---|---|---|
| apple | 0 | 2581 | CH 2667, CL 1385, CN 2659, IT 2659, US 1385, ZA 1281 |
| pear | 0 | 1193 | AR 1187, BE 2239, CH 2667, CN 1187, ZA 1298 |
| peach | 0 | 1575 | CN, ES, IT 1575 |
| apricot | 0 | 350 | ES 156, FR 499, IT 472, TR 299 |
| almond | 0 | 242 | CN 171, US 244 |
| lemon, lime | 0 | 172 | ES 171, MX 171, TR 183 |
| mandarin | 0 | 171 | CN, ES 171, ZA 32,088 |
| orange fresh / processing | 0 | 262 / 246 | ES 332, US 219, ZA 288 / BR 216, US 319 |
| olive | 0 | 125 | ES, IT 125 |
| grape | 0 | 4490 | CH 5600, IN 3380 |
| coffee arabica | 0 | 5772 | BR 4464, CO 4667, IN 2952 |
| coffee robusta | 0 | 908 | BR 2513, ID 459, IN 1097, VN 997 |
| cocoa | 0 | 140 | CI, GH, ID 140 |
| coconut | 0 | 666 | ID 739, IN 175, PH 739 |
| tea | 0 | 131 | CN, KE, LK 131, IN 7500 |
| banana | 0 | 131 | CO, CR, EC, IN 131 |
| cashew, mango, palm | 0 | 128, 251, 113 | IN 128; BR 251; ID 113 |
| mulberry, pomegranate | 0 | 13,838, 875 | IN |
| asparagus (white, green) | 0 | 71,236 | CN, FR, PE 71,236 |
| onion | 3.30 | 608,619 | CH 1,027,480, CN 443,560, NL and NZ 1,130,000 (IN: GLO) |
| tomato fresh | 3.125 | 24,606 | ES 28,000, MX 23,000, NL 28,000 |
| tomato processing | 3.125 | 32,786 | IT 34,000 |
| strawberry (fresh, processing) | 0 | 48,434 | CH 43,000, ES 70,000, US 56,511 |
| mint | 0 | 36,162 | IN 36,900, US 27,703 (per year) |
| white and red cabbage | 0 | 7113 | CH 7113 |
| bell pepper | 0 | 326 | IN 25,000 |

(Trees and asparagus: number planted per ha at the default lifetime of 20 years; seedlings: per ha and crop cycle.
Legacy 0 = empty table, default 0.)

The legacy onion (3.30) and tomato (3.125) values have no source. As values per ha they are 4 to 5 orders of magnitude
below the ecoinvent datasets. The ecoinvent onion IN dataset has exactly 3.30189 seedlings per ha, and its land use is
'calculated by using the ecoinvent LCI calculation tool for crop production': it was produced with this tool and the
legacy default; FC excluded it (IN takes GLO). Section 34 called these values seedlings per kg of product; that is not
established.

Effect: the default planting of the tree crops changes from 0 to the values above, with the yearly planting input,
the rooting up of the trees (1 / lifetime) and, from 500 trees per ha (legacy rule of `outputMapping.py`), the trellis
system: apple, pear, peach, coffee (not robusta ID), grape, mulberry, pomegranate, coconut ID, PH and GLO, tea IN,
mandarin ZA. The ecoinvent datasets of these crops have the trellis input, and so do apricot FR and RoW (499 and 350
trees here), coconut IN, coffee robusta ID and orange fresh (tiny amounts).

Regression (`scripts/compare_regression.py`): no change (the three cases give the plantings).

Flagged for review (FC: kept, not excluded): tea CN, KE, LK, RoW 131 trees per ha against IN-HP 7500; banana 131 plants
per ha; cocoa 7 trees per ha and year (350 per ha in 50 years); mandarin ZA 32,088; bell pepper RoW 326. Densities
from the land use differ from some dataset comments: white cabbage CH 5830 and 8395 against 25,000 and 30,000 seedlings
per ha, tomato NL 28,000 against 25,000, broccoli CH 27,500 against 50,000.

Open: the orchard lifetime of 20 years (legacy); bell pepper, chilli, eggplant, cabbages, ginger and sugarcane have no
seedling exchange in the tool (no_exchange), so their values have no effect yet; the ecoinvent findings (onion IN,
tea, datasets without a planting input) to be reported to the ecoinvent data team.

## 36. Default total pesticides from the Global atlas of pesticide use (decision L48, 2026-10-21)

The default total pesticides (`pest_total`, g a.i. per ha and crop cycle, used when the template gives no total) come
from the Global atlas of pesticide use (Zhang, Gladbach, Kosnik, Settles, Norinder, Glas, Fantke 2026, Research Square
preprint v1, doi 10.21203/rs.3.rs-10665000/v1, CC BY 4.0; reference years 2016-2020). The Zenodo data record is still
restricted; the two public supplementary files (supplied by FC) give, in Table S1, the annual applied mass per country,
crop and active ingredient. `scripts/build_atlas_pesticides.py` writes `atlas2026_pesticides_country.csv`:

- tool crop -> atlas crop by the FAOSTAT item code of `faostat_crop_item_mapping.csv` and Table S6 (57 of 67 crops);
  tool country -> atlas country by ISO alpha-3 (Table S4) and M49 (39 of 39 countries, all with reported data);
- applied mass = all active ingredients, target classes and treatments, soil fumigants included (FC);
- value = applied mass / FAOSTAT area harvested, mean 2016-2020: per ha and crop cycle, as the yield (L24). The atlas
  annual load (per ha of mapSPAM 2020 physical area) is not in the public files; FC chose the FAOSTAT area;
- GLO = applied mass of all countries and regions of the atlas / FAOSTAT World area.

Flags (`pesticide_outlier_factor` 10, `pesticide_min_active_ingredients` 5 in `model_parameters.csv`): no FAOSTAT area,
at most 5 a.i., or outside x10 / ÷10 of the median of the tool-country values of the crop. The 74 flagged values are
decided in `atlas2026_pesticides_review.csv` (signed by FC):

| Flag | Values | Use |
|---|---|---|
| above the range, soil fumigants > 50 % of the mass | 9: strawberry ES, US, IL, MA; raspberry ES; carrot IT, US; onion IL; groundnut IL | atlas value kept (real use) |
| above the range, forage types in the atlas crop | 4: maize NL, NZ (silage maize); cabbage AU, NZ (forage brassicas) | fallback |
| above the range, no evident cause | 5: almond IL, oats ZA, onion TH, tomato AU, EC | fallback |
| below 1/10 of the median | 25, e.g. onion VN, banana PE, cocoa PE, potato RU, UA | fallback |
| at most 5 a.i. | 17, e.g. onion CN (4), rice, cotton, tea KE (1) | fallback |
| no FAOSTAT area | 14, e.g. onion NZ, olive CN, apple ID | fallback |

Fallback, and countries without an atlas value: the WFLDB 2017 value of the country (L43; e.g. onion CN 10.6, potato
RU 0.87, pear AR 13.8, strawberry CH 45.8 kg/ha), else the GLO of the atlas. The soil fumigants (12 CAS RN,
`soil_fumigant_active_ingredients.csv`) are stored as an information column; the atlas class 'Others' is mostly sulfur,
copper and mineral oils, not fumigants.

| Crop | Old GLO (kg a.i./ha) | New GLO | Countries (old -> new) |
|---|---|---|---|
| wheat | 1.37 | 0.97 | FR 1.37 -> 2.19, IT 1.37 -> 0.76 |
| maize grain | 0.13 | 1.81 | US 0.13 -> 3.68 |
| rice | 2.53 | 1.25 | IN 1.50 -> 0.65 |
| soybean | 0.92 | 3.38 | BR 0.92 -> 5.63 |
| potato | 1.64 | 6.06 | US 1.64 -> 90.4 (soil fumigants 82 %) |
| apple | 14.5 | 15.6 | FR 14.5 -> 33.2 |
| grape | 0 | 22.6 | IT 0 -> 38.3 |
| tomato fresh | 39.2 | 10.6 | ES 32.3 -> 66.2 |
| strawberry | 38.0 | 19.2 | ES 26.3 -> 229 (soil fumigants 84 %) |
| banana | 23.5 | 5.87 | CR 64.8 -> 71.3 |
| coffee arabica | 4.49 | 1.70 | BR 7.82 -> 5.04 |
| cocoa | 8.15 | 1.04 | CI 9.59 -> 1.61 |
| cotton | 0 | 3.83 | US 0 -> 7.37 |
| mango, pineapple | 0, 0 | 3.45, 4.70 | |
| cabbage, bell pepper | 0, 0 | 12.7, 8.59 | |
| blueberry, raspberry | 97.4, 33.9 (legacy) | 1.56, 8.17 | |

Over the 547 tool-crop and country values with an old value above 0, the median ratio new/old is 1.0 (226 within x2, 171
below half, 150 above double); 184 values change from 0. Full table: `Literature/atlas_6b_step1/review_atlas_values.csv`
(770 values, confirmed by FC). `default_pesticides.csv` keeps 9 legacy rows (castor beans, flax, guar, hemp, mulberry,
pomegranate GLO 0; cranberry 97.4 kg/ha); coconut, mint and sweet corn keep WFLDB 2017 (no atlas crop).

The default only sets the pesticide packaging (`models/packmodel.py`). Regression (`scripts/compare_regression.py`):
apple_FR and wheat_IT unchanged (total from the template); rice_IN 1500 -> 645 g/ha, `wfldb_packaging_liquid`
3.000 -> 1.290 and `ecoinvent_packaging_liquid` 4.500 -> 1.935 kg/ha.

Open: the preprint is under review (check the published version and the Zenodo data); the atlas maize and cabbage
include forage types; flax, mint, mulberry and pomegranate are only in aggregated atlas crops.

## 37. Data never used by the model (decision L49, 2026-10-26)

Analysis of 2026-10-21: every module-level table of `defaultTables.py` and of the `defaultMatrix*.py` modules wrapped in
an access tracker, then every default of `DEFAULTS_VALUES_GENERATORS` computed for the 67 crops and 39 countries
(scripts in the git-ignored `Literature/unused_data_check/`).

Removed (no code change, results unchanged): the five P parameters of `model_parameters.csv` (`p_gw_arable` 0.07,
`p_gw_grassland` 0.06, `p_ro_arable` 0.175, `p_ro_grassland_intensive` 0.25, `p_ro_grassland_extensive` 0.15 kg P/ha
and year), duplicates of `p_landuse_classes.csv`, the only table read by `models/pmodel.py`.

Files of `data/` read only outside the model: `elementary_flow_alignment.csv`, `intermediate_exchange_alignment.csv`
and `fertiliser_product_basis.csv` (checks and tests, for the ecoSpold writer); `pfister2014_blue_water_watershed.csv`
and the `mialyk2024_*.csv` tables (cross-check, L44); `faostat_manure_n_applied_world.csv` (built and tested, not read
since L42); the inputs of the build scripts (`fao_tcf_seed_rates.csv`, `ifastat_country_mapping.csv`,
`ifastat_product_type_mapping.csv`, `ipcc2019_m49_region_mapping.csv`, `pfister2014_country_mapping.csv`,
`soil_fumigant_active_ingredients.csv`). `ecoinvent_flows_md312.csv`, read by nothing, removed (FC does not need it; the flooded-crop land flow UUIDs are in
`docs/java_changes_pending.md`).

Open, because they need code changes:

| Item | Entries | Read by the model |
|---|---|---|
| soil constants in `model_parameters.csv` (`soil_volume_m3` 5000, `bulk_density_kg_m3` 1300, `soil_cn_ratio` 11, `norg_ntot_ratio` 0.85) | 4 | 0 (same values hardcoded in `defaultGeneration.py`) |
| `defaultMatrixNUptake.py` | 215 | 3 (mulberry CN, IN, GLO = 400) |
| `defaultMatrixTotalManure.py`, liquid and solid | 191 each | 25 each (all GLO = 0) |
| `defaultMatrixTotalMineralFert.py` | 191 | 25 (all GLO = 0) |
| `_LEGACY_EVAPO` (`defaultTables.py`) | 1024 | 9 (flax, hemp, mint, mulberry) |
| WFLDB 2017 total pesticides (L43) | 158 | 28 reach the final table |

Unused code: `NotFoundGenerator`, `ConvertRatioToValueDefaultGenerator` and `OneRatioToValueConvertor` in
`defaultGeneration.py`; the package `src/agritool/` (only `tests/test_agritool.py`).

Files of `data/external_data/` not read by any script: `Inputs_FertilizersProduct_E_All_Data_(Normalized).zip` and
`SMMenegat2022.xlsx` (rejected in L45), `spam2020V0r1_global_physical_area.zip` (rejected in L48),
`national_wf_175_crops_annual_1990_2019.csv` (L44 uses the 2010-2019 average), `ER_updated_scope_irrigation_activities_and_geos.xlsx`
(consulted by hand in L44), the FAOSTAT QCL metadata files (`Production_Crops_Livestock_E_AreaCodes.csv`, `_Elements`,
`_Flags`, `_ItemCodes`), `WSMix Implementation in betav2.xlsx` (regional water supply mixes: water withdrawal and tap water
treatment technologies adapted to local conditions, tap water transport losses and average transport distance per
country) and `Mialyk_WaterFootprints.pdf` (description of the Mialyk et al. 2024 water footprint data).


## 38. Default orchard lifetime from ecoinvent 3.12 (decision L50, 2026-10-26)

Before: `orchard_lifetime` = 20 years for every crop, 3 for sugarcane (legacy, undocumented, provisional). It divides
the plantings of the amortised crops (seedlings and trees per year, rooting up of the trees), the perennial land
transformation (10000 m2 / lifetime) and the greenhouse.

Now: per crop and country from the ecoinvent 3.12 undefined release (`ecoinvent312_orchard_lifetime.csv`, lifetime =
occupation / transformation of each dataset; `orchard_lifetime_crop_mapping.csv`), or set by FC.

| Crop | Before | Now |
|---|---|---|
| almond, apricot, banana, coffee arabica and robusta, lemon, lime, mango, olive, orange processing, palm, peach, tea | 20 | 20 (WFLDB datasets; mango, palm MY/CO from their formulas) |
| apple, pear | 20 | 20; CH 15 |
| grape | 20 | GLO 25 (FC), CH 25, IN 20 |
| mandarin | 20 | 20; ZA 25 |
| orange fresh | 20 | 20; ZA 33 |
| cocoa | 20 | 50 |
| coconut | 20 | 60 |
| asparagus green and white | 20 | 9 |
| cashew | 20 | 25 (FC) |
| blueberry / cranberry / raspberry / pineapple | 20 | 25 / 20 / 8 / 2 (FC) |
| sugarcane | 3 | 5 (FC; ecoinvent GLO comment, Macedo et al. 2004) |
| mulberry, pomegranate | 20 | 20 (ecoinvent datasets made with this tool; legacy) |
| all other crops | 20 | 20 (`orchard_lifetime_other_crops`, legacy; greenhouse only) |

Default plantings per ha planted (L47 rate per ha and year x lifetime), before -> now: cocoa 140 -> 349, coconut GLO
666 -> 1997 (ID, PH 739 -> 2216; IN 175 -> 524), grape GLO 4490 -> 5612, CH 5600 -> 6999, apple and pear CH 2667 -> 2000,
mandarin ZA 32,088 -> 40,110, orange fresh ZA 288 -> 476, cashew 128 -> 159, asparagus 71,236 -> 32,056 seedlings. The
yearly planting is unchanged; it now matches the ecoinvent transformation per planting (cocoa CI 349 against 350).

Regression cases: no change (apple_FR gives 25 years in the template; rice_IN and wheat_IT are annual).

## 39. Greenhouse and plastic tunnel per m2 and year (decision L51, 2026-10-26)

Template fields `greenhouse_glass_roof`, `greenhouse_plastic_roof`, `greenhouse_plastic_tunnel`: m2 of infrastructure
measured on the soil, per ha. The ecoinvent 3.12 products 'greenhouse, glass walls and roof', 'greenhouse, plastic walls
and roof' (m2*year) and 'plastic tunnel' (m2) stand for 1 m2 used over 1 year; the construction is amortised inside.

| Field | Before (per ha and crop cycle) | Now |
|---|---|---|
| `greenhouse_glass_roof`, `greenhouse_plastic_roof` | m2 / orchard lifetime | m2 / crop cycles per year |
| `greenhouse_plastic_tunnel` | m2 / 25 / orchard lifetime | m2 / crop cycles per year |

Example, 1 ha fully covered, 1 crop cycle per year, former default lifetime 20 years: glass or plastic greenhouse 500 ->
10,000 m2*year (x 20); plastic tunnel 20 -> 10,000 m2 (x 500). The new amount equals the land occupation, as in the
ecoinvent tomato and strawberry greenhouse and tunnel datasets.

`orchard_lifetime_other_crops` (20 years, legacy) removed from `model_parameters.csv`: the orchard lifetime is read only
for the crops of `orchard_lifetime_crop_mapping.csv` (L50).

Regression cases: no change (no greenhouse in apple_FR, rice_IN, wheat_IT).

Reference for the check: the ecoinvent 3.12 greenhouse and tunnel crop datasets, where the greenhouse or tunnel amount
equals the land occupation (tomato, fresh grade, in heated greenhouse NL and GLO and in unheated greenhouse ES and GLO;
strawberry in heated and unheated greenhouse CH and GLO; strawberry, open field, macro tunnel ES, US and GLO).

Known limits:

- Unit of the tunnel. The ecoinvent product 'plastic tunnel' is declared in m2 but means m2*year (1 m2 used over 1
  year). The model needs no conversion, but a reader who sees only "m2" could reintroduce a division by a lifetime;
  the code comment in `outputMapping.py` says so.
- Years of use. The ecoinvent datasets use the actual years of use of the crop cycle; 1 / `crop_cycle_per_year` is an
  approximation that is exact when the cycles of the year have the same length, the usual case of the templates. A
  cycle duration would be needed only for greenhouse rotations with very different cycles. The land occupation uses
  the same rule, so greenhouse and occupation stay aligned.
- Fixed lifetimes. The annualised ecoinvent datasets contain a lifetime of the structure and of the film that the model
  cannot change. For now this keeps the tool equal to ecoinvent. Distinguishing e.g. a single-use film from a
  three-year film, or assigning the film only to the covered cycle of a mixed rotation, would need the film as a
  separate material input. Not planned.

## 40. Soil constants from `model_parameters.csv`, unused code removed (decision L52, 2026-10-26)

Code part of the clean-up of section 37. The defaults of four inputs of the SQCB nitrate model are now read from
`model_parameters.csv` instead of being written in `defaultGeneration.py`:

| Input | Parameter | Value |
|---|---|---|
| `considered_soil_volume` | `soil_volume_m3` | 5000 m3/ha |
| `bulk_density_of_soil` | `bulk_density_kg_m3` | 1300 kg/m3 |
| `c_per_n_ratio` | `soil_cn_ratio` | 11 |
| `norg_per_ntotal_ratio` | `norg_ntot_ratio` | 0.85 |

A value given in the template is still used. Removed: `NotFoundGenerator`, `ConvertRatioToValueDefaultGenerator` and
`OneRatioToValueConvertor`, never called. The package `src/agritool/` is kept as a reference (FC).

Regression cases: no change.

## 41. IFASTAT time factor of the IFA rates, upper bound of the region rates (decision L53, 2026-10-26)

Side item of L37 (section 26): the region rate of a crop missing in a country gave high values where the crop is
marginal (wheat TH 202 / 234 / 127 kg N / P2O5 / K2O per ha). The cause was mostly the time factor, the FAOSTAT RFN use
per area of cropland 2021-2023 / FUBC year, whose series have breaks:

| Country, nutrient | FAOSTAT RFN | IFASTAT | Remark |
|---|---|---|---|
| TH P2O5 | 1.87 | 0.75 | FAOSTAT 13 kg/ha in 2021, 31 and 36 in 2022-2023, 15.5 in 2024 |
| TH K2O | 1.73 | 0.86 | same peak |
| PH P2O5 | 2.57 | 1.16 | 2023 almost twice 2022, 2024 = 2023 |
| CS P2O5 | 1.74 | 1.08 | |
| ID P2O5 | 0.44 | 0.90 | |
| IT P2O5 | 0.58 | 0.95 | |
| CH P2O5 | 0.54 | 1.10 | region rates only |

New (FC decisions 2026-10-26):

- Time factor = IFASTAT consumption of the country, summed over the products, mean 2021-2023 / mean over the base
  years of L35 (`ifastat_fertiliser_time_factor.csv`, `scripts/build_ifastat_time_factor.py`, export of 2026-10-19).
  Only the ratios are stored (IFASTAT values reserved for IFA members, as for L45). It replaces
  `faostat_fertiliser_use_country.csv` for the FUBC 9 rates and the region rates; the own rates of the earlier
  reports (CH, CI, CO, CR, EC, KE, LK) stay without time scaling.
- A region rate (median of the region countries x factor of the country) is at most the highest rate of these
  countries, each brought to 2021-2023 with its own factor. The FUBC 9 countries are mapped to IFASTAT by
  `ifastat_fubc_country_mapping.csv` (71 rows, by name, signed by FC 2026-10-26). Bolivia (not a country of the export) and Burkina Faso (no
  value before 2020) have no factor and count unscaled.

Effect on the IFA table (6155 values of crop, country and nutrient): median ratio new / old 1.00, 5-95 % 0.63-1.29.
22 of the 117 factors of the tool countries differ by more than 30 %. The bound applies to 77 values, mostly by a
few percent (palm AR 166 -> 142 kg N/ha; sugar beet CI and ZA from Egypt and Morocco, up to 318 -> 237 kg N/ha).

| Crop, country | Before (kg N / P2O5 / K2O per ha) | After |
|---|---|---|
| wheat TH (region) | 202 / 234 / 127 | 127 / 94 / 63 |
| tea TH (region) | 533 / 215 / 206 | 336 / 86 / 103 |
| soybean PH (region) | 21 / 118 / 37 | 20 / 53 / 26 |
| rice TH (own) | 128 / 37 / 30 | 81 / 15 / 15 |
| rice PH (own) | 82 / 51 / 21 | 75 / 23 / 14 |
| palm ID (own) | 103 / 22 / 135 | 97 / 44 / 129 |
| wheat FR (own) | 149 / 15 / 14 | 140 / 13 / 11 |
| rice IN (own) | 153 / 59 / 17 | 152 / 58 / 17 |

Rejected: the median of the region countries each with its own factor (1354 of 1359 region values change, and the
FAOSTAT break of JP P2O5 74 -> 7 kg/ha in 2021 would enter).

Limit still open: the region median of a marginal crop comes from the countries where the crop is intensive (tea TH
336 kg N/ha from CN and JP).

Regression cases: no change (the cases give the mineral fertilisers in the template).

## 42. NH3 of urea and AS on flooded rice (decision L54, 2026-10-26)

Open point of L38 (section 27). EMEP/EEA 2023 Table 3-2 does not cover rice paddies: Annex 1 (pp. 34-35) says that
rice was not included in the 2023 analysis and keeps the text of the 2019 Guidebook, where an EF of 22 % for urea on
rice paddies is proposed by Yan et al. (2003) and the same EF is used for AS.

New: on the flooded crops of `crop_types.csv` (rice only), urea and AS take 22 % of the N applied as NH3-N, i.e.
0.22 x 17/14 = 0.2675 kg NH3 per kg N, for both pH classes (`emep2023_flooded_rice_nh3.csv`). The other fertiliser
types, and all types on the other crops, keep Table 3-2. FC choices (2026-10-26): apply the value; read it as NH3-N
(Yan et al. 2003 was not accessible, so the unit is not checked); all countries; only urea and AS.

| kg NH3 per kg N | Table 3-2 (normal / high pH) | Flooded rice |
|---|---|---|
| Urea | 0.195 / 0.206 | 0.2675 |
| AS | 0.084 / 0.187 | 0.2675 |

With the default N fertiliser mix and pH share of the countries, the mean NH3 factor of rice changes by x1.00 (FI,
no urea or AS) to x1.54 (PH), median about x1.3.

Regression, rice_IN (120 kg N urea):

| Key | Before | After |
|---|---|---|
| `ammonia_total` | 33.331 | 41.371 |
| `N2o_air` | 1.8362 | 1.8975 |
| `Nox_as_n2o_air` | 5.7177 | 5.4533 |
| `nitrate_to_groundwater` | 134.35 | 118.82 |

NOx and nitrate decrease because they are computed on the N left after the NH3 loss. apple_FR and wheat_IT: no change.

Limit: EMEP notes (Hayashi et al. 2006, 2008) that the high losses of paddy fields may reflect high temperatures and
apply less to temperate regions; the tool has no climate classes since L38, so the value applies everywhere.

## 43. Legacy crop x country matrices removed (decision L55, 2026-10-27)

Open point of section 37. Of the legacy matrices of N uptake, liquid and solid manure, mineral N and irrigation water
consumption, only 12 values were still read; they were hardcoded in the code. No value changes in this step.

| Legacy table | Values | Read | Now |
|---|---|---|---|
| `defaultMatrixNUptake.py` | 215 | 3: mulberry CN, IN, GLO = 400 kg N/ha | `data/legacy_n_uptake.csv` |
| `_LEGACY_EVAPO_TRANSPI_PER_CROP_PER_COUNTRY` | 1024 | 9: flax, hemp, mint, mulberry | `data/legacy_irrigation_water_consumption.csv` |
| `defaultMatrixTotalManure.py`, liquid and solid | 191 each | GLO = 0 only | explicit 0 in `ManureDefaultGenerator` |
| `defaultMatrixTotalMineralFert.py` | 191 | GLO = 0 only | explicit 0 in `MineralNitrogenDefaultGenerator` |

Irrigation water consumption kept, m3 per t of main product (legacy, undocumented, provisional):

| Crop | Values |
|---|---|
| flax | CN 229.87, FR 7.8, GLO 229.87 |
| hemp | CN 51.73, GLO 51.73 |
| mint | GLO 0 |
| mulberry | CN 300, IN 164.74, GLO 300 |

The default mineral N and the default manure are 0 for the crops without level 1 coefficients where IFA gives no rate,
or where the crop has no default yield as reference for the level 2 factor (guar, mulberry, pomegranate). This is the
result the legacy matrices gave (GLO cell 0), now written as a rule.

Check: every default of `DEFAULTS_VALUES_GENERATORS` for the 67 crops x 39 countries, with the default yield and with a
yield of 1000 kg, computed on `main` and on the branch: 689 832 values, no difference. Snapshots unchanged.

Open:

- sourced values for the 12 legacy values; mint GLO 0 is implausible (separate branch);
- 0 default mineral N and 0 default manure in 428 crop-country pairs: turmeric, ginger, flax, hemp, mulberry, guar and
  pomegranate in all 39 countries, mint and coriander in 38, cassava 16, cotton, chick pea and lentil 15, grape and
  sesame 4, ten crops in one country (mostly AU).

## 44. Sources for the remaining legacy values (decision L56, 2026-10-27)

Follow-up of section 43. The 12 legacy values moved to `data/` in L55, now with a source where one fits the basis of
the default yield.

Irrigation water consumption, m3 per t of main product:

| Crop | Before (legacy) | Now | Source |
|---|---|---|---|
| mint | GLO 0 | AR 101.3, MX 185.2, MA 154.8, GLO 150.9 | Mialyk et al. (2024), item 748, 2010-2019 |
| hemp | CN 51.73, GLO 51.73 | 17 countries, e.g. CN 0.5, FR 0, ES 357.8; GLO 3.86 | Mialyk et al. (2024), item 777, 2010-2019 |
| mulberry | IN 164.74, CN 300, GLO 300 | IN 164.73, GLO 164.73 | ecoinvent 3.12 'mulberry production, IN', irrigation (interview data) x 0.5 |
| flax | CN 229.87, FR 7.8, GLO 229.87 | unchanged (legacy) | no source on the basis of the default yield |

Not used:

- Pfister & Bayer (2014) 'flax' and 'hemp': their world production of 2000 (341 kt and 29 kt) is 1/2.4 and 1/3.9 of
  FAOSTAT 771 and 777 (824 kt and 113 kt), so they are per t of another product.
- Mialyk item 773 'Flax, processed but not spun': not the item of the default yield.
- The WFLDB datasets 'mint production' (US, IN; Fuchs et al. 2000) as a source: one literature value for the US, the
  IN dataset a proxy of it. They are the check: about 95 m3/t to air and 200-210 m3/t irrigation; the new default
  withdrawal for mint US is 242 m3/t at 1 t/ha.

N uptake of mulberry: kept at 400 kg N/ha (legacy). Published range: recommended doses for irrigated mulberry 168 kg
N/ha and year (CSR&TI Berhampore, Central Silk Board) and 350 kg N/ha and year (Dandin et al. 2003, South India); N
removed with the leaves 52-484 kg N/ha and year in Indian trials. Mulberry has no default yield and no leaf N content
with a source, so the uptake cannot be computed as for the other crops.

Changed defaults (67 crops x 39 countries): only the irrigation water of hemp, mint and mulberry (585 values), e.g.
withdrawal at 1 t/ha mint IN 0 -> 327 m3, hemp FR 69 -> 0 m3, hemp ES 68 -> 472 m3, mulberry CN 640 -> 351 m3.
Snapshots unchanged.

Limit: Mialyk is below the Pfister range for 74 % of the production (L44), so the hemp and mint values are probably on
the low side compared with the other crops.

## 45. Default mineral N without an IFA rate (decision L57, 2026-10-27)

Since L55 the crops without WFLDB level 1 coefficients had 0 kg mineral N and no manure where IFA gives no N rate for
the country: 428 crop-country pairs. New rule per crop (column `mineral_n_without_ifa_rate` of
`n_uptake_other_crop_parameters.csv`):

| Rule | Crops | Mineral N |
|---|---|---|
| `ifa_crop_median` | 19 crops with IFA rates in other countries | median of IFA rate / default yield over the countries with a rate, x yield |
| `n_uptake` | flax, hemp, ginger, turmeric, coriander, mint, guar, pomegranate | 0.8 x N uptake (WFLDB L1, N uptake of L41) |
| none | mulberry | 0 (legacy N uptake) |

The default manure follows the mineral N (L40). Examples at the default yield, kg N/ha (before 0):

| Crop | Country | Rule | Mineral N |
|---|---|---|---|
| cotton | ES | crop median | 105 |
| chick pea | AU | crop median | 38 |
| lentil | CN | crop median | 40 |
| cassava | CI / KE | crop median | 55 / 134 |
| bell pepper | AU | crop median | 122 |
| flax | FR | N uptake | 123 |
| hemp | FR | N uptake | 74 |
| ginger | IN | N uptake | 117 |
| mint | MX | N uptake | 114 |
| coriander | IN | N uptake | 16 |

Guar and pomegranate have no default yield: 0 at the default, 0.8 x N uptake with the yield of the template (guar IN at
1 t/ha: 13 kg N). Still 0: mulberry; chick pea and lentil FR, IT (IFA pulses rate 0).

Changed defaults (67 crops x 39 countries, default yield and 1000 kg): 4456 of 689 832 values (mineral N, manure,
fertiliser mixes of 24 crops; P2O5 and K2O of mint, level 1 minus the new default manure). Snapshots unchanged.

Limits: the L1 split is below the IFA rates for herbs (coriander IL x12), so coriander is probably low; the crop median
scales with the yield, so high default yields give high N (cassava GH 233, coriander KE 217 and MX 237, ginger and
turmeric US 327 kg N/ha; the coriander yields of FAOSTAT 711 in KE and MX, 13-15 t/ha, are to be checked).

## 46. Erosion C and P factors from Panagos, Borrelli and AH 537 (decision L59, 2026-10-30)

Eroded soil = R x K x LS x C_crop x C_tillage x P (`erosionmodel.py`). C_crop, C_tillage and P now come from `data/`:

| Factor | Source | Mapping (signed by FC) |
|---|---|---|
| C_crop | Panagos et al. (2015a) Table 1; Borrelli et al. (2017) Supplementary Table 2 and Data 1 | `erosion_crop_c_factor_mapping.csv` |
| C_tillage | Panagos et al. (2015a) Eq. 4a: conventional 1, conservation/ridge 0.35, no till 0.25 | `erosion_tillage_mapping.csv` |
| P | USDA Agriculture Handbook 537, Tables 13-15, by slope class | `erosion_practice_mapping.csv` |

Default C_crop of the 67 crops: 62 changed (22 up, 40 down), 5 unchanged (chick pea, ginger, soybean, sunflower,
turmeric). Largest changes: grape 0.15 -> 0.35, tree crops and citrus 0.10 -> 0.15, flax 0.18 -> 0.28; hemp 0.45 -> 0.15,
mint 0.47 -> 0.15, pineapple 0.48 -> 0.15, mulberry 0.50 -> 0.15, sugarcane 0.40 -> 0.15, tomato 0.47 -> 0.25,
strawberry 0.47 -> 0.20.

Tillage factors changed: spring plow 0.9 -> 1, mulch tillage 0.6 -> 0.35, zone tillage 0.25 -> 0.35. P, at the default
slope of 3 %: contour farming 0.5 (unchanged), strip cropping on the contour 0.25 -> 0.38 (system B), cross slope 0.75
-> 1, strip cropping cross slope 0.37 -> 1; new practice terraces 0.5.

Regression cases (tillage and practice give 1 in all three; eroded soil x new C / old C):

| Case | C_crop | P to surface water by erosion, kg P/ha |
|---|---|---|
| wheat_IT | 0.22 -> 0.20 | 0.2173 -> 0.1976 |
| rice_IN | 0.17 -> 0.15 | 0.2812 -> 0.2481 |
| apple_FR | 0.10 -> 0.15 | 0.0503 -> 0.0755 |

The heavy metals to surface water change in the same ratio for the erosion part; the heavy metals to soil change by
-4 % to +7 %, except rice_IN Ni and Pb (+12 % and +15 % to soil; +22 % and +61 % of the balance minus uptake, whose values are small).

## 47. Rainfall erosivity R from GloREDa (decision L60, 2026-10-30)

R (MJ mm/(ha h yr)) per crop and country from the GloREDa monthly maps, averaged over the SPAM 2020 V2r2 physical area
of the crop (`gloreda2023_rainfall_erosivity.csv`), instead of the LANCA equation of the climate zone (default zone
"warm summer dry warm" with the template precipitation). Country values over all crops against the median of the
GloREDa stations: FR 795 / 547, IT 1322 / 1447, DE 606 / 452, ES 562 / 849, IN 4207 / 3780, US 1940 / 1716, CN 3094 /
1859, BR 6183 / 6011; 12 tool countries have no station (CI, EC, GH, ID, LK, MA, PE, PH, TH, UA, VN, CS).

| Case | R LANCA -> GloREDa | Eroded soil, t/(ha yr) | P to surface water by erosion, kg P/ha |
|---|---|---|---|
| wheat_IT | 307 -> 1211 | 2.79 | 0.198 -> 0.780 |
| rice_IN | 5146 -> 5444 | 1.78 | 0.248 -> 0.262 |
| apple_FR | 128 -> 807 | 1.35 | 0.075 -> 0.477 |

The heavy metals to surface water rise by x2.6 to x6.3 (wheat_IT, apple_FR) and x1.06 (rice_IN); the heavy metals to
soil fall. In wheat_IT the balances of Pb, Ni and Cr become negative (minus uptake: Pb -0.0024, Ni -0.0043, Cr -0.00008
kg/ha): the metal removed with 2.8 t of eroded soil exceeds the inputs. They are kept negative (SALCA, FC option a).

## 48. Annual precipitation from TerraClimate (decision L61, 2026-11-02)

Default `average_annual_precipitation` (mm/yr) per crop and country from the TerraClimate monthly climatology
1991-2020, averaged over the SPAM 2020 V2r2 physical area of the crop (`terraclimate1991_2020_climate.csv`), instead of
the WFLDB 2017 value of the whole country. Only the SQCB nitrate leaching reads it. Median ratio TerraClimate (all
crops) / WFLDB over the 39 countries 0.95; largest differences: NZ 0.48, PE 0.60, CH 0.65, CL 1.73, IL 1.61, KE 1.46,
AR 1.47, CN 1.40.

The three regression cases give the precipitation in the template, so the snapshots do not change. Effect on the
default, with the inputs of a case and the country changed and the precipitation left to the default (NO3 to ground
and surface water, kg NO3/ha):

| Case inputs | Country | Precipitation WFLDB -> TerraClimate, mm | NO3 old -> new | Ratio |
|---|---|---|---|---|
| wheat_IT | IT | 930 -> 666 | 121.1 -> 108.0 | 0.89 |
| wheat_IT | FR | 839 -> 787 | 129.5 -> 126.1 | 0.97 |
| wheat_IT | CH | 1646 -> 1112 | 232.2 -> 181.1 | 0.78 |
| wheat_IT | CL | 631 -> 1304 | 140.5 -> 210.5 | 1.50 |
| wheat_IT | NZ | 1791 -> 811 | 218.7 -> 140.0 | 0.64 |
| wheat_IT | PE | 1513 -> 756 | 177.7 -> 126.3 | 0.71 |
| rice_IN | IN | 1072 -> 1375 | 118.1 -> 126.1 | 1.07 |
| rice_IN | CN | 575 -> 1010 | 211.0 -> 240.9 | 1.14 |
| apple_FR | FR | 839 -> 784 | 153.2 -> 150.1 | 0.98 |
| apple_FR | PE | 1513 -> 118 | 191.1 -> 112.5 | 0.59 |

## 49. Support-practice factor P of the EU from Panagos et al. (2015b) (decision L62, 2026-11-02)

New default input `support_practice_factor`: P of the support practices (contouring, stone walls, grass margins) of the
crop in the country, from the ESDAC map of Panagos et al. (2015b) averaged over the SPAM 2020 V2r2 physical area of the
crop (`panagos2015b_p_factor.csv`). The erosion model uses it for the practices without an AH 537 factor (`unknown`,
`no_practice`, `cross_slope`, `strip_cropping_cross_slope`), which gave P = 1 before; outside the EU it is 1.

Country values (all crops) against Table 6 of the paper (mean over the whole country):

| Country | P, tool | P, Table 6 | Difference | Range over the 67 crops |
|---|---|---|---|---|
| BE | 0.9260 | 0.9465 | -2.2 % | 0.856 - 0.999 |
| DE | 0.9737 | 0.9782 | -0.5 % | 0.962 - 0.985 |
| ES | 0.9292 | 0.9293 | 0.0 % | 0.903 - 0.996 |
| FI | 0.9840 | 0.9942 | -1.0 % | 0.940 - 0.987 |
| FR | 0.9504 | 0.9627 | -1.3 % | 0.935 - 0.980 |
| HU | 0.9801 | 0.9840 | -0.4 % | 0.962 - 0.983 |
| IT | 0.9249 | 0.9519 | -2.8 % | 0.874 - 0.956 |
| NL | 0.9508 | 0.9561 | -0.6 % | 0.880 - 0.999 |
| PL | 0.9630 | 0.9781 | -1.5 % | 0.937 - 0.982 |

CH, CS, RU, TR and UA reach the map only with SPAM cells across the EU border (coverage 0.09, 0.08 and under 0.01):
no value, P = 1.

Regression snapshots: eroded soil, P to surface water by erosion and heavy metals to surface water of wheat_IT x 0.930
(`no_practice`, P of wheat in IT) and apple_FR x 0.951 (`unknown`, P of apple in FR); the heavy-metal balances to soil
rise by the metal no longer removed with the soil (wheat_IT Cr soil minus uptake from -0.00008 to +0.00145 kg/ha,
Ni and Pb still negative). rice_IN unchanged (IN outside the EU).

## 50. Soil properties and erodibility K from HWSD v2.0 (decision L63, 2026-11-02)

Default `clay_content` (topsoil 0-20 cm), `organic_carbon_content` (0-50 cm, the soil volume of the nitrate model),
`soil_with_ph_under_or_7` (share of the soil units with pH in water <= 7) and `soil_erodibility_factor` (K of LANCA,
Bos et al. 2016, Eq. 7, very fine sand = 0) per crop and country from the Harmonized World Soil Database v2.0,
averaged over the SPAM 2020 V2r2 physical area of the crop (`hwsd2_soil.csv`), instead of the WFLDB 2017 country
values. Medians over the 39 countries (all crops, HWSD / WFLDB): clay 0.70, organic carbon 1.08, K 0.72 (K of Renard
et al. 1997 Eq. 3-5, built as a cross-check: 1.10).

Regression cases (crop row of the country):

| Case | Clay WFLDB -> HWSD | OC WFLDB -> HWSD | pH <= 7 | K WFLDB -> HWSD | Eroded soil | NO3 |
|---|---|---|---|---|---|---|
| wheat_IT | 30.1 -> 25.6 % | 1.10 -> 1.27 % | 0.80 -> 0.77 | 0.0346 -> 0.0227 | x 0.656 | x 1.129 |
| rice_IN | 34.7 -> 27.7 % | 0.88 -> 1.11 % | 0.50 -> 0.85 | 0.0285 -> 0.0192 | x 0.673 | x 1.366 |
| apple_FR | 30.4 -> 20.7 % | 1.42 -> 1.56 % | 0.80 -> 0.77 | 0.0335 -> 0.0247 | x 0.737 | x 1.202 |

P to surface water by erosion and heavy metals to surface water follow the eroded soil; the heavy-metal balances to
soil rise by the metal no longer removed with the soil. N2O rises with the leached nitrate (indirect EF5: wheat_IT
x 1.008, rice_IN x 1.061, apple_FR x 1.033); NH3 changes by less than 1 % with the pH share (rice_IN unchanged: urea on
flooded rice takes the paddy factor for both pH classes, L54).

## 51. N2O factors of the IPCC 2019 Refinement by wet and dry climate (decision L64, 2026-11-05)

The N2O of the N model uses the factors of the IPCC 2019 Refinement Vol. 4 Tables 11.1 and 11.3 (Updated), transcribed
with their uncertainty ranges and footnotes in `ipcc2019_n2o_emission_factors.csv` (checked against the PDF text: all 11
values and ranges equal), instead of the aggregated IPCC 2006 factors of `model_parameters.csv`:

| Factor | IPCC 2006 (before) | IPCC 2019 (now) | Uncertainty range | Table, page |
|---|---|---|---|---|
| EF1, mineral fertiliser N | 0.010 | wet 0.016, dry 0.005 | 0.013-0.019; 0.000-0.011 | 11.1, p. 11.13 |
| EF1, manure, other organic fertilisers, crop residues, N_som | 0.010 | wet 0.006, dry 0.005 | 0.001-0.011; 0.000-0.011 | 11.1, p. 11.13 |
| EF1FR, flooded rice | 0.003 | 0.004 (aggregated) | 0.000-0.029 | 11.1, p. 11.13 |
| EF4, on NH3-N + NOx-N of the tool | 0.010 | wet 0.014, dry 0.005 | 0.011-0.017; 0.000-0.011 | 11.3, p. 11.26 |
| EF5, on leached NO3-N | 0.0075 | 0.011 | 0.000-0.020 | 11.3, p. 11.26 |

Recorded but not read: aggregated EF1 and EF4 0.010 (0.002-0.018); EF1FR continuous flooding 0.003 (0.000-0.010) and
single and multiple drainage 0.005 (0.000-0.016), to be used once the template asks the water regime.

### Wet and dry climate

Rule of Vol. 4 Annex 3A.5 Figure 3A.5.2 (p. 3.48) and of the notes of Tables 11.1 and 11.3: a cell is tropical when the
mean annual temperature is above 18 degC and it has at most 7 frost days per year; tropical cells are wet when the annual
precipitation exceeds 1000 mm, the other cells when precipitation / PET exceeds 1. Data: CRU TS 4.10 (run 2604091129),
1991-2020, 0.5 degree: annual sum of the monthly means of `pre`, of `pet` x days of the month and of `frs`; mean of the
monthly means of `tmp`. Each 1/12 degree cell of the SPAM grid takes the CRU cell of its centre; `wet_climate_share` is
the mean over the SPAM 2020 V2r2 physical area of the crop in the country (coverage at least 0.969, coconut PH).

Wet share of all crops per tool country, chosen variant (CRU 1991-2020) and rejected variants (TerraClimate 1991-2020:
TerraClimate tmax, tmin, ppt and pet with the CRU frost days; CRU 1985-2015, the period of Figure 3A.5.1; JRC 2010 map
`Climate_Zone.zip`, IPCC 2006 scheme on WorldClim 1950-2000: moist and wet classes wet, dry classes dry, tropical montane
by the 1000 mm rule on TerraClimate precipitation):

| Country | CRU 1991-2020 | TerraClimate 1991-2020 | CRU 1985-2015 | JRC 2010 | Country | CRU 1991-2020 | TerraClimate 1991-2020 | CRU 1985-2015 | JRC 2010 |
|---|---|---|---|---|---|---|---|---|---|
| AR | 0.05 | 0.04 | 0.06 | 0.07 | IL | 0.00 | 0.00 | 0.00 | 0.00 |
| AU | 0.01 | 0.02 | 0.01 | 0.02 | IN | 0.42 | 0.50 | 0.41 | 0.42 |
| BE | 1.00 | 1.00 | 1.00 | 1.00 | IT | 0.27 | 0.15 | 0.30 | 0.30 |
| BR | 0.93 | 0.92 | 0.94 | 0.94 | KE | 0.53 | 0.41 | 0.45 | 0.45 |
| CA | 0.13 | 0.16 | 0.13 | 0.24 | LK | 1.00 | 1.00 | 1.00 | 1.00 |
| CH | 1.00 | 1.00 | 1.00 | 1.00 | MA | 0.00 | 0.00 | 0.00 | 0.01 |
| CI | 1.00 | 0.90 | 1.00 | 1.00 | MX | 0.35 | 0.32 | 0.35 | 0.35 |
| CL | 0.44 | 0.55 | 0.44 | 0.68 | NL | 1.00 | 1.00 | 1.00 | 1.00 |
| CN | 0.41 | 0.35 | 0.41 | 0.39 | NZ | 0.74 | 0.29 | 0.66 | 0.62 |
| CO | 0.99 | 0.97 | 0.99 | 0.96 | PE | 0.30 | 0.32 | 0.29 | 0.44 |
| CR | 1.00 | 1.00 | 1.00 | 1.00 | PH | 1.00 | 1.00 | 1.00 | 1.00 |
| CS | 0.03 | 0.03 | 0.03 | 0.10 | PL | 0.10 | 0.10 | 0.12 | 0.40 |
| DE | 0.53 | 0.62 | 0.60 | 0.77 | RU | 0.06 | 0.04 | 0.06 | 0.31 |
| EC | 0.73 | 0.70 | 0.72 | 0.69 | TH | 1.00 | 0.92 | 1.00 | 0.99 |
| ES | 0.05 | 0.05 | 0.05 | 0.09 | TR | 0.01 | 0.01 | 0.01 | 0.06 |
| FI | 1.00 | 1.00 | 1.00 | 1.00 | UA | 0.01 | 0.03 | 0.01 | 0.30 |
| FR | 0.41 | 0.36 | 0.49 | 0.78 | US | 0.35 | 0.41 | 0.27 | 0.56 |
| GH | 0.88 | 0.68 | 0.87 | 0.86 | VN | 1.00 | 1.00 | 1.00 | 0.99 |
| HU | 0.01 | 0.00 | 0.01 | 0.04 | ZA | 0.01 | 0.00 | 0.02 | 0.02 |
| ID | 1.00 | 1.00 | 1.00 | 1.00 | | | | | |

Check against the IPCC map in Europe (wet share of the cropland of all SPAM crops; United Kingdom, Ireland, Denmark,
Greece, Romania and Northern Italy, the regions Piemonte, Valle d'Aosta, Lombardia, Trentino-Alto Adige, Veneto,
Friuli-Venezia Giulia, Liguria and Emilia-Romagna, computed for this check only; expected class read by FC from Figure
3A.5.1):

| Area | Expected | CRU 1991-2020 | TerraClimate 1991-2020 | CRU 1985-2015 | JRC 2010 |
|---|---|---|---|---|---|
| United Kingdom | mostly wet | 0.86 | 0.73 | 0.86 | 0.85 |
| Ireland | mostly wet | 1.00 | 1.00 | 1.00 | 1.00 |
| Netherlands | mostly wet | 1.00 | 1.00 | 1.00 | 1.00 |
| Belgium | mostly wet | 1.00 | 1.00 | 1.00 | 1.00 |
| Denmark | mostly wet | 0.85 | 0.88 | 0.93 | 1.00 |
| Germany | mostly wet | 0.53 | 0.62 | 0.60 | 0.77 |
| France | mixed | 0.41 | 0.36 | 0.49 | 0.78 |
| Poland | mixed | 0.10 | 0.10 | 0.12 | 0.40 |
| Northern Italy | mixed | 0.67 | 0.35 | 0.71 | 0.60 |
| Italy | mostly dry | 0.27 | 0.15 | 0.30 | 0.30 |
| Spain | mostly dry | 0.05 | 0.05 | 0.05 | 0.09 |
| Greece | mostly dry | 0.01 | 0.02 | 0.01 | 0.09 |
| Hungary | mostly dry | 0.01 | 0.00 | 0.01 | 0.04 |
| Romania | mostly dry | 0.05 | 0.01 | 0.05 | 0.07 |
| Ukraine | mostly dry | 0.01 | 0.03 | 0.01 | 0.30 |

With CRU 1991-2020 the mostly wet and mostly dry groups match; France (0.41) and Northern Italy (0.67) are mixed; Poland
stays mostly dry (0.10) with all recent data (median P/PET of the cropland 0.80 with TerraClimate). The data set moves
the share more than the period (CRU against TerraClimate: Northern Italy 0.67 against 0.35, United Kingdom 0.86 against
0.73; CRU 1985-2015 against 1991-2020: 0 to +0.08). The gap to the JRC map (France 0.78, Poland 0.40, Ukraine 0.30)
comes from the map (older climate data and scheme), not from the period or the data set.

### Regression cases

| Case | Wet share | Effective EF1 mineral / other | Effective EF4 | N2O before | N2O after | Ratio | NO3 to groundwater | NO3 to surface water |
|---|---|---|---|---|---|---|---|---|
| wheat_IT | 0.138 | 0.0065 / 0.0051 | 0.0062 | 4.918 kg | 3.236 kg | x 0.658 | 90.591 -> 90.973 | 38.825 -> 38.989 |
| rice_IN | 0.722 | EF1FR 0.004 | 0.0115 | 2.013 kg | 2.637 kg | x 1.310 | 162.315 -> 161.808 | 0 |
| apple_FR | 0.457 | 0.0100 / 0.0055 | 0.0091 | 2.467 kg | 2.395 kg | x 0.971 | 157.342 -> 157.418 | 17.482 -> 17.491 |

N2O of the regression cases with the rejected variants (same factors): wheat_IT 3.111 kg (TerraClimate), 3.314 kg (CRU
1985-2015), 3.491 kg (JRC 2010); rice_IN 2.676, 2.637, 2.640 kg; apple_FR 2.313, 2.515, 2.967 kg. wheat_IT is mostly in
a dry climate (EF1 and EF4 about 0.006 instead of 0.01); rice_IN rises with EF1FR 0.004, EF4 0.0115 and EF5 0.011; in
apple_FR the lower EF1 of the other N inputs and EF4 almost offset EF5 0.011. The nitrate changes slightly because the
direct N2O-N is subtracted from the N supply of the SQCB model (Fix F3).

## 52. Pesticide emissions with OLCA-Pest (decision L65, 2026-11-06)

Before, the ecoSpold writer emitted 100 % of every active ingredient (`pestikg_*`) to soil, agricultural. Now the model
splits each active ingredient with the OLCA-Pest default fractions (Nemecek et al. 2022, primary distribution without
buffer zone) as in the OLCApest mapping tool (sheet 'calculation pathway' step 8, sheet OLCA CALC):

| Output key (kg) | Master Data 3.12 flow | Amount |
|---|---|---|
| `pestiair_<category>_<name>` | air, non-urban air or from high stacks | f_air x m |
| `pestisoil_<category>_<name>` | soil, agricultural | (f_soil + f_crop + f_off_field x agri) x m |
| `pestiforestry_<category>_<name>` | soil, forestry | f_off_field x forest x m |
| `pestiwater_<category>_<name>` | water, surface water | f_off_field x water x m |

`pesti_*` (g) and `pestikg_*` (kg) stay the applied amounts (product inputs). The scenario is the OLCA-Pest crop archetype
of the crop x the OLCA-Pest class of the active ingredient (`olca_pest_pesticide_class.csv`: Hrb-post 120, Fun 101,
Ins 90, Ac/Mi 12, Hrb-Avg 9, Hrb-pre 8, PGR 2; all 342 CAS numbers equal to sheet contextualized_Pest). Tree archetypes
have no Hrb-pre and Hrb-Avg scenarios: Hrb-post is used (17 active ingredients; for Oil-Bearing trees Hrb-post has
f_crop 0.228, for the other tree archetypes 0).

### Land shares

FAOSTAT Land Use (RL), element Area, year 2024 (2025 has Forest land only): agri, forest and water = Agricultural land,
Forest land and Inland waters / Country area (missing Inland waters 0); delta = agri + forest + water - 1 is removed
from agri and forest in proportion to their size. The OLCApest mapping tool uses FAOSTAT 2020 downloaded 2026-07-08:
the script run on 2020 reproduces Italy exactly (0.560164507 / 0.418813736 / 0.021021757). Against the 2020 values of the
current download, the ratios of `Land area countries.xlsx` (sheet Full1) are identical for 130 agricultural land, 225
forest land and 215 inland waters values of 235 countries, the redistributed shares of OLCA CALC for 116 / 116 / 198 of
219 countries (exact comparison at the published precision); the rest differ through later FAOSTAT revisions.

Tool countries, agri / forest / water:

| Country | OLCA CALC (FAOSTAT 2020 of 2026-07-08) | FAOSTAT 2020 (2026-11-06) | FAOSTAT 2024 (used) | Flags 2024 (area/agri/forest/water) |
|---|---|---|---|---|
| AR | 0.701 / 0.283 / 0.016 | 0.705 / 0.279 / 0.016 | 0.717 / 0.267 / 0.016 | A/A/I/I |
| AU | 0.723 / 0.271 / 0.006 | 0.723 / 0.271 / 0.006 | 0.727 / 0.267 / 0.006 | I/I/I/I |
| BE | 0.667 / 0.328 / 0.005 | 0.667 / 0.328 / 0.005 | 0.665 / 0.330 / 0.005 | A/X/I/A |
| BR | 0.314 / 0.667 / 0.019 | 0.314 / 0.667 / 0.019 | 0.320 / 0.661 / 0.019 | I/I/I/I |
| CA | 0.126 / 0.815 / 0.058 | 0.126 / 0.815 / 0.058 | 0.124 / 0.806 / 0.069 | A/I/I/A |
| CL | 0.371 / 0.610 / 0.019 | 0.371 / 0.610 / 0.019 | 0.363 / 0.617 / 0.019 | A/I/I/A |
| CN | 0.691 / 0.290 / 0.018 | 0.629 / 0.353 / 0.018 | 0.623 / 0.359 / 0.018 | I/I/I/I |
| CO | 0.412 / 0.561 / 0.027 | 0.412 / 0.561 / 0.027 | 0.394 / 0.579 / 0.027 | A/A/I/I |
| CR | 0.365 / 0.634 / 0.001 | 0.372 / 0.627 / 0.001 | 0.347 / 0.652 / 0.001 | A/A/I/I |
| CI | 0.851 / 0.135 / 0.014 | 0.849 / 0.137 / 0.014 | 0.862 / 0.125 / 0.014 | I/I/I/I |
| EC | 0.294 / 0.675 / 0.031 | 0.294 / 0.675 / 0.031 | 0.281 / 0.688 / 0.031 | A/A/I/I |
| FI | 0.082 / 0.816 / 0.102 | 0.082 / 0.816 / 0.102 | 0.082 / 0.816 / 0.102 | A/A/I/A |
| FR | 0.610 / 0.373 / 0.017 | 0.610 / 0.373 / 0.017 | 0.606 / 0.377 / 0.017 | A/A/I/A |
| DE | 0.579 / 0.399 / 0.022 | 0.579 / 0.399 / 0.022 | 0.578 / 0.400 / 0.022 | A/A/I/A |
| GH | 0.617 / 0.337 / 0.046 | 0.617 / 0.337 / 0.046 | 0.613 / 0.341 / 0.046 | I/A/I/A |
| HU | 0.692 / 0.289 / 0.019 | 0.692 / 0.289 / 0.019 | 0.695 / 0.286 / 0.019 | A/A/I/A |
| IN | 0.644 / 0.261 / 0.096 | 0.644 / 0.261 / 0.096 | 0.643 / 0.262 / 0.096 | A/A/I/I |
| ID | 0.355 / 0.624 / 0.021 | 0.355 / 0.624 / 0.021 | 0.356 / 0.623 / 0.021 | I/I/I/I |
| IL | 0.779 / 0.201 / 0.019 | 0.779 / 0.201 / 0.019 | 0.762 / 0.219 / 0.019 | A/I/I/I |
| IT | 0.560 / 0.419 / 0.021 | 0.560 / 0.419 / 0.021 | 0.566 / 0.413 / 0.021 | I/I/I/I |
| KE | 0.872 / 0.109 / 0.019 | 0.873 / 0.110 / 0.017 | 0.868 / 0.115 / 0.017 | A/I/I/A |
| MX | 0.594 / 0.397 / 0.009 | 0.594 / 0.397 / 0.009 | 0.593 / 0.400 / 0.007 | A/A/I/I |
| MA | 0.840 / 0.160 / 0.001 | 0.839 / 0.161 / 0.001 | 0.840 / 0.159 / 0.001 | I/I/I/I |
| NL | 0.757 / 0.153 / 0.090 | 0.757 / 0.153 / 0.090 | 0.756 / 0.155 / 0.090 | A/A/I/I |
| NZ | 0.496 / 0.487 / 0.016 | 0.496 / 0.487 / 0.016 | 0.478 / 0.505 / 0.016 | A/A/I/I |
| PE | 0.262 / 0.734 / 0.004 | 0.261 / 0.735 / 0.004 | 0.264 / 0.732 / 0.004 | A/I/I/I |
| PH | 0.633 / 0.361 / 0.006 | 0.633 / 0.361 / 0.006 | 0.629 / 0.365 / 0.006 | I/I/I/I |
| PL | 0.596 / 0.383 / 0.021 | 0.596 / 0.383 / 0.021 | 0.583 / 0.391 / 0.025 | A/I/I/A |
| RU | 0.198 / 0.760 / 0.042 | 0.198 / 0.760 / 0.042 | 0.197 / 0.761 / 0.042 | I/I/I/I |
| CS (Serbia) | 0.510 / 0.480 / 0.011 | 0.510 / 0.480 / 0.010 | 0.488 / 0.502 / 0.010 | A/A/I/I |
| ZA | 0.807 / 0.188 / 0.005 | 0.807 / 0.188 / 0.005 | 0.805 / 0.190 / 0.005 | A/I/I/I |
| ES | 0.572 / 0.415 / 0.013 | 0.572 / 0.415 / 0.013 | 0.556 / 0.431 / 0.012 | A/A/I/A |
| LK | 0.535 / 0.408 / 0.057 | 0.535 / 0.408 / 0.057 | 0.553 / 0.390 / 0.057 | I/I/I/I |
| CH | 0.521 / 0.436 / 0.043 | 0.521 / 0.436 / 0.043 | 0.517 / 0.439 / 0.043 | A/A/I/A |
| TH | 0.531 / 0.464 / 0.004 | 0.531 / 0.464 / 0.004 | 0.525 / 0.470 / 0.004 | I/I/I/I |
| TR | 0.617 / 0.363 / 0.020 | 0.617 / 0.363 / 0.020 | 0.617 / 0.363 / 0.020 | A/A/I/A |
| UA | 0.774 / 0.186 / 0.040 | 0.774 / 0.186 / 0.040 | 0.772 / 0.188 / 0.040 | A/A/I/A |
| US | 0.538 / 0.393 / 0.070 | 0.538 / 0.393 / 0.070 | 0.537 / 0.394 / 0.070 | I/I/I/I |
| VN | 0.432 / 0.514 / 0.054 | 0.432 / 0.514 / 0.054 | 0.430 / 0.516 / 0.054 | A/I/I/I |
| GLO (World) | - | 0.513 / 0.456 / 0.030 | 0.514 / 0.454 / 0.031 | E/E/E/E |

Check values, glyphosate 1500 g on wheat with the Pooideae / Hrb-post fractions (SC83: 0.1 / 0.667104385 / 0.222368128 /
0.010527486): with the OLCA CALC shares of Italy air 150.000 g, soil agricultural 1343.054 g, soil forestry 6.614 g,
surface water 0.332 g; with FAOSTAT 2024 150.000 / 1343.148 / 6.520 / 0.332 g. The sum is 1500 g less 2e-6 g, because
the fractions of SC83 sum to 0.999999999.

### Regression cases

Before: 100 % of the applied amount to soil, agricultural (writer). After (kg/ha):

| Case | Active ingredient | Applied | Class, scenario | Air | Soil, agricultural | Soil, forestry | Surface water |
|---|---|---|---|---|---|---|---|
| wheat_IT | glyphosate | 1.5 | Hrb-pre, SC88 (Pooideae) | 0.150 | 1.342687 | 0.006959 | 0.000354 |
| wheat_IT | mancozeb | 0.5 | Fun, SC85 (Pooideae) | 0.050 | 0.447716 | 0.002173 | 0.000111 |
| apple_FR | copper | 3.0 | Fun, SC25 (Fruit trees temperate) | 0.240 | 2.720454 | 0.037852 | 0.001695 |
| rice_IN | none | - | - | - | - | - | - |

Glyphosate is Hrb-pre in sheet contextualized_Pest (and in the example sheet of the tool), so the wheat_IT case uses SC88,
not the SC83 fractions of the check values. Only new keys are added to the snapshots; no other output changes (the heavy
metals of pesticides keep the same field fraction f_soil + f_crop, L14).

Open points: Master Data 3.12 has no crop compartment (the crop deposit goes to agricultural soil) and the country and
region geographies (CS = Serbia, fallback to sub-region, region and World) are to be revised with Master Data v4.
Copper is written twice on "Copper, soil, agricultural": as the pesticide flow `pestisoil_fungicides_copper_cu` and in
the heavy-metal balance `heavymetal_to_soil_minus_uptake_cu` (both existed before L65, with 100 % of the copper as the
pesticide flow). In the legacy product mapping two keys differ from the template keys (`pesti_herbicides_bromfenoxim`,
`pesti_herbicides_fenoxaprop_ethyl` against `bromofenoxim` and `fenoxaprop_ethyl_ester` of the substance mapping and the
template), so the writer finds no product input for these two active ingredients.

## 53. Methane of flooded rice, IPCC 2019 Tier 1 (decision L66, 2026-11-09)

New output `ch4_rice_air` (kg CH4 per ha and crop cycle; Master Data 3.12 `Methane, non-fossil`, air, non-urban air or
from high stacks, UUID 57bdb443-d4a6-423d-8024-959b8261d02e) of the new model `models/ricech4model.py`, for flooded
crops only (column `flooded` of `crop_types.csv`: rice). Source: IPCC 2019 Refinement Vol. 4 ch. 5.5
(`docs/methodology/19R_V4_Ch05_Cropland.pdf`), issue #47.

    CH4 = EF_c x SF_w x SF_p x SF_o x t                    (Eq. 5.1 per ha, p. 5.49; Eq. 5.2 (Updated), p. 5.51)
    SF_o = (1 + sum_i ROA_i x CFOA_i)^0.59                  (Eq. 5.3, p. 5.55; exponent range 0.54-0.64)

### Factors (`ipcc2019_rice_ch4_factors.csv`)

Transcribed from the PDF text and checked against the rendered pages 5.53-5.56. The text extraction of Table 5.14
mixes the order of the error ranges; they were read from the rendered page.

| Region | EF_c (kg CH4/ha/d) | Range | t (days) | Range |
|---|---|---|---|---|
| World | 1.19 | 0.80-1.76 | 113 | 74-152 |
| Africa (World values, footnote 1) | 1.19 | 0.80-1.76 | 113 | 74-152 |
| East Asia | 1.32 | 0.89-1.96 | 112 | 73-147 |
| Southeast Asia | 1.22 | 0.83-1.81 | 102 | 78-150 |
| South Asia | 0.85 | 0.58-1.26 | 112 | 90-140 |
| Europe | 1.56 | 1.06-2.31 | 123 | 111-153 |
| North America | 0.65 | 0.44-0.96 | 139 | 110-165 |
| South America | 1.27 | 0.86-1.88 | 124 | 110-146 |

| Water regime during cultivation (`rice_water_regime`) | SF_w aggregated | SF_w disaggregated |
|---|---|---|
| `upland` | 0 | 0 |
| `continuously_flooded` | 0.60 (0.44-0.78) | 1.00 (0.73-1.27) |
| `single_drainage` | 0.60 | 0.71 (0.53-0.94) |
| `multiple_drainage` (incl. AWD) | 0.60 | 0.55 (0.41-0.72) |
| `regular_rainfed` | 0.45 (0.32-0.62) | 0.54 (0.39-0.74) |
| `drought_prone` | 0.45 | 0.16 (0.11-0.24) |
| `deep_water` | 0.06 (0.03-0.12) | 0.06 (0.03-0.12) |

The disaggregated value applies when the regime is given; otherwise the aggregated value of `irrigated` (yes 0.60,
no 0.45). `irrigated` is a new optional input; its default is 'yes' when the crop cycle has irrigation water
(`water_use_total` > 0), the rule of the irrigated and non-irrigated land use flows (`outputMapping.mapLucModel`).

| Water regime before cultivation (`rice_preseason_water_regime`) | SF_p |
|---|---|
| not given (aggregated, one value for the four regimes) | 1.22 (1.08-1.37) |
| `non_flooded_lt180` | 1.00 (0.88-1.12) |
| `non_flooded_gt180` | 0.89 (0.80-0.99) |
| `flooded_gt30` | 2.41 (2.13-2.73) |
| `non_flooded_gt365` | 0.59 (0.41-0.84) |

| Organic amendment (Table 5.14) | CFOA | Range | Tool inputs (`ipcc2019_rice_organic_amendment_mapping.csv`) |
|---|---|---|---|
| Straw incorporated < 30 days before cultivation | 1.00 | 0.85-1.17 | none (not a tool input) |
| Straw incorporated > 30 days before cultivation | 0.19 | 0.11-0.28 | none (not a tool input) |
| Compost | 0.17 | 0.09-0.29 | `composttype_compost` |
| Farm yard manure | 0.21 | 0.15-0.28 | `solid_manure_*` (6 types), `composttype_dried_poultry_manure` |
| Green manure | 0.45 | 0.36-0.57 | none (not a tool input) |

ROA in t fresh matter/ha = kg / 1000. Not counted (no factor in Table 5.14): liquid manure (4 types), sewage sludge
(3 types), castor oil shell, feather meal, horn meal, horn shavings, meat and bone meal, stone meal, vinasse. Rice
straw and green manure wait for the residue fields of the template (template v3 specification section 7).

The cultivation period is the default of the region unless `rice_cultivation_period_days` is given; it is never taken
from `crop_cycle_duration`, which runs from harvest to harvest (rice_IN: 5 months against 112 days).

### IPCC rice region (`ipcc2019_rice_region_mapping.csv`)

First row on the M49 chain country, sub-region, region (`olcapestmodel.m49_chain`, the hierarchy of
`faostat_country_land_shares.csv`), else World. Latin America and the Caribbean (419) goes to South America because
Annex 5A.2 (p. 5.63) groups the non-Asian sites as 'Latin America, Europe and United States'; the FAOSTAT hierarchy
lists these countries under the intermediate regions South America (005), Central America (013) and Caribbean (029),
which have their own rows. Tool countries:

| IPCC rice region | Countries |
|---|---|
| South Asia | IN, LK |
| Southeast Asia | ID, PH, TH, VN |
| East Asia | CN |
| Europe | BE, CH, CS, DE, ES, FI, FR, HU, IT, NL, PL, RU, UA |
| North America | CA, US |
| South America | AR, BR, CL, CO, CR, EC, MX, PE |
| Africa (World values) | CI, GH, KE, MA, ZA |
| World | AU, IL, NZ, TR, GLO |

### Direct N2O of flooded rice

`rice_water_regime` also selects the direct N2O factor in `nmodel.py` (replaces the boolean `_is_flooded_rice`):

| `rice_water_regime` | Direct N2O factor (Table 11.1) |
|---|---|
| `continuously_flooded` | EF1FR 0.003 |
| `single_drainage`, `multiple_drainage` | EF1FR 0.005 |
| `regular_rainfed`, `drought_prone`, `deep_water`, not given | EF1FR 0.004 (aggregated; no disaggregation, footnote 7) |
| `upland` | EF1 by wet and dry climate, as for the other crops (footnote 7) |

The direct N2O-N subtracted from the N supply of the nitrate model (Fix F3) follows the selected factor.

### Regression

| Case | Key | Before | After |
|---|---|---|---|
| rice_IN | `ch4_rice_air` | - | 128.03063 |
| rice_IN | `N2o_air` | 2.637089 | 2.637089 (regime not given, EF1FR 0.004) |
| wheat_IT, apple_FR | all | | unchanged (no `ch4_rice_air` key) |

rice_IN: South Asia, irrigated (8000 m3/ha), regimes not given: 0.85 x 0.60 x 1.22 x SF_o x 112 days. Default solid
manure 7678.7027 (cattle) + 2.3219 (horses) + 166.2237 (laying hens) + 27.7822 (pigs) + 714.2383 (sheep and goats) kg =
8.589269 t; SF_o = (1 + 8.589269 x 0.21)^0.59 = 1.8372398; liquid pig manure (87.1 m3) not counted.

### Note on the worked example (Tables 5.14a-c, pp. 5.58-5.59)

The example's SF_o of 1.21 does not match its text (2 t/ha straw incorporated shortly before cultivation, CFOA 1.0:
(1 + 2)^0.59 = 1.912); 1.21 is (1 + 2 x 0.19)^0.59, the factor of straw incorporated long before cultivation. The IPCC
corrigenda of Vol. 4 change "long" to "shortly" on p. 5.58 but leave column H of Table 5.14b and the totals of
Table 5.14c. Eq. 5.3 and Table 5.14 are not affected. The tests use the example only for the products of Eq. 5.2 with
its own SF values (1.4762, 0.586332 and 0.176412; printed 1.48, 0.59, 0.18).

### Ecoinvent finding

The ecoinvent 3.12 cut-off rice datasets write `Methane, non-fossil` to two sub-compartments: non-basmati CN, RoW and
US to non-urban air or from high stacks (the choice of the tool, as its N2O and NH3); non-basmati IN and basmati IN and
RoW (IPCC 2006 comment) to urban air close to ground. To report to the ecoinvent data team.

## 54. CO2 of lime and urea, IPCC 2006 Eq. 11.12-11.13 (decision L67, 2026-11-12)

Issue #52. `models/co2model.py` follows IPCC 2006 Vol. 4 ch. 11 (`Literature/IPCC_V4_11_Ch11_N2O&CO2.pdf`), checked
against the PDF text: Eq. 11.12 (p. 11.27; Step 1: M includes the lime applied in mixture with fertilisers; oxides and
hydroxides contain no inorganic carbon) and Eq. 11.13 (p. 11.32; Step 3: urea share of a solution not known -> the
entire solution is urea). The 2019 Refinement has no refinement for sections 11.3 and 11.4 (p. 11.27).

### Factors

Stoichiometric, as before (atomic masses of `models/atomicmass.py`); the IPCC defaults differ only by rounding:

| Material | Model | IPCC default (0.12 / 0.13 / 0.20 x 44/12) |
|---|---|---|
| Urea, kg CO2 / kg N | 44.0095 / (2 x 14.00674) = 1.5710 | 1.5721 |
| Limestone, kg CO2 / kg Ca | 44.0095 / 40.078 = 1.0981 | 1.0988 |
| Dolomite, kg CO2 / kg product | 2 x 44.0095 / 184.4008 = 0.47732 | 0.47667 |
| Dolomite, kg CO2 / kg Mg (before L67) | 2 x 44.0095 / 24.305 = 3.6214 | 3.6164 |
| Calcium ammonium nitrate, kg CO2 / kg N | 0.229 x 0.47732 / 0.2699 = 0.40499 | - |

### Inputs

| Input | Before | L67 |
|---|---|---|
| `part_of_urea_in_UAN` | default 0.5 (legacy, no source) | default 1.0 (`model_parameters.csv` `part_of_urea_in_UAN_default`); a given value overrides it |
| `magnesium_as_dolomite` (v2 field `fert_other_dolomite_in_mg`) | share of the Mg fertiliser given as dolomite, default 1.0 | removed |
| `dolomite_applied` | - | kg dolomite (CaMg(CO3)2) per ha, default 0; no v2 field (template v3) |
| `magnesium_from_fertilizer` (`fert_other_total_mg`) | kg Mg/ha, CO2 via the dolomite share | kg Mg/ha of all Mg fertilisers, including the dolomite; no longer read by `co2model.py` |

### Calcium ammonium nitrate (`can_composition.csv`)

Composition per kg of CAN from the ecoinvent technical correction CPSTC-520 (epic CPSTC-519, Fertilizers Europe
composition, accessed 2026-11-12): 0.771 kg ammonium nitrate (0.164 kg NH3 + 0.607 kg HNO3), 0.229 kg dolomite,
0.2699 kg N (ticket: C 0.0298, Ca 0.0498, Mg 0.0302 kg/kg).

    CO2 (kg/ha) = kg N of CAN x 0.229 x 2 M(CO2) / M(CaMg(CO3)2) / 0.2699 = kg N x 0.40499       fossil

Check against the ecoinvent 3.12 undefined release (`exchanges (3.12, undef).xlsx`): 'calcium ammonium nitrate
production' CN, GLO, RER and RNA take 0.164 kg ammonia, anhydrous, liquid, 0.607 kg nitric acid (without water) and
0.229 kg dolomite per kg (Fertilizer Europe 2014); carbon of the dolomite 0.229 x 2 x 12.0107 / 184.4008 = 0.029831
kg C/kg (with the Master Data carbon content of dolomite, 0.13043: 0.029870). The market 'inorganic nitrogen
fertiliser, as N' takes 0.27 kg N per kg CAN. No value of the release contradicts the ticket.

Master Data 3.12, 'calcium ammonium nitrate' (not used for the CO2):

| Property | Master Data 3.12 | Formula of the comments, CH4CaN2O6 | H4CaN2O3 |
|---|---|---|---|
| carbon content, fossil | 0 | 0.0667 | 0 |
| nitrogen content | 0.2332 | 0.1555 | 0.2332 |
| calcium content | 0.3336 | 0.2225 | 0.3336 |
| hydrogen content | 0.0336 | 0.0224 | 0.0336 |
| oxygen content | 0.3996 | 0.5329 | 0.3996 |

The properties are those of H4CaN2O3 (M 120.12): the carbonate is missing. To report to the Master Data team with
reference to CPSTC-520. The CO2 factor is per kg N and does not depend on the nitrogen content; R8 still uses 0.2332
to convert kg N of CAN to kg of product (open point of L67, until the Master Data v4 gives N 0.2699 and carbon content
0.0298; `can_composition.csv` is then removed and the contents read from the Master Data).

### Mg fertiliser exchanges

`outputMapping.magnesium_fertiliser_split`: dolomite exchange = `dolomite_applied`; Mg of the dolomite = kg dolomite x
24.305 / 184.4008 (stoichiometry; the Master Data 3.12 'dolomite' has carbon content, fossil 0.13043 but no magnesium
content); MgSO4 = (total Mg - Mg of the dolomite) x 120.3686 / 24.305, not below 0, with a warning when the dolomite Mg
exceeds the total. Example: 30 kg Mg with 100 kg dolomite (13.1805 kg Mg) -> 83.2971 kg MgSO4 and 100 kg dolomite,
+47.7324 kg fossil CO2. Without dolomite the whole Mg goes to MgSO4 (before L67 the default share 1.0 sent it to
dolomite: 30 kg Mg -> 227.6 kg dolomite).

### Regression

| Case | Key | Before | After |
|---|---|---|---|
| wheat_IT | `CO2_from_fertilisers` | 117.825865 | 117.825865 (75 kg N urea, 75 kg N ammonium nitrate) |
| rice_IN | `CO2_from_fertilisers` | 188.521383 | 188.521383 (120 kg N urea) |
| apple_FR | `CO2_from_fertilisers` | 0 | 0 (80 kg N ammonium nitrate) |
| all three | `magnesium_from_fertilizer_as_mgso4`, `magnesium_from_fertilizer_as_dolomite` | 0, 0 | 0, 0 (no Mg) |

Snapshots unchanged. Effect with the default N mixes of IFASTAT (L45, `ifastat_fertiliser_mix.csv`, shares of the
mineral N), kg CO2 per 100 kg mineral N:

| Country | Urea | UAN | CAN | Before | After |
|---|---|---|---|---|---|
| NL | 0.037 | 0.138 | 0.667 | 16.64 | 54.52 |
| BE | 0.068 | 0.340 | 0.536 | 37.45 | 85.86 |
| DE | 0.214 | 0.136 | 0.497 | 44.32 | 75.14 |
| FR | 0.266 | 0.290 | 0.164 | 64.64 | 94.10 |
| US | 0.264 | 0.288 | 0 | 64.04 | 86.68 |
| IT | 0.589 | 0.010 | 0.114 | 93.28 | 98.69 |
| IN | 0.809 | 0 | 0 | 127.15 | 127.15 |

The difference comes from two terms: the carbonate of CAN, CAN share x 100 x 0.40499 (new), and the second half of the
UAN, UAN share x 100 x 0.5 x 1.5710 (urea share 1.0 instead of 0.5). Before = 157.10 x (urea + 0.5 x UAN); after =
157.10 x (urea + UAN) + 40.50 x CAN. IN uses neither UAN nor CAN.

## 55. PM10 and PM2.5 of field operations, EMEP/EEA 2023 3.D Tier 2 (decision L68, 2026-11-17)

Issue #53. New model `models/pmmodel.py` for the soil and crop dust of field operations, EMEP/EEA air pollutant emission
inventory guidebook 2023, 3.D Crop production and agricultural soils (`Literature/emep_3.DAgriculturalsoils2023FINAL.pdf`),
checked against the PDF text:

    E_PM [kg/(ha and crop cycle)] = sum_k EF_PM(t, k) x N(t, k)          (Eq. (5), p. 22, per ha)
    EF_PM(t, k) = (1 - d) x EF_PM,wet(t, k) + d x EF_PM,dry(t, k)

Dry = Mediterranean climate, wet = all other climates (p. 22). The factors are filterable PM measured next to the
machinery; the Guidebook notes that much of it deposits near the field (p. 22) but gives no correction.

### Factors (`emep2023_3d_tables3_6_3_9.csv`, kg/ha per pass)

Tables 3-6 to 3-9, p. 23 (van der Hoek and Hinz, 2007), transcribed from the PDF text (`pdftotext -raw`; `-layout`
shifts the rows). NC = not calculable (note (a) of Table 3-1, p. 14), read as 0. Annex 4 Table A4.1 (p. 48) lists the
soil operations behind the soil cultivation factor (harrowing, discing, cultivating, ploughing).

| Crop | PM10 wet: soil / harvest / cleaning / drying | PM10 dry | PM2.5 wet | PM2.5 dry |
|---|---|---|---|---|
| Wheat | 0.25 / 2.7 / 0.19 / 0.56 | 2.25 / 2.45 / 0.19 / 0 | 0.015 / 0.02 / 0.009 / 0.168 | 0.12 / 0.098 / 0.0095 / 0 |
| Rye | 0.25 / 2.0 / 0.16 / 0.37 | 2.25 / 1.85 / 0.16 / 0 | 0.015 / 0.015 / 0.008 / 0.111 | 0.12 / 0.074 / 0.008 / 0 |
| Barley | 0.25 / 2.3 / 0.16 / 0.43 | 2.25 / 2.05 / 0.16 / 0 | 0.015 / 0.016 / 0.008 / 0.129 | 0.12 / 0.082 / 0.008 / 0 |
| Oats | 0.25 / 3.4 / 0.25 / 0.66 | 2.25 / 3.10 / 0.25 / 0 | 0.015 / 0.025 / 0.0125 / 0.198 | 0.12 / 0.125 / 0.0125 / 0 |
| Other arable | 0.25 / NC / NC / NC | 2.25 / NC / NC / NC | 0.015 / NC / NC / NC | 0.12 / NC / NC / NC |
| Grass (hay making only) | 0.25 / 0.25 / 0 / 0 | 2.25 / 1.25 / 0 / 0 | 0.015 / 0.01 / 0 / 0 | 0.12 / 0.05 / 0 / 0 |

PM2.5 <= PM10 in every cell (guard in the model).

### Mappings (signed by FC 2026-11-17)

- Operations (`emep2023_pm_operation_mapping.csv`, 38 rows): soil cultivation = the 8 tillage operations (plough,
  chisel, rotary harrow, rotary cultivator, roll, hoeing and earthing up, spring tine weeder, sprint tine harrow) and
  decompactation; harvesting = combine harvester; the other 28 operations are not counted (sowing and planting,
  fertilising, plant protection, the other 10 harvesting operations, other work processes, and the six free-text
  `*_other` operations, written as diesel in MJ without passes). Cleaning and drying have no pass.
- Crops (`emep2023_pm_crop_mapping.csv`, 67 rows): wheat -> wheat, oat -> oats, the other 65 -> other arable.
- Passes: the ha of each operation per ha and crop cycle of `OutputMapping.mapMachineries` (diesel of the legacy inputs
  divided by the legacy diesel per ha of the operation), the amounts written as the field operation inputs. The 30
  diesel intensities (plough 26.1, combine harvester 33.3 kg/ha, ...; 24 operations in ha, the others per m3, kg, unit
  or tkm) moved unchanged from `outputMapping.py` to `legacy_machinery_diesel_intensity.csv` ('legacy, undocumented,
  provisional'), read through `dataloader.py`; regression identical. Only the operations with an intensity per ha give
  passes: decompactation is written by the legacy model as diesel energy (10 kg diesel -> 450.045 MJ), not as ha, so
  it gives no PM on this path (test). The 8 fuel energy factors (45.00450045 MJ/kg diesel, 46.35 MJ/kg flaming) stay
  in the code; the legacy 45.0045 MJ/kg against the 42.8 MJ/kg of the Master Data 3.12 is a separate issue. With the
  template v3 reader the passes come from the sheet `Operations` (spec 5.5).

### Mediterranean share (`koppen_mediterranean_share.csv`)

Built by `scripts/build_koppen_mediterranean_share.py` from the Koppen-Geiger map 1991-2020 of Beck et al. (2023)
(`data/external_data/koppen_geiger_1991_2020_0p1.tif`, 0.1 degree, 1800 x 3600, WGS 84, codes 1-30, 0 = sea): dry =
Csa, Csb, Csc (codes 8, 9, 10, checked against the legend file). Each 1/12 degree cell of the SPAM grid takes the class of
the 0.1 degree cell that contains its centre; code 0 is left out. Weights, area, coverage and the all_crops fallback are
those of `ipcc_climate_wet_share.csv` (L64), identical row by row: 2652 rows (39 countries, all_crops + 67 crops), 461
crop rows on the all_crops weights, minimum coverage 0.9978 (coconut ID), all_crops coverage 1.0 everywhere. Spot checks
of the map: Sicily 37.5 N 14.2 E and Seville 37.4 N 6.0 W code 8 (Csa), Po valley 45.0 N 10.0 E 14 (Cfa), Madrid plateau
40.4 N 3.7 W 7 (BSk), Central Valley 37.0 N 120.5 W 6 (BSh).

Countries with a dry share above 0 (the other 24 are 0; * = weights of all crops):

| Crop | CL | ES | TR | IL | MA | IT | KE | AU | ZA | CO | EC | FR | US | PE | MX |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all_crops | 0.902 | 0.61 | 0.605 | 0.577 | 0.559 | 0.439 | 0.128 | 0.116 | 0.063 | 0.039 | 0.024 | 0.017 | 0.016 | 0.009 | 0.001 |
| wheat | 0.85 | 0.675 | 0.517 | 0.324 | 0.618 | 0.49 | 0.33 | 0.087 | 0.205 | 0.23 | 0.109 | 0.014 | 0.018 | 0.043 | 0.0 |
| oat | 0.83 | 0.647 | 0.379 | 0.557 | 0.431 | 0.375 | 0.087 | 0.172 | 0.315 | 0.753 | 0.029 | 0.024 | 0.009 | 0.004 | 0.0 |
| maizegrain | 0.992 | 0.495 | 0.709 | 0.845 | 0.328 | 0.115 | 0.161 | 0.029 | 0.004 | 0.019 | 0.025 | 0.004 | 0.002 | 0.022 | 0.002 |
| sunflower | 0.85 | 0.775 | 0.737 | 0.799 | 0.627 | 0.312 | 0.131 | 0.018 | 0.001 | 0.039* | 0.032 | 0.027 | 0.018 | 0.0 | 0.001 |
| potato | 0.668 | 0.719 | 0.385 | 0.294 | 0.458 | 0.589 | 0.405 | 0.173 | 0.064 | 0.363 | 0.041 | 0.007 | 0.048 | 0.008 | 0.002 |
| tomato_processing | 1.0 | 0.544 | 0.587 | 0.492 | 0.424 | 0.45 | 0.118 | 0.07 | 0.064 | 0.096 | 0.317 | 0.08 | 0.27 | 0.0 | 0.0 |
| grape | 0.994 | 0.594 | 0.754 | 0.673 | 0.478 | 0.496 | 0.232 | 0.262 | 0.442 | 0.179 | 0.031 | 0.02 | 0.447 | 0.02 | 0.001 |
| olive | 0.865 | 0.595 | 0.962 | 0.822 | 0.556 | 0.746 | 0.017 | 0.007 | 0.586 | 0.039* | 0.032 | 0.006 | 0.113 | 0.017 | 0.001 |
| orange_fresh | 0.929 | 0.502 | 0.718 | 0.709 | 0.483 | 0.523 | 0.058 | 0.073 | 0.071 | 0.061 | 0.051 | 0.137 | 0.274 | 0.002 | 0.0 |
| almond | 0.857 | 0.604 | 0.841 | 0.619 | 0.545 | 0.556 | 0.018 | 0.05 | 0.204 | 0.032 | 0.003 | 0.526 | 0.344 | 0.002 | 0.0 |
| rice | 1.0 | 0.607 | 0.746 | 0.577* | 0.437 | 0.092 | 0.0 | 0.0 | 0.0 | 0.0 | 0.012 | 0.597 | 0.189 | 0.002 | 0.0 |

Wheat DE 0.0, wheat IT 0.490, wheat FR 0.014. Limits: BSk and BSh count as wet (inland Spain, Central Valley: US
almond 0.344, grape 0.447); Csb of tropical highlands counts as dry (KE wheat 0.330, CO wheat 0.230 and oat 0.753, EC
wheat 0.109).

### Test cases (kg/ha per crop cycle)

| Case | PM10 | PM2.5 | PM 2.5-10 |
|---|---|---|---|
| Wheat, 1 plough + 1 rotary harrow + 1 combine, wet | 3.20 | 0.050 | 3.150 |
| Same, dry | 6.95 | 0.338 | 6.612 |
| Same, dry share 0.4 | 4.70 | 0.1652 | 4.5348 |
| Maize grain (other arable), 2 tillage + 1 combine, wet | 0.50 | 0.030 | 0.470 |
| Same, dry | 4.50 | 0.24 | 4.26 |
| Oat, 1 plough + 1 combine, wet | 3.65 | 0.040 | 3.610 |
| Sowing, spraying, fertilising only; no operations | 0 | 0 | 0 |

### Regression

| Case | Passes (ha/ha) | Dry share | `pm2_5_field_operations_air` | `pm2_5_to_10_field_operations_air` |
|---|---|---|---|---|
| wheat_IT | plough 30/26.1 = 1.149425, combine 25/33.3 = 0.750751 | 0.490 | None -> 0.120088 | None -> 3.228765 |
| rice_IN | none | - | None -> 0 | None -> 0 |
| apple_FR | spraying only (not counted) | - | None -> 0 | None -> 0 |

wheat_IT: PM10 = 0.51 x (0.25 x 1.149425 + 2.7 x 0.750751) + 0.49 x (2.25 x 1.149425 + 2.45 x 0.750751) = 0.51 x
2.314383 + 0.49 x 4.425546 = 3.348853; PM2.5 = 0.51 x 0.032256 + 0.49 x 0.211505 = 0.120088. No other key changes.

## 56. Fuel factors from the background datasets (decision L69, 2026-11-18)

Issue #55. The legacy `outputMapping.py` converted the declared fuels (kg, Nm3) to MJ of an ecoinvent exchange with
undocumented factors ('legacy, undocumented, provisional'). All of them now come from `data/fuel_heating_values.csv`
(`dataloader.fuel_factor`): factor = 1 / fuel input of the background dataset per MJ it produces = conversion x LHV x
efficiency of that dataset. The fuel declared in the template is then the fuel burned in the background dataset
(mass-consistent). Only the derived factor (`factor_MJ_per_template_unit`) and the conversion are stored; the ecoinvent
exchange amounts are neither stored nor quoted here (rule of L50, FC 2026-11-18): the slow test recomputes them from the
factor and checks them against the release file. Only `materials_fleece` (0.017 kg/m2) keeps the legacy tag in
`outputMapping.py`.

### Phase 1: legacy, Master Data 3.12 and background datasets (read-only, 2026-11-18)

Template v2 (sheet User Guidance, rows 134-177): every fuel in kg, natural gas in Nm3; the guidance gives LHV 43.8
(diesel), 9.0 (lignite briquette), 31.5, 42.7, 40.0, 36.8 MJ/Nm3, 17.0, 18.3, 15.6 MJ/kg. Master Data 3.12, sheet
'IntermediateExchanges prop.'; datasets of `exchanges (3.12, undef).xlsx`, GLO (LHV and efficiency from their comments).

| Item | Legacy MJ/unit | Master Data 3.12 | Background dataset |
|---|---|---|---|
| diesel items (9) | 45.0045 | 'diesel' heating value, net 42.8 MJ/kg (Report 6 part IV p. 16) | diesel, burned in agricultural machinery: input = inverse of 45 MJ/kg ('1 kg diesel (45 MJ)') |
| petrol | 45.300 | 'petrol, unleaded' 43.2 ('assumed equal to petroleum') | petrol, unleaded, burned in machinery: input = inverse of 45.3 MJ/kg |
| flaming | 46.35 | 'propane' 46.4; LPG 45.5; natural gas vehicle grade 48.98 | heat, natural gas: no value per kg |
| lignite briquette | 9.009 | 'lignite briquettes' 19.5, wet mass 1/19.5 kg per MJ; 'lignite' 8.8 | stove 5-15kW: 'caloric value 19.5 MJ/kg', efficiency 0.70 |
| hard coal briquette | 31.447 | 'hard coal briquettes' wet mass 1/31.40 kg per MJ, no heating value | stove 5-15kW: '31.4 MJ/kg', efficiency 0.699 |
| light fuel oil | 42.699 | 'light fuel oil' 42.6 | boilers: LHV 42.70 MJ/kg; efficiency condensing 1.00, non-condensing 0.94 |
| heavy fuel oil | 40.000 | 'heavy fuel oil' 41.2 | industrial furnace 1MW: LHV 40.6 MJ/kg, efficiency 0.95 |
| natural gas | 36.765 per Nm3 | 'natural gas, low pressure' 36 MJ/m3 (gross 40) | condensing modulating <100kW: LHV 36 MJ/m3, efficiency 1.020 (legacy = the same, rounded) |
| wood pellets | 17.036 | 13.38 MJ/kg dry, wet mass 1.1 | furnaces: LHV 18.7 MJ/kg dry ('Corresponds to a LHV of 18.7 MJ/kg'); legacy = 18.74 / 1.1 |
| wood chips | 18.349 | 'wood chips, green' 10.84 MJ/kg dry (water 1.1 on dry) | furnace 50kW: LHV 18.3 MJ/kg dry (hardwood); the legacy used 18.3 per kg dry for fresh chips |
| wood logs | 15.552 | 'cleft timber, green' 14.46 MJ/kg dry, wet mass 1.3 | furnace 30kW: LHV 18.55 MJ/kg dry, efficiency 0.70 |

The ecoinvent reports No. 15 (Nemecek and Kaegi 2007) and No. 6 part IV are not in `Literature/` (`Nemecek2022.pdf`
is the OLCA-Pest article): the heating values they use are not quoted.

### Chosen values (FC 2026-11-18; MJ per template unit)

factor = conversion x LHV x efficiency (diesel and petrol: 1 / dataset input). LHV and efficiency are rounded as quoted
in the dataset comments; the stored factor is exact.

| Item | Dataset (GLO) | Conversion | LHV | Efficiency | Factor | Legacy |
|---|---|---|---|---|---|---|
| diesel items (9) | diesel, burned in agricultural machinery | 1 | 45 MJ/kg (input = inverse, 12 decimals) | - | 45.0000 | 45.0045 |
| total_machinery_gazoline | petrol, unleaded, burned in machinery | 1 | 45.3 MJ/kg (input = inverse, 12 decimals) | - | 45.3000 | 45.3001 |
| plantprotection_flaming | heat production, propane, at industrial furnace >100kW | 1 | 46.4 MJ/kg (Master Data propane) | 0.9512 | 44.1370 | 46.35 |
| energy_natural_gas | heat production, natural gas, at boiler condensing modulating <100kW | 1 m3 per Nm3 | 36 MJ/m3 | 1.020 | 36.7347 | 36.7647 |
| energy_fuel_oil_light | heat production, light fuel oil, at boiler 100kW, non-modulating | 1 | 42.70 MJ/kg | 0.94 | 40.1366 | 42.6985 |
| energy_fuel_oil_heavy | heat production, heavy fuel oil, at industrial furnace 1MW | 1 | 40.6 MJ/kg | 0.95 | 38.5708 | 40.0 |
| energy_lignite_briquette | heat production, lignite briquette, at stove 5-15kW | 19.5 MJ/kg (= LHV) | - | 0.70 | 13.6500 | 9.0090 |
| energy_hard_coal_briquette | heat production, hard coal briquette, stove 5-15kW | 31.4 MJ/kg (= LHV) | - | 0.6993 | 21.9580 | 31.4465 |
| energy_wood_pellets_humidity_10_percent | heat production, wood pellet, at furnace 25kW | 1/1.1 kg dry/kg | 18.74 MJ/kg dry | 0.75 | 12.7765 | 17.0358 |
| energy_wood_chips_fresh_humidity_40_percent | heat production, hardwood chips from forest, at furnace 50kW | 0.6 kg dry/kg | 18.3 MJ/kg dry | 0.70 | 7.6860 | 18.3486 |
| energy_wood_logs | heat production, mixed logs, at furnace 30kW | 1/1.3 kg dry/kg | 18.55 MJ/kg dry | 0.70 | 9.9900 | 15.5521 |

Choices of FC when the brief did not match the release: logs 'at furnace 30kW' (no 'wood heater 30kW' exists;
alternatives: wood heater 6kW efficiency 0.50, furnace 100kW 0.75, state-of-the-art 2014 versions 0.75 to 0.80);
light fuel oil 'at boiler 100kW, non-modulating' (the 10kW boiler has the same efficiency); chips 'hardwood chips from
forest, at furnace 50kW'; GLO for all datasets (the CH and Europe without Switzerland versions of the heat datasets have
the same LHV and efficiency). Moisture: pellets 'humidity 10 %' read as 10 % of the dry mass (1.1 kg per kg dry, the
Master Data convention and the basis of the legacy factor); chips 'fresh, humidity 40 %' as 40 % of the wet mass (0.6
kg dry per kg); logs with the Master Data wet mass 1.3 (the dataset gives no moisture). With 10 % on the wet basis (0.9
kg dry per kg) the pellet factor would be 12.65 instead of 12.78 MJ/kg (-1 %), rejected for consistency with the Master
Data basis. The briquette inputs are in MJ of briquettes; 19.5 and 31.4 MJ/kg are the comments of the Europe without
Switzerland datasets and equal 1 / wet mass of the Master Data.

Flaming: the legacy 46.35 MJ/kg is the propane of the Master Data (46.4), written as heat of natural gas. The exchange
changes to 'heat, district or industrial, other than natural gas' (71e2f1db), the product of the propane dataset;
`intermediate_exchange_alignment.csv` row `plantprotection_flaming` is confirmed, reviewed_by 'FC 2026-11-18' (before
the signature `VARIABLE_PROPOSAL_RULES` of `scripts/check_master_data.py` kept the unsigned row as a proposal instead
of recomputing it from its legacy name). The writer requirement is in `java_changes_pending.md` (L69).

Effect per 10 template units (legacy -> new MJ): petrol 453.0 -> 453.0, flaming 463.5 -> 441.4, natural gas 367.6 ->
367.3, light fuel oil 427.0 -> 401.4, heavy fuel oil 400.0 -> 385.7, lignite briquettes 90.1 -> 136.5, hard coal
briquettes 314.5 -> 219.6, pellets 170.4 -> 127.8, chips 183.5 -> 76.9, logs 155.5 -> 99.9.

### Tests (`tests/legacy_model/test_fuel_heating_values.py`)

- Table: 19 rows (9 diesel items, petrol, flaming, 8 `energy_*`), no `input_amount` column, factor > 0, source given,
  units, exchanges written equal to the alignment table, flaming row signed.
- Mass balance: 10 kg of each `*_other` operation, decompactation, flaming, `energy_diesel_excluding...`, petrol and
  each `energy_*`, 25 kg of `remains_machinery_diesel`: MJ written / factor = the declared amount (rel 1e-9); wood: 10
  kg -> 9.0909 (pellets), 6.0 (chips), 7.6923 (logs) kg dry in the heat dataset.
- Hand values: diesel 10 kg -> 450.00000000045 MJ (45 MJ/kg to 12 decimals); petrol 10 kg -> 453.0; lignite briquettes
  10 kg -> 136.5 MJ heat (10 x 19.5 x 0.70; no longer 90.1); natural gas 1 Nm3 -> 36.73 (36 x 1.020); hard coal
  briquettes 10 kg -> 219.58 (10 x 31.4 x 0.6993).
- Plough 1/26.1 and combine harvester 1/33.3 unchanged (L68); none of the 12 legacy fuel literals (listed in the test)
  left in `outputMapping.py`.
- Master Data (skipped without it): conversions of briquettes, pellets and logs = 1 / wet mass; diesel 42.8 and petrol
  43.2 as read (10 kg diesel x 42.8 MJ/kg / 45 MJ/kg = 9.51 kg).
- Release file (slow, `AGRITOOL_SLOW_TESTS=1`, about 50 s): input_per_template_unit / factor equals the input amount
  of each dataset in `exchanges (3.12, undef).xlsx` (rel 1e-9); units and reference products as in the release.

### Regression

| Case | Key | Before | After |
|---|---|---|---|
| wheat_IT | `remains_machinery_diesel` (25 kg) | 1125.1125 | 1125.0 (25 x 45) |
| apple_FR | `remains_machinery_diesel` (20 kg) | 900.0900 | 900.0 |
| rice_IN | - | unchanged | unchanged |

No other key changes: the three cases declare no petrol, flaming, decompactation, `*_other` diesel or `energy_*` fuel.

## 57. Dolomite, Mg fertiliser, quicklime and hydrated lime as independent inputs (decisions L71, L72, 2026-11-25)

Model side of the template v3 decisions T19 (dolomite and Mg) and T20 (quicklime and hydrated lime).

### Inputs

| Input | Unit | Default | Exchange | CO2 | Heavy metals (SALCAheavymetal 2023 Table 1) |
|---|---|---|---|---|---|
| `magnesium_from_fertilizer` | kg Mg/ha, fertilisers other than dolomite | 0 | magnesium sulfate, kg Mg x 120.3686 / 24.305 | none | row "Mg magnesium", kg Mg |
| `dolomite_applied` | kg CaMg(CO3)2/ha | 0 | dolomite, as it is | 2 x 44.0095 / 184.4008 = 0.47732 kg/kg (L67) | row "Mg magnesium", kg x 24.305 / 184.4008 = 0.131805 kg Mg/kg |
| `quicklime_applied` | kg CaO/ha | 0 | 'quicklime, milled, loose', as it is | none | row "Ca limestone", kg x 40.078 / 56.0774 = 0.714691 kg Ca/kg |
| `hydrated_lime_applied` | kg Ca(OH)2/ha | 0 | 'hydrated lime, loose', as it is | none | row "Ca limestone", kg x 40.078 / 74.09268 = 0.540916 kg Ca/kg |

Atomic masses of `models/atomicmass.py` (H 1.00794, C 12.0107, O 15.9994, Mg 24.3050, S 32.066, Ca 40.078). The
rows "Mg magnesium" and "Ca limestone" of Table 1 have the same contents per kg (Cd 0.12, Cu 4, Zn 8, Pb 3.6, Ni 12.2,
Cr 314, Hg 0.446 mg/kg).

### Change from L67

`magnesium_fertiliser_split(magnesium, dolomite)` returns (magnesium x M(MgSO4) / M(Mg), dolomite). Under L67 the Mg of
the dolomite was subtracted from the Mg total and the rest, not below 0, was magnesium sulfate, with a warning when the
dolomite carried more Mg than the total. Example 30 kg Mg + 100 kg dolomite: L67 83.297 kg MgSO4, L71 148.573 kg MgSO4
(the 30 kg Mg are now Mg of the other fertilisers only). The heavy metals of the dolomite were counted only through the
Mg total; they are now added from `dolomite_applied` (new row `dolomite_applied` of `hm_fertiliser_row_mapping.csv`).

### Packaging

`packmodel.py` sums the kg of nutrient of the fertilisers (N, P2O5, K2O, Mg, Ca, Zn) and multiplies the
solid part by the existing dilution factors (2.0 WFLDB, 2.0 ecoinvent; legacy, provisional). The stoichiometric Mg
of the dolomite and Ca of quicklime and hydrated lime are added to that total, with the same factors as for the heavy
metals (`fertilisermodel.PRODUCT_TO_NUTRIENT_FACTORS`): 100 kg dolomite -> +13.1805 kg, 100 kg quicklime -> +71.469
kg, 100 kg hydrated lime -> +54.092 kg, solid packaging +2 x these values. Under L67 the Mg of the dolomite was in the
Mg total and so in the packaging; with independent inputs it would otherwise be lost.

### Tests (`tests/legacy_model/test_dolomite_mg_lime.py`)

- Split: 30 kg Mg + 100 kg dolomite -> 148.573 kg MgSO4 and 100 kg dolomite, no warning; dolomite alone -> (0, 100).
- Heavy metals: 100 kg dolomite = 13.1805 kg Mg on the row "Mg magnesium"; 30 kg Mg + 100 kg dolomite = 43.1805 kg Mg;
  100 kg quicklime = 71.469 kg Ca and 100 kg hydrated lime = 54.092 kg Ca on the row "Ca limestone" (rel 1e-5).
- Defaults 0; quicklime and hydrated lime are not inputs of `Co2Model`.
- Packaging (base total 116 kg of nutrient): +13.1805 (dolomite), +71.469 (quicklime), +54.092 (hydrated lime)
  kg in the fertiliser total; solid packaging WFLDB and ecoinvent +2 x these values; liquid packaging unchanged.
- Model sequence (wheat_IT): 30 kg Mg + 100 kg dolomite -> CO2 +47.732 kg, exchanges 100 kg dolomite and 148.573 kg
  MgSO4, more Cd to soil; 100 kg quicklime or hydrated lime -> CO2 (fossil and non-fossil) unchanged, exchange 100 kg,
  more Cd to soil.
- `test_co2_lime_urea.py`: the three tests of the L67 subtraction (rest as MgSO4, warning, model sequence 83.297 kg) are
  replaced by the tests above.

### Regression

| Case | Key | Before | After |
|---|---|---|---|
| wheat_IT, rice_IN, apple_FR | `quicklime_applied`, `hydrated_lime_applied` | (no key) | 0 |

No other key changes: the three cases declare no Mg, dolomite, quicklime or hydrated lime.

## 58. P of compost, other organic fertilisers and solid sewage sludge in SALCA-P (decision L73, 2026-11-25)

Closes walkthrough item B5. Before, the P model counted the P2O5 of liquid sewage sludge only.

### Contents (`data/organic_fertiliser_composition.csv`, column `p2o5_kg_per_t_fm`)

| Type | kg P2O5/t FM | Source |
|---|---|---|
| `composttype_compost` | 3 | GRUDAF 2009 (Flisch et al., AGRARForschung 16 (2)) Table 42, p. 63, compost, median, n = 1038. Printed "P (P2O5) 0,1 (3)": P 0.1 is a misprint (below the printed minimum 0.4, inconsistent with 3 kg P2O5); the P2O5 value is used. |
| `sewagesludge_liquid` | 2.5 | Agribalyse 3.1 Table 142, p. 230, liquid sewage sludge (unchanged) |
| `sewagesludge_dehydrated` | 7.5 | Agribalyse 3.1 Table 142, p. 230, semi-solid sewage sludge |
| `sewagesludge_dried` | 60 | Agribalyse 3.1 Table 142, p. 230, dried sewage sludge |
| `composttype_dried_poultry_manure` | 37.9 | Agribalyse 3.1 Table 142, p. 230, dry poultry droppings |
| `composttype_vinasse` | 0 | Agribalyse 3.1 Table 142, p. 231, concentrated sugar beet vinasse (printed 0) |
| meat and bone meal, castor oil shell, feather meal, horn meal, horn shavings, stone meal | (empty) | No P2O5 in the supplied sources (Table 142 gives none for feather meal): P counted as 0, with a warning when the type is applied |

### Classification (Prasuhn 2006, SALCA-Phosphor)

| P2O5 of | Leaching factor (0.2/80, p. 7) | Run-off factor Fro (p. 13) |
|---|---|---|
| Liquid sewage sludge | yes (unchanged) | slurry term 0.7/80 (unchanged) |
| Dehydrated and dried sewage sludge | no | slurry term 0.7/80 ("Klaerschlamm wird wie Guelle ... beruecksichtigt") |
| Compost types, dried poultry manure included | no | solid manure term 0.4/80 ("Kompost wie Mist") |

`OtherOrganicFertModel.computeP2O5` returns (liquid sludge, dehydrated and dried sludge, compost types) in kg
P2O5/ha; `modelsSequence` passes them to `PModel` as `p2o5_in_liquid_sludge`, `p2o5_in_solid_sludge` and
`p2o5_in_compost`. The slope rule is unchanged: run-off is 0 for a known slope <= 3 %.

### Tests (`tests/legacy_model/test_organic_p.py`, arable land)

| Input | kg P2O5/ha | Fro increment | Leaching factor increment |
|---|---|---|---|
| 10 t compost | 30 | 0.4/80 x 30 = 0.15 | 0 |
| 1 t dehydrated sludge | 7.5 | 0.7/80 x 7.5 = 0.065625 | 0 |
| 1 t dried sludge | 60 | 0.7/80 x 60 = 0.525 | 0 |
| 1 t liquid sludge | 2.5 | 0.7/80 x 2.5 = 0.021875 | 0.2/80 x 2.5 = 0.00625 |
| 1 t dried poultry manure | 37.9 | 0.4/80 x 37.9 = 0.1895 | 0 |
| 1 t vinasse | 0 | 0 | 0 (no warning) |
| 1 t of each type without a P2O5 value | 0 | 0 | 0 (warning) |

Known slope 3 % with compost and sludge: run-off 0.

### Regression

apple_FR (fruit trees, 2000 kg compost = 6 kg P2O5; mineral 30 and solid manure 13.5 kg P2O5): Fro 1.1425 -> 1.1725.

| Case | Key | Before | After | Change |
|---|---|---|---|---|
| apple_FR | `PO4_surfacewater_ro` (kg PO4/ha) | 0.875780 | 0.898776 | +2.6 % |
| apple_FR | `PO4_surfacewater` (drained + run-off) | 0.986163 | 1.009159 | +2.3 % |

Groundwater, drained and erosion P unchanged; wheat_IT and rice_IN unchanged (no compost or sludge).

## 59. CO2 uptake from the Master Data 3.12 carbon of the products (decision L74, 2026-11-26)

Model side of template v3 T23; closes walkthrough item B6 for the model. Before, `CO2_from_yield` was the carbon of
the main product only, with the legacy tables `CARBON_CONTENT_PER_CROP` (kg C/kg DM) and
`WATER_CONTENT_FM_RATIO_PER_CROP`, and the by-products carried no carbon.

### Tables

- `data/crop_main_product.csv` (review table): the reference product of each of the 67 crops. Legacy names from
  `ecospold_main_output_mapping.properties` (sri-crop-tool, `src/main/resources`), aligned with the Master Data 3.12
  sheet IntermediateExchanges by `scripts/check_master_data.py`: 52 ok, 2 renamed (red cabbage, white cabbage),
  4 confirmed by FC on 2026-11-26 (rice -> 'rice, non-basmati', cotton -> 'seed-cotton', hemp -> 'hemp stem,
  dew-retted', mulberry -> 'mulberry leaves'; R9), 1 decision (flax: 'flax straw, dew-retted' or 'flax plant, harvested'), 8 missing (blueberry,
  cassava, cranberry, ginger, guar, citrus lime, raspberry, turmeric: no Master Data 3.12 product).
- `data/coproduct_list.csv` (review table): the Master Data products offered as co-products, seeded with the legacy
  labels of `yield_BP1..3`: straw, coconut husk, biowaste (ok), 'waste wood, untreated' (renamed), linseed for
  "flax seeds" (confirmed by FC, R9), "mulberry" (decision: no mulberry fruit in the Master Data).
- `data/md312_product_properties.csv` (generated, no judgement): for the 60 products named in the two tables, the
  Master Data 3.12 dry mass (kg/kg), water in wet mass (kg/kg), carbon content, non-fossil (kg C/kg DM), price
  (EUR2005 per unit) and by-product classification. One product is flagged: mandarin, dry mass 0.11 but water in
  wet mass 0.457 (sum 0.567 kg, not 1 kg); the model reads the dry mass.

### Model

| Key | Before | After |
|---|---|---|
| `yield_main_product_dry_content` | 1 - legacy water content | Master Data dry mass of the product of the crop |
| `yield_main_product_carbon_content` | legacy `CARBON_CONTENT_PER_CROP` | Master Data carbon content, non-fossil |
| `coproducts` (new optional input) | - | [{"product", "amount" (kg FM per ha and crop cycle), "fate" (removed, left on field)}], default [] |
| `CO2_from_main_product` (new) | - | dry yield x carbon content x 44/12 |
| `CO2_from_yield` | carbon of the main product | `CO2_from_main_product` + sum over removed co-products of fresh mass x dry mass x carbon content x 44/12 |
| `energy_gross_calorific_value` | GCV x dry yield, else 11.5 x `CO2_from_yield` | GCV x dry yield, else 11.5 x `CO2_from_main_product` (main product only) |

Co-products left on field count 0; fate `burned` and a product not in `md312_product_properties.csv` are errors;
the legacy fields `yield_BP1..3_per_crop_cycle` give no carbon (they still feed the heavy-metal export with the
SALCA row "co-product, mean"). The crops without a Master Data product (8 missing and flax) keep the legacy
tables, which no other model reads (legacy, undocumented, provisional).

Master Data 3.12 against legacy carbon content (kg C/kg DM), largest differences: wheat grain 0.465 / 0.424,
grape 0.475 / 0.800, soybean 0.525 / 0.682, sunflower seed 0.780 / 0.843, rape seed 0.574 / 0.471, cashew 0.475 /
0.900, mango 0.42 / 0.75, bell pepper 0.52 / 0.73. Dry mass: apricot 0.540 / 0.147, peach 0.534 / 0.127, chickpea
0.211 / 0.91, coriander 0.078 / 0.919, mint 0.595 / 0.319, sweet corn 0.581 / 0.28.

### Tests (`tests/legacy_model/test_coproduct_carbon.py`)

| Case | Expected |
|---|---|
| wheat grain | carbon 0.4646009 kg C/kg DM, dry mass 0.85 |
| 1000 kg FM straw removed (dry mass 0.85, C 0.4373767) | 1000 x 0.85 x 0.4373767 x 44.0095/12.0107 = 1362.24 kg CO2 |
| the same straw left on field | 0 |
| 1000 kg coconut husk removed (dry mass 1, C 0.52) | 1905.38 kg CO2 |
| apple, 10 000 kg FM, with 1000 kg straw removed | gross energy 11.5 x 2418.366 (main product only); CO2 2418.366 + 1362.24 |

`test_master_data_alignment.py` checks the generated table against the Master Data (skipped on CI).

### Regression

| Case | Key | Before | After | Change |
|---|---|---|---|---|
| wheat_IT | `CO2_from_yield` | 8585.878 | 9405.686 | +9.5 % (C 0.4241 -> 0.4646; dry mass 0.85 unchanged) |
| apple_FR | `CO2_from_yield` | 8361.684 | 8464.28 | +1.2 % (C 0.4318 -> 0.44; dry mass 0.151 -> 0.15) |
| apple_FR | `energy_gross_calorific_value` | 96159.37 | 97339.24 | +1.2 % (proxy 11.5 x CO2) |
| apple_FR | dry yield (`hm_uptake_formula`) | 5285 | 5250 | -0.7 %; `heavymetal_to_soil_minus_uptake_*` +0.01 to +0.74 % |
| rice_IN | `CO2_from_yield` | 7562.43 | 7397.72 | -2.2 % ('rice, non-basmati': C 0.475 -> 0.46412, dry mass 0.869 -> 0.87) |
| rice_IN | `energy_gross_calorific_value` | 78687.9 | 78778.5 | +0.1 % (GCV table x dry yield) |
| rice_IN | `N2o_air` | 2.637089 | 2.637298 | +0.008 % (crop residue N from the dry yield; value updated in `test_rice_ch4.py`) |
| rice_IN | dry yield (`hm_uptake_formula`) | 4345 | 4350 | +0.1 %; `heavymetal_to_soil_minus_uptake_*` -0.004 to -0.27 % |

Snapshots updated with `compare_regression.py --update` after FC's agreement (2026-11-26).

## 60. Heavy metals of the removed co-products (decision L75, 2026-11-26)

Follows L74. The `removed` co-products of the input `coproducts` add to the harvest export of SALCAheavymetal 2023
Eq. 4 (`HeavyMetalExportWithHarvestGenerator`, `hm_export_with_harvest`, then x A_i in `hmmodel`):
fresh mass x Master Data 3.12 dry mass x concentration (mg/kg DM) of a Table 1 row. Co-products left on field
export nothing; fate `burned` is an error. The legacy fields `yield_BP1..3_per_crop_cycle` are unchanged (row
"co-product, mean", DM 0.6, R5).

### Mapping (`data/hm_coproduct_product_mapping.csv`, signed by FC 2026-11-26, R10)

| Master Data product | Crop | Table 1 row | Master Data dry mass | Zn (mg/kg DM) |
|---|---|---|---|---|
| straw | wheat | wheat straw | 0.85 | 9.6 |
| straw | any | co-product, mean | 0.85 | 20.6 |
| coconut husk | any | co-product, mean | 1 | 20.6 |
| biowaste | any | green waste shredding | 0.4 | 71 |
| waste wood, untreated | any | wood chips | 0.8 | 107 |
| linseed | any | main product, mean | 0.909 | 29.1 |

### Tests (`tests/legacy_model/test_coproduct_heavy_metals.py`, 1000 kg FM removed)

| Crop, co-product | Expected |
|---|---|
| wheat, straw | Zn 1000 x 0.85 x 9.6 = 8160 mg; Cd 1000 x 0.85 x 0.2 = 170 mg |
| apple, straw | Zn 1000 x 0.85 x 20.6 = 17 510 mg |
| wheat, straw left on field | 0 |
| coconut husk | Zn 20 600 mg; Hg 150 mg |
| biowaste | Zn 28 400 mg; Pb 8000 mg |
| waste wood, untreated | Zn 85 600 mg |
| linseed | Zn 26 454.5 mg |

### Regression

No change: the regression cases have no co-products.

## 61. Flax, co-product mulberry and the crops without a Master Data product (decision L76, R11, 2026-11-26)

Closes the open points of L74 (section 59).

- **Flax** (R11): reference product 'flax straw, dew-retted', consistent with the default yield (FAOSTAT item 771
  'Flax; raw or retted'). Master Data 3.12: dry mass 0.9, carbon content, non-fossil 0.475 kg C/kg DM (legacy table:
  water 0.11, so dry 0.89; carbon 0.46). Rejected: 'flax plant, harvested' (fresh plant, dry mass 0.18).
  `md312_product_properties.csv` now has 61 products.
- **Co-product 'mulberry'** (R11): removed from `coproduct_list.csv`; 'mulberry leaves' is the main product of the
  crop mulberry and no crop of the tool has it as a co-product.
- **Crops without a Master Data 3.12 product** (L76): blueberry, cassava, cranberry, ginger, guar, citruslime,
  raspberry, turmeric. Signed `not_needed`; they keep `CARBON_CONTENT_PER_CROP` and
  `WATER_CONTENT_FM_RATIO_PER_CROP` (legacy, undocumented, provisional), and `MainProductPropertyGenerator` warns
  when it falls back to them. The writer cannot write their reference product (blocker in
  `docs/java_changes_pending.md`).
- **To report to the Master Data team** (same list as L67 (b) and L69 (c)): no reference product for the 8 crops;
  'mandarin' has dry mass 0.11 but water in wet mass 0.457 (sum 0.567 kg, not 1 kg).

Tests (`test_coproduct_carbon.py`): the 8 crops are the only ones without a product, signed `not_needed` with the
legacy tag, and warn; flax reads the properties of 'flax straw, dew-retted'; 'mulberry' is not a co-product.

Regression: no change (flax and the 8 crops are not in the cases).

## 62. Nitrate leaching from a nitrogen balance, compared with SQCB (decision L77, 2026-11-26)

The balance nitrate is computed next to the SQCB regression and not written (`NModel.last_balance_nitrate`,
`models/nitratebalance.py`, `scripts/compare_nitrate_methods.py`).

Decision of FC (2026-11-26): keep both. SQCB stays the written nitrate and drives EF5; the balance is a check until
the soil mineralisation term Mh is added (COMIFER 2013 Eq. 7-10, pp. 33-35, separate branch), then the replacement is
re-evaluated. Reason: 428 of 1475 default datasets (29 %) give zero leaching with the balance; Sio et al. (2008) start
the balance from the N mineralised the year before (Taula 2, 50-120 kg N/ha) and add the humus mineralisation
(Taula 7, 20-35 kg N/ha), while the balance of the tool has only the crop residue N and N_som. Rejected: replacing
SQCB now; holding the branch until Mh is added.

### Tables

- `sio2008_taula6_leaching.csv`: Taula 6 of Sio et al. (2008), p. 5, transcribed from the page image (the PDF has no
  text layer), checked cell by cell against an independent reading of the page and signed by FC; 56 cells (90 and 60 cm x 100-500 mm, 30 cm x 100, 200, 300 and > 400 mm, x 4 textures), two columns
  (previous crop irrigated in summer; rain-fed summer or winter previous crop). Check: 90 cm, 200 mm, silty gives
  1 - (0.75 + 0.85) / 2 = 0.20 (Anton 2026 Table 4 prints 0.225).
- `sio2008_drainage_factors.csv`: note of Taula 6, 1.00 / 1.10 / 1.20, coefficient never above 1.
- `hwsd2_sio2008_class_mapping.csv`: codes of the HWSD2 lookup tables D_ROOT_DEPTH, D_TEXTURE_USDA and D_DRAINAGE;
  checked against the footnotes of Taula 6 and signed by FC (24 rows).
  Drainage (FC 2026-11-26): E, SE, W, MW -> 1.00; I -> 1.10; P, VP -> 1.20. The reference drainage of HWSD v2.0 is an
  estimate by soil type and topsoil texture and codes ordinary free-draining soils as moderately well drained (report
  Table 2.1: Vitric Andosol, Haplic Podzol, Dystric Cambisol all MW); the topsoil layer D1 uses no W or E class.
  Rejected: MW -> 1.10 and I, P, VP -> 1.20 (first brief), which put 97.5 % of the cropland of all SPAM crops under a
  correction (well 2.5 %, 1.10 74 %, 1.20 23.5 %).
- `hwsd2_leaching_soil_shares.csv` (`build_hwsd_leaching_soil.py`): 2652 rows, coverage >= 0.978, shares sum to 1.
  Cropland of all SPAM crops with the adopted mapping: factor 1.00 76.5 %, 1.10 5.4 %, 1.20 18.1 %.
- `terraclimate1991_2020_climate.csv`: new column `drainage_season_precipitation_mm`; the other columns are unchanged
  by the rebuild (0 changed cells). wheat IT 350, apple FR 424, rice IN 1130 mm/yr. Zero (no month with precipitation
  above PET over the crop area) for pearl millet MX, sugar beet MX and tea ZA.
- `organic_fertiliser_composition.csv`: `n_available_share` and `n_available_source`. COMIFER Table 8 (caption on
  p. 47), KeqN of the cycle for spring maize: sewage sludge rows on p. 46, boues activees liquides urbaines (C/N 4.9)
  0.45, boues activees pateuses filtre a bandes (C/N 5.2) 0.40 (row chosen by FC on 2026-11-09), boues activees
  sechees (C/N 6.0) 0.35; p. 47: fientes de volailles, incorporation immediate 0.65, vinasse de betterave concentree
  0.50.

### Regression cases

| term (kg N per crop cycle) | wheat_IT | apple_FR |
|---|---|---|
| mineral N | 150.0000 | 80.0000 |
| available organic N | 31.5000 | 9.5500 |
| crop residue N | 63.8584 | 0.0000 |
| N uptake | -154.8083 | -36.1000 |
| NH3-N | -29.1858 | -6.4991 |
| NOx-N | -2.0308 | -1.3757 |
| direct N2O-N | -1.2140 | -1.0177 |
| balance | 58.1194 | 44.5575 |
| drainage-season rain of the cycle (mm) | 277 | 424 |
| coefficient | 0.5238 | 0.7356 |
| balance NO3 (kg NO3/ha) | 134.8 | 145.1 |
| SQCB NO3 (kg NO3/ha) | 130.0 | 174.9 |

rice_IN (flooded rice): SQCB only, 161.81 kg NO3. The gaseous losses are those of the SQCB supply S (F3) and the
conversions use the atomic masses of `atomicmass.py` (FC 2026-11-26); the first brief split the same sum (32.4306 and
8.8926 kg N) with 14/17 for NH3. NO3 <-> N with the atomic masses differs by 0.04 % from 62/14.

### Default datasets (crop x country of `default_yield.csv`, without GLO and flooded rice, all inputs default)

1475 datasets, no error. Balance NO3 / SQCB NO3: median 0.21, quartiles 0.00-0.57, range 0-3.1. Median kg NO3/ha:
balance 53.3, SQCB 218.5. Largest differences: potato CR (SQCB 2733, balance 263), strawberry FI (1676, 72),
blueberry FI, potato FI, ID, CL, CA.

Zero balance nitrate: 428 datasets (29 %; SQCB 15, 1 %). All the datasets use default N inputs. Causes: N inputs
below the N uptake 248 (median inputs 61, uptake 91 kg N); inputs above the uptake but negative after the gaseous
losses 179 (median balance -7 kg N); drainage-season rain 0 with a positive balance 1 (sugar beet MX). Origin of the
default mineral N: IFA rate of the crop in the country 1323 datasets (90 %, 25 % zero); 0.8 x default N uptake without
an IFA rate 122 (8 %, 80 % zero: ginger, turmeric, flax, hemp and mint always zero); median IFA rate per kg of yield 30
(2 %, 20 % zero). Crops with an IFA rate and most often zero: sunflower 96 %, soybean 84 %, cotton 78 %, linseed 68 %,
tea 67 %, processing tomato 63 %.

### Moisture of the N contents of the default N uptake (report only)

WFLDB 2017 sheet 4 gives g/kg FM without a moisture (39 crops) and GRUDAF 2009 Tab. 1 none (flax, hemp); the
extracted Ludemann table has a dry mass for 8 crops: sesame the same as the Master Data product; lentil -0.057,
pomegranate -0.090, grape -0.039, millet -0.038 (open point of L77: moisture basis of their N contents); cassava and
guar have no Master Data product. Chick pea: 0.86 against
0.2114 for 'chickpea' of the Master Data 3.12, the dry mass of green peas (comment of the property): open point for
the Master Data team (L77), no workaround.

### Tests (`tests/legacy_model/test_nitrate_balance.py`)

Leached fraction (60 cm loam 250 mm 0.6125; 90 cm sandy 50 mm 0.025; 30 cm clay 700 mm 1.0; 90 cm clay 100 mm 0;
90 cm silty 200 mm 0.20; 30 cm loam 350 mm 0.975), drainage (0.505, 0.46, cap: 0.02), weighted 0.325, drainage-season
rain 570 mm and 285 mm per cycle, available organic N (24.83, 1.05, 13.5, feather meal 0 with a warning), irrigation N
(22.58, 20.0, Taula 9: 14.0, not irrigated 0), the balance terms of wheat_IT and apple_FR, 128.69 kg NO3 with
coefficient 0.5, negative balance, flooded and upland rice.

Regression: no change (the balance nitrate is not written).

## 63. Copper fungicide counted once in agricultural soil (decision L78, 2026-11-27)

Closes walkthrough A8. Before L78 the copper of copper fungicides reached the flow 'Copper' (soil, agricultural,
`fb876e1f-7bc3-54fb-9bb2-c06a863283de`) twice:

1. OLCA-Pest (L65, `models/olcapestmodel.py`): soil, agricultural = (f_soil + f_crop + f_off_field x agri) x m, key
   `pestisoil_fungicides_copper_cu`;
2. SALCAheavymetal 2023 balance (L10, L14, `models/hmmodel.py`): the pesticide metal input of Eq. 2 is
   (1 - f_air - f_OFS) x m = (f_soil + f_crop) x m, written to soil (`heavymetal_to_soil_minus_uptake_cu`), to water
   and in the harvest.

Now OLCA-Pest leaves out the field share (f_soil + f_crop) x m for the active ingredients with
`field_share_in_hm_balance` = yes in `hm_pesticide_mapping.csv` (only `copper_cu`, flow 'Copper'): soil, agricultural =
f_off_field x agri x m (drift to other fields). Air, off-field water and off-field forestry are unchanged. The
dithiocarbamates (mancozeb, metiram, propineb, zineb, ziram) are unchanged: their OLCA-Pest flows are the molecules and
the HM balance counts only their Zn and Mn contents (SALCAheavymetal 2023 Table 1).

Copper reaches the field through the same Excel field `part_fungicides_copper_cu` in both models
(`hm_pesticides_quantities` and `specified_pesticides`, `excelInputMappingRules.py`); the default generator gives only
a total a.i. (`pest_total`), never copper, so no copper is lost.

### apple_FR (3000 g copper, OLCA-Pest scenario SC25, Fruit trees temperate / Fun)

f_air 0.08, f_soil 0.265964823, f_crop 0.620584586, f_off_field 0.033450591; field share f_soil + f_crop =
0.886549409.

| Key (kg/ha) | Before | After |
|---|---|---|
| `pestiair_fungicides_copper_cu` | 0.24 | 0.24 |
| `pestiwater_fungicides_copper_cu` | 0.0016946 | 0.0016946 |
| `pestiforestry_fungicides_copper_cu` | 0.0378517 | 0.0378517 |
| `pestisoil_fungicides_copper_cu` | 2.7204537 | 0.0608055 |
| field share in the HM balance, (f_soil + f_crop) x 3 kg | 2.6596482 | 2.6596482 |

Mass check after L78: 0.24 + 0.0016946 + 0.0378517 + 0.0608055 + 2.6596482 = 3.0000 kg (applied amount). The
agricultural-soil total of 'Copper' falls by 2.6596482 kg; the heavy-metal outputs of Cu are unchanged.

### Tests (`tests/legacy_model/test_copper_pesticide_soil.py`)

Scenario SC25 for apple; apple_FR copper 3000 g: soil 0.0608055, air 0.24, water 0.0016946, forestry 0.0378517 kg;
mancozeb 1000 g keeps (f_soil + f_crop + f_off_field x agri) x 1 kg; mass balance OLCA-Pest + HM field share = 3 kg;
only `copper_cu` is flagged yes.

Regression: apple_FR `pestisoil_fungicides_copper_cu` 2.72045 -> 0.0608055 kg, every other key unchanged; wheat_IT and
rice_IN unchanged (no copper).

## 64. Default seed of six sown crops from ecoinvent 3.12; crops without source flagged (decision L79, 2026-11-27)

Walkthrough C3. The six sown crops without FAOSTAT SUA seed and without TCF rate that have an ecoinvent 3.12 dataset take
their default seed from these datasets (same source and method as the plantings of L47, section 35). Per dataset of
'exchanges (3.12, cut-off).xlsx':

seed [kg/(ha and crop cycle)] = seed input of the crop [kg/kg product] x 10000 / Transformation, from [m2/kg product]

`scripts/build_ecoinvent_seed_rates.py` writes `data/ecoinvent312_seed_rates.csv` (only the derived values per ha):

| Activity | Geography | Seed exchange | kg/(ha and crop cycle) |
|---|---|---|---|
| carrot production | CN, IL, NL, RoW | carrot seed, for sowing | 4.2 each |
| carrot production, conventional, plain region | CH | carrot seed, Swiss integrated production, at farm | 1.6 |
| carrot production, organic, plain region | CH | carrot seed, Swiss integrated production, at farm | 1.2 |
| sugar beet production | DE, FR, RU, RoW, US | sugar beet seed, for sowing | 3.0, 2.0, 3.0, 2.1, 2.1 |
| sugar beet production, conventional / organic, plain region | CH | sugar beet seed, for sowing | 2.1, 2.1 |
| sweet corn production | HU, RoW, TH | maize seed, Swiss integrated production, for sowing | 15.0, 21.7996, 16.0 |
| sweet corn production | US-CA, US-FL, US-MN, US-OR, US-WA, US-WI | maize seed, for sowing | 9.49774, 11.0807, 12.2679, 12.2729, 12.2729, 9.68475 |
| flax straw production, dew-retted | RER | linseed seed, at farm | 115.0 |
| hemp stem production, dew-retted | FR | linseed seed, for sowing | 47.2603 |
| coriander production | IN, RoW | linseed seed, at farm | 45.0 each |

Not counted, because they are not seed of the crop: the grass seed of the four Swiss datasets ('grass seed, Swiss
integrated production, for sowing' or 'grass seed, organic, for sowing': green manure, not seed of the crop; with it the Swiss
carrot would get 31.6 kg/ha) and 'planting, by row crop planter' of the US sweet corn datasets (an operation, in ha). Rejected: 'flax
production' IN and RoW, 60 kg/ha of linseed seed for 'flax plant, harvested' (the fresh plant, rejected as product of
flax in R11).

Defaults (`defaultMatrixSeed._ecoinvent_means`, the rule of L47): country = mean of its datasets, GLO = RoW or, without
RoW, the mean of all geographies.

| Crop | Legacy GLO | New GLO | Countries |
|---|---|---|---|
| carrot | 4.2 | 4.2 | CN, IL, NL 4.2; CH 1.4 |
| sugar beet | 2.1 | 2.1 | DE 3.0, FR 2.0, RU 3.0, US 2.1, CH 2.1 |
| sweet corn | 25 | 21.80 | HU 15.0, TH 16.0, US 11.18 |
| flax | 0 | 115.0 (RER) | none |
| hemp | 0 | 47.26 (FR) | FR 47.26 |
| coriander | 0 | 45.0 | IN 45.0 |

Sweet corn RoW, limit recorded by FC (2026-11-27): seed 0.00153831 kg/kg, transformation 0.705657 m2/kg (14,171 kg/ha per crop cycle),
occupation 0.214672 m2a/kg (123 days), no yield comment on the reference product; the seed comment states 'Sowing
density: 16kg/ha' (Nordby et al. 2004), which at this transformation would be 0.00112905 kg/kg. TH (same comment) gives
16.0 kg/ha. The method value 21.8 is kept, without correction by hand.

Crops without source (11): the legacy value, or 0 when the legacy table has none (legacy, undocumented, provisional),
with a warning naming the crop and the field each time the default is used:

| Field | Crops | Legacy value |
|---|---|---|
| `seeds` | cassava, guar | 0 |
| `seeds` | turmeric | 100 kg/ha (kept by FC, O7) |
| `nb_seedlings` | chilli, eggplant, ginger | 0 |
| `nb_seedlings` | raspberry | none -> 0 |
| `nb_planted_trees` | sugarcane, blueberry, cranberry, pineapple | none -> 0 |

For blueberry, cranberry, pineapple and raspberry (exchange 'fruit tree seedling, for planting' in
`seed_exchange_mapping.csv`) the warning adds that the dataset has no planting input although the exchange exists.

Code: `defaultGeneration.SowingDefaultGenerator` (field `seeds`, base of `PlantingDefaultGenerator`) looks up the crop in
its table; a crop in no table raises KeyError (before: `SafeDefaultGenerator("unsafe_seeds", 0.0)` and
`SeedQuantitiesDefaultGenerator` turned any KeyError into 0). The legacy plantings are not multiplied by the orchard
lifetime (all are 0).

### Tests (`tests/legacy_model/test_ecoinvent_seed_defaults.py`)

Expected values through the default generator (tolerance 1 %): carrot GLO 4.2, NL 4.2, CH 1.4; sugar beet GLO 2.1,
DE 3.0, FR 2.0, CH 2.1, US 2.1; sweet corn GLO 21.8, HU 15.0, TH 16.0, US 11.18; flax GLO 115; hemp GLO and FR 47.26;
coriander GLO 45; a country without dataset takes GLO; each of the 11 crops without source gives its legacy value and
exactly one warning; a template value gives no warning; a crop in no table raises KeyError; slow test: the table equals
a rebuild from the exchanges file. `test_default_seed.py`: sugar beet DE 2.1 -> 3.0. `test_planting_defaults.py`: the
legacy plantings warn.

Regression: wheat_IT, rice_IN and apple_FR unchanged (sourced seed defaults or own plantings).

## 65. Soil N mineralisation Mh of SALCA-NO3 in the nitrogen balance (decision L80, 2026-11-30)

The nitrogen balance of L77 (section 62) gave zero leaching for 428 of the 1475 default datasets (29 %): it had no soil
mineralisation. L80 adds the term Mh of SALCA-NO3 and removes the crop residue N. SQCB stays the written nitrate
(D-C); the regression snapshots are unchanged.

### Method

    Mh_yr           = 120 x corr_clay_humus x corr_dens x corr_LU x f_climate        [kg N/(ha yr)]
    balance         = mineral N + available organic N + N_som + irrigation water N + Mh_yr x t
                      - N uptake - NH3-N - NOx-N - direct N2O-N                        [kg N per crop cycle]
    corr_clay_humus = 1 + (humus - 2) x (0.04 - 0.001 x (clay - 15)) - 0.01 x (clay - 15), humus <= 15, clay <= 50
    corr_dens       = bulk density [kg/m3] / 1350;  corr_LU = 1
    f_climate       = min(1, max(0.5, (120 - 6.02 x (10.16 - T)) / 120)),  6.02 = (120 - 91.7) / 4.7

| Parameter | Value | Source |
|---|---|---|
| Valley mineralisation | 120 kg N/(ha yr) | Richner et al. (2014) Table 3, p. 11; Annex 1 section 3.3.1, p. A11 (144 reduced to 120) |
| Mountain mineralisation | 91.7 kg N/(ha yr) | Annex 1 p. A11 and Table 14, p. A12 (Table 3 rounds to 92) |
| Valley mean annual temperature | 10.16 degC | Fig. 5, p. A14, mean of the 12 monthly valley values read from the vector coordinates of the PDF figure |
| Valley - mountain temperature | 4.7 degC | Annex 1 section 4, p. A14 (valley - hill 0.8) |
| Clay/humus correction | 2 %, 15 %, 0.04, 0.001, 0.01, caps 15 % and 50 % | Agroscope SALCA v1.0.1, SALCAnitrate_field.py lines 648-651 |
| Reference bulk density | 1350 kg/m3 | SALCAnitrate_field.py line 659 |
| Humus per organic carbon | 1.72 | COMIFER (2013) p. 33 |
| Floor of f_climate | 0.5 | FC (no document) |

Checks against the sources:

- Fig. 5 (vector coordinates, axis 0 to 20 degC): valley 1.3, 2.7, 6.7, 9.2, 14.3, 17.0, 19.5, 19.5, 14.7, 10.3, 5.0,
  1.9 degC, mean 10.16; hill 9.35; mountain 5.45; valley - 4.7 = 5.46. The brief used 10.1; FC chose 10.16.
- Table 3 (p. 11) prints the annual sums 120, 110, 92; its monthly integers add to 121, 114 and 92 (hill March 3 and
  April 8 against 2.5 and 6.7 in Table 14). Table 14 (p. A12) decimals add to 120.1, 110.0 and 91.6; the code CSVs
  Mineralisation1-3.csv to 120.0, 110.0 and 91.67. The printed 120 is the base of Mh (FC; both tables signed in
  `salca2014_mineralisation_monthly.csv`).
- COMIFER (2013) Table 5, p. 39: Mr of incorporated cereal straw -20 kg N/ha (balance opened at the end of winter),
  -10 (opened in April): the net effect of the residues is already in the soil mineralisation.

Aggregation (`scripts/build_salca_mh.py`, `data/salca_mh_soil_climate.csv`, 2652 rows, coverage >= 0.999): per HWSD
v2.0 soil unit of layer D1 humus = ORG_CARBON x 1.72, clay, corr_clay_humus and corr_dens (BULK g/cm3 x 1000; every unit
with clay and organic carbon has a bulk density); mapping unit = SHARE-weighted mean; SPAM cell = mean of the HWSD cells
with data; T per SPAM cell = 2 x 2 mean of the TerraClimate cells; Mh_yr per SPAM cell, then the mean over the SPAM 2020
physical area of the crop in the country (mean of the cell products). The humus column is the mean before the cap at
15 % (FI up to 24 %).

Residue N: Table 3 is a net field mineralisation (Annex 1 ch. 3: N uptake - N fertiliser + (Nmin autumn - Nmin spring)
on fertilised fields whose residues are returned), so the residue N incorporated every year is already inside the 120 kg
N/ha; adding the gross residue N (IPCC F_CR) would count it twice at steady state. The residue N stays in the direct N2O
(L64). N_som (net SOC loss) stays in the balance.

### Inputs of Mh over the 1475 default datasets

| variable | min | 5 % | 25 % | median | 75 % | 95 % | max |
|---|---|---|---|---|---|---|---|
| humus % | 0.86 | 1.98 | 2.57 | 3.21 | 5.28 | 8.23 | 23.94 |
| clay % | 11.8 | 16.2 | 21.4 | 24.1 | 27.2 | 33.0 | 41.2 |
| corr_clay_humus | 0.762 | 0.839 | 0.902 | 0.943 | 0.990 | 1.127 | 1.427 |
| corr_dens | 0.638 | 0.851 | 0.959 | 1.011 | 1.048 | 1.090 | 1.152 |
| mean annual temperature degC | 2.53 | 7.56 | 11.79 | 17.74 | 23.07 | 26.79 | 28.32 |
| f_climate | 0.617 | 0.843 | 0.995 | 1.000 | 1.000 | 1.000 | 1.000 |
| Mh_yr kg N/(ha yr) | 73.0 | 92.7 | 105.5 | 113.2 | 117.0 | 121.9 | 140.9 |

f_climate < 1 for 794 datasets (54 %), but most at 0.99x (a few cold cells in the crop area); f_climate < 0.95 for 176
datasets: CA 33, UA 32, PL 31, RU 31, FI 22, US 14, CN 13. Countries with a median f below 0.99 or a minimum below 0.95:

| country | datasets | with f < 1 | median T degC | median f | min f |
|---|---|---|---|---|---|
| CA | 33 | 33 | 6.82 | 0.832 | 0.617 |
| CH | 30 | 30 | 9.90 | 0.984 | 0.974 |
| CN | 57 | 44 | 15.43 | 0.980 | 0.765 |
| DE | 25 | 25 | 9.55 | 0.965 | 0.956 |
| FI | 22 | 22 | 4.93 | 0.737 | 0.700 |
| PL | 31 | 31 | 8.83 | 0.933 | 0.926 |
| RU | 34 | 32 | 8.04 | 0.868 | 0.670 |
| UA | 34 | 34 | 9.05 | 0.938 | 0.892 |
| US | 52 | 43 | 14.57 | 0.984 | 0.731 |

corr_clay_humus > 1.4 (warning): 10 datasets, all FI (organic soils; humus capped at 15 % in the formula):

| crop | country | humus % | clay % | corr_clay_humus | Mh_yr |
|---|---|---|---|---|---|
| wheat | FI | 23.94 | 13.2 | 1.427 | 84.7 |
| rapeseed | FI | 19.86 | 12.7 | 1.422 | 93.3 |
| apple, blueberry, pear, raspberry, strawberry_fresh, strawberry_processing | FI | 23.47 | 13.5 | 1.416 | 84.8 |
| oat | FI | 20.03 | 13.2 | 1.409 | 92.5 |
| linseed | FI | 21.49 | 13.4 | 1.407 | 89.7 |

### Regression cases

| | Mh_yr | t | Mh x t | balance kg N | coefficient | balance NO3 | L77 balance NO3 | SQCB NO3 |
|---|---|---|---|---|---|---|---|---|
| wheat_IT | 118.02 | 0.7917 | 93.43 | 87.69 | 0.5238 | 203.3 | 134.8 | 130.0 |
| apple_FR | 121.43 | 1 | 121.43 | 165.99 | 0.7356 | 540.5 | 145.1 | 174.9 |
| rice_IN | 111.78 | | | flooded: SQCB only | | | | 161.8 |

wheat_IT: 150 + 31.5 + 93.4325 - 154.8083 - 29.1858 - 2.0308 - 1.2140 = 87.6935 (L77: 58.1194 with the residue N
63.8584). apple_FR: 80 + 9.55 + 121.43 - 36.1 - 6.4991 - 1.3757 - 1.0177 = 165.9875 (no residue N). Tests with the fixed
inputs of the brief (Da 1300, f 1): wheat_IT Mh_yr 103.99, x 0.792 = 82.36, balance 76.62, 177.7 kg NO3/ha; apple_FR
111.74, balance 156.30, 509.0 kg NO3/ha. apple_FR is accepted as a written limit (FC): the cause is the orchard N uptake
of 36 kg N/ha and the missing sward term, not Mh. Open point: perennial crop N uptake.

### Default datasets (`scripts/compare_nitrate_methods.py`)

| | L77 | L80 |
|---|---|---|
| zero balance nitrate | 428 (29 %) | 59 (4 %; 57 negative balance, 2 without drainage-season rain) |
| balance NO3 / SQCB NO3, median (quartiles) | 0.21 (0-0.57) | 1.05 (0.51-1.69), range 0-3.82 |
| median kg NO3/ha, balance against SQCB | 53 against 218 | 282.9 against 218.5 |

Split by the temperature factor:

| group | datasets | ratio median (quartiles) | zero balance nitrate | median balance / SQCB kg NO3/ha |
|---|---|---|---|---|
| f_climate = 1 | 681 | 1.34 (0.71-1.93) | 14 (2 %) | 306.2 / 208.7 |
| f_climate < 1 | 794 | 0.84 (0.42-1.46) | 45 (6 %) | 253.7 / 229.8 |
| f_climate >= 0.95 | 1299 | 1.17 (0.63-1.77) | 45 (3 %) | 303.7 / 216.6 |
| f_climate < 0.95 | 176 | 0.41 (0.23-0.65) | 14 (8 %) | 119.4 / 236.1 |

Zero balance nitrate by cause: N inputs below the N uptake 42 (median balance -93.3 kg N), N inputs above the uptake but
negative after the gaseous losses 15, drainage-season rain 0: 2. By crop: sugar beet 9 of 23, tomato fresh and processing
8 of 38 each, bell pepper and chilli 6 of 36 each, cotton 4 of 23, coconut 3 of 16. Highest ratios: cassava GH 3.82,
sweet corn CI 3.67, mandarin MX 3.63, sweet corn PE 3.59, orange MX 3.44, pear MX 3.43, sweet corn CN 3.43, orange CI 3.40,
lemon and lime CN 3.36.

The 20 largest absolute differences (balance - SQCB, kg NO3/ha and crop cycle):

| crop | country | SQCB NO3 | balance NO3 | difference | balance kg N | rain mm | coefficient |
|---|---|---|---|---|---|---|---|
| potato | CR | 2732.8 | 413.3 | -2319.5 | 129.1 | 2674 | 0.723 |
| strawberry_fresh | FI | 1675.5 | 284.0 | -1391.5 | 113.6 | 336 | 0.565 |
| strawberry_processing | FI | 1675.5 | 284.0 | -1391.5 | 113.6 | 336 | 0.565 |
| blueberry | FI | 1679.7 | 305.7 | -1374.0 | 122.3 | 336 | 0.565 |
| cabbage_red | CR | 1940.8 | 596.5 | -1344.3 | 163.5 | 2769 | 0.824 |
| cabbage_white | CR | 1940.8 | 596.5 | -1344.3 | 163.5 | 2769 | 0.824 |
| potato | FI | 1449.6 | 114.2 | -1335.3 | 49.7 | 333 | 0.519 |
| potato | ID | 1507.4 | 302.6 | -1204.9 | 98.4 | 2467 | 0.694 |
| cabbage_red | ID | 1607.2 | 476.9 | -1130.3 | 153.9 | 2430 | 0.700 |
| cabbage_white | ID | 1607.2 | 476.9 | -1130.3 | 153.9 | 2430 | 0.700 |
| cabbage_red | FI | 1153.4 | 56.4 | -1097.1 | 24.3 | 351 | 0.525 |
| cabbage_white | FI | 1153.4 | 56.4 | -1097.1 | 24.3 | 351 | 0.525 |
| potato | CA | 1413.9 | 332.3 | -1081.5 | 111.2 | 583 | 0.675 |
| potato | CL | 1404.6 | 358.7 | -1045.9 | 124.9 | 1076 | 0.649 |
| ginger | ID | 1141.6 | 132.7 | -1008.9 | 43.0 | 2148 | 0.697 |
| wheat | FI | 1167.0 | 198.5 | -968.5 | 79.1 | 336 | 0.567 |
| potato | NL | 1249.9 | 336.1 | -913.7 | 96.6 | 492 | 0.786 |
| bellpepper | FI | 901.3 | 0.0 | -901.3 | -93.7 | 351 | 0.525 |
| onion | CR | 1571.7 | 675.2 | -896.6 | 199.8 | 2373 | 0.764 |
| sugarcane | CN | 384.8 | 1254.5 | +869.7 | 380.7 | 1113 | 0.744 |

### Files

- `data/salca2014_mineralisation_monthly.csv` (new, signed by FC), `data/salca_mh_parameters.csv` (new),
  `data/salca_mh_soil_climate.csv` (new, built by `scripts/build_salca_mh.py` with `.venv-gis`).
- `src/legacy_model/models/soilmineralisation.py` (new), `models/nmodel.py` (input `soil_mineralisation_n`, term
  `soil_mineralisation_n`, `crop_residue_n` removed from the balance and from its dict), `defaultGeneration.py` and
  `defaultTables.py` (default per crop and country, row all_crops as fallback).
- `scripts/compare_nitrate_methods.py`: Mh in the terms and in the zero causes, distributions of the inputs of Mh, split
  by f_climate, datasets with corr_clay_humus > 1.4. `scripts/build_hwsd_soil.py`: `spam_cell_means` for any number of
  variables (output unchanged).
- Tests: `tests/legacy_model/test_soil_mineralisation.py`; the balance terms of `test_nitrate_balance.py` updated.
- TerraClimate tmax and tmin are now read by a build script (`data/external_data/README.md`).

## 66. Nitrate of the nitrogen balance written for the annual crops; perennial Mh, tree N requirement and livestock units (decision L81, 2026-12-03)

Decisions DC-1 to DC-5 of FC (2026-11-30 and 2026-12-03), implemented in `models/nmodel.py`,
`models/nitratebalance.py` (`written_method`, `is_perennial`, `tree_n_requirement`) and `models/soilmineralisation.py`
(`corr_lu`, `perennial_divisor`); data `data/tree_n_requirement.csv` and three rows of `data/salca_mh_parameters.csv`.

| | Rule |
|---|---|
| DC-1 written nitrate | Balance for the annual crops that are not flooded and for upland rice; SQCB for the 30 perennial crops and flooded rice. The written NO3-N enters EF5. Both methods are computed for every crop. |
| DC-2 perennial Mh | Mh / 1.2 (intensive permanent grassland, Richner et al. 2014 section 5.2.5, p. 15) |
| DC-3 tree N requirement | `tree_n_requirement_n` = per_t_fruit x yield [t per crop cycle] or per_ha x t, subtracted in the balance only |
| DC-4 zeros | Negative balance -> 0 with a warning when the balance is written |
| DC-5 livestock units | corr_LU = 1 + 0.1 x (LU - 1), LU = manure N applied per year / 110 kg N per DGVE |

Balance (kg N per ha and crop cycle):

    balance = mineral N + available organic N + N_som + irrigation water N + Mh_yr x corr_LU x t (/ 1.2 perennial)
              - N uptake - tree N requirement - NH3-N - NOx-N - direct N2O-N

### Sources of the new parameters

| Parameter | Value | Source (checked in the PDF) |
|---|---|---|
| Perennial divisor | 1.2 | Richner et al. (2014) section 5.2.5, p. 15: Mh of permanent grassland reduced by 1.2 (intensive), 1.72 (medium), 2.24 (extensive) |
| N per DGVE | 110 kg N/yr | Richner et al. (2014) list of abbreviations, p. 24 (dairy cow 6000 kg milk); GRUDAF 2009 Table 35: dairy cow 6500 kg milk 115 kg N |
| Change per DGVE | 10 % | Richner et al. (2014) section 5.2.3, p. 14: monthly mineralisation +/- 10 % per DGVE/ha of deviation from 1 DGVE/ha; SALCA code line 654 (min_incr_LU) |

The brief gave p. 15 for the 110 kg N and the 10 %; the PDF has them on p. 24 and p. 14.

Tree N requirement (`data/tree_n_requirement.csv`, signed by FC):

| Crop | Value | Derivation |
|---|---|---|
| apple, pear | 79.0 kg N/(ha yr) | GRUD 2017 Modul 13 Table 2 (Batjer et al. 1952), 40 t/ha: fruit 20 + leaves 43 + wood 15.5 + buds and fallen wood 10.5 + prunings 10 = 99; minus the fruit (yield term) |
| apricot | 2.77 kg N/t | Vida Rural 2008 n. 262 (Aragon) cuadro II-III: 5.2 kg N/t x (1 - 0.467 fruit share) |
| peach, almond | 2.56 kg N/t | same, 4.8 kg N/t; almond proxy peach (whole fruit) |
| orange (fresh, processing) | 4.62 kg N/t | Vida Rural 2006 n. 237 (IVIA) cuadro I: adult tree 667 g N gross, 453 g net of the 32 % translocated from the old leaves; cuadro II 416 trees/ha (6 x 4 m): 188 kg N/ha - fruit N 49.3 at 30 t = 139 / 30 t |
| mandarin | 5.22 kg N/t | 454 trees/ha (5.5 x 4 m): 206 - 49.3 = 157 / 30 t |
| lemon, citruslime | 2.66 kg N/t | 285 trees/ha (7 x 5 m): 129 - 49.3 = 80 / 30 t |
| olive | 5.1 kg N/t | Vida Rural 1997 n. 49 (Jaen): 25 kg N/ha at 80 trees/ha and 2.6 t/ha, minus fruit N 11.8 = 13.2 / 2.6 t |
| grape | 30 kg N/(ha yr) | COMIFER 2013 vine sheet: lower bound of 30-60 kg N/ha (6-10 t/ha), provisional proxy |
| 15 crops without source | 0, warning | banana, cashew, cocoa, coconut, coffee (2), mango, palm, pineapple, pomegranate, tea, mulberry, blueberry, raspberry, cranberry |
| asparagus (2), sugarcane | 0 | residues or whole plant already in the N uptake (L28) |

Check: Richtlinien fuer die sachgerechte Duengung im Obstbau (AT) section 3.3.2: uptake of an orchard 70-80 kg N/ha
against a removal with the fruit of 30-60 kg N/ha.

The warning rows are marked in a column `no_source_warning` added to the signed table: DC-3 lists asparagus and
sugarcane as 0 without warning, although their source cell is empty like the 15 warning rows. FC approved the column on 2026-12-03 as part of the signature of the table (30 rows signed, 15 with yes).

The warning of the tree term without a source does not fire as long as the perennial crops are not written (DC-1): it becomes active with the re-evaluation of DC-1 for the perennial crops; until then the report counts the rows.

### Regression cases

| | written method | Mh_yr | corr_LU | Mh in the balance | tree N | balance kg N | coefficient | balance NO3 | SQCB NO3 |
|---|---|---|---|---|---|---|---|---|---|
| wheat_IT | balance | 118.02 | 0.95282 (58.105 kg N/yr, LU 0.52823) | 89.0246 (x 0.791667) | 0 | 83.2857 | 0.523756 | 193.10 | 129.96 |
| apple_FR | SQCB | 121.43 | 0.92318 (25.5 kg N/yr) | 93.4183 (/ 1.2) | 79.0 | 58.9758 | 0.735631 | 192.05 | 174.91 |
| rice_IN | SQCB | 111.78 | | | | flooded: no balance | | | 161.81 |

| Output (kg/ha) | wheat_IT before | wheat_IT after |
|---|---|---|
| nitrate to groundwater | 90.9731 | 135.172 |
| nitrate to surface water | 38.9885 | 57.931 |
| N2O | 3.23644 | 3.48295 |

wheat_IT: NO3-N 83.2857 x 0.523756 = 43.6214 kg N; NO3 x 62.0049/14.0067 = 193.10, split 0.7 / 0.3 (drained_part
0.3); N2O 3.2364 + (43.6214 - 29.3579) x 0.011 x 44.013/28.0134 = 3.48295. The brief rounded the coefficient to 0.5238
(NO3-N 43.6250, 135.18 / 57.94 / 3.4830); the model, the snapshot and the tests use the exact coefficient. NOx unchanged. apple_FR and rice_IN: all
outputs unchanged (SQCB written); the apple_FR balance is a check, 540.5 -> 192.05 kg NO3/ha (L80 -> L81).

### Default datasets (`scripts/compare_nitrate_methods.py`)

| Group | datasets | main before L81: ratio median (quartiles), zeros | L81: ratio median (quartiles), zeros | median balance / SQCB kg NO3/ha |
|---|---|---|---|---|
| annual, balance written | 878 | 0.81 (0.39-1.41), 53 | 0.76 (0.36-1.32), 57 | 212.3 / 221.5 |
| perennial, SQCB written | 597 | 1.46 (0.84-2.05), 6 | 0.80 (0.37-1.30), 46 | 203.8 / 217.0 |
| flooded rice, SQCB written | 29 | no balance | no balance | |
| all | 1475 | 1.05 (0.51-1.69), 59 | 0.78 (0.36-1.31), 103 | 210.2 / 218.5 |

Zeros by cause (L81): annual 41 with N inputs below the N uptake, 15 negative after the gaseous losses, 1 without
drainage-season rain; perennial 32, 13 and 1. corr_LU of the default datasets: annual median 0.936 (0.901-1.255, 41
above 1), perennial 0.917 (0.903-1.077): the default manure is mostly below 110 kg N per year. Mulberry and pomegranate
have no default yield and no default dataset.

Perennial crops (balance as a check), median balance NO3 / SQCB NO3 per crop with corr_LU and at corr_LU = 1 (the
expected values of FC, computed at corr_LU = 1, are reproduced exactly):

| crop | datasets | ratio | ratio at corr_LU = 1 (expected) | zeros (at corr_LU = 1) | median tree N kg N/ha |
|---|---|---|---|---|---|
| apple | 31 | 0.35 | 0.41 (0.41) | 4 (1) | 79.0 |
| pear | 31 | 0.35 | 0.41 (0.41) | 5 (2) | 79.0 |
| orange_fresh | 29 | 0.23 | 0.31 (0.31) | 8 (8) | 79.8 |
| mandarin | 22 | 0.02 | 0.07 (0.07) | 10 (7) | 99.4 |
| lemon, citruslime | 25 | 0.84 | 0.98 (0.98) | 1 (1) | 50.0 |
| apricot | 25 | 1.06 | 1.12 (1.12) | 0 (0) | 17.5 |
| peach | 27 | 0.75 | 0.85 (0.85) | 0 (0) | 32.9 |
| olive | 13 | 1.33 | 1.44 (1.44) | 0 (0) | 12.6 |
| almond | 15 | 1.27 | 1.38 (1.38) | 1 (1) | 3.7 |
| grape | 31 | 1.01 | 1.08 (1.08) | 0 (0) | 30.0 |

215 of the 597 perennial datasets have a tree term of 0 without a source (warning in the written mode, counted by the
report; the warning stays silent until DC-1 is re-evaluated for the perennial crops). Orange and mandarin: the IFA mineral N rates of MX and CI are below the citrus requirement (open point).

### Checks of DC-1

Mass balance (1475 default datasets, main before L81): the SQCB NO3-N exceeds the N surplus of the balance in 249
datasets and all the N inputs (mineral, available organic, N_som, irrigation water, Mh) in 44 (FI, CR, CA, EC, ID).
With L81: 417 and 52. Both sets are reported: L81 lowers Mh in the balance (corr_LU, median 0.936 for the annual
and 0.917 for the perennial crops, and the perennial divisor 1.2), so the N surplus falls and SQCB exceeds it more
often; the SQCB values themselves do not change.

FracLEACH check, NO3-N / (mineral N + available organic N), median of the 1475 default datasets: main before L81
SQCB 0.63, balance 0.74; L81 SQCB 0.63, balance 0.54 (annual crops: SQCB 0.60, balance 0.53), the balance lower for
the same reason, against FracLEACH of IPCC
2019 Table 11.3, 0.24 (0.01-0.73): both methods leach more than the IPCC default; kept as a limit.

## 67. Nitrate of the nitrogen balance written for 13 perennial crops; citrus floor of the default mineral N (decision L82, 2026-12-03)

Decisions DC-6 to DC-9 of FC (2026-12-03), the re-evaluation of DC-1 (L81) for the perennial crops. Implemented in
`models/nitratebalance.py` (`written_method`), `defaultGeneration.py` (`MineralNitrogenDefaultGenerator.floor`,
`without_floor`) and `dataloader.py` (`perennial_nitrate_written_methods`, `mineral_n_floor_crops`); data: two new
columns of `data/tree_n_requirement.csv`, signed by FC in the pull request.

| | Rule |
|---|---|
| DC-6 scope | Balance written (and its NO3-N in EF5) for apple, pear, apricot, peach, almond, the 5 citrus crops, asparagus green and white, sugarcane; SQCB for olive, grape, the 15 crops with a tree term of 0 without a source and flooded rice. Column `nitrate_written_method` (balance or sqcb) |
| DC-7 citrus floor | Default mineral N = max(default of L33 / L34 / level 1, N uptake + tree N requirement), only for `mineral_n_floor` = yes (5 citrus crops) and only when the provider gives no mineral N; manure not subtracted; warning 'default mineral N raised to the N uptake + tree N requirement (x kg N; decision L82)' |
| DC-8 asparagus, sugarcane | Balance written: no missing term (residues or whole plant in the N uptake, L28) |
| DC-9 warnings | Negative-balance warning (DC-4) active for the DC-6 crops; 'tree N requirement not available' silent (none of the 15 crops is written) |

Floor (kg N per ha and crop cycle):

    floor = nitrogen_uptake_by_crop + tree N requirement
          = yield x N per kg of fruit + 18.6 (L32)  +  per_t_fruit x yield [t] (DC-3)

### Regression cases

| Output (kg/ha) | apple_FR 86f479b | apple_FR L82 |
|---|---|---|
| nitrate to groundwater | 157.418 | 172.849 |
| nitrate to surface water | 17.4909 | 19.2054 |
| N2O | 2.39456 | 2.46150 |

apple_FR gives the mineral N (80 kg N), so the floor does not apply. Written NO3-N: balance 43.3844 (58.9758 kg N x
coefficient 0.735631) instead of SQCB 39.512; NO3 192.054 split 0.9 / 0.1 (drained_part 0.1); N2O 2.39456 + (43.3844
- 39.512) x 0.011 x 44.013 / 28.0134 = 2.46150. NH3 and NOx unchanged. wheat_IT and rice_IN: all outputs unchanged.

### Default datasets (open ground, all inputs default)

| Dataset | Mineral N 86f479b -> L82 (kg N/ha) | Written NO3 86f479b -> L82 (kg/ha) |
|---|---|---|
| orange_fresh ES | 45.67 -> 150.09 (= U 53.10 + tree 96.99) | 117.95 (SQCB) -> 126.56 (balance) |
| mandarin ES | 45.67 -> 149.11 | 119.81 -> 126.00 |
| lemon ES | 45.67 -> 101.14 | 118.20 -> 136.78 |
| orange_fresh MX | 116.66, unchanged (floor 107.76) | 172.73 -> 278.36 |

Groups of the 597 perennial default datasets (`scripts/compare_nitrate_methods.py`; groups from
`data/tree_n_requirement.csv`; SQCB above the surplus: SQCB NO3-N > max(balance, 0)):

| Group | Written | Datasets | Balance / SQCB median | SQCB above the N surplus |
|---|---|---|---|---|
| (a) apple, pear, apricot, peach, almond | balance | 129 | 0.51 (0.27-1.03) | 46 |
| (b) citrus (5 crops) | balance | 130 | 0.40 (0.07-1.09) without the floor -> 0.89 (0.64-1.27) with it | 68 without the floor, 24 with it |
| (c) olive, grape | SQCB | 44 | 1.20 (0.69-1.47) | 1 |
| (d) 15 crops with a tree term of 0 without a source | SQCB | 215 | 1.11 (0.67-1.53) | 39 |
| asparagus (2), sugarcane | balance | 79 | 0.74 (0.44-1.15) | 22 |

Balance written for 338 perennial datasets (a 129, b 130, asparagus and sugarcane 79), SQCB for 259 (c 44, d 215).
Median written NO3 of the 338: 197.3 kg/ha at 86f479b (SQCB, citrus without the floor) -> 200.8. Zero written nitrate
in 12 of them: almond IL, apple FI, NZ, RU, UA, pear FI, KE, NZ, RU, UA, sugarcane CO, KE (negative balance; in (a)
5 with N inputs below the N uptake incl. the tree term, 5 negative after the gaseous losses); 0 in citrus. Annual
crops unchanged: ratio median 0.76, 57 zeros. The warning 'tree N requirement not available' would fire for 0
datasets (the 215 rows without a source are all on SQCB).

Per crop (balance / SQCB median; tree N per ha and crop cycle, median):

| Crop | Group | Written | Datasets | Ratio median | Zero balance | Tree N kg N/ha |
|---|---|---|---|---|---|---|
| apple | a | balance | 31 | 0.35 | 4 | 79.0 |
| pear | a | balance | 31 | 0.35 | 5 | 79.0 |
| apricot | a | balance | 25 | 1.06 | 0 | 17.5 |
| peach | a | balance | 27 | 0.75 | 0 | 32.9 |
| almond | a | balance | 15 | 1.27 | 1 | 3.7 |
| orange_fresh, orange_processing | b | balance | 29 each | 0.87 | 0 | 79.8 |
| mandarin | b | balance | 22 | 0.79 | 0 | 99.4 |
| lemon, citruslime | b | balance | 25 each | 1.10 | 0 | 50.0 |
| asparagus_green, asparagus_white | - | balance | 29 each | 0.71 | 0 | 0 |
| sugarcane | - | balance | 21 | 1.03 | 2 | 0 |
| olive | c | SQCB | 13 | 1.33 | 0 | 12.6 |
| grape | c | SQCB | 31 | 1.01 | 0 | 30.0 |

### Citrus floor (DC-7)

The floor raises 90 of the 130 default citrus datasets, by a median of 56.5 kg N (4.0-210.1); the zero balances of
the citrus datasets go from 28 to 0. Change of the 90 raised datasets against 86f479b (mineral N of 86f479b, SQCB
written), median (min to max):

| Output | Change |
|---|---|
| NH3 (kg NH3/ha) | +9.19 (+0.46 to +23.83) |
| N2O (kg N2O/ha) | +0.91 (-0.29 to +6.04) |
| written NO3 (kg NO3/ha) | -0.49 (-438.12 to +145.37) |

| Crop | Datasets | Raised | Mineral N 86f479b | Mineral N L82 | N2O 86f479b | N2O L82 | NH3 86f479b | NH3 L82 |
|---|---|---|---|---|---|---|---|---|
| orange_fresh, orange_processing | 29 each | 21 | 72.0 | 149.5 | 2.301 | 3.457 | 12.26 | 27.04 |
| mandarin | 22 | 18 | 78.7 | 158.3 | 2.164 | 3.099 | 13.96 | 26.01 |
| lemon, citruslime | 25 each | 15 | 53.8 | 101.1 | 1.836 | 2.886 | 11.88 | 19.76 |

(medians over the raised datasets of each crop). NH3 and N2O rise with the mineral N (EF of the fertiliser mix and
EF1); the written NO3 changes in both directions, because the method changes from SQCB to the balance at the same time.

Reason: 16 of the 18 citrus zeros of the balance come from the generic IFA 'Fruits & Treenuts' rate, while the WFLDB
2017 sheet 2c (L3) gives orange ES 300, mandarin ES 200, lemon ES 230 and lemon TR 473 kg N. The floor follows the
principle of WFLDB Guidelines v3.0 section 3.6.1 (L1: the N input covers the N need). Not for apple and pear: their
real L3 doses (IT 50, US 67, CN 30 kg N) are below U + 79.

Rejected: scope (a) only; (a) + (b) + (c); all perennial crops; none. Citrus: the WFLDB L3 doses where they exist (16
zeros remain); a cap of the tree term at 30 t (only 2 zeros fewer); no correction. Olive and grape: SQCB above the
balance surplus in only 1 of 44 datasets; the balance 1.20 x SQCB, above the SALCA vineyard default of 30; grape term
provisional.

Limit: in the citrus datasets raised by the floor the leaching is driven by Mh: with mineral N = N uptake + tree N
requirement, the N surplus is Mh + available organic N + N_som - the gaseous losses.

## 68. Sourced tree N requirement for 11 perennial crops, balance check only (decision L83, 2026-12-04)

The 0 rows without a source of 11 crops in `data/tree_n_requirement.csv` (DC-3 of L81) are replaced by values from the
documents supplied by FC on 2026-12-04 (`Literature/`, registered in `data/sources.csv`). 12 rows (coffee arabica and
robusta), signed by FC on 2026-12-04 in the pull request, `no_source_warning` no. `nitrate_written_method`
stays sqcb for all of them: the term is used in the balance computed next to SQCB, not written (DC-6 is re-evaluated
later). No change to the model code, to the default N uptake U, to SQCB or to the regression snapshots.

| Crop | Basis | Value | Unit | Source | Derivation |
|---|---|---|---|---|---|
| coffee_arabica, coffee_robusta | per_t_fruit | 37 | kg N/t green beans | Fenilli et al. 2008 Fig. 5 and text; Fenilli et al. 2007 Table 1 | leaf litter of year 2: (149.8 - 79.4) / Ndff 0.498 = 141 + root increment 35 kg N/ha, at 4764 kg/ha dry beans; frame growth of the young plantation excluded (with it 66); robusta proxy arabica |
| tea | per_t_fruit | 129 | kg N/t made tea | IFA 1992, tea chapter (UPASI) | foliage 3.9 + fallen leaves 2.6 + stems 3.2 + roots 3.2 kg N per 100 kg made tea; plucks 4.0 = WFLDB 40.7 g N/kg (yield term) |
| pineapple | per_t_fruit | 5.2 | kg N/t | Pegoraro et al. 2014 | (452 - 78) / 71.77 t: leaves, stem, roots, slips; per crop cycle |
| banana | per_t_fruit | 3.0 | kg N/t | Irizarry et al. 1988 Table 1 | 276 kg N/ha per crop / 55.485 t = 4.97, minus U per t 2.018 (fruit 1.822 + 1/3 x residue 0.588 g N/kg) = 2.96 |
| mango | per_t_fruit | 1.8 | kg N/t | Silber et al. 2022 Tables 1-2, section 3.4 | (196 - 94 g N/tree) / 56 kg; young trees in lysimeters; provisional |
| palmtree | per_t_fruit | 2.0 | kg N/t FFB | IFA 1992, oil palm chapter (Ng and Thamboo 1967) | total uptake 191 kg N/ha at 24 t FFB = 8.0 kg N/t minus the WFLDB 'whole plant' content 6.0 in U |
| cashew | per_t_fruit | 87 | kg N/t nuts | IFA 1992, cashew chapter (Mohapatra et al. 1973) | (1.72 leaf, stem, root + 0.37 cashew apple kg N/tree) / 0.024 t nuts; 72 without the apple; weak |
| blueberry | per_ha | 45 | kg N/(ha yr) | Banados et al. 2006 Fig. 2 | mature 'Bluecrop', plant N February-September 48 (0.45 m) and 42 (1.2 m) kg N/ha |
| raspberry | per_ha | 30 | kg N/(ha yr) | Strik and Bryla 2015 Table 1 (Rempel et al. 2004) | floricane prunings in August 17.3 lb/acre = 19.4 + senescing primocane leaves 9.5 lb/acre = 10.6 |
| cocoa | per_ha | 88 | kg N/(ha yr) | Hartemink 2005 Table II; van Vliet et al. 2015 Table 3 | litter fall of the cocoa trees alone, mean of MY 84, VE 115, CM 52 = 84, + growth 3.5 (Boyer 1973) |
| coconut | per_ha | 41.3 | kg N/(ha yr) | Somasiri et al. 2003, COCOS 15, Table 4 | fallen fronds 33.38 + inflorescences 7.88 at 158 palms/ha, 17 380 nuts |
| cranberry, pomegranate, mulberry | per_ha | 0 | kg N/(ha yr) | - | unchanged: no source, warning when written |

Banana: the brief gave 2.6 kg N/t = (276 - 134.8) / 55.5. 134.8 = 55.485 t x 1.82208 x (1 + 1/3) applies the legacy
residue ratio 1/3 to the N content of the fruit instead of the residues (0.58752 g N/kg FM, WFLDB sheet 4), and
(276 - 134.8) / 55.485 is 2.54. The default N uptake of the tool is 2.01792 g N/kg of yield (111.96 kg N at
55.485 t), so the term net of U is (276 - 111.96) / 55.485 = 2.96; FC chose 3.0 (2026-12-04).

### Tree term at the default yield (`data/default_yield.csv`, 1 crop cycle per year)

| Dataset | Yield kg/ha | Tree N requirement kg N/ha |
|---|---|---|
| tea KE | 2493.9 | 129 x 2.4939 = 321.7 |
| banana EC | 38 961 | 3.0 x 38.961 = 116.9 |
| pineapple CR | 66 568 | 5.2 x 66.568 = 346.2 |
| coffee_arabica BR | 1708 | 37 x 1.708 = 63.2 |
| cashew VN | 1195 | 87 x 1.195 = 104.0 |
| mango IN | 9758 | 1.8 x 9.758 = 17.6 |
| palmtree ID | 17 354 | 2.0 x 17.354 = 34.7 |
| cocoa CI, coconut ID, blueberry US, raspberry RU | - | 88, 41.3, 45, 30 |

The warning 'tree N requirement not available' no longer applies to the 11 crops; it stays for cranberry (and
pomegranate and mulberry, which have no default dataset).

### Regression cases

apple_FR, wheat_IT and rice_IN: all outputs unchanged (`scripts/compare_regression.py`: 0 changed keys).

### Report groups: new column `sqcb_reason`

The groups of the perennial crops written with SQCB are taken from a new column `sqcb_reason` of
`data/tree_n_requirement.csv` (evaluated or pending; empty for the crops written with the balance), not from lists of
crops: (c) evaluated = olive and grape (SQCB chosen in DC-6 of L82); (d) pending = the 11 crops of this decision and
cranberry, pomegranate and mulberry (0 without a source). Without the column the 11 crops, now with a sourced term and
`no_source_warning` no, would have moved from (d) to (c). The column is signed by FC with the 12 rows (2026-12-04).

### Default datasets of group (d)

`scripts/compare_nitrate_methods.py` rerun on the 1475 default datasets. Group (d) keeps the same 215 datasets,
before (main 9e72fe2) and after:

| | Before | After |
|---|---|---|
| balance NO3 / SQCB NO3, median (quartiles) | 1.11 (0.67-1.53) | 0.49 (0.00-0.93) |
| zero balance nitrate | 6 | 65 |
| median balance NO3 (kg/ha) | 268.2 | 136.6 |
| SQCB NO3-N above the N surplus | 39 | 119 |
| written method | SQCB 215 | SQCB 215 |
| median written NO3 (kg/ha) | 240.7 | 240.7 (unchanged in every dataset) |

The 65 zeros: 53 with N inputs below the N uptake incl. the tree term, 11 negative after the gaseous losses, 1 with a
leaching coefficient of 0.

| Crop | Datasets | Ratio median before | after | Zero balance before | after | Median tree N kg N/ha | Zero datasets after |
|---|---|---|---|---|---|---|---|
| banana | 24 | 1.34 | 0.40 | 0 | 10 | 93.1 | CI ES ID IL IN KE MA PH TR ZA |
| blueberry | 20 | 0.74 | 0.45 | 0 | 0 | 45.0 | - |
| cashew | 14 | 0.94 | 0.50 | 2 | 4 | 92.1 | CO PE PH TH |
| cocoa | 14 | 1.49 | 0.00 | 0 | 12 | 88.0 | CI CO CR EC GH ID IN LK MX PH TH VN |
| coconut | 16 | 0.70 | 0.00 | 3 | 11 | 41.3 | BR CN CO CR EC GH ID MX PE PH VN |
| coffee_arabica | 17 | 1.30 | 0.94 | 0 | 2 | 30.2 | CN VN |
| coffee_robusta | 17 | 1.32 | 0.91 | 0 | 2 | 30.2 | CN VN |
| cranberry | 3 | 0.77 | 0.77 | 0 | 0 | 0.0 | - |
| mango | 22 | 1.05 | 0.88 | 0 | 0 | 18.7 | - |
| palmtree | 12 | 0.96 | 0.66 | 0 | 1 | 29.4 | TH |
| pineapple | 21 | 1.10 | 0.00 | 0 | 15 | 194.5 | AU BR CI CN CO CR EC GH ID IL KE MX PH TH US |
| raspberry | 20 | 1.18 | 0.87 | 0 | 0 | 30.0 | - |
| tea | 15 | 1.14 | 0.00 | 1 | 8 | 183.7 | AR BR CO EC IN KE TR ZA |

Examples (kg N/ha and crop cycle; mineral N, available organic N, Mh, N uptake, tree term, balance):

| Dataset | Mineral N (origin) | Avail. org. N | Mh | U | Tree N | Balance | SQCB NO3 | Balance NO3 |
|---|---|---|---|---|---|---|---|---|
| coffee_robusta ID | 10.0 (IFA) | 5.6 | 79.3 | 28.0 | 22.8 | 40.8 | 390.6 | 124.2 |
| coffee_robusta VN | 10.0 (IFA) | 12.6 | 82.0 | 63.2 | 108.3 | -72.4 | 168.9 | 0 |
| cocoa CI | 22.1 (level 1) | 5.5 | 79.8 | 27.6 | 88.0 | -13.6 | 128.8 | 0 |
| coconut ID | 3.9 (IFA) | 14.2 | 78.4 | 70.9 | 41.3 | -20.7 | 401.6 | 0 |
| tea KE | 50.0 (IFA) | 24.0 | 72.7 | 120.1 | 321.7 | -311.0 | 139.7 | 0 |
| pineapple CR | 160.0 (IFA) | 40.0 | 80.7 | 68.6 | 346.2 | -170.1 | 854.2 | 0 |
| banana EC | 210.0 (IFA) | 15.7 | 80.0 | 78.6 | 116.9 | 75.5 | 359.8 | 206.9 |
| cashew VN | 115.6 (IFA) | 28.9 | 77.0 | 25.3 | 104.0 | 66.9 | 508.5 | 177.2 |

The brief expected many zeros for tea, cashew and coffee where the IFA dose is low (coffee robusta ID and VN at 10 kg
N). Tea has 8 of 15; cashew 4 of 14; coffee 2 of 17 (CN, VN): at ID the yield (615 kg/ha) keeps U and the tree term
low (22.8 kg N), so the balance stays positive. The most zeros are in pineapple (large tree term at high FAOSTAT
yields), cocoa (level 1 mineral N, no IFA rate) and coconut (IFA rates of 4-9 kg N/ha).

Rejected: tea 158 kg N/t from Long et al. 2022 (15N harvest index 0.205; a check); coffee 66 kg N/t with the frame
growth of the young plantation; cashew 72 without the cashew apple. Oil palm: Pardon et al. 2016 (Table 2): pruned fronds 67-131 (mean 99) + male inflorescences 6-11.2 (8.6) + frond bases 3 + root turnover 3.3-36.8 (20) + trunk and crown immobilisation (whole palm above ground 400-577 kg N over a 25-year cycle, 19.5 per year) = about 150 kg N/(ha yr); rejected because the WFLDB bunch content (6.0 g N/kg, whole plant) already holds most of the vegetative uptake; the IFA alternative 118 kg N/(ha yr) needs U corrected to the bunch content (3.0 kg N/t).

Open: DC-6 for these 11 crops; U of oil palm ('whole plant' 6.0 against bunches 3.0 kg N/t); sources for cranberry,
pomegranate and mulberry.

## 69. Default mineral N and N uptake behind the zero nitrogen balances (decision L84, 2026-12-04)

Decisions of FC (2026-12-04) on the zero balance nitrate of the default datasets left after L83. Four changes, all to
default values: a mineral N or a yield given in the template is never changed.

### Floor of the default mineral N for banana, coffee and oil palm

`mineral_n_floor` = yes for banana, coffee_arabica, coffee_robusta and palmtree in `data/tree_n_requirement.csv`,
signed by FC on 2026-12-04 (pull request #81).
Same rule as DC-7 of L82 (section 67): default mineral N = max(default, U + tree N requirement), at the yield of the
dataset and per crop cycle, manure not subtracted, default only. `nitrate_written_method` stays sqcb (L85 changes it),
so the floor changes the written SQCB nitrate (through the mineral N) and the balance computed next to it. The warning
reads 'default mineral N raised to the N uptake + tree N requirement (x kg N; decisions L82, L84)'.

| Dataset | Mineral N before | after | Balance before | after | Balance NO3 before | after |
|---|---|---|---|---|---|---|
| banana IN | 88.4168 | 185.8249 | -20.142 | 60.902 | 0 | 179.193 |
| banana ES | 45.6660 | 232.5727 | -89.841 | 73.241 | 0 | 229.631 |
| banana CO | 200.0 | 200.0 (floor 122, does not bind) | 129.961 | 129.961 | 360.461 | 360.461 |
| coffee_robusta VN | 10.0341 | 171.4549 | -72.446 | 67.476 | 0 | 235.909 |
| coffee_robusta ID | 10.0330 | 50.7406 | 40.782 | 74.810 | 124.188 | 227.807 |
| palmtree TH | 47.8220 | 146.3396 | -8.624 | 73.541 | 0 | 234.211 |

Raised: banana 16 of 24 datasets, coffee arabica 9 of 17, coffee robusta 9 of 17, oil palm 9 of 12. Zero balance
nitrate of these crops 15 -> 0 (banana 10, coffee 2 + 2, oil palm 1). Median written (SQCB) NO3: banana 219.1 -> 274.8,
coffee arabica 228.9 -> 238.8, coffee robusta 250.0 -> 277.2, oil palm 252.5 -> 274.5 kg/ha.

### Protected-cultivation yields

New column `yield_basis` (open_ground or protected) in `data/default_yield.csv`. 30 rows are protected, note 'FAOSTAT
yield of protected cultivation (decision L84)', signed by FC on 2026-12-04 (pull request #81): tomato_fresh and tomato_processing BE,
NL, FI, DE, CH, FR, NZ, PL; bellpepper and chilli BE, NL, DE, FI, NZ, PL; eggplant BE, NL (e.g. tomato NL 447 t/ha,
eggplant NL 506 t/ha).

- `cultivation_type` open_ground with the yield N/A: `DefaultYieldGenerator` raises 'no open-ground default yield for
  <crop> in <country>: the FAOSTAT yield is a protected-cultivation yield (decision L84); give the yield in the
  template'.
- Greenhouse soil (and every other greenhouse type): the FAOSTAT yield stays the default.
- Open ground with the provider's yield: the level 2 reference yield (decisions L33, L34) is the yield of the dataset
  (`_level2_reference_yield`), so the default mineral N, P2O5 and K2O are the IFA rates (with the default manure).
  Confirmed by FC 2026-12-04.
- The median of L57 (`ifa_crop_median`) leaves out the countries whose default yield is protected (see below).
- `scripts/build_default_yield.py` keeps the column on a rebuild (rows marked protected in the current table); the
  rebuild from the FAOSTAT download gives the same file.

`scripts/compare_nitrate_methods.py` skips the 30 pairs in the default datasets and reports their count. All 30 had a
zero balance nitrate (U of a greenhouse yield against an open-ground IFA rate).

### Cotton N content

New column `n_content_basis` (fresh or dry_matter) in `data/n_uptake_other_crop_parameters.csv`; dry_matter for cotton,
fresh for the other 26 crops (column signed by FC on 2026-12-04 (pull request #81)). N per kg of seed cotton = `n_pc_dm` of `ludemann2023_world_crop_coefficients.csv` (3.34 %,
Zhang et al. 2021) / 100 x the dry mass of the main product of `crop_main_product.csv` (seed-cotton, 0.923 kg/kg,
`md312_product_properties.csv`) = 0.0308282; IPCC 2019 residues unchanged (generic row: 0.85 x 1.0 x 0.008 = 0.0068).
Total 0.0376282 kg N/kg instead of 0.0652998 (Ludemann Tier 1 58.5 kg N/t fresh weight, the mean of 4.75 % and 6.4 %
N, + 0.0068). The open note of the cotton row is removed.

| Dataset | U before | after | Balance before | after | Written NO3 (balance) before | after |
|---|---|---|---|---|---|---|
| cotton MX | 300.1 | 172.9430 | -129.082 | -1.900 | 0 | 0 |
| cotton TR | 313.5 | 180.6586 | -40.518 | 92.339 | 0 | 261.025 |
| cotton IL | 309.4 | 178.2815 | -95.055 | 36.054 | 0 | 67.396 |
| cotton US | 184.0 | 106.0 | 10.6 | 88.6 | 26.9 | 224.4 |
| cotton CN | 416.7 | 240.1 | 5.9 | 182.5 | 2.4 | 75.1 |

All 23 cotton datasets change (U only; the mineral N is the IFA rate of the country or the median of L57). Zeros 5 ->
1 (MX); median ratio balance / SQCB 0.61 -> 1.54; median written NO3 38.9 -> 261.0 kg/ha.

### Sweet corn cap

Where the IFA match of sweetcorn is not exact (all countries but TH: group 'Fruits and vegetables' or 'Vegetables',
own or region), the N rate is min(IFA rate, r x default yield); P2O5 and K2O unchanged. r = median over the countries
with an exact FUBC N rate of rate / default yield: today TH only, 138.2214 / 9654.3 = 0.0143171 kg N/kg (brief:
138.221 / 9654 = 0.0143175). Data-driven: new column `ifa_n_cap` in `data/n_uptake_crop_parameters.csv`
(exact_crop_median for sweetcorn, empty for the other crops; signed by FC on 2026-12-04 (pull request #81)); the match level of every IFA rate is now kept next to the
rates (`IFA_MATCH_LEVEL_PER_CROP_PER_COUNTRY`). The cap is applied to the IFA rate before the level 2 factor, so the
default mineral N at the default yield is the capped rate.

| Country | IFA N rate | r x default yield | Default mineral N | Written NO3 before | after |
|---|---|---|---|---|---|
| CI | 212.3130 | 34.9932 | 34.9932 | 843.9 | 363.4 |
| CN | 294.2438 | 136.9429 | 136.9429 | 894.8 | 483.0 |
| CH | 164.0 | 26.6660 | 26.6660 | 709.9 | 345.8 |
| PE | 164.5577 | 141.8838 | 141.8838 | 594.3 | 530.7 |
| ID | 133.5787 | 75.9391 | 75.9391 | 534.9 | 385.5 |
| NZ | 113.4491 | 82.1173 | 82.1173 | 446.7 | 374.0 |
| ZA | 212.3130 | 152.5822 | 152.5822 | 50.9 | 39.2 |
| TH | 138.221 (exact) | - | 138.221 | unchanged | |
| US | 197.0 | above | 197.0 | unchanged | |
| FR | 76.3 | above | 76.3 | unchanged | |

7 of the 17 sweetcorn datasets change; no zero before or after.

### L57 median without the protected yields

Decision of FC (2026-12-04): in `_ifa_n_per_kg_crop_median` (rule `ifa_crop_median` of
`data/n_uptake_other_crop_parameters.csv`, decision L57) the countries whose default yield has `yield_basis` =
protected are left out: the IFA rate is a field rate, and rate / default yield over a greenhouse yield is not a field
reference. The countries without a row of their own in `data/default_yield.csv` keep the GLO yield in the median, as
since L57. Only the datasets with this rule change: today bellpepper, chilli and eggplant AU (no IFA rate), with their
default manure, which follows the mineral N (L40, L57).

| Crop | Countries in the median | Median kg N/kg | AU default yield kg/ha | AU mineral N before | after |
|---|---|---|---|---|---|
| bellpepper, chilli | 38 -> 32 | 0.0055134 -> 0.0066983 | 22 062.8 | 121.6405 | 147.7833 |
| eggplant | 38 -> 36 | 0.0041696 -> 0.0041949 | 21 770.9 | 90.7749 | 91.3274 |

Written (balance) NO3 of AU: bellpepper and chilli 165.9 -> 190.2, eggplant 129.3 -> 129.8 kg/ha. The brief expected
35 -> 29 countries (0.0061713 -> 0.0068026, AU 136.1559 -> 150.0833) and eggplant 25 -> 23 (0.0049013 -> 0.0052465,
AU 106.7066 -> 114.2214): these values also leave out the countries that take the GLO yield (bellpepper BR, RU, VN;
eggplant 13 countries). That would change the median of every crop with the rule (e.g. chick pea 0.0165 -> 0.0287,
lentil 0.0158 -> 0.0318, sesame 0.0451 -> 0.0103 kg N/kg); FC chose the protected yields only (2026-12-04).

### Default datasets (`scripts/compare_nitrate_methods.py`)

| | Before (main 79518e3) | After |
|---|---|---|
| default datasets | 1475 | 1445 (+ 30 protected pairs skipped) |
| zero balance nitrate | 134 | 85 |
| annual crops | 878, 57 zeros, ratio 0.76 | 848, 23 zeros, ratio 0.79 (0.38-1.33) |
| group (d) | 215, 65 zeros, ratio 0.49 | 215, 50 zeros, ratio 0.60 (0.14-0.97) |
| groups (a), (b), no tree term, (c) | unchanged | unchanged |
| datasets changed | | 76 (cotton 23, banana 16, coffee arabica 9, coffee robusta 9, oil palm 9, sweetcorn 7, bellpepper AU, chilli AU, eggplant AU) |

Zeros 134 -> 85: -30 protected pairs, -4 cotton, -15 in group (d) (banana 10, coffee 2 + 2, oil palm 1).

### Regression cases

apple_FR, wheat_IT and rice_IN: all outputs unchanged (`scripts/compare_regression.py`: 0 changed keys).

### Rejected alternatives and crops not changed

(1) the floor for all 11 perennial crops with a tree term of L83 (4 zeros left, but the floor is above the documented doses: cocoa WFLDB L3 CI 30, GH 0, ID 66 against U + tree ~115; coconut ID 45 against 112; tea KE 82 and LK 62 (L1) against 442 and 237; tea TR 670); the crop-specific FUBC exact median per t for these crops (46 zeros left); WFLDB L3 doses (21 datasets only). Pineapple, cocoa, coconut, tea and cashew keep their defaults: their zeros are structural (gross litter term as uptake, litter N not an input; Mh / 1.2 is an arable value). (2) Protected yields: floor = N uptake (up to 1321 kg N/ha; WFLDB TomatoNL is a greenhouse dataset, 1025 kg N at 483 t); a proxy open-field yield (median of the other countries: no source); removing the 30 yields (would also remove the greenhouse default). Red and white cabbage NZ and RU are not protected cultivation (36-76 t/ha): zero balance kept with the DC-4 warning. (3) Cotton: floor = N uptake (up to 314 kg N/ha); the Tier 1 fresh content 58.5 kg N/t (mean of IFA 2020 4.75 % and FAO 2020 6.4 % N in fresh seed cotton) kept. (4) Sweet corn: 14.3 kg N/t x yield in every country without an exact rate (raises FR 76 -> 297, US 197 -> 262 against WFLDB L3 US 100 at 13.9 t); the median of WFLDB L3 per t (7.7 kg N/t). Not changed: sugar beet (exact FUBC rates close to WFLDB L3: FR 85 / 103, DE 95 / 150, US 118 / 190; floor = U ~270 rejected), cassava GH, apple, mandarin and lemon CN (FUBC 9 subgroup), tea CN (exact FUBC 9 rate over 2.99 Mha; WFLDB L3 35 is below U + tree 193), almond US.

Open: the written method of banana, coffee and oil palm (L85).

## 70. Nitrate of the nitrogen balance written for 7 more perennial crops (decision L85, 2026-12-04)

DC-6 of L82 re-evaluated for the 14 perennial crops (15 rows) with `sqcb_reason` pending after L83 and L84 (brief of
FC, 2026-12-04). Changes in `data/tree_n_requirement.csv` (12 rows, proposed until FC signs them in the pull request):

| Crops | `nitrate_written_method` | `sqcb_reason` | Report group |
|---|---|---|---|
| banana, coffee_arabica, coffee_robusta, palmtree | sqcb -> balance | pending -> empty | (d) -> (b) (floor of L84) |
| mango, raspberry, blueberry | sqcb -> balance | pending -> empty | (d) -> (a) |
| pineapple, cocoa, coconut, tea, cashew | sqcb | pending -> evaluated | (d) -> (c) |
| cranberry, pomegranate, mulberry | sqcb | pending (unchanged) | (d) |

20 perennial crops are now written with the balance (13 of L82 and 7 of L85). The model code is unchanged
(`nitratebalance.written_method` reads the column); only the docstrings follow.

### Warnings (DC-9)

The negative-balance warning of DC-4 is active for the 7 crops (written with the balance); none of their 132 default
datasets has a negative balance. The warning 'tree N requirement not available' stays silent for them (sourced terms
of L83, `no_source_warning` no) and stays for cranberry, pomegranate and mulberry, which keep SQCB.

### Report groups (`scripts/compare_nitrate_methods.py`)

Until L84 group (b) was the crops with the balance written and `mineral_n_floor` yes, labelled 'citrus crops'. With
L85 banana, coffee and oil palm (floor of L84) enter it, so the label and the floor section are now defined by the
column alone: '(b) perennial crops with the default mineral N floor (mineral_n_floor = yes; L82, L84)'; the crops of
each group are printed from the data, and no crop list is in the code. The floor section lists the crops of (b) and
compares, as for the citrus crops in L82, the state of 86f479b (SQCB written, mineral N without the floor) with now.
New table in 'Perennial crops with the balance written': per crop the median written NO3 at 86f479b, the median SQCB
NO3 now (for the crops of L85 the written NO3 before L85) and the median written NO3 now, with the zeros.

### Default datasets

`scripts/compare_nitrate_methods.py` on the 1445 default datasets, before (main b39c768) and after. Only the written
method and the written nitrate of the 132 datasets of the 7 crops change; balance and SQCB are the same in every
dataset.

| | Before | After |
|---|---|---|
| perennial crops, balance written | 338 (a 129, b 130, no tree term 79) | 470 (a 191, b 200, no tree term 79) |
| perennial crops, SQCB written | 259 (c 44, d 215) | 127 (c 124, d 3) |
| zero written nitrate of the perennial crops with the balance | 12 | 12 (almond IL, apple FI / NZ / RU / UA, pear FI / KE / NZ / RU / UA, sugarcane CO / KE) |
| group (a): ratio balance / SQCB, zeros | 129, 0.51 (0.27-1.03), 10 zeros | 191, 0.63 (0.32-1.01), 10 zeros |
| group (b): ratio, zeros | 130 (citrus), 0.89 (0.64-1.27), 0 zeros | 200, 0.90 (0.65-1.24), 0 zeros |
| group (c): ratio, zero balance | 44 (olive, grape), 1.20 (0.69-1.47), 0 | 124, 0.29 (0.00-0.97), 50 |

The 132 datasets of the 7 crops: SQCB -> balance, 0 zeros, balance / SQCB median 0.87 (quartiles 0.56-1.16); written
NO3 up in 42, down in 90; median written NO3 269.3 -> 244.5 kg/ha.

| Crop | Datasets | Median written NO3 before (SQCB) | after (balance) | Ratio median | Zeros |
|---|---|---|---|---|---|
| banana | 24 | 274.8 | 219.4 | 0.83 | 0 |
| coffee_arabica | 17 | 238.8 | 254.2 | 1.07 | 0 |
| coffee_robusta | 17 | 277.2 | 249.1 | 0.94 | 0 |
| palmtree | 12 | 274.5 | 235.3 | 0.80 | 0 |
| mango | 22 | 290.1 | 280.8 | 0.88 | 0 |
| raspberry | 20 | 219.5 | 240.9 | 0.87 | 0 |
| blueberry | 20 | 331.9 | 220.1 | 0.45 | 0 |

| Dataset | Written NO3 before (SQCB) | after (balance) | N2O before | after |
|---|---|---|---|---|
| banana ES | 276.699 | 229.631 | 3.7691 | 3.5853 |
| coffee_robusta VN | 332.489 | 235.909 | 6.4022 | 6.0252 |
| palmtree ID | 1076.671 | 186.435 | 10.1977 | 6.7222 |
| mango IN | 349.083 | 346.521 | 3.8590 | 3.8490 |
| blueberry US | 287.166 | 278.704 | 2.6131 | 2.5800 |

Largest changes: blueberry FI 1679.7 -> 143.3, palmtree ID 1076.7 -> 186.4, blueberry CA 1142.2 -> 369.1; mango CI
272.5 -> 745.8, coffee_robusta TH 238.9 -> 505.7, mango AU 200.8 -> 444.2 kg NO3/ha.

Indirect N2O (EF5 x written NO3-N): change median -0.136 kg N2O/ha, range -6.00 to +1.85 (N2O change = NO3-N change x
0.011 x 44.013 / 28.0134, checked per dataset in `tests/legacy_model/test_perennial_nitrate_pending.py`). NH3, NOx and
direct N2O unchanged.

### Crops kept on SQCB after evaluation

SQCB stays written (`sqcb_reason` evaluated). With the L84 defaults the balance of pineapple, cocoa, coconut, tea and
cashew gives 50 zeros in their 80 default datasets (49 with a negative balance), and SQCB NO3-N is above the balance
surplus in 68 of 80:

| Crop | Datasets | Zero balance | Ratio median | SQCB NO3-N above the surplus |
|---|---|---|---|---|
| pineapple | 21 | 15 | 0.00 | 20 |
| cocoa | 14 | 12 | 0.00 | 14 |
| coconut | 16 | 11 | 0.00 | 15 |
| tea | 15 | 8 | 0.00 | 11 |
| cashew | 14 | 4 | 0.50 | 8 |

The zeros are structural, not a dose defect: the gross tree term (DC-3; litter of cocoa 88 kg N/(ha yr), tea 129 kg
N/t) leaves the balance as uptake while the litter N does not come back as an input (Mh / 1.2 is an arable value), and
the floor of DC-7 was rejected for these crops in L84 because U + tree is above the documented doses (cocoa WFLDB L3 CI
30, GH 0, ID 66 against ~115 kg N; coconut ID 45 against 112; tea KE 82 and LK 62 (L1) against 442 and 237).

Rejected: the balance written for them (zeros); the floor (L84). Re-evaluate when a litter-return input or a net tree
term with a source is available.

### Regression cases

apple_FR, wheat_IT and rice_IN: all outputs unchanged (`scripts/compare_regression.py`: 0 changed keys).

Open: sources for cranberry, pomegranate and mulberry; U of oil palm ('whole plant' 6.0 against bunches 3.0 kg N/t).
