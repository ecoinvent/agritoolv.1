# data/

Input tables of the crop LCI model (`src/legacy_model`). Every file is registered in `sources.csv`, which gives
the full reference, edition, table or page and history of each file. This README is the short guide: where each
file comes from and what the model does with it. Decision numbers (L.., R..) refer to `docs/DECISIONS.md`.

Rules:

- All external values live in these CSV files and are read through `src/legacy_model/dataloader.py` or
  `defaultTables.py`. None is hardcoded.
- Tables derived from large downloads are rebuilt by the `scripts/build_*.py` named below. The raw files are
  in `external_data/`, which is git-ignored (see `external_data/README.md`).
- Values kept from the legacy tool without a source carry the note "legacy, undocumented, provisional".
- Mapping and review tables have `status` and `reviewed_by` columns. `scripts/review_status.py` checks that every
  row is reviewed; unreviewed rows stop the run.

The **Use** column below means:

- **model:** read when the model runs.
- **build:** read only by a build script that writes another table of this folder.
- **check:** read only by checks, tests or comparisons, never by the model.

## Registry

| File | Source | Use |
|---|---|---|
| `sources.csv` | AgriToolV.1 | Registry of all files: reference, edition, table or page, date added, notes. |
| `SOURCES.md` | AgriToolV.1 | Notes on the transcription of the Quantis (2019) tables and on the heavy-metal decisions backed by Nemecek et al. (2023). `sources.csv` is the registry. |

## General parameters and crop lists

| File | Source | Use | How it is used |
|---|---|---|---|
| `model_parameters.csv` | Quantis (2019) sections 2.2-2.7; EMEP/EEA 2023 3.D; IPCC 2006 Vol. 4 ch. 11; Faist Emmenegger et al. 2009; Prasuhn 2006; SALCA 2023; WFLDB Guidelines v3.0 (irrigation efficiencies); FC judgement (seed and pesticide thresholds). Source per row in column `source`. | model | Scalar parameters: emission factors (NH3, NOx; the N2O factors are in `ipcc2019_n2o_emission_factors.csv` since L64), the nitrate and P model, heavy metals, irrigation efficiency, liquid manure density, the mineral N share of the N uptake, legume share, tree residues, the default urea share of UAN (L67). Four soil constants are also hardcoded in `defaultGeneration.py` (open, L49). |
| `crop_types.csv` | Legacy `lucmodel.py`; FC decisions (flooded rice F7, planting amortisation, legumes L30) | model | Annual / perennial / flooded type of the 67 crops: selects the land use and LUC flows, the N2O factor of flooded rice, the amortisation of planting material and the legume rule of the N uptake. |
| `crop_key_aliases.csv` | Legacy `crops.properties` | model | Translates 16 legacy crop codes into the keys of `seed_exchange_mapping.csv`. |
| `faostat_country_mapping.csv` | FAOSTAT area codes (QCL download 2026-10-13) | model, build | Tool country -> FAOSTAT area code and M49 code. Used by all FAOSTAT-based build scripts, by the manure model for the IPCC region of the country and by the pesticide emissions for the land shares (L65). |
| `faostat_crop_item_mapping.csv` | FAOSTAT QCL item list; ecoinvent "crop mapping EI FAO.xlsx" | model, build | Tool crop -> FAOSTAT item, with the type of match. Defines the item of the default yield (L23) and links the crops to the Global atlas of pesticide use (L48). |

## Yield, seed and planting material

| File | Source | Use | How it is used |
|---|---|---|---|
| `default_yield.csv` | FAOSTAT QCL 2021-2024, element Yield; tea converted with Thevathasan & Thevadasan (1987). Built by `build_default_yield.py`. | model | Default yield per crop cycle and country, mean of the latest 4 years (L23, L24). Column `yield_basis` (open_ground or protected, L84, signed by FC 2026-12-04): the 30 protected-cultivation yields (tomato, pepper, chilli, eggplant in BE, NL, FI, DE, CH, FR, NZ, PL) are the default of greenhouse datasets only; an open-ground dataset must give its yield (error otherwise) and its level 2 reference is its own yield. |
| `default_seed.csv` | FAOSTAT SUA (seed) and QCL (area harvested) 2021-2024; FAO Technical Conversion Factors. Built by `build_default_seed.py`. | model | Default seed rate of the 16 sown crops with a usable source (L46). Column `source` = faostat_sua, fao_tcf or glo. |
| `seed_rate_crop_mapping.csv` | AgriToolV.1 (FAOSTAT and TCF item names, ecoinvent 3.12 activity and exchange names) | model, build | Sown crop -> FAOSTAT seed item, area item and TCF item, or ecoinvent activities and seed exchanges. `use` = sua_tcf, ecoinvent or legacy (no source, legacy seed kept with a warning). |
| `fao_tcf_seed_rates.csv` | FAO Technical Conversion Factors for Agricultural Commodities (data 1992-1996), extracted from the PDF | build | Seeding rates per country, used by `build_default_seed.py` as reference for the SUA rates. |
| `ecoinvent312_planting_rates.csv` | ecoinvent 3.12 cut-off, release file `exchanges (3.12, cut-off).xlsx`. Built by `build_ecoinvent_planting_rates.py`. | model | Planting material per ha and year or per ha and crop cycle, and plantation lifetime, of 133 ecoinvent datasets (L47). Only derived per-ha values are stored. |
| `ecoinvent312_planting_crop_mapping.csv` | AgriToolV.1 | model, build | Seedling and tree crops -> ecoinvent activities and quantity used (`use` = ecoinvent, proxy or legacy). |
| `ecoinvent312_seed_rates.csv` | ecoinvent 3.12 cut-off, release file `exchanges (3.12, cut-off).xlsx`. Built by `build_ecoinvent_seed_rates.py`. | model | Seed per ha and crop cycle of 26 ecoinvent datasets of carrot, sugar beet, sweet corn, flax, hemp and coriander (L79). Only derived per-ha values are stored. |
| `ecoinvent312_orchard_lifetime.csv` | ecoinvent 3.12 undefined, release file `exchanges (3.12, undef).xlsx`. Built by `build_orchard_lifetime.py`. | model | Plantation lifetime (occupation / transformation) of 102 datasets of perennial crops, with a flag for the datasets made with this tool (L50). |
| `orchard_lifetime_crop_mapping.csv` | AgriToolV.1, values of FC | model, build | Crops with amortised planting -> ecoinvent activities of the lifetime, or lifetime set by FC (`use` = ecoinvent, proxy, fc or legacy). Gives the default `orchard_lifetime` (L50). |
| `seed_exchange_mapping.csv` | ecoinvent Master Data v3.12, IntermediateExchanges | model | Crop -> seed or seedling product written in the ecoSpold output. |

## Nitrogen uptake and mineral fertilisers

| File | Source | Use | How it is used |
|---|---|---|---|
| `wfldb2017_crop_nutrient_contents.csv` | WFLDB 3.1 Background Parameters 2017, sheet 4 | model | N, P2O5 and K2O per kg of product: default N uptake (L28) and default mineral P and K (L31); N of tree residues (L32). |
| `grudaf2009_table1_reference_yields.csv` | GRUDAF 2009 (Flisch et al.) Table 1 | model | Residue / main product ratio of the arable crops (L28) and N uptake of fibre flax and hemp (L41). |
| `n_uptake_crop_parameters.csv` | AgriToolV.1 | model | The 39 crops with WFLDB coefficients: WFLDB crop, GRUDAF row, residue ratio, tree residues. Their N uptake follows the yield; mineral N and manure are derived from it (L28, L29). Column `ifa_n_cap` (L84, signed by FC 2026-12-04): `exact_crop_median` for sweetcorn, cap of the IFA N rate where the IFA match is not exact. |
| `n_uptake_other_crop_parameters.csv` | AgriToolV.1 | model | The 27 crops without WFLDB coefficients -> Ludemann item, GRUDAF row, IPCC residue row (L41); rule of the default mineral N without an IFA rate (L57; median without the protected yields, L84). Column `n_content_basis` (fresh or dry_matter, L84, signed by FC 2026-12-04): cotton takes the Ludemann N in the dry matter x the Master Data dry mass of seed-cotton (0.0376282 kg N/kg with the IPCC residues, was 0.0652998). |
| `ludemann2023_world_crop_coefficients.csv` | Ludemann et al. (2023), Dryad, Tier 1 world coefficients. Built by `build_ludemann_crop_coefficients.py`. | model | N concentration of the product of the crops of `n_uptake_other_crop_parameters.csv` (L41); N in the dry matter (`n_pc_dm`) for cotton (L84). |
| `ipcc2019_table11_1a.csv` | IPCC 2019 Refinement Vol. 4 ch. 11, Table 11.1a | model | Residue N of the field crops without WFLDB coefficients (DRY x R_AG x N_AG, L41). |
| `legacy_n_uptake.csv` | Quantis GD_crop (legacy, undocumented, provisional) | model | Default N uptake of mulberry, the only crop without coefficients (L55); published range in the notes (L56). |
| `pk_crop_parameters.csv` | AgriToolV.1 | model | Mint -> WFLDB crop for the default mineral P and K (L31). |
| `ifa_fubc_rates.csv` | Ludemann et al. (2022) IFA Fertilizer Use by Crop, Dryad (FUBC 9 and earlier reports). Built by `build_ifa_fertiliser_use.py`. | model | Mineral N, P2O5 and K2O per ha by crop and country: default mineral fertiliser of the crops without WFLDB coefficients (L33-L37, L53). |
| `ifa_fubc_country_mapping.csv` | AgriToolV.1 | model, build | Tool country -> FUBC country and IFA region; the region gives the rate of a crop missing in the country (L37). |
| `ifa_fubc_crop_mapping.csv` | AgriToolV.1 | model, build | FUBC crop names -> tool crops (exact, subgroup, group). |
| `ifastat_fertiliser_mix.csv` | IFA IFASTAT, consumption by product 2021-2023. Built by `build_ifastat_fertiliser_mix.py`. Only derived shares (IFASTAT values are not stored). | model | Default split of mineral N, P2O5 and K2O into fertiliser types per country (L45). |
| `ifastat_fertiliser_time_factor.csv` | IFA IFASTAT, consumption 2015-2023. Built by `build_ifastat_time_factor.py`. Only derived ratios (IFASTAT values are not stored). | model | Ratio of fertiliser consumption 2021-2023 to the FUBC years: brings the FUBC rates to 2021-2023 and bounds the region rates (L35, L53). |
| `ifastat_country_mapping.csv` | AgriToolV.1 | build | Tool country -> IFASTAT country. |
| `ifastat_fubc_country_mapping.csv` | AgriToolV.1 | build | FUBC country -> IFASTAT country (L53). |
| `ifastat_product_type_mapping.csv` | AgriToolV.1 | build | IFASTAT products -> tool fertiliser types. |
| `emep2023_3d_table3_2.csv` | EMEP/EEA Guidebook 2023, 3.D Table 3-2 and Annex Table A1.1 | model | NH3 emission factors of the mineral fertilisers (L38). |
| `emep2023_fertiliser_type_mapping.csv` | AgriToolV.1 | model | Tool fertiliser types -> rows of Table 3-2. |
| `legacy_machinery_diesel_intensity.csv` | Legacy tool code (legacy, undocumented, provisional) | model | kg diesel per unit of 30 machinery operations: diesel of the legacy inputs -> field operation inputs, and the passes of the PM model for the operations in ha (L68). |
| `fuel_heating_values.csv` | ecoinvent 3.12 undefined, release file `exchanges (3.12, undef).xlsx` (fuel input of the GLO combustion and heat datasets); Master Data v3.12 wet mass of briquettes and wood | model | MJ of the written exchange per kg (Nm3) of diesel, petrol, propane (flaming) and the `energy_*` fuels = 1 / fuel input of the background dataset, with the moisture or MJ-per-kg conversion: mass-consistent (L69). Only the derived factor is stored; the dataset input amounts are not (L50), the slow test recomputes them from the factor and checks them against the release file. |
| `emep2023_3d_tables3_6_3_9.csv` | EMEP/EEA Guidebook 2023, 3.D Tables 3-6 to 3-9 | model | PM10 and PM2.5 emission factors of field operations per pass, wet and dry (Mediterranean) climate (L68). |
| `emep2023_pm_operation_mapping.csv` | AgriToolV.1 (signed by FC) | model | Tool field operations -> soil cultivation or harvesting of Tables 3-6 to 3-9, or not counted (L68). |
| `emep2023_pm_crop_mapping.csv` | AgriToolV.1 (signed by FC) | model | Tool crops -> wheat, oats or other arable of Tables 3-6 to 3-9 (L68). |
| `emep2023_flooded_rice_nh3.csv` | EMEP/EEA Guidebook 2023 3.D Annex 1 (text of 2019; Yan et al. 2003) | model | NH3 of urea and AS on flooded rice, 22 % of the N as NH3-N (L54). |
| `can_composition.csv` | ecoinvent technical correction CPSTC-520 (Fertilizers Europe composition) | model | Ammonium nitrate, dolomite and N per kg of calcium ammonium nitrate: fossil CO2 of the dolomite of CAN per kg N (L67). Replaces the Master Data 3.12 contents of CAN until the Master Data v4 is corrected. |
| `fertiliser_product_basis.csv` | AgriToolV.1 / Master Data 3.12 | check | Master Data product, amount basis and nutrient property of each mineral fertiliser exchange (R8). Read by `dataloader.py` for the ecoSpold writer and its tests; the contents themselves are read from the Master Data at run time. |

## Manure and other organic fertilisers

| File | Source | Use | How it is used |
|---|---|---|---|
| `grudaf2009_table39.csv` | GRUDAF 2009 chapter 11, Table 39 | model | N, soluble N, available N, P2O5 and K2O of farmyard manure: NH3 and N inputs of the manure (L12), conversion of the default organic N into m3 and t (L29), P and K of the manure subtracted from the default mineral P and K (L31). |
| `manure_type_composition.csv` | AgriToolV.1 | model | Tool manure types -> rows of GRUDAF Table 39 and EMEP Table 3-9, with weights (L12). |
| `emep2023_3b_table3_9.csv` | EMEP/EEA Guidebook 2023, 3.B Table 3-9 | model | NH3 emission factor at application, as share of TAN (L12). |
| `faostat_manure_n_applied_country.csv` | FAOSTAT Emissions from Livestock (GLE), manure applied to soils, 2021-2023. Built by `build_faostat_manure_country.py`. | model | Manure N per animal and country: default liquid / solid split and manure type shares per country (L29, L42). |
| `faostat_manure_n_applied_ipcc_region.csv` | FAOSTAT GLE 2021-2023 summed by IPCC region. Built by `build_faostat_manure_ipcc_region.py`. | model | World mix of the "other" liquid and solid manure (L13, L42). |
| `faostat_manure_n_applied_world.csv` | FAOSTAT GLE 2021-2023, sum of the countries | check | World totals; replaced in the model by the regional table since L42, kept as its control sum. |
| `manure_other_faostat_mapping.csv` | AgriToolV.1 | model, build | FAOSTAT livestock items -> tool manure types per form (L13). |
| `ipcc2019_table10a_awms.csv` | IPCC 2019 Refinement Vol. 4 ch. 10, Tables 10A.6-10A.9 | model | Manure management systems per region: liquid share of the N of cattle, buffalo, pigs and laying hens (L42). |
| `ipcc2019_awms_forms.csv` | IPCC 2019 Table 10A.10; EMEP/EEA 2016 | model | Form (liquid, solid, not applied) of each management system. |
| `ipcc2019_regions.csv` | IPCC 2019 Refinement Vol. 4 ch. 10 | model | Productivity class and fallback region of each IPCC region. |
| `ipcc2019_faostat_item_awms_mapping.csv` | AgriToolV.1 | model | FAOSTAT livestock items -> IPCC animal categories. |
| `ipcc2019_country_region.csv` | FAOSTAT GLE areas; UNSD M49. Built by `build_faostat_manure_ipcc_region.py`. | model | IPCC region of every FAOSTAT area. |
| `ipcc2019_m49_region_mapping.csv` | AgriToolV.1 (UNSD M49 sub-regions) | build | M49 sub-regions and exceptions -> IPCC regions. |
| `organic_fertiliser_composition.csv` | GRUDAF 2009 Table 42 (compost); Agribalyse 3.1 Tables 59 and 142 (sludge, feather meal, poultry droppings, vinasse); COMIFER 2013 Table 8 (plant-available N); some legacy values | model | N, TAN and P2O5 of compost, sewage sludge and other organic fertilisers, and their EMEP source category (L15, L20, L21); P2O5 enters the P model, sludge as slurry and compost types as solid manure (L73). Plant-available N share of the nitrogen balance of the nitrate (L77). |
| `emep2023_3d_table3_1.csv` | EMEP/EEA Guidebook 2023, 3.D Table 3-1 | model | NH3 factors of sewage sludge and other organic wastes (L15). |

## Nitrate of the nitrogen balance

Nitrate leaching = N balance x leaching coefficient, computed next to SQCB and not written (L77;
`models/nitratebalance.py`, `scripts/compare_nitrate_methods.py`).

| File | Source | Use | How it is used |
|---|---|---|---|
| `sio2008_taula6_leaching.csv` | Sio et al. (2008) Taula 6, p. 5 (signed by FC) | model | Fraction of the residual N retained from 1 October to 1 March by soil depth, rain and texture, for the two previous-crop columns; leached fraction = 1 - mean of the columns (L77). |
| `sio2008_drainage_factors.csv` | Sio et al. (2008), note of Taula 6 | model | Factor on the retained fraction per drainage group (1.00, 1.10, 1.20), never above 1 (L77). |
| `hwsd2_sio2008_class_mapping.csv` | AgriToolV.1 (signed by FC): HWSD v2.0 lookup tables -> Taula 6 classes | build | Rootable depth -> 90, 60 or 30 cm, USDA texture of D1 -> clay, silty, loam, sandy, drainage class -> drainage group (L77). |
| `hwsd2_leaching_soil_shares.csv` | HWSD v2.0 (FAO & IIASA 2023) over the SPAM 2020 V2r2 crop area. Built by `build_hwsd_leaching_soil.py`. Licence CC BY-NC-SA 3.0 IGO. | model | Shares of the 36 soil classes (depth x texture x drainage group) per crop and country: weights of the leaching coefficient (L77). |
| `salca2014_mineralisation_monthly.csv` | Richner et al. (2014) SALCA-NO3, Table 3 p. 11 and Annex 1 Table 14 p. A12 (signed by FC) | check | Monthly and annual soil N mineralisation of the valley, hill and mountain regions; read by the tests only (L80). |
| `salca_mh_parameters.csv` | SALCA-NO3 (Richner et al. 2014) Table 3, sections 5.2.3 and 5.2.5, Annex 1; Agroscope SALCA code v1.0.1 (lines 648-651, 654, 659); COMIFER (2013) p. 33 | model | Parameters of the soil N mineralisation Mh: 120 and 91.7 kg N/(ha yr), 10.16 and 4.7 degC, clay/humus and bulk density corrections, humus = C x 1.72, floor 0.5 (L80); perennial divisor 1.2 and livestock-unit correction corr_LU (110 kg N per DGVE, 10 % per DGVE) of the nitrogen balance (L81). |
| `tree_n_requirement.csv` | GRUD 2017 Modul 13 Table 2; Vida Rural 2008 n. 262, 2006 n. 237, 1997 n. 49; COMIFER (2013) vine sheet; L83: Fenilli et al. 2008, 2007 (coffee), IFA World Fertilizer Use Manual 1992 (tea, oil palm, cashew), Pegoraro et al. 2014 (pineapple), Irizarry et al. 1988 (banana), Silber et al. 2022 (mango), Banados et al. 2006 (blueberry), Strik and Bryla 2015 after Rempel et al. 2004 (raspberry), Hartemink 2005 and van Vliet et al. 2015 (cocoa), Somasiri et al. 2003 COCOS 15 (coconut). Signed by FC (the 12 rows of L83 and `sqcb_reason` on 2026-12-04). | model | Annual N requirement of the non-fruit organs of the 30 perennial crops (tree term of the nitrogen balance, L81, L83); 0 with a warning where there is no source (column `no_source_warning`, signed by FC with the table; fires only when the balance is written, so silent for the 3 crops still without a source, cranberry, pomegranate and mulberry, all on SQCB). The 11 crops of L83 have a sourced term; L85: 7 of them are written with the balance (banana, coffee_arabica, coffee_robusta, palmtree, mango, raspberry, blueberry), pineapple, cocoa, coconut, tea and cashew stay on SQCB after evaluation. Column `sqcb_reason` (evaluated or pending; empty when the balance is written): groups (c) and (d) of `scripts/compare_nitrate_methods.py` (L83, L85: evaluated for olive, grape, pineapple, cocoa, coconut, tea, cashew; pending for cranberry, pomegranate, mulberry). Column `nitrate_written_method` (balance or sqcb): nitrate written in the dataset of each perennial crop, read by `nitratebalance.written_method` (L82, DC-6; L85: 20 crops with the balance). Column `mineral_n_floor` (yes or no): yes for the 5 citrus crops (L82, DC-7) and for banana, coffee_arabica, coffee_robusta and palmtree (L84, signed by FC 2026-12-04; balance written since L85), whose default mineral N is at least the N uptake + the tree N requirement (`MineralNitrogenDefaultGenerator.floor`). |
| `salca_mh_soil_climate.csv` | HWSD v2.0 layer D1 and TerraClimate 1991-2020 tmax/tmin over the SPAM 2020 V2r2 crop area. Built by `build_salca_mh.py`. Licence of HWSD CC BY-NC-SA 3.0 IGO. | model | Default annual soil N mineralisation Mh (`mh_kg_n_ha_yr`) of the nitrogen balance per crop and country, with humus, clay, the correction factors, the mean annual temperature and f_climate (L80). |

## Phosphorus and soil

| File | Source | Use | How it is used |
|---|---|---|---|
| `p_landuse_classes.csv` | Prasuhn (2006) SALCA-Phosphor, Tab. 1 and 2 | model | Average P leaching and run-off per land use class (`pmodel.py`). |
| `wfldb2017_agr_system_parameters.csv` | WFLDB 3.1 Background Parameters 2017, sheet 1 | model | Default share of precipitation as snow per country (`defaultTables.py`, L22). MA and CS are legacy values. The soil columns (clay, sandy soils, organic carbon, pH <= 7, soil-type shares; L26, L27) are no longer read (L63), nor is the annual precipitation column (L61). |
| `wfldb2017_soil_type_k_factors.csv` | WFLDB 3.1 Documentation 2017, Tab. 6 (Panagos et al. 2014) | reference | K factor per soil type: default soil erodibility per country until L63 (L27); not read. |

## Erosion factors

C, P and R factors of the erosion model (`erosionmodel.py`, decisions L59 and L60; template v3 specification section 5.13) and the
maps aggregated over the crop area (build environment `.venv-gis`: numpy, tifffile, imagecodecs, h5py, pyshp, openpyxl; the netCDF classic files of CRU TS are read
by `scripts/netcdf_classic.py`).

| File | Source | Use | How it is used |
|---|---|---|---|
| `panagos2015a_crop_c_factors.csv` | Panagos et al. (2015a), Table 1 | model | C factor per arable crop (C_crop of C = C_crop x C_tillage). |
| `panagos2015a_tillage_factors.csv` | Panagos et al. (2015a), Eq. 4a | model | Tillage factor: conventional 1, conservation or ridge 0.35, no till 0.25. |
| `borrelli2017_crop_group_c_factors.csv` | Borrelli et al. (2017), Supplementary Table 2 | model | C factor of the crops not in Panagos Table 1, by crop group. |
| `borrelli2017_faostat_crop_groups.csv` | Borrelli et al. (2017), Supplementary Data 1 | model | FAOSTAT crop -> crop group. |
| `ah537_p_factors.csv` | USDA Agriculture Handbook 537, Tables 13-15 | model | P factor by support practice and slope class. |
| `erosion_crop_c_factor_mapping.csv` | AgriToolV.1 (signed by FC) | model | Tool crop -> Panagos crop type or Borrelli FAOSTAT crop and sub-group: default `crop_factor`. |
| `erosion_tillage_mapping.csv` | AgriToolV.1 (signed by FC) | model | Tillage method of the template -> Panagos tillage class. |
| `erosion_practice_mapping.csv` | AgriToolV.1 (signed by FC) | model | Anti-erosion practice -> AH 537 table and system (without a table: `support_practice_factor`, L62). |
| `gloreda2023_rainfall_erosivity.csv` | GloREDa (ESDAC 2023) over the SPAM 2020 V2r2 crop area. Built by `build_gloreda_erosivity.py`. | model | Default rainfall erosivity R per crop and country (L60). |
| `spam2020_crop_mapping.csv` | AgriToolV.1 (signed by FC), from mapspamc | build | Tool crop -> SPAM 2020 crop: weights of the crop x country maps (L60). |
| `mapspamc_faostat_spam_crops.csv` | mapspamc R package, faostat2crop | reference | FAOSTAT item -> SPAM crop, reference of `spam2020_crop_mapping.csv`. |
| `spam2020_crops.csv` | SPAM 2020 V2r2 README | reference | The 46 SPAM crops. |
| `terraclimate1991_2020_climate.csv` | TerraClimate 1991-2020 over the SPAM 2020 V2r2 crop area. Built by `build_terraclimate_climate.py`. | model | Default annual precipitation per crop and country (L61); drainage-season precipitation (months with precipitation above PET), rain of the leaching coefficient of the nitrogen balance (L77); PET and the precipitation/PET ratio not read. |
| `hwsd2_soil.csv` | HWSD v2.0 (FAO & IIASA 2023) over the SPAM 2020 V2r2 crop area. Built by `build_hwsd_soil.py`. Licence CC BY-NC-SA 3.0 IGO. | model | Default clay, organic carbon 0-50 cm, share of soils with pH <= 7 and erodibility K (LANCA) per crop and country (L63); silt, sand, coarse fragments, pH and K of Renard not read. |
| `lanca2016_permeability_classes.csv` | LANCA v2.0 (Bos et al. 2016), Table 4 (signed by FC) | build | USDA texture class of HWSD -> permeability class of the K equation (L63). |
| `lanca2016_stoniness_factors.csv` | LANCA v2.0 (Bos et al. 2016), Table 5 | build | Stoniness factor per class of coarse fragments (L63). |
| `hwsd_k_factor_parameters.csv` | Renard et al. (1997) Eq. 3-6, LANCA Eq. 7 (signed by FC) | build | Parameters and assumptions of the K equations (L63). |
| `ipcc2019_n2o_emission_factors.csv` | IPCC 2019 Refinement Vol. 4 Tables 11.1 and 11.3 (Updated), transcribed with uncertainty ranges and footnotes (confirmed by FC) | model | N2O factors of `nmodel.py` (L64): EF1 by wet/dry climate and synthetic/other N input, EF1FR of flooded rice by water regime (continuous flooding, drainage, aggregated; L66), EF4 by climate, EF5; the aggregated EF1 and EF4 are recorded only. |
| `ipcc_climate_wet_share.csv` | CRU TS 4.10 1991-2020 (pre, pet, tmp, frs) with the IPCC 2019 climate rule (Vol. 4 Annex 3A.5, Figure 3A.5.2) over the SPAM 2020 V2r2 crop area. Built by `build_ipcc_climate_wet_share.py`. | model | Default `wet_climate_share`, share of the crop area in a wet climate per crop and country, weighting the wet and dry N2O factors (L64); `tropical_share` not read. |
| `koppen_mediterranean_share.csv` | Koppen-Geiger map 1991-2020 (Beck et al. 2023), classes Csa, Csb, Csc, over the SPAM 2020 V2r2 crop area. Built by `build_koppen_mediterranean_share.py`. | model | Default `mediterranean_climate_share`, share of the crop area in a Mediterranean (dry) climate per crop and country, weighting the wet and dry PM factors of field operations (L68). |
| `ipcc2019_rice_ch4_factors.csv` | IPCC 2019 Refinement Vol. 4 Tables 5.11, 5.11A, 5.12, 5.13, 5.14 and Equation 5.3, transcribed with uncertainty ranges (confirmed by FC) | model | Methane of flooded rice, `ricech4model.py` (L66): baseline EF_c and cultivation period per IPCC rice region, scaling factors of the water regime during (SF_w) and before (SF_p) cultivation, CFOA and exponent of SF_o. |
| `ipcc2019_rice_region_mapping.csv` | AgriToolV.1 (M49 hierarchy -> IPCC rice regions, signed by FC) | model | IPCC rice region of the country for EF_c and the default cultivation period (L66); World when no row applies. |
| `ipcc2019_rice_organic_amendment_mapping.csv` | AgriToolV.1 (FC), classes of IPCC 2019 Table 5.14 | model | Organic inputs of the tool counted in SF_o of the rice methane (L66): solid manures and dried poultry manure as farm yard manure, compost as compost; the others `none`. |
| `panagos2015b_p_factor.csv` | Panagos et al. (2015b) P-factor map (ESDAC) over the SPAM 2020 V2r2 crop area. Built by `build_panagos_p_factor.py`. | model | Default `support_practice_factor` per crop and country in the EU (9 tool countries), for the practices without AH 537 factor; 1 elsewhere (L62). |

## Irrigation and water

| File | Source | Use | How it is used |
|---|---|---|---|
| `aquastat_irrigation_technique_area.csv` | FAO AQUASTAT, area equipped by technique (export 2025-07-31). Built by `build_aquastat_irrigation_techniques.py`. | model | Default shares of surface, sprinkler and localized irrigation per country, hence the irrigation efficiency (L44). |
| `irrigation_technique_source.csv` | AgriToolV.1 | model | Per country: AQUASTAT or the legacy shares. |
| `wfldb2017_irrigation_water_sources.csv` | WFLDB 3.1 Background Parameters 2017, sheet 2 (Siebert et al. 2010) | model | Groundwater, surface water and tap water shares of irrigation water (L22). |
| `pfister2014_blue_water_country.csv` | Pfister & Bayer (2014), Appendix B and watershed data. Built by `build_pfister_blue_water.py`. | model | Default irrigation water per t of crop and country (expected value, with min and max) (L44). |
| `pfister2014_crop_mapping.csv` | AgriToolV.1 | model, build | Tool crops -> Pfister crops; hemp and mint -> Mialyk, flax and mulberry -> legacy table (L56). |
| `legacy_irrigation_water_consumption.csv` | Quantis GD_crop (flax, legacy, undocumented, provisional); ecoinvent 3.12 'mulberry production, IN' (mulberry) | model | Irrigation water per t of flax and mulberry, the crops without a Pfister or Mialyk value (L44, L55, L56). |
| `pfister2014_country_mapping.csv` | AgriToolV.1 | model, build | Tool countries -> Pfister countries. |
| `pfister2014_blue_water_watershed.csv` | Pfister & Bayer (2014), watershed and monthly data | check | Water use per watershed and month, kept for a future regionalisation of water scarcity; not read by the model. |
| `mialyk2024_national_blue_wf.csv` | Mialyk et al. (2024), national water footprints 2010-2019. Built by `build_mialyk_blue_water.py`. | model, check | Default irrigation water of hemp and mint (L56); cross-check of the Pfister default (`compare_mialyk_pfister.py`). |
| `mialyk2024_crop_mapping.csv` | AgriToolV.1 | model, check | Tool crops -> Mialyk items. |

## Pesticides

| File | Source | Use | How it is used |
|---|---|---|---|
| `atlas2026_pesticides_country.csv` | Zhang et al. (2026) Global atlas of pesticide use, Tables S1, S4, S6; FAOSTAT area harvested 2016-2020. Built by `build_atlas_pesticides.py`. | model | Default total pesticides (kg a.i. per ha) per crop and country (L48). |
| `atlas2026_pesticides_review.csv` | AgriToolV.1 | model | Flagged atlas values and whether the atlas or the fallback value is used. |
| `soil_fumigant_active_ingredients.csv` | Atlas Table S1 (active ingredient names) | build | Soil fumigants, for the information column and the review of flagged values only. |
| `wfldb2017_pesticides_total_ai.csv` | WFLDB 3.1 Documentation 2017, Excel annex | model | Total pesticides of the WFLDB datasets: fallback of the atlas and value of the crops not in the atlas (L43, L48). |
| `wfldb2017_pesticides_crop_mapping.csv` | AgriToolV.1 | model | WFLDB datasets -> tool crops. |
| `default_pesticides.csv` | Legacy GD_crop sheet Pesticides_L1 | model | The 9 crops without atlas or WFLDB value; legacy, undocumented, provisional. |
| `pesticide_crop_archetype_mapping.csv` | OLCApest mapping tool (AG updated) | model | Tool crops -> OLCA-Pest crop archetypes. |
| `olca_pest_default_fractions.csv` | Nemecek et al. (2022) OLCA-Pest, Online Resource 2, via the OLCApest mapping tool | model | Share of each pesticide reaching soil, crop, air and off-field: emissions of the active ingredients (L65) and soil input of the metals in pesticides (L14). |
| `olca_pest_pesticide_class.csv` | OLCApest mapping tool, sheet contextualized_Pest | model | OLCA-Pest class of each active ingredient of the tool (L65). |
| `olca_pest_scenario_substitution.csv` | AgriToolV.1 (FC) | model | Pest class used when the crop archetype has no OLCA-Pest scenario for the class: tree herbicides Hrb-pre and Hrb-Avg -> Hrb-post (L65). |
| `faostat_country_land_shares.csv` | FAOSTAT Land Use 2024, UNSD M49. Built by `build_faostat_country_land_shares.py`. | model | Shares of agricultural land, forest land and inland waters per country and M49 region: split of the off-field pesticide emissions (L65). |

## Heavy metals

| File | Source | Use | How it is used |
|---|---|---|---|
| `hm_salca2023_table1.csv` | Nemecek et al. (2023) SALCAheavymetal V1.0, Table 1 | model | Metal contents of plant products, fertilisers, manure, organic fertilisers and pesticides for the heavy-metal balance (L10). |
| `hm_crop_product_mapping_salca2023.csv` | AgriToolV.1 | model | Tool crops -> SALCA plant products (harvest export and seed input). |
| `hm_coproduct_mapping.csv` | AgriToolV.1 | model | By-products -> SALCA "co-product, mean". |
| `hm_coproduct_product_mapping.csv` | AgriToolV.1 | model | Removed co-products of the input `coproducts` (Master Data products of `coproduct_list.csv`) -> SALCA Table 1 rows, per crop or for any crop: their harvest export (L75). |
| `hm_fertiliser_row_mapping.csv` | AgriToolV.1 | model | Mineral fertiliser types -> SALCA fertiliser rows. |
| `hm_manure_class_mapping.csv` | AgriToolV.1 | model | Manure types -> SALCA farmyard manure rows. |
| `hm_organic_fertiliser_mapping.csv` | AgriToolV.1 | model | Compost and sludge types -> SALCA organic fertiliser rows. |
| `hm_pesticide_mapping.csv` | AgriToolV.1 (contents from Perkow & Ploss 1994 via SALCA) | model | Metal-containing pesticides -> SALCA pesticide rows; `field_share_in_hm_balance` = yes (copper only) keeps their field share out of the OLCA-Pest soil emission (L78). |

## Land use change

| File | Source | Use | How it is used |
|---|---|---|---|
| `luc_blonk_country_expansion.csv` | WFLDB-adapted Blonk direct LUC tool 2016-06-09a, sheet 5 | model | Area expansion of all crops per country (L16). |
| `luc_blonk_crop_expansion.csv` | Same tool, sheet 6 | model | Area expansion per crop and country (L16). |
| `luc_product_mapping.csv` | AgriToolV.1 / Master Data 3.12 | model | Crop type and flooding -> LUC product of the Master Data. |

## Alignment with the ecoinvent Master Data

| File | Source | Use | How it is used |
|---|---|---|---|
| `elementary_flow_alignment.csv` | ecoinvent Master Data v3.12, ElementaryExchanges | check | Every elementary flow written by the ecoSpold writer, aligned with its Master Data name, UUID and unit. Maintained by `check_master_data.py`. |
| `intermediate_exchange_alignment.csv` | ecoinvent Master Data v3.12, IntermediateExchanges | check | Same for the intermediate exchanges. |
| `crop_main_product.csv` | Legacy `ecospold_main_output_mapping.properties`, aligned with Master Data v3.12 IntermediateExchanges | model | Reference product of each crop; its Master Data dry mass and carbon content give the dry yield and the CO2 uptake (L74). Review table, maintained by `check_master_data.py`. |
| `coproduct_list.csv` | Legacy template labels of `yield_BP1..3`, aligned with Master Data v3.12 IntermediateExchanges | model | Master Data products offered as co-products in template v3 (T23); their properties give the carbon of removed co-products (L74). Review table, maintained by `check_master_data.py`. |
| `md312_product_properties.csv` | ecoinvent Master Data v3.12, sheets IntermediateExchanges prop. and IntermediateExchanges. Generated by `check_master_data.py`. | model | Dry mass, water in wet mass, carbon content (non-fossil), price and by-product classification of the products of the two tables above (L74); the dry mass of seed-cotton also converts the N content of cotton (L84). |

## Checks

| File | Source | Use | How it is used |
|---|---|---|---|
| `data_completeness.csv` | AgriToolV.1, built by `scripts/build_data_completeness.py` | check | Data completeness view of the defaults: for each crop x country of the 39 countries (L58) and each of 12 dimensions (yield, planting, N uptake, mineral N, mineral P and K, manure, pesticides, irrigation water, soil and climate, nitrate method, Master Data product, orchard lifetime) the status of the default the model uses, its score and a detail naming the table and the branch of the default generator (L86). Columns crop, country, cultivation (open_ground, or greenhouse_soil for the 30 protected pairs of L84), dimension, status, score, detail. Reviewed, not signed: no `status` or `reviewed_by` column. |

Status scale of `data_completeness.csv` (score in brackets): **sourced** (1.0) value of the crop and country from a
documented source; **derived** (0.8) documented rule applied to sourced values (WFLDB level 1, IFA rate of a crop
subgroup or group, Ludemann + IPCC); **fallback** (0.6) documented value of a wider scope (GLO row, IFA region median,
all-crops map); **proxy** (0.5) documented value of another crop, or a documented rule without data of the crop;
**legacy** (0.4) legacy, undocumented, provisional value; **warning** (0.2) 0 with a warning at run time; **missing**
(0.0) no default (0 without a warning, or the template must give the value); **n/a** the dimension does not apply to
the crop (only the orchard lifetime of the crops with `planting_amortised_over_lifetime` = no), left out of the score.
Score of a cell = mean of its applicable dimensions. For the dimension nitrate, **warning** means a written nitrogen
balance that is negative (default mineral N below U + tree N requirement, DC-4 of L81, nitrate 0), not a missing
source. The scale is proposed in L86 and signed by FC on merge.

Regenerate after any change of a default table or generator, and commit the CSV with the change:

```
python scripts/build_data_completeness.py
```

The script runs the model on the default dataset of every cell (about 10 s) and also writes the self-contained page
`docs/data_completeness.html` (statuses, default inputs, field emissions per ha and per kg of product), which is not
committed (git-ignored, about 10 MB). The checks workflow rebuilds the view with `--check`: the run fails when the committed
CSV differs from the rebuilt one, so a pull request that changes a default also shows its completeness change; the page
of the run is uploaded as the workflow artifact `data-completeness`.
