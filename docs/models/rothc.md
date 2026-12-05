---
title: RothC
icon: lucide/worm
---

# Rothamsted Carbon model (RothC)


## Overview

<!-- stub: what RothC is for. -->

- Monthly soil organic carbon turnover in non-waterlogged soils ([Jenkinson, 1990](https://doi.org/10.1098/rstb.1990.0177)).
- Decay rates depend on clay content, temperature, moisture and plant cover.
- Stateful: the pools carry over from month to month, after a spin-up.
- Wraps [our fork](https://github.com/SatTerC/RothC_Py) of [Rothamsted Research's Python implementation](https://github.com/Rothamsted-Models/RothC_Py/), repackaged for pip and ~20× faster.

Five pools, four active:

| Pool | Name | Description |
|------|------|-------------|
| DPM | Decomposable Plant Material | Easily decomposed organic matter |
| RPM | Resistant Plant Material | More slowly decomposed organic matter |
| BIO | Microbial Biomass | Living microbial biomass |
| HUM | Humified Organic Matter | Stable humus |
| IOM | Inert Organic Matter | Chemically inert, does not decompose |

--8<-- "docs_tools/_generated/graphs/rothc.html"

--8<-- "docs_tools/_generated/guides/rothc.md"

## Theory

First-order decay of each active pool $k$:

$$
\frac{dC_k}{dt} = I_k - k_k \cdot C_k
$$

- $C_k$: carbon in the pool; $I_k$: input to it; $k_k$: rate constant.
- $k_k$ is scaled by modifiers for temperature (rising with it), moisture (rainfall against evaporation) and soil cover (slower under vegetation).

### Spin-up

- Initial pools come from running repeated climate cycles to equilibrium; `rothc_spinup_years` sets how many years of forcing.

Full details:

- [SatTerC RothC_Py documentation](https://satterc.github.io/RothC_Py/science.html)
- [Original model description paper](https://github.com/Rothamsted-Models/RothC_Py/blob/main/RothC_description.pdf) (Coleman, Prout and Milne, Rothamsted Research)

## Details

### Evapotranspiration, not open-pan evaporation

- RothC_Py takes open-pan evaporation and scales it by 0.75 to evapotranspiration.
- viresco supplies potential evapotranspiration directly (SPLASH computes it), so `evap_factor` defaults to 1.0.
- PET, not AET: RothC's water balance is rainfall minus evaporative *demand*. AET is already suppressed by the dryness RothC computes, so it would double-count the limitation and hold the soil too wet.

### Input-building nodes

- `plant_cover_monthly`, `dpm_rpm_ratio_monthly` and `farmyard_manure_input_monthly` are built from per-cell static data, not loaded.
- Each reads `temperature_monthly` only for its calendar; a replacement of your own needs a time-bearing input too.

### Other sources of inputs

- `inert_organic_matter` is loaded, unless `inert_organic_matter_from = "falloon"` derives it from total SOC, `organic_carbon_stocks`: $\text{IOM} = 0.049\,\text{SOC}^{1.139}$ ([Falloon et al., 1998](https://doi.org/10.1016/S0038-0717(97)00256-3)).
- `soil_carbon_input_monthly` can come from SGAM's litter pool: `soil_carbon_input_monthly_from = "sgam"`; see [Couplings](couplings.md).

## Reference

--8<-- "docs_tools/_generated/reference/rothc.md"
