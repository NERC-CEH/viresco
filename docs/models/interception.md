---
title: Interception
icon: lucide/umbrella
---

# Interception

## Overview

- Precipitation held by the canopy and evaporated before it reaches the soil, and the evaporative demand that leaves for the soil and plants.
- Takes crop evapotranspiration from [evapotranspiration](evapotranspiration.md); feeds `throughfall` and `residual_evaporative_demand` to the [bucket](bucket.md).
- **Assumes no interception.** The only variant so far is `interception_from = "none"`: a default that states an assumption rather than modelling the canopy ([ADR 0004](../adr/0004-assumptions-are-variants.md)).
- Stateless and daily.

--8<-- "docs_tools/_generated/graphs/interception.html"

--8<-- "docs_tools/_generated/guides/interception.md"

## Theory

A canopy stores some precipitation on its leaves and stems, up to a storage capacity, and that water evaporates without reaching the soil.
Of precipitation $P$, throughfall $P_T$ reaches the soil and interception evaporation $E_i$ returns to the air:

$$
P_T = P - E_i
$$

Evaporating intercepted water uses part of the surface's evaporative demand, so the demand left for the soil and the plants is

$$
E_{\text{residual}} = ET_c - E_i
$$

and $E_i$ is at most $ET_c$.

## Details

- `interception_from = "none"` is the only variant: throughfall is precipitation, $E_i = 0$, and the whole of ET<sub>c</sub> is left.
  Interception from observed leaf or plant area index is planned as another value of the same key.
- Subtracting $E_i$ from the demand is part of this module rather than of each soil water model, so the bucket and any later soil water model get the same accounting.
- An unknown value of `interception_from` raises, rather than falling back to the default.

## Reference

--8<-- "docs_tools/_generated/reference/interception.md"
