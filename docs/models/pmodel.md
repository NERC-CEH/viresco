---
title: P-model
icon: lucide/leaf
---

# P-model


## Overview

<!-- stub: what the P-model is for, and why one would pick it over ACM. -->

- Optimality-based light use efficiency model of GPP ([Stocker et al., 2020](https://doi.org/10.5194/gmd-13-1545-2020)): plants acclimate to their environment rather than taking fixed traits per PFT.
- Three hypotheses:
    - **Least cost**: water loss is balanced against carbon fixation, setting $\chi = c_i/c_a$ ([Prentice et al., 2014](https://doi.org/10.1111/ele.12211)).
    - **Coordination**: $V_\text{cmax}$ is just enough to use the available light.
    - **Cost–benefit**: $J_\text{max}$ is balanced against $V_\text{cmax}$ ([Wang et al., 2017](https://doi.org/10.1038/s41477-017-0006-x)).
- Needs no biome-specific calibration: light, temperature, CO₂, VPD, soil moisture and fAPAR.
- Wraps [pyrealm](https://github.com/ImperialCollegeLondon/pyrealm)'s implementation; [pyrealm's P-model docs](https://pyrealm.readthedocs.io/en/latest/users/pmodel/module_overview.html) are the authority on the theory.
- Run daily, though pyrealm's `PModel` has no timestep of its own: each step assumes plants acclimated to that step's drivers.
- Rates (PPFD, GPP, $V_\text{cmax}$, $J_\text{max}$) are per second, as means over the day.
- The model is nonlinear: weekly means of daily outputs are not the outputs of weekly mean drivers.
- Background: [LEMONTREE blog on the P-model](https://research.reading.ac.uk/lemontree/the-p-model-challenges-we-face-and-plan-to-address/).

--8<-- "docs_tools/_generated/graphs/pmodel.html"

--8<-- "docs_tools/_generated/guides/pmodel.md"

## Theory

Built on the Farquhar–von Caemmerer–Berry (FvCB) model of C3 photosynthesis: net assimilation $A$ is the lesser of two limiting rates,

$$A = \min(W_c, W_j) - R_d$$

where $W_c$ is the Rubisco-limited rate, $W_j$ is the electron-transport-limited rate, and $R_d$ is dark respiration.

### Key quantities

Environmental:

- **$\Gamma^*$** – the photorespiratory CO₂ compensation point, which varies predictably with temperature and O₂ partial pressure
- **$K$** – the effective Michaelis–Menten coefficient of Rubisco, also temperature- and O₂-dependent
- **$\phi_0$** – the maximum light-use efficiency of photosynthesis (theoretical maximum ≈ 0.125, i.e., at least 8 photons per fixed carbon atom)

Optimised by the plant:

- **$V_{\text{cmax}}$** – maximum CO₂ fixation capacity (Rubisco activity)
- **$J_{\text{max}}$** – maximum electron transport capacity
- **$\chi = c_i / c_a$** – the ratio of leaf-internal to ambient CO₂

### Optimal $\chi$ (least-cost hypothesis)

From temperature, VPD $D$, pressure $p$ and the relative viscosity of water $\eta^*$:

$$\chi = \frac{\Gamma^*}{c_a} + \left(1 - \frac{\Gamma^*}{c_a}\right) \frac{\xi}{\xi + \sqrt{D \cdot \eta^*}}$$

- $\xi$: a cost factor depending on $p$ and $\eta^*$.
- $\chi$ falls with VPD, rises with temperature (via $\eta^*$), and falls with altitude (via $p$).

### Light use efficiency

Coordination sets $V_{\text{cmax}}$ so that $W_c = W_j$ at typical light; with optimal $\chi$ this gives LUE:

$$\text{LUE} = \frac{A}{\text{PPFD} \cdot f_{\text{APAR}}}$$

with PPFD the photosynthetic photon flux density and $f_{\text{APAR}}$ the fraction of absorbed PAR, so

$$\text{GPP} = \text{LUE} \cdot \text{PPFD} \cdot f_{\text{APAR}}$$

### Soil moisture stress

- A stress factor $\beta(\theta)$ reduces GPP under dry conditions.
- In pyrealm, volumetric water content $\theta$ modulates both $\chi$ and LUE.

## Details

- $\theta$ reaches pyrealm only with the `lavergne20` optimal $\chi$ methods; see [their inputs](#inputs-method-optchi-lavergne20-c3).
- `method_kphio = "sandoval"` takes an aridity index, from [SPLASH](splash.md) through the [coupling](couplings.md) selected by `aridity_index_from = "splash"`.
- `sandoval` and `kattge_knorr` Arrhenius scaling take `mean_growth_temperature`, derived here from daily temperature, never loaded.
- Every time-varying driver is daily; the [drivers](drivers.md) derive VPD, PPFD, pressure, and daily fAPAR and CO₂ from what datasets distribute.

### Outputs for SGAM

- SGAM reads GPP, LUE and iWUE as weekly means, via `[[resample]]` (see [Combining models](../guides/combining-models.md)).
- GPP and LUE need converting too: the couplings `gpp__pmodel` and `lue__pmodel` act on the daily values.
- iWUE needs no coupling: pyrealm and SGAM both use µmol mol⁻¹.

## Reference

--8<-- "docs_tools/_generated/reference/pmodel.md"
