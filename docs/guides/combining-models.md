---
title: Combining models
icon: lucide/workflow
---

# Combining models

<!-- stub: when you would run more than one model, and that the models know nothing of each other; catena joins them by node name. -->

- `catena init -m splash -m sgam` writes one config for both models, but joins nothing between them: it lists `temperature_weekly` as an input to load, for instance, where a `[[resample]]` of `temperature` would make it.
- Two models connect where one produces a node the other reads, in the same unit and at the same frequency.
- Where they don't, add the joins by hand:
    - a key in `[couplings]` for each [coupling](../models/couplings.md) you want;
    - a `[[resample]]` for each daily node a weekly or monthly model reads.
- [`recipes/config.toml`](https://github.com/SatTerC/viresco/blob/main/recipes/config.toml) wires SPLASH, the P-model, SGAM and RothC together; copy from it.
- `catena run --dry-run config.toml` reports any input nothing produces, and any unit or frequency that does not match.

## Resampling

<!-- stub: one sentence on why a weekly model needs weekly means of a daily output. -->

```toml
[[resample]]
vars = ["gpp", "temperature"]
from = ""          # daily names have no suffix
to = "weekly"      # writes gpp_weekly, temperature_weekly
freq = "7D"
units = { gpp = "g m-2 d-1", temperature = "degC" }
```

- `aggfunc` defaults to a mean; SGAM's `disturbances_weekly` wants `aggfunc = "max"`.
- RothC's monthly precipitation and PET are totals: see the `[[resample]]` with `overwrite_units` in `recipes/config.toml`.
- catena's [configuration reference](https://nerc-ceh.github.io/catena/reference/configuration.html) has every `[[resample]]` key.

## How the models connect { #connections }

- One graph per pair of models where one feeds the other, drawn from the config viresco writes for the two.
- Each shows only the path between them; the model pages list everything else.
- A coupling selected only by a non-default setting is drawn with that setting, named under its graph.

--8<-- "docs_tools/_generated/coupling_graphs.md"
