---
title: Pedotransfer
icon: lucide/layers
---

# Pedotransfer

## Overview

- Soil hydraulic properties from texture: the water content at saturation, field capacity and wilting point, the saturated hydraulic conductivity and the retention curve's parameters, from sand and clay content.
- One function so far, the regressions of Cosby et al. [@Cosby1984], selected by `hydraulics_from = "cosby"`, the default.
- Sizes the soil water models: `max_soil_moisture_from = "pedotransfer"` makes `max_soil_moisture`, which [SPLASH](splash.md) and the [bucket](bucket.md) read, and `bucket_field_capacity_from = "pedotransfer"` gives the bucket its field-capacity fraction from the same soil.
- **Rooting depth defaults to 1 m everywhere** (`rooting_depth_from = "constant"`): an assumption stated as a node ([ADR 0004](../adr/0004-assumptions-are-variants.md)). `rooting_depth_from = "data"` reads `rooting_depth` as an input instead.
- Written here in xarray, from the published regressions.
- Static: no time dimension.

--8<-- "docs_tools/_generated/graphs/pedotransfer.html"

--8<-- "docs_tools/_generated/guides/pedotransfer.md"

## Theory

A soil's water retention curve relates its volumetric water content $\theta$ to the matric potential $\psi$, the suction holding the water in its pores.
In the Brooks–Corey form as Campbell writes it,

$$
\theta = \theta_s \left( \frac{\psi}{\psi_s} \right)^{-1/b}, \qquad \psi \le \psi_s,
$$

with $\theta_s$ the water content at saturation, $\psi_s$ the air-entry potential, below which the soil starts to drain, and $b$ the inverse of the pore-size index; the soil is saturated above $\psi_s$.
Field capacity $\theta_{fc}$ and the wilting point $\theta_{wp}$ are the water contents at conventional potentials, −33 kPa and −1500 kPa, and their difference is the water available to plants.

Cosby et al. [@Cosby1984] regressed the curve's parameters, and the saturated hydraulic conductivity $K_s$, on the sand, silt and clay content of 1448 soil samples, grouped into the mean properties of 11 USDA texture classes.
With $S$, $Z$ and $C$ the sand, silt and clay content in percent, their multivariate regressions (Table 4) are

$$
\begin{aligned}
b &= 3.10 + 0.157 \, C - 0.003 \, S \\
\log_{10} |\psi_s| &= 1.54 - 0.0095 \, S + 0.0063 \, Z \\
\theta_s &= 0.505 - 0.00142 \, S - 0.00037 \, C \\
\log_{10} K_s &= -0.60 + 0.0126 \, S - 0.0064 \, C
\end{aligned}
$$

with $|\psi_s|$ in cm of water and $K_s$ in inches per hour.
They were fitted to mineral soils of the USA, and the fitted range is that spanned by the 11 class means; this page does not yet give it, since the coefficients were checked against a transcription of Table 4, not the paper itself.
Organic soils lie outside it.

## Details

- Cosby et al.'s Table 4, the multivariate regressions; the univariate ones of their Table 5 are not offered.
  The coefficients were checked against the transcription of Table 4 in NicheMapR's `Cosby1984Tbl4` dataset, with $|\psi_s|$ in cm and $K_s$ in inches per hour as NicheMapR converts them.
- `max_soil_moisture` is $(\theta_{fc} - \theta_{wp}) \, z$ over the rooting depth $z$, in mm, the meaning [ADR 0004](../adr/0004-assumptions-are-variants.md) gives it everywhere.
- The bucket's field-capacity fraction is $(\theta_{fc} - \theta_{wp}) / (\theta_s - \theta_{wp})$, so its full store is the soil's plant-available water at saturation.
- `volumetric_water_content_from = "pedotransfer"` in `[couplings]`, with `relative_available_water_from` naming SPLASH or the bucket, turns the store into a water content from the same soil, $\theta_{wp} + (\theta_{fc} - \theta_{wp}) \, S / S_{fc}$, so it can be compared with a measured one ([couplings](couplings.md)).
- Potentials are converted to a head of water with the density of water, 1000 kg m<sup>-3</sup>, and standard gravity.
  The field-capacity and wilting-point potentials are settings, `field_capacity_potential` and `wilting_point_potential`, in kPa; −10 kPa is also used for field capacity in sandy soils.
- `saturated_matric_potential` is negative, a potential, where Cosby et al. tabulate its magnitude.
- **Departures:** a texture outside 0–100 %, or with sand and clay summing to more than 100 %, raises rather than giving NaN, since it means mislabelled or mis-scaled inputs; NaN texture gives NaN.
- Texture is one value per cell, for one layer: SoilGrids' depth intervals are to be averaged where the data enter.

## Bibliography

<!-- bibliography -->

## Reference

--8<-- "docs_tools/_generated/reference/pedotransfer.md"
