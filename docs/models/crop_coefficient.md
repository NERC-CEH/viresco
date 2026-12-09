---
title: Crop coefficient
icon: lucide/sun
---

# Crop coefficient

## Overview

- The surface's evaporative demand, crop evapotranspiration ET<sub>c</sub>, from reference evapotranspiration ET<sub>0</sub> and a crop coefficient K<sub>c</sub>.
- Feeds [interception](interception.md), and through it the [bucket](bucket.md).
- **Assumes the surface is reference grass.** The only crop coefficient so far is K<sub>c</sub> = 1 (`crop_coefficient_from = "reference"`): a default that states an assumption rather than modelling the surface ([ADR 0004](../adr/0004-assumptions-are-variants.md)).
- ET<sub>0</sub> is an input: from [Penman–Monteith](penman_monteith.md) or [Hargreaves](hargreaves.md), or from data such as COSMOS-UK's `pe` (see [Details](#details)).
- Stateless and daily.

--8<-- "docs_tools/_generated/graphs/crop_coefficient.html"

--8<-- "docs_tools/_generated/guides/crop_coefficient.md"

## Theory

FAO-56 [@Allen1998] separates the weather's demand for water from the surface's response to it.
Reference evapotranspiration ET<sub>0</sub> is the evapotranspiration of a hypothetical, well-watered grass reference: 0.12 m tall, with a fixed surface resistance of 70 s m<sup>-1</sup> and an albedo of 0.23.
A crop coefficient scales it to another surface:

$$
ET_c = K_c \, ET_0
$$

FAO-56 calls ET<sub>c</sub> crop evapotranspiration whatever the vegetation, and so does viresco.
K<sub>c</sub> above 1 means a surface that loses more water than the reference grass, as tall, rough or dense canopies do; below 1, less, as sparse vegetation and bare soil do.

## Details

- `crop_coefficient_from = "reference"` is the only variant: K<sub>c</sub> = 1 everywhere, every day.
  A crop coefficient from observed leaf area index is planned as another value of the same key; until then, every surface is treated as reference grass.
- An unknown value of `crop_coefficient_from` raises, rather than falling back to the default.
- COSMOS-UK's daily `pe` is FAO-56 Penman–Monteith on the site's measured net radiation, soil heat flux, temperature, humidity, wind speed and pressure, computed every 30 minutes and summed with negative values dropped (dataset supporting information, section 5).
  FAO-56 computes net radiation for the reference grass, so `pe` is close to ET<sub>0</sub> at grassland sites and higher over darker surfaces such as forest or heather.

## Bibliography

<!-- bibliography -->

## Reference

--8<-- "docs_tools/_generated/reference/crop_coefficient.md"
