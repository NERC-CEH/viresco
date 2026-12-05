---
title: ACM
icon: lucide/leaf
---

# Aggregated Canopy Model (ACM)

## Overview

<!-- stub: what ACM is for, and why one would pick it over the P-model. -->

- Daily canopy GPP from a few drivers available at daily, regional scale ([Williams et al., 1997](https://doi.org/10.1890/1051-0761%281997%29007%5B0882%3APGPPIT%5D2.0.CO%3B2)).
- An emulator: ten parameters fitted to a multilayer half-hourly soil–plant–atmosphere model, then tested without refitting at Harvard Forest, Toolik Lake (Alaska) tundra and an Oregon conifer transect.
- viresco implements version 1, as published; the DALEC and CARDAMOM variants differ in structure and are not reproduced.
- No state: each day's GPP depends only on that day's drivers.
- LAI is an observed input, so no vegetation model is needed upstream; its GPP can drive [SGAM](sgam.md).
- Written here, not wrapped: four nodes, split where later ACM variants differ, so a variant replaces one and keeps the rest.

| Node | Computes | Paper |
|------|----------|-------|
| `acm_nitrogen_limited_capacity` | photosynthetic capacity limited by canopy nitrogen and temperature | eq. 2 |
| `acm_canopy_conductance` | canopy conductance to CO2 | eq. 5 |
| `acm_seasonal_factor` | the seasonal correction, from `acm_days_from_midsummer` | eq. 9 |
| `acm` | internal CO2, co-limitation by light, and GPP | eqs. 3, 4 and 6–9 |

- Every intermediate can be written out, to diagnose a fit.

--8<-- "docs_tools/_generated/graphs/acm.html"

--8<-- "docs_tools/_generated/guides/acm.md"

## Theory

- Equation numbers are the paper's; symbols follow its Table 2. The settings table under [Reference](#reference) gives each one's config name.
- $T = (T_\max + T_\min)/2$ and $D_T = (T_\max - T_\min)/2$, from the daily extremes.

**Nitrogen-limited capacity**, from canopy nitrogen (foliar $N$ times LAI $L$) and temperature:

$$
p_N = a_1 N L \, e^{a_2 T} \tag{2}
$$

**Canopy conductance**, rising with the soil–leaf water potential difference $\Psi_d$ (negative, MPa), falling with temperature, canopy height $H$ and temperature range:

$$
g_c = \frac{-\Psi_d \, e^{b_1 T}}{b_2 H + D_T} \tag{5}
$$

**Internal CO2**, setting metabolic supply $p_N (C_i - \theta)/(k + C_i - \theta)$ equal to diffusive supply $p_D = g_c (C_a - C_i)$:

$$
C_i = \tfrac{1}{2}\left[C_a + q - p + \sqrt{(C_a + q - p)^2 - 4(C_a q - p\theta)}\right], \quad q = \theta - k, \quad p = p_N / g_c \tag{6}
$$

with the CO2-limited rate $p_D$ from eq. 4.

**Light** co-limits, through a canopy quantum yield saturating with LAI; $I$ is daily irradiance (MJ m-2 d-1):

$$
p_I = \frac{E_0 I p_D}{E_0 I + p_D}, \quad E_0 = \frac{c_1 L^2}{c_2 + L^2} \tag{7, 8}
$$

**Day-of-year correction**, linear in days from midsummer $D_{ms}$, since long days outproduce short ones with the same total irradiance:

$$
P_T = p_I (d_1 D_{ms} + d_2) \tag{9}
$$

### Validity

Fitted over the driver ranges of the paper's Table 1; outside them ACM extrapolates.

| Driver | Range |
|---|---|
| LAI | 0.5–8 |
| Foliar N | 1–4 g m-2 |
| Mean temperature | 7–30 °C |
| Temperature half-range | 1–12 °C |
| $C_a$ | 250–750 ppm |
| $\Psi_d$ | −0.5 to −4 MPa |
| Canopy height | 0.5–50 m |
| Latitude | 0–70° N |
| Day of year | 173–365 |

- GPP below 1 g m-2 d-1 was excluded from the fit.
- The authors found it underpredicts below an LAI of about 2.

## Details

### Where viresco departs from the paper

- **Days from midsummer** (`acm_days_from_midsummer`) counts from the cell's hemisphere's solstice: day 173 north, as in the paper; day 355 south, which the paper does not cover.
  The count wraps around the year, so 31 December is 173 days from the northern midsummer, not the paper's $|173 - \text{day}| = 192$; they agree up to day 355.
- **The tropics.** The paper sets $D_{ms} = 80$ "within the tropics"; viresco does so for $|\text{latitude}| < 23.44°$.
- **Irradiance** is read as daily mean shortwave in W m-2, as elsewhere in viresco, and converted to MJ m-2 d-1 inside the node.
- **Zero LAI** gives zero GPP, where the equations give $0/0$.
- **Frost**: the paper zeroed GPP below −2 °C for the Oregon transect; that belongs to the application, not the model, and is not applied.

### Site settings

- Calibrated parameters default to the paper's Table 2.
- Three settings describe the site, and default to Harvard Forest (Table 4): set `acm_foliar_nitrogen`, `acm_canopy_height` and `acm_water_potential_difference` for yours.

### Tests

- `tests/test_acm.py` checks against the paper's predictions for the six Toolik Lake plots (Table 5, Fig. 3).

## Reference

--8<-- "docs_tools/_generated/reference/acm.md"
