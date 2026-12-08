---
title: Bucket
icon: lucide/cylinder
---

# Bucket model

## Overview

- Daily single-layer water balance: soil moisture, actual evapotranspiration, runoff and drainage.
- The simplest alternative to [SPLASH](splash.md): it has SPLASH's output names and units, so one replaces the other in a pipeline.
- Takes potential evapotranspiration as an input, from data such as COSMOS-UK's Penman–Monteith `pe` or from another model's `potential_evapotranspiration`, where SPLASH computes its own from radiation.
- The water balance of SatTerC's weekly [soil-moisture-model](https://github.com/SatTerC/soil-moisture-model), run daily, without its biomass, interception and frozen-week terms.
- Stateful: the store carries from one day to the next, from the `initial_soil_moisture` input.
- Written here, not wrapped: one node over a numpy kernel.

--8<-- "docs_tools/_generated/graphs/bucket.html"

--8<-- "docs_tools/_generated/guides/bucket.md"

## Theory

A store $S$ (mm) with capacity $S_{\max}$ fills with precipitation $P$ and empties by runoff, evapotranspiration and drainage.
The settings table under [Reference](#reference) gives each symbol's config name.

**Runoff** rises with relative storage, and anything that would overfill the store runs off too:

$$
Q = r_{\max} \left(\frac{S_{t-1}}{S_{\max}}\right)^{\gamma} P + \max\!\left(S_{t-1} + P - Q_s - S_{\max},\, 0\right)
$$

where $Q_s$ is the first term.
The store after infiltration is $S^{+} = S_{t-1} + P - Q$.

**Evapotranspiration** is the demand $E_p$ scaled by relative storage, so a drying store approaches empty gradually:

$$
E_a = \min\!\left(E_p \left(\frac{S^{+}}{S_{\max}}\right)^{\beta},\, S^{+}\right)
$$

**Drainage** removes a fraction of the water above field capacity $\phi_{fc} S_{\max}$:

$$
D = k_d \max\!\left(S^{+} - E_a - \phi_{fc} S_{\max},\, 0\right), \qquad S_t = S^{+} - E_a - D
$$

Drainage keeps the store from sitting at capacity through a wet season.

## Details

- The defaults are soil-moisture-model's, with its weekly drainage fraction 0.10 made daily (0.015).
- The initial store is clipped to between 0 and capacity.
- `runoff` is an amount over the day (`mm`), as SPLASH's is; the other fluxes are rates (`mm d-1`).
- Nothing is fitted: in the COSMOS-UK study the capacity is calibrated per site against neutron-sensor soil moisture, outside the pipeline.

## Reference

--8<-- "docs_tools/_generated/reference/bucket.md"
