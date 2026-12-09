---
title: Hargreaves
icon: lucide/thermometer
---

# Hargreaves

## Overview

- Reference evapotranspiration ET<sub>0</sub>, by the Hargreaves equation [@Hargreaves1985], from daily maximum and minimum temperature and latitude alone.
- An alternative to [Penman–Monteith](penman_monteith.md): both produce `reference_evapotranspiration`, so a pipeline loads one or the other.
  Pick Hargreaves where shortwave radiation, humidity or wind are missing.
- Feeds [crop coefficient](crop_coefficient.md), and through it [interception](interception.md) and the [bucket](bucket.md).
- Written here in xarray, from FAO-56's equation 52 [@Allen1998].
- Stateless and daily.

--8<-- "docs_tools/_generated/graphs/hargreaves.html"

--8<-- "docs_tools/_generated/guides/hargreaves.md"

## Theory

The daily temperature range tracks cloudiness: clear skies give hot days and cold nights, cloud narrows the range.
Its square root therefore stands in for the share of extraterrestrial radiation $R_a$ that reaches the surface, and the mean temperature for the energy that goes into evaporation, giving

$$
ET_0 = 0.0023 \, (T + 17.8) \, (T_{max} - T_{min})^{0.5} \, R_a
$$

with $T$ the mean temperature, $T_{max}$ and $T_{min}$ the daily extremes, all in °C, and $R_a$ and ET<sub>0</sub> both in mm d<sup>-1</sup> [@Allen1998].
$R_a$ depends on latitude and day of year only.

FAO-56 recommends Penman–Monteith wherever its data can be had or estimated, and Hargreaves only as the alternative.
It asks that Hargreaves be checked against Penman–Monteith in each new region, and calibrated there if need be.
It notes that Hargreaves tends to underpredict in high winds ($u_2$ > 3 m s<sup>-1</sup>) and to overpredict at high relative humidity.

## Details

- FAO-56 equations 52 (ET<sub>0</sub>), 9 ($T$), 20 (conversion of $R_a$ from MJ m<sup>-2</sup> d<sup>-1</sup> to mm d<sup>-1</sup> by 0.408) and 21–25 ($R_a$).
  $R_a$ is computed exactly as in [Penman–Monteith](penman_monteith.md), from the same code.
- The coefficients are FAO-56's, uncalibrated.
  FAO-56's regional calibration, a linear regression of Penman–Monteith ET<sub>0</sub> on Hargreaves ET<sub>0</sub>, is not offered.
- The equation is taken from FAO-56; the original paper [@Hargreaves1985] was not consulted for this implementation.
- **Departures:** a negative ET<sub>0</sub>, below a mean temperature of −17.8 °C, is set to zero, as is ET<sub>0</sub> on a day whose minimum temperature exceeds its maximum.
  FAO-56 does neither.
- Beyond the polar circles $R_a$, and so ET<sub>0</sub>, are NaN on days of polar day or night.
- FAO-56 has no worked example of equation 52.
  `tests/test_hargreaves.py` checks the node against a hand calculation that uses FAO-56's Example 8 value of $R_a$, 32.2 MJ m<sup>-2</sup> d<sup>-1</sup> at 20° S on 3 September.

## Bibliography

<!-- bibliography -->

## Reference

--8<-- "docs_tools/_generated/reference/hargreaves.md"
