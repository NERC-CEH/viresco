---
title: Bucket
icon: lucide/cylinder
---

# Bucket model

## Overview

- Daily single-layer water balance: soil moisture, actual evapotranspiration, runoff and drainage.
- The simplest alternative to [SPLASH](splash.md): it has SPLASH's output names and units, so one replaces the other in a pipeline.
- Computes no evaporative demand of its own: it takes `throughfall` and `residual_evaporative_demand` from [interception](interception.md), which takes crop evapotranspiration from [crop coefficient](crop_coefficient.md), which takes FAO-56 reference evapotranspiration [@Allen1998] from data such as COSMOS-UK's `pe`, or from [Penman–Monteith](penman_monteith.md) or [Hargreaves](hargreaves.md).
  Their defaults state the assumptions a plain bucket makes silently: the surface is reference grass, and the canopy intercepts nothing ([ADR 0004](../adr/0004-assumptions-are-variants.md)).
- The water balance of SatTerC's weekly [soil-moisture-model](https://github.com/SatTerC/soil-moisture-model), run daily, without its own evaporation, biomass, interception and frozen-week terms.
- Stateful: the store carries from one day to the next, from a spin-up by default or from an `initial_soil_moisture` input.
- Written here, not wrapped: one node over a numpy kernel, with two small nodes for field capacity and the initial state.

--8<-- "docs_tools/_generated/graphs/bucket.html"

--8<-- "docs_tools/_generated/guides/bucket.md"

## Theory

A store $S$ (mm) of plant-available water, measured from the wilting point, fills with throughfall $P$ and empties by runoff, evapotranspiration and drainage.
Field capacity is $S_{fc}$, `max_soil_moisture`, as SPLASH's capacity is.
The soil holds water above field capacity only while it drains, up to the full store

$$
S_{full} = \frac{S_{fc}}{\phi_{fc}}
$$

where $\phi_{fc}$ is field capacity as a fraction of the full store, the node `bucket_field_capacity_fraction`.
For a soil whose water contents at saturation, field capacity and wilting point are $\theta_{sat}$, $\theta_{fc}$ and $\theta_{wp}$, $\phi_{fc} = (\theta_{fc} - \theta_{wp}) / (\theta_{sat} - \theta_{wp})$.
The settings table under [Reference](#reference) gives each other symbol's config name.

**Runoff** rises with relative storage, and anything that would overfill the store runs off too:

$$
Q = r_{\max} \left(\frac{S_{t-1}}{S_{full}}\right)^{\gamma} P + \max\!\left(S_{t-1} + P - Q_s - S_{full},\, 0\right)
$$

where $Q_s$ is the first term.
The store after infiltration is $S^{+} = S_{t-1} + P - Q$.

**Evapotranspiration** is the residual demand $E_p$ scaled by relative storage, so a drying store approaches empty gradually:

$$
E_a = \min\!\left(E_p \min\!\left(1, \frac{S^{+}}{S_{ref}}\right)^{\beta},\, S^{+}\right)
$$

By default $S_{ref} = S_{full}$, as in soil-moisture-model: evaporation is rationed as soon as the store falls below full.
`bucket_stress_reference = "field_capacity"` sets $S_{ref} = S_{fc}$ instead, so evaporation meets demand while water is above field capacity; which fits COSMOS-UK sites better is an open question.

**Drainage** removes a fraction of the water above field capacity:

$$
D = k_d \max\!\left(S^{+} - E_a - S_{fc},\, 0\right), \qquad S_t = S^{+} - E_a - D
$$

Drainage keeps the store from sitting full through a wet season.

## Details

- The equations are soil-moisture-model's, run daily, with the store sized from field capacity rather than from its capacity.
  Its capacity is $S_{full}$ here, so a capacity calibrated for it, or for cosmos-calibration's copy, is $S_{fc} = \phi_{fc} S_{full}$ here: 0.7 of the old number.
  At that value the outputs are the same, which `tests/test_bucket.py` checks against the bucket before the change.
- Left out of soil-moisture-model, each to another module or to none yet:
    - its degree-day potential evapotranspiration, replaced by FAO-56 reference evapotranspiration;
    - interception and the biomass terms, replaced by [interception](interception.md) and the crop coefficient, which later variants take from observed leaf area;
    - the root-uptake factor, which the crop coefficient replaces;
    - the clay adjustment to capacity, replaced by [pedotransfer](pedotransfer.md), which sets `max_soil_moisture` and `bucket_field_capacity_fraction`;
    - frozen weeks: there is no snow or soil frost, so a frozen or snow-covered soil takes up throughfall and evaporates as if it were not.
- The defaults are soil-moisture-model's.
  Its weekly drainage fraction, 0.10, is made daily as $1 - 0.9^{1/7} = 0.015$.
  The runoff fraction $r_{\max}$, its exponent $\gamma$ and the stress exponent $\beta$ are its weekly calibrations, untested at a daily step.
- `bucket_field_capacity_from = "constant"`, the default, gives $\phi_{fc} = 0.7$ everywhere; `"pedotransfer"` takes it from the soil's retention curve ([pedotransfer](pedotransfer.md)).
- `bucket_max_runoff_fraction = 0` turns surface runoff off, leaving only overflow, for a pipeline whose runoff comes from elsewhere.
- The initial store, `bucket_init_method`:
    - `"spinup"`, the default, starts at field capacity and runs the first 365 days `bucket_spinup_years` times, so a grid runs without an initial-state file;
    - `"prescribed"` reads `initial_soil_moisture`, clipped to between 0 and $S_{full}$, as cosmos-calibration does.
- `runoff` is an amount over the day (`mm`), as SPLASH's is; the other fluxes are rates (`mm d-1`).
  cosmos-calibration labels it `mm d-1`.
- Nothing is fitted: in the COSMOS-UK study the capacity is calibrated per site against neutron-sensor soil moisture, outside the pipeline.

## Bibliography

<!-- bibliography -->

## Reference

--8<-- "docs_tools/_generated/reference/bucket.md"
