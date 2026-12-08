---
title: SGAM
icon: lucide/layers
---

# Simplified Growth and Allocation Model (SGAM)

!!! warning "Experimental: removed in viresco 0.10"

    SGAM has the known problems listed under [Details](#known-problems), and its parameters are untraced.
    viresco 0.10 replaces it with DALEC-style vegetation carbon nodes written in viresco ([#100](https://github.com/NERC-CEH/viresco/issues/100)).
    The `sgam` node emits a `FutureWarning` each time it runs.


## Overview

<!-- stub: what SGAM is for. -->

- Weekly allocation of photosynthetic carbon to leaf, stem and root, with litter and removed-by-disturbance pools.
- Four plant functional types: tree, grass, shrub, crop.
- Driven by GPP, temperature, soil moisture, VPD, LUE and iWUE.
- Handles autotrophic respiration, litterfall turnover, and disturbance or harvest; checks mass balance every step.
- Stateful: the pools carry from week to week.
- Wraps [`sgam`](https://github.com/SatTerC/sgam), our own package; its [science docs](https://satterc.github.io/sgam/science.html) have the full detail.

```mermaid
flowchart TD
    GPP["GPP"]
    NPP["NPP"]
    RESP["Respiration"]
    LEAF["Leaf"]
    STEM["Stem"]
    ROOT["Root"]
    LIT["Litter"]
    REM["Removed"]

    GPP -- "× CUE" --> NPP
    GPP -- "× (1 − CUE)" --> RESP

    NPP -- "f_leaf" --> LEAF
    NPP -- "f_stem" --> STEM
    NPP -- "f_root" --> ROOT

    LEAF -- "turnover" --> LIT
    STEM -- "turnover" --> LIT
    ROOT -- "turnover" --> LIT

    LEAF -. "disturbance" .-> LIT
    LEAF -. "disturbance (crops)" .-> REM
    STEM -. "disturbance (crops)" .-> REM
    ROOT -. "disturbance (crops)" .-> LIT
```

--8<-- "docs_tools/_generated/graphs/sgam.html"

--8<-- "docs_tools/_generated/guides/sgam.md"

## Theory

### Carbon use efficiency

CUE, the fraction of GPP kept as biomass, from LUE and iWUE scored against per-PFT maxima:

$$s_{\text{LUE}} = \min\left(\frac{\text{LUE}}{\text{LUE}_{\max}}, 1\right), \qquad s_{\text{iWUE}} = \min\left(\frac{\text{iWUE}}{\text{iWUE}_{\max}}, 1\right)$$

CUE runs linearly from 0.2 to 0.7 with the mean score:

$$\text{CUE} = \text{CUE}_{\min} + \bar{s} \cdot (\text{CUE}_{\max} - \text{CUE}_{\min}), \quad \bar{s} = \tfrac{1}{2}(s_{\text{LUE}} + s_{\text{iWUE}})$$

$\text{NPP} = \text{GPP} \times \text{CUE}$; the rest is autotrophic respiration.

### Drought modifier

- Soil moisture stress $f_\text{sm}$: linear between wilting point and field capacity.
- VPD stress $f_\text{vpd}$: exponential decline above a per-PFT threshold.
- The lesser of the two (Liebig's law of the minimum):

$$f_{\text{drought}} = \min(f_{\text{sm}},\; f_{\text{vpd}})$$

### Dynamic allocation

Per-PFT base fractions of NPP to leaf, stem and root, adjusted by:

- **Seasonality**: towards leaves, peaking at the summer solstice.
- **Temperature**: towards roots below the optimum, leaves above.
- **Drought**: towards roots under water or VPD stress.

The fractions are renormalised to 1, with minimum floors.
`use_dynamic_allocation = false` uses the base fractions unchanged.

### Turnover and litter

- Each pool loses a fixed fraction per week to litter.
- Residence times run from ~20 weeks (crop leaves) to ~5000 weeks (tree wood).

### Disturbances

- Detected from simultaneous daily declines in GPP and LAI in the growing season.
- The decline must exceed the PFT's `disturbance_threshold`: tree 0.3, shrub 0.25, grass 0.2, crop 0.1.
- Crops: harvest, removing all above-ground biomass; roots go to litter.
- Other PFTs: defoliation in proportion to severity (fire, grazing, pests).

### Plant functional type parameters

SGAM's defaults, one set per PFT. Not calibrated, nor traced to sources: a starting point, not recommended values.

| Parameter | Tree | Grass | Shrub | Crop |
|-----------|------|-------|-------|------|
| Leaf base allocation | 0.25 | 0.45 | 0.20 | 0.40 |
| Stem base allocation | 0.45 | 0.10 | 0.40 | 0.40 |
| Root base allocation | 0.30 | 0.45 | 0.40 | 0.20 |
| Leaf turnover (wk⁻¹) | 0.012 | 0.035 | 0.010 | 0.050 |
| Stem turnover (wk⁻¹) | 0.0002 | 0.015 | 0.002 | 0.025 |
| Root turnover (wk⁻¹) | 0.010 | 0.025 | 0.010 | 0.030 |
| LUE_max (gC MJ⁻¹) | 2.5 | 3.0 | 2.2 | 4.2 |
| iWUE_max (μmol mol⁻¹) | 450 | 350 | 650 | 300 |
| VPD threshold (Pa) | 800 | 500 | 1200 | 400 |
| Wilting point (m³ m⁻³) | 0.12 | 0.08 | 0.05 | 0.15 |
| Field capacity (m³ m⁻³) | 0.35 | 0.30 | 0.25 | 0.40 |

### Mass balance

Carbon is conserved across live pools each step:

$$P_{\text{pool}}(t) = P_{\text{pool}}(t-1) + \text{NPP}_{\text{pool}}(t) - \Delta P_{\text{pool}}^{\text{turn}}(t) - \Delta P_{\text{pool}}^{\text{dist}}(t)$$

A violation beyond $10^{-6}$ relative raises if `strict_mass_balance`, else warns.

## Details

Two of the `sgam` node's inputs are built here, not loaded:

- `pft_params`: the PFT parameters above, from the `sgam` package, keyed on each cell's `plant_type`. Not config.
- `disturbances`: daily severity from `gpp_obs`, `lai_obs` and `temperature`.
    - SGAM reads `disturbances_weekly`, the weekly *maximum*: a mean dilutes a short event and SGAM under-responds.
    - Make it with its own `[[resample]]`, `aggfunc = "max"`.

`gpp_weekly` is a weekly mean of a daily rate, in g m⁻² d⁻¹, but SGAM adds one step's growth per step against weekly turnover rates.
The node therefore multiplies it by each step's length in days, read from the time coordinate, with the last step repeating the length of the one before.
Before viresco 0.9.0 it was passed unscaled, which made every pool 7 times too small.

### Known problems

- **CUE** is a heuristic of the LUE and iWUE scores, not a carbon use efficiency: it rises when stomata close, and `iwue_max` is several times typical iWUE, so that score stays low.
- **Respiration by pool** splits GPP × (1 − CUE) by the allocation fractions of new growth, not by tissue maintenance.
- **The drought modifier** is a diagnostic only: no other output depends on it.
- **Allocation's drought terms** use the wilting point, field capacity and VPD threshold differently from the drought modifier: soil stress starts at the midpoint of the two and reaches 1 only at zero moisture, and VPD stress is greatest at the threshold where the modifier's begins.
- **The temperature modifier** saturates at `temp_optimum` ± 4 °C, not over `temp_sensitivity` (40 °C) as SGAM documents.
- **No phenology or labile pool**: seasonality is a fixed calendar sine, so deciduous leaves persist through winter.
- **Disturbance**: outside crops, the leaf loss is severity × `disturbance_leaf_loss_frac`, though severity is already a fractional loss, and all of it goes to litter, including fire and grazing losses; for crops, any event is a full harvest.
- **Detection** compares consecutive days of LAI, which satellite products give as 4- to 8-day composites.
- **Week of year** is the ISO week, which reaches 53, against a 52-week sine; the `7D` resample's bins do not follow ISO weeks.
- **Litter to RothC**: `soil_carbon_input_monthly__sgam` differences the cumulative litter pool, so the first week's litter is dropped.
- **Mass balance** checks only that the update equation was applied, so it cannot fail in practice, and does not cover litter or removed carbon.

## Reference

--8<-- "docs_tools/_generated/reference/sgam.md"
