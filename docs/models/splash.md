---
title: Splash
icon: lucide/droplet
---

# SPLASH model


## Overview

<!-- stub: what SPLASH is for, in a sentence or two. -->

- Daily bucket water balance: soil moisture, actual evapotranspiration (AET) and runoff ([Davis et al., 2017](https://doi.org/10.5194/gmd-10-689-2017)).
- Driven by precipitation, temperature and sunshine fraction; elevation and latitude set the radiation.
- Wraps [pyrealm](https://github.com/ImperialCollegeLondon/pyrealm)'s implementation; [pyrealm's SPLASH docs](https://pyrealm.readthedocs.io/en/latest/users/splash.html) are the authority on the theory.
- Stateful: soil moisture carries from one day to the next.

--8<-- "docs_tools/_generated/graphs/splash.html"

--8<-- "docs_tools/_generated/guides/splash.md"

## Theory

Daily water balance:

$$
W_{n[t]} = W_{n[t-1]} + P_{[t]} + C_{[t]} - \textrm{AET}_{[t]},
$$

where:

- $W_{n[t]}$ – current soil moisture (mm)
- $W_{n[t-1]}$ – previous day's soil moisture (mm)
- $P_{[t]}$ – precipitation (mm·d⁻¹)
- $C_{[t]}$ – condensation (mm·d⁻¹)
- $\textrm{AET}_{[t]}$ – actual evapotranspiration (mm·d⁻¹)

Runoff is the excess over capacity $W_m$, taken before the cap:

$$
R_{[t]} = \max\left(W_{n[t]} - W_m,\; 0\right), \qquad W_{n[t]} \leftarrow \min\left(W_{n[t]}, W_m\right)
$$

- Supply rate for evaporation: $S_w = S_c W_{n[t-1]} / W_m$, with $S_c = 1.05$ mm·h⁻¹.
- $W_m$ is the `max_soil_moisture` input, so it can vary per cell.

## Details

/// admonition | Results differ from pyrealm 2.0.0 called directly
    type: note

pyrealm 2.0.0 uses the configured capacity for runoff but a fixed 150 mm for the supply rate.
viresco uses the configured capacity for both, as [Theory](#theory) and [Davis et al. (2017)](https://doi.org/10.5194/gmd-10-689-2017) specify.
///

### Initial soil moisture

- Default (`equilibrate`): repeat the first year until year-start and year-end soil moisture agree to within `soil_moisture_init_max_diff`.
- Needs at least one full calendar year of forcing; less fails.
- Fails if any valid cell has not converged after `soil_moisture_init_max_iter` years.
- The tolerance is evaluated over a whole block, so changing `[blocking]` or `[subset]` shifts results by ~1e-4 relative.
- `soil_moisture_init_method = "prescribed"` takes `initial_soil_moisture` instead: no spin-up, no year minimum, no block dependence.

### Sunshine fraction from measured radiation

- SPLASH derives all its radiation from sunshine fraction $s_f$: shortwave as $\tau R_a$, with $\tau = (0.25 + 0.5\,s_f)(1 + 2.67\times10^{-5} z)$ ([Linacre, 1968](https://doi.org/10.1016/0002-1571(68)90022-8)), and net longwave from $s_f$ and temperature.
- `sunshine_fraction_method = "shortwave"` inverts that relation from a measured `shortwave_radiation`, for sites with a radiometer but no sunshine recorder (e.g. COSMOS-UK).
- $s_f$ is clipped to 0–1. On days with $\tau < 0.25$ SPLASH's shortwave then exceeds the measurement; a third of November–February days at Chimney Meadows (COSMOS-UK) fall there.
- Net longwave still comes from [Prentice et al. (1993)](https://doi.org/10.1016/0304-3800(93)90126-D); a longwave measurement goes unused.

### Missing values

| Cell | Example | Outcome |
|---|---|---|
| Masked | All climate inputs NaN, or NaN in `elevation`, `latitude`, `max_soil_moisture` or `initial_soil_moisture` | NaN outputs, no error |
| Gap | Some climate values NaN, or one variable all NaN while others have data | Error naming the cells |
| Model failure | Complete inputs, but pyrealm returns NaN (its AET can, at high latitudes) | NaN outputs, warning naming the cells |

- A gap is an error because soil moisture carries over: everything after it would be lost. Fill it in a node upstream, or mask the cell.
- A misconfigured input that makes every climate variable NaN looks like a masked block: NaN outputs, no error.
- Dates must be consecutive; a missing date is an error.

## Reference

--8<-- "docs_tools/_generated/reference/splash.md"
