import warnings

import dataloader
from models import nitratebalance, ricech4model, soilmineralisation
from models.atomicmass import NH3_TO_N_FACTOR, NO2_TO_N_FACTOR, N_TO_NO3_FACTOR,\
    N_TO_N2O_FACTOR, N_TO_NO2_FACTOR


class NModel(object):
    """Inputs:
      crop: crop code ("rice" = flooded rice, EF1FR)
      rice_water_regime: water regime of flooded rice during cultivation (IPCC 2019 Table 5.12) or None (N/A);
        selects the direct N2O factor of flooded rice (decision L66)
      soc_change_kg_c: kg C / (ha*crop cycle), change of soil organic carbon (negative = loss)
      luc_from_forest_or_grassland: "yes" / "no" (C:N ratio 15 / 11 for the mineralised N)
      ammonia_due_to_manure: kg NH3 / (ha*crop cycle)
      ammonia_due_to_mineral_fert: kg NH3 / (ha*crop cycle)
      ammonia_due_to_other_orga_fert: kg NH3 / (ha*crop cycle)
      bulk_density_of_soil: kg/m3
      c_per_n_ratio: ratio
      clay_content: ratio
      considered_soil_volume: m3/ha
      drained_part: ratio
      nitrogen_from_all_manure: kg N / (ha*crop cycle)
      nitrogen_from_crop_residues: kg N / (ha*crop cycle)
      nitrogen_from_mineral_fert: kg N / (ha*crop cycle)
      nitrogen_from_other_orga_fert: kg N / (ha*crop cycle)
      nitrogen_uptake_by_crop: kg N / (ha*crop cycle)
      norg_per_ntotal_ratio: ratio
      soluble_nitrogen_from_organic_fert: kg N / (ha*crop cycle), TAN of manure, compost and sludge
      organic_carbon_content: kg C/kg soil,
      average_annual_precipitation: mm/year
      crop_cycle_per_year: ratio (occupation period = 1 / crop_cycle_per_year years)
      rooting_depth: m
      water_use_total: m3/(ha*crop cycle)
      wet_climate_share: ratio, share of the crop area in a wet climate of IPCC 2019 (N2O factors, decision L64)
      available_nitrogen_from_organic_fert: kg N / (ha*crop cycle), plant-available N of manure, compost and sludge
      irrigated: "yes" / "no"
      irrigation_water_nitrate: nitrate concentration of the irrigation water or None (N/A, template field T18)
      irrigation_water_nitrate_unit: "mg NO3/l" or "mg NO3-N/l"
      drainage_season_precipitation: mm/year, precipitation of the months with precipitation above PET
      leaching_soil_shares: {(depth_cm, texture, drainage_group): share} of the soil classes of Taula 6
      (the last six inputs: nitrate of the nitrogen balance, decision L77)
      soil_mineralisation_n: kg N / (ha*year), annual soil N mineralisation Mh of SALCA-NO3 (decision L80,
        models/soilmineralisation.py); nitrogen balance only
      yield_main_product_per_crop_cycle: kg / (ha*crop cycle), for the tree N requirement of the nitrogen balance
        (decision L81)

    Outputs:
      m_N_ammonia_total: kg NH3 / (ha*crop cycle)
      m_N_nitrate_to_groundwater: kg NO3 / (ha*crop cycle)
      m_N_nitrate_to_surfacewater: kg NO3 / (ha*crop cycle)
        (nitrate of the written method, nitratebalance.written_method: the nitrogen balance for the annual crops
        that are not flooded, for upland rice and for the 20 perennial crops with nitrate_written_method = balance in
        data/tree_n_requirement.csv, SQCB-NO3 for the other perennial crops and flooded rice; decisions L81, L82, L85)
      m_N_N2o_air: kg N2O / (ha*crop cycle)
      m_N_Nox_as_n2o_air: kg NOx as N2O / (ha*crop cycle)
    """

    _input_variables = [
                        "crop",
                        "soc_change_kg_c",
                        "luc_from_forest_or_grassland",
                        "ammonia_due_to_manure",
                        "ammonia_due_to_mineral_fert",
                        "ammonia_due_to_other_orga_fert",
                        "bulk_density_of_soil",
                        "c_per_n_ratio",
                        "clay_content",
                        "considered_soil_volume",
                        "drained_part",
                        "nitrogen_from_all_manure",
                        "nitrogen_from_crop_residues",
                        "nitrogen_from_mineral_fert",
                        "nitrogen_from_other_orga_fert",
                        "nitrogen_uptake_by_crop",
                        "norg_per_ntotal_ratio",
                        "soluble_nitrogen_from_organic_fert",
                        "organic_carbon_content",
                        "average_annual_precipitation",
                        "crop_cycle_per_year",
                        "rooting_depth",
                        "water_use_total",
                        "wet_climate_share",
                        "rice_water_regime",
                        "available_nitrogen_from_organic_fert",
                        "irrigated",
                        "irrigation_water_nitrate",
                        "irrigation_water_nitrate_unit",
                        "drainage_season_precipitation",
                        "leaching_soil_shares",
                        "soil_mineralisation_n",
                        "yield_main_product_per_crop_cycle"
                       ]

    # Direct N2O factor of flooded rice per water regime (IPCC 2019 Table 11.1, footnote 7; decision L66): EF1FR
    # disaggregated for irrigated rice, aggregated EF1FR for rain-fed and deep-water rice (not disaggregated) and
    # when the regime is not given, EF1 (None) for upland rice. Factor names of ipcc2019_n2o_emission_factors.csv.
    _EF1FR_BY_WATER_REGIME = {
        None: "ef1fr_aggregated",
        "continuously_flooded": "ef1fr_continuous_flooding",
        "single_drainage": "ef1fr_drainage",
        "multiple_drainage": "ef1fr_drainage",
        "regular_rainfed": "ef1fr_aggregated",
        "drought_prone": "ef1fr_aggregated",
        "deep_water": "ef1fr_aggregated",
        "upland": None,
    }

    def __init__(self, inputs):
        #TODO: Should we log usage of default value?
        for key in NModel._input_variables:
            setattr(self, key, inputs[key])
        self.last_nitrogen_supply = None  # S of the last compute(), for tests and reports
        self.last_balance_nitrate = None  # nitrate of the nitrogen balance of the last compute() (decisions L77, L81)
        self.last_sqcb_nitrate = None  # nitrate of SQCB-NO3 of the last compute() (decision L81)
        self.last_written_method = None  # "balance" or "sqcb" (nitratebalance.written_method, decision L81)

    def compute(self):
        """Both nitrate methods are computed for every crop; the nitrate of the written method
        (nitratebalance.written_method, decision L81 DC-1) goes to the outputs and its NO3-N to the indirect N2O (EF5).
        Flooded rice other than upland rice has no balance (None)."""
        self._check_fractions()
        total_fert_nitrogen = self._compute_total_fert_nitrogen()
        organic_nitrogen = self.nitrogen_from_all_manure + self.nitrogen_from_other_orga_fert
        ammonia_total = self._compute_total_due_ammonia()
        nox = self._compute_nox_as_no2(total_fert_nitrogen, ammonia_total)
        ef1fr = self._ef1fr()
        n2o_direct_as_n = self._compute_direct_n2o_as_n(self.nitrogen_from_mineral_fert, organic_nitrogen, ef1fr)
        sqcb_no3_as_n = self.computeNO3leachAsN(ammonia_total, nox, n2o_direct_as_n)
        sqcb_ground, sqcb_surface = self._split_n3oasNleach_between_ground_and_surface_waters(sqcb_no3_as_n)
        self.last_sqcb_nitrate = {"no3_as_n": sqcb_no3_as_n, "nitrate_to_groundwater": sqcb_ground,
                                  "nitrate_to_surfacewater": sqcb_surface}
        self.last_written_method = nitratebalance.written_method(self.crop, self.rice_water_regime)
        written_balance = self.last_written_method == "balance"
        self.last_balance_nitrate = self._compute_balance_nitrate(ammonia_total, nox, n2o_direct_as_n,
                                                                  written=written_balance)
        written = self.last_balance_nitrate if written_balance else self.last_sqcb_nitrate
        no3asNleach, no3gw, no3sw = (written["no3_as_n"], written["nitrate_to_groundwater"],
                                     written["nitrate_to_surfacewater"])
        n2o = self._compute_n2o_total(self.nitrogen_from_mineral_fert,
                                      organic_nitrogen + self.nitrogen_from_crop_residues + self._compute_n_som(),
                                      ammonia_total, nox, no3asNleach, ef1fr)
        return {"m_N_ammonia_total": ammonia_total,
                "m_N_nitrate_to_groundwater": no3gw,
                "m_N_nitrate_to_surfacewater": no3sw,
                "m_N_N2o_air": n2o,
                "m_N_Nox_as_n2o_air": nox}

    def _compute_total_due_ammonia(self):
        return self.ammonia_due_to_mineral_fert + self.ammonia_due_to_manure + self.ammonia_due_to_other_orga_fert

    def _compute_total_fert_nitrogen(self):
        return self.nitrogen_from_all_manure + self.nitrogen_from_mineral_fert + self.nitrogen_from_other_orga_fert

    def _compute_nox_as_no2(self, total_fert_nitrogen, ammonia_total):
        """NOx [kg NO2/ha] from mineral and organic N (Fix F1, reference_models.nox).

        EF = 0.04 kg NO2/kg N (EEA 2023, 3.D Table 3-1, note a: reported as NO2; decision L39), stored as
        ef_nox_n = 0.012174 kg NOx-N/kg N in model_parameters.csv, applied to the N applied
        minus the N volatilised as NH3, then converted to NO2 with 46/14.
        Deviation from Quantis (2019), which converted the factor with 14/30 as if it were
        expressed as NO (0.018667 kg NOx-N/kg N, +53 %) and did not subtract the NH3-N.
        """
        n_base = max(total_fert_nitrogen - NH3_TO_N_FACTOR * ammonia_total, 0.0)
        return dataloader.param("ef_nox_n") * n_base * N_TO_NO2_FACTOR

    def _ef1fr(self):
        """Name of the EF1FR factor of the direct N2O, or None when EF1 applies (decision L66).

        Flooded crops (column "flooded" of data/crop_types.csv: rice) take the factor of their rice_water_regime
        (_EF1FR_BY_WATER_REGIME); upland rice and the other crops take EF1.
        """
        if not ricech4model.is_flooded(self.crop):
            return None
        return self._EF1FR_BY_WATER_REGIME[ricech4model.water_regime(self.rice_water_regime)]

    def _compute_n_som(self):
        """N mineralised from soil organic carbon loss [kg N] (IPCC F_SOM; Fix F2).

        N_som = max(-delta_SOC, 0) / C:N, with C:N 15 for land converted from forest or
        grassland and 11 for cropland (Quantis 2019 section 2.9.1.2). The SOC change comes
        from the land-use / land-management block (0 in the legacy template), which must not
        report this N2O itself (SALCAfieldN, Nemecek et al. 2023 ESM1 Eq. 5).
        """
        cn_ratio = dataloader.param("cn_ratio_luc" if self.luc_from_forest_or_grassland == "yes"
                                    else "cn_ratio_cropland")
        return max(-self.soc_change_kg_c, 0.0) / cn_ratio

    @staticmethod
    def _factor(name):
        """N2O factor of the IPCC 2019 Refinement Tables 11.1 and 11.3 (ipcc2019_n2o_emission_factors.csv, L64)."""
        return dataloader.table("ipcc2019_n2o_emission_factors.csv", "parameter")[name]["value"]

    def _climate_factor(self, wet, dry):
        """Factor of the crop area: wet climate share x wet factor + the rest x dry factor (decision L64)."""
        return self.wet_climate_share * wet + (1.0 - self.wet_climate_share) * dry

    def _compute_direct_n2o_as_n(self, n_synthetic, n_other, ef1fr):
        """Direct N2O-N [kg N], IPCC 2019 Refinement Eq. 11.1 with the factors of Table 11.1 (decisions L64, L66).

        n_synthetic: mineral fertiliser N; n_other: N of manure, other organic fertilisers, crop residues and N
        mineralised from SOC loss. ef1fr: name of the EF1FR factor of flooded rice (_ef1fr()) x all N. None: EF1 of
        synthetic fertilisers or of the other N inputs in the wet climate share of the crop area, EF1 of the dry
        climate on the rest (other crops and upland rice).
        """
        if ef1fr is not None:
            return self._factor(ef1fr) * (n_synthetic + n_other)
        wet = self._factor("ef1_synthetic_wet") * n_synthetic + self._factor("ef1_other_wet") * n_other
        dry = self._factor("ef1_dry") * (n_synthetic + n_other)
        return self._climate_factor(wet, dry)

    def _compute_n2o_total(self, n_synthetic, n_other, nh3_kg, nox_kg, no3_as_n, ef1fr):
        """N2O [kg N2O] = 44/28 x (direct + indirect) (Fix F2; factors of IPCC 2019, decision L64).

        direct   = EF1 (Table 11.1, by climate and N input) or EF1FR x N inputs (Eq. 11.1)
        indirect = EF4 (Table 11.3, by climate) x (NH3-N + NOx-N) + EF5 x leached NO3-N (Eq. 11.9 and 11.10)
        The volatilised and leached N are those of the tool (EMEP/EEA NH3 and NOx, nitrate of the written method:
        nitrogen balance or SQCB, decision L81), not FracGASF,
        FracGASM and FracLEACH. The legacy code added the volatilised N to the direct term with EF1 and had no
        N_som and no rice factor.
        """
        direct = self._compute_direct_n2o_as_n(n_synthetic, n_other, ef1fr)
        ef4 = self._climate_factor(self._factor("ef4_wet"), self._factor("ef4_dry"))
        indirect = ef4 * (NH3_TO_N_FACTOR * nh3_kg + NO2_TO_N_FACTOR * nox_kg) \
            + self._factor("ef5_leaching") * no3_as_n
        return N_TO_N2O_FACTOR * (direct + indirect)

    def computeNO3leachAsN(self, ammonia_total, nox, n2o_direct_as_n):
        corg = self._compute_carbon_in_soil_orga_matter()
        s = self._compute_nitrogen_supply(nh3_as_n=NH3_TO_N_FACTOR * ammonia_total,
                                          nox_as_n=NO2_TO_N_FACTOR * nox,
                                          n2o_as_n=n2o_direct_as_n)
        self.last_nitrogen_supply = s
        norg = self._compute_nitrogen_in_soil_orga_matter(corg)
        return self._compute_nitrogen_leaching(s, norg)

    def _compute_balance_nitrate(self, ammonia_total, nox, n2o_direct_as_n, written=False):
        """Nitrate of the nitrogen balance x leaching coefficient (decisions L77, L80, L81). Written (nitrate of the
        dataset and NO3-N of EF5) when nitratebalance.written_method gives "balance": the annual crops that are not
        flooded and upland rice (L81, DC-1) and the perennial crops with nitrate_written_method = balance in
        data/tree_n_requirement.csv (L82, DC-6); a check for the other perennial crops.

        balance = mineral N + available organic N + N_som + irrigation water N + Mh_cycle
                  - N uptake - tree N requirement - NH3-N - NOx-N - direct N2O-N (the losses of the N supply of SQCB,
                  Fix F3)
        Mh_cycle = soil_mineralisation_n x corr_LU x t, divided by 1.2 for the perennial crops. soil_mineralisation_n is
        the annual soil N mineralisation Mh_yr of SALCA-NO3 (Richner et al. 2014 Table 3 and Annex 1, correction factors
        of the Agroscope SALCA code v1.0.1; decision L80, models/soilmineralisation.py); t = 1 / crop_cycle_per_year.
        corr_LU = 1 + 0.10 x (LU - 1), LU = manure N applied in the year (nitrogen_from_all_manure x
        crop_cycle_per_year; other organic fertilisers excluded) / 110 kg N per DGVE (DC-5). 1.2: factor of intensive
        permanent grassland of SALCA-NO3 (section 5.2.5): no tillage under an orchard sward (DC-2).
        Tree N requirement (DC-3, nitratebalance.tree_n_requirement, data/tree_n_requirement.csv): N taken up in the
        year by the non-fruit organs of the 30 perennial crops (gross: new leaves, wood growth, prunings, roots), 0 for
        the annual crops; in the balance only (nitrogen_uptake_by_crop, SQCB, the direct N2O and the fertiliser
        defaults keep the rule of L32; the citrus floor of the default mineral N uses it, L82 DC-7). Rows with 0 and no
        source: warning when the balance is written (none of them is written: they are perennial crops with
        nitrate_written_method = sqcb, L82 DC-9, L83, L85; the report counts them).
        Crop residue N not in the balance (decision L80): Table 3 of Richner et al. (2014) is a net field
        mineralisation (Annex 1 ch. 3: N uptake - N fertiliser + (Nmin autumn - Nmin spring) on fertilised fields
        whose residues are returned), so the N of the residues incorporated every year is already inside Mh; adding
        the gross residue N (IPCC F_CR) on top would count it twice at steady state (COMIFER 2013 Table 5, p. 39:
        net term Mr of incorporated cereal straw -20 kg N/ha). The residue N stays in the direct N2O (L64) and is not
        in the returned dict (NModel.nitrogen_from_crop_residues). N_som (net SOC loss, L64) stays: it is a flow
        outside the steady state.
        Limits of Mh: Swiss calibration; no tillage, meadow, catch crop, fertiliser-month or winter-rain term;
        humus = OC x 1.72; temperature factor capped at 1 above 10.16 degC; manure N applied, not excreted.
        NO3-N   = max(balance, 0) x coefficient (nitratebalance.weighted_leached_fraction) at the drainage-season
                  rain of the crop cycle, drainage_season_precipitation x t (t = 1 / crop_cycle_per_year; the
                  irrigation water is not counted); split between ground and surface water with drained_part.
                  A negative balance gives 0, with a warning when the balance is written (DC-4).
        Flooded crops (crop_types.csv: rice) other than upland rice (rice_water_regime "upland"): None, SQCB only.
        Returns a dict with the terms, corr_lu, tree_n_requirement_missing (row with 0 and no source), the
        coefficient and the nitrate [kg NO3] to ground and surface water.
        """
        if ricech4model.is_flooded(self.crop) and ricech4model.water_regime(self.rice_water_regime) != "upland":
            return None
        t = self._duration_years()
        corr_lu = soilmineralisation.corr_lu(self.nitrogen_from_all_manure * self.crop_cycle_per_year)
        mh_cycle = self.soil_mineralisation_n * corr_lu * t
        if nitratebalance.is_perennial(self.crop):
            mh_cycle /= soilmineralisation.perennial_divisor()
        tree_n, tree_n_missing = nitratebalance.tree_n_requirement(
            self.crop, self.yield_main_product_per_crop_cycle, self.crop_cycle_per_year)
        terms = {
            "mineral_n": self.nitrogen_from_mineral_fert,
            "available_organic_n": self.available_nitrogen_from_organic_fert,
            "n_som": self._compute_n_som(),
            "irrigation_water_n": nitratebalance.irrigation_water_n(
                self.irrigation_water_nitrate, self.irrigation_water_nitrate_unit, self.water_use_total,
                self.irrigated),
            "soil_mineralisation_n": mh_cycle,
            "n_uptake": -self.nitrogen_uptake_by_crop,
            "tree_n_requirement_n": -tree_n,
            "nh3_n": -NH3_TO_N_FACTOR * ammonia_total,
            "nox_n": -NO2_TO_N_FACTOR * nox,
            "direct_n2o_n": -n2o_direct_as_n,
        }
        balance = sum(terms.values())
        if written and tree_n_missing:
            warnings.warn("tree N requirement not available for %s: 0 in the nitrogen balance (decision L81)"
                          % self.crop)
        if written and balance < 0.0:
            warnings.warn("N inputs below the N uptake: the nitrogen balance is negative (%.1f kg N), nitrate "
                          "leaching 0 (decision L81)" % balance)
        rain = self.drainage_season_precipitation * t
        coefficient = nitratebalance.weighted_leached_fraction(self.leaching_soil_shares, rain)
        no3_as_n = max(balance, 0.0) * coefficient
        ground, surface = self._split_n3oasNleach_between_ground_and_surface_waters(no3_as_n)
        return dict(terms, balance=balance, corr_lu=corr_lu, tree_n_requirement_missing=tree_n_missing,
                    drainage_rain_mm=rain, coefficient=coefficient, no3_as_n=no3_as_n,
                    nitrate_to_groundwater=ground, nitrate_to_surfacewater=surface)

    def _compute_carbon_in_soil_orga_matter(self):  # kg C/kg soil * kg soil/m3 * m3/ha -> kg C/ha
        return self.organic_carbon_content * self.bulk_density_of_soil * self.considered_soil_volume

    def _compute_nitrogen_supply(self, nh3_as_n, nox_as_n, n2o_as_n):
        """N supply S of the SQCB-NO3 regression [kg N] (Fix F3, reference_models.nitrate_leaching).

        S = N_mineral + soluble N_organic - (NH3-N + NOx-N + direct N2O-N), never negative.
        The legacy code used the total organic N, subtracted only 99 % of the NH3-N and no
        NOx-N; Quantis (2019) section 2.4 counts only the soluble part of the organic N and
        subtracts all gaseous losses.
        """
        s = (self.nitrogen_from_mineral_fert + self.soluble_nitrogen_from_organic_fert
             - nh3_as_n - nox_as_n - n2o_as_n)
        return max(s, 0.0)

    def _check_fractions(self):
        """Clay content must be a fraction (Annex 1 of Quantis 2019 gives ratios, e.g. 0.30)."""
        if not 0.0 < self.clay_content < 1.0:
            raise ValueError("clay_content must be a fraction in (0, 1), got %r" % self.clay_content)
        if not 0.0 <= self.wet_climate_share <= 1.0:
            raise ValueError("wet_climate_share must be a fraction in [0, 1], got %r" % self.wet_climate_share)

    def _compute_nitrogen_in_soil_orga_matter(self, carbon_in_soil):
        return carbon_in_soil / self.c_per_n_ratio * self.norg_per_ntotal_ratio

    def _compute_nitrogen_leaching(self, s, nitrogen_in_soil):
        """Leached NO3-N [kg N per crop cycle], SQCB-NO3 regression (Quantis 2019 section 2.4)
        applied per crop cycle (decision D1, reference_models.nitrate_leaching):

        N = 21.37 x t + P / (c x L) x (0.0037 x S + 0.0000601 x Norg x t - 0.00362 x U)

        t = occupation period [yr] = 1 / crop_cycle_per_year; P = annual precipitation +
        irrigation of the cycle expressed per year [mm/yr]; c = clay [%]; L = rooting depth [m];
        S and U are cycle totals. Identical to the documented annual formula for t = 1.
        Coefficients from model_parameters.csv (Faist Emmenegger et al. 2009).
        """
        t = self._duration_years()
        res = dataloader.param("sqcb_intercept") * t \
              + self._compute_annual_water_in_mm() / (self.clay_content * 100 * self.rooting_depth) \
              * (dataloader.param("sqcb_coef_s") * s
                 + dataloader.param("sqcb_coef_norg") * nitrogen_in_soil * t
                 - dataloader.param("sqcb_coef_u") * self.nitrogen_uptake_by_crop)
        return max(0.0, res)

    def _duration_years(self):
        """Occupation period of the crop cycle in years (harvest to harvest)."""
        return 1.0 / self.crop_cycle_per_year

    def _compute_annual_water_in_mm(self):
        """Precipitation plus irrigation on an annual basis [mm/yr]: the irrigation of the
        cycle [m3/ha] is converted to mm (x 0.1) and divided by the occupation period."""
        return self.average_annual_precipitation + self.water_use_total * 0.1 / self._duration_years()

    def _split_n3oasNleach_between_ground_and_surface_waters(self, no3asNleach):
        nitrate = no3asNleach * N_TO_NO3_FACTOR
        surface = nitrate * self.drained_part
        ground = nitrate - surface
        return (ground, surface)
