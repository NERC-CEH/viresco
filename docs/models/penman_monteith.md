---
title: Penman–Monteith
icon: lucide/wind
---

# Penman–Monteith

## Overview

- Reference evapotranspiration ET<sub>0</sub>, by the FAO-56 Penman–Monteith equation [@Allen1998], from daily maximum and minimum temperature, vapour pressure deficit, pressure, wind speed and shortwave radiation.
- Feeds [crop coefficient](crop_coefficient.md), and through it [interception](interception.md) and the [bucket](bucket.md); an alternative to loading ET<sub>0</sub> from data, and to [Hargreaves](hargreaves.md), which needs temperature alone.
- Net radiation over the reference surface is a node of its own, `reference_net_radiation`.
- **Wind speed defaults to 2 m s<sup>-1</sup>** (`wind_speed_from = "constant"`), FAO-56's value for where no wind data exist: an assumption stated as a node ([ADR 0004](../adr/0004-assumptions-are-variants.md)). `wind_speed_from = "data"` reads `wind_speed` as an input instead.
- Written here in xarray, from FAO-56's equations, and tested against its worked examples.
- Stateless and daily.

--8<-- "docs_tools/_generated/graphs/penman_monteith.html"

--8<-- "docs_tools/_generated/guides/penman_monteith.md"

## Theory

ET<sub>0</sub> is the evapotranspiration of a hypothetical, well-watered grass surface, 0.12 m tall, with a surface resistance of 70 s m<sup>-1</sup> and an albedo of 0.23 [@Allen1998].
For that surface, at a daily step and with soil heat flux taken as zero, the Penman–Monteith equation becomes

$$
ET_0 = \frac{0.408 \, \Delta \, R_n + \gamma \, \dfrac{900}{T + 273} \, u_2 \, (e_s - e_a)}{\Delta + \gamma \, (1 + 0.34 \, u_2)}
$$

with $R_n$ the net radiation in MJ m<sup>-2</sup> d<sup>-1</sup>, $T$ the mean temperature in °C, $u_2$ the wind speed at 2 m in m s<sup>-1</sup>, $e_s - e_a$ the vapour pressure deficit in kPa, $\Delta$ the slope of the saturation vapour pressure curve at $T$ and $\gamma$ the psychrometric constant, both in kPa °C<sup>-1</sup>.
The first term is the radiative demand, the second the aerodynamic.

Net radiation is estimated from shortwave radiation $R_s$:

$$
R_n = (1 - 0.23) \, R_s - \sigma \, \frac{T_{max,K}^4 + T_{min,K}^4}{2} \left(0.34 - 0.14 \sqrt{e_a}\right) \left(1.35 \frac{R_s}{R_{so}} - 0.35\right)
$$

where $R_{so} = (0.75 + 2 \times 10^{-5} z) \, R_a$ is the clear-sky radiation at elevation $z$, and $R_a$ the extraterrestrial radiation, from latitude and day of year.

## Details

- FAO-56 equations 6 (ET<sub>0</sub>), 8 (γ), 9 (T), 11–13 (e<sub>s</sub>, Δ), 21–25 (R<sub>a</sub>), 37–40 (R<sub>so</sub>, R<sub>n</sub>), in its units, converted at the node boundaries.
- $e_s$ is the mean of saturation at $T_{max}$ and $T_{min}$, as FAO-56 prescribes.
  $e_a$ is recovered from `vpd`, taken as a deficit at the daily mean temperature $(T_{max} + T_{min})/2$, which is how `viresco.drivers.humidity` and most datasets give it.
  The deficit used is therefore larger than `vpd`, by the convexity of saturation in temperature.
- $R_s / R_{so}$ is capped at 1, as FAO-56 requires.
  Beyond the polar circles $R_a$, and so $R_n$ and ET<sub>0</sub>, are NaN on days of polar day or night.
- Soil heat flux is zero, FAO-56's recommendation for a daily step.
- **Departure:** FAO-56's rounded coefficients are written as what they round.
  0 °C is 273.15 K, where FAO-56 has 273 in equation 6 and 273.16 in equation 39.
  0.408 (equation 20) is $1/\lambda$ with $\lambda = 2.45$ MJ kg<sup>-1</sup>, 4098 (equation 13) is the product of equation 11's coefficients 17.27 and 237.3, and 0.665 × 10<sup>-3</sup> (equation 8) is $c_p / (\varepsilon \lambda)$.
  None moves Example 18's results at the precision FAO-56 prints them.
- **Departure:** a negative daily ET<sub>0</sub>, possible on a still, humid winter day with net radiation below zero, is set to zero. FAO-56 does not clip.
- Wind speed is at 2 m; convert a 10 m wind (ERA5) where the data enter, with FAO-56 equation 47, $u_2 = 0.748 \, u_{10}$.
- `reference_net_radiation` is the reference surface's, at albedo 0.23, not the site's.
  COSMOS-UK's `pe` uses the site's measured net radiation instead, so it differs from this ET<sub>0</sub> over surfaces darker than grass ([crop coefficient](crop_coefficient.md#details)).
- Against FAO-56's Example 18 (Brussels, 6 July) the nodes reproduce R<sub>n</sub> = 13.28 MJ m<sup>-2</sup> d<sup>-1</sup> and ET<sub>0</sub> = 3.9 mm d<sup>-1</sup>; `tests/test_penman_monteith.py`.

## Bibliography

<!-- bibliography -->

## Reference

--8<-- "docs_tools/_generated/reference/penman_monteith.md"
