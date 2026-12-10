# 4. Assumptions are variants

Status: proposed, December 2026.

## Context

The bucket model (`viresco.models.bucket`) took `potential_evapotranspiration` as an input and applied it to the soil store unchanged.
Fed COSMOS-UK's Penman–Monteith `pe`, that treats every surface as FAO-56's reference grass, an assumption nothing in the pipeline showed: no node, no setting and no line of config named it.
The model it was ported from, `SatTerC/soil-moisture-model`, adjusted demand for vegetation with an internal function of biomass, which hid the assumption the other way: a pipeline could not see, replace or switch off the adjustment.

Reviewing it found three further problems of the same kind:

- `potential_evapotranspiration` already names SPLASH's output, a Priestley–Taylor demand for a wet surface, which is not the grass reference the bucket was given.
  ADR 0003 holds a name to one unit; the two had one unit and different meanings.
- `max_soil_moisture` meant plant-available water to SPLASH and to the planned pedotransfer model (#67), and the whole store, field capacity at 0.7 of it, to the bucket.
- The water-content couplings multiply a relative store by a porosity, which assumes the empty store is completely dry soil rather than soil at the wilting point; the porosity is a documented setting, but the reference level is not stated anywhere.

Planned work will add the processes these assumptions stand in for: a crop coefficient from observed LAI, interception, pedotransfer functions, a reference-evapotranspiration driver.
Each should arrive as a choice a pipeline makes, not as a change to the models that consume it.

## Decision

### An assumption is a variant, not an absence

Where a process could be modelled but is not, a node states the assumption, as the default variant of the node the real process will produce.

- The crop coefficient is a node, `crop_coefficient`, whose default variant, `crop_coefficient_from = "reference"`, returns 1: the surface is FAO-56's reference grass.
- Interception is a node, whose default variant, `interception_from = "none"`, passes precipitation through and uses no evaporative demand.

The variant lives in the module of the process it stands in for, placed by ADR 0003 as that process would be, not in the module that consumes it.
It is selected by `<quantity>_from`, as drivers and couplings are, and is the default, so a module runs alone in the conformance tests.
The default variant also takes its key as a keyword-only setting whose default is its own value, `crop_coefficient_from: str = "reference"`.
Hamilton passes a config key to a node that names it, so:

- `catena init` and `config_gen` write the key with the settings, and a generated config reads `crop_coefficient_from = "reference"` rather than nothing;
- the node raises on a value no variant names, where `config.when_not_in` alone would fall back to the default for a typo or for a variant not yet written.
Its docstring and its model page state it as an assumption and name the variants planned to replace it.
A later variant is added beside it under the same key, and its consumers do not change.

This applies to quantities a node can compute from forcings and static data, which ADR 0002 already makes separate nodes.
An assumption about a state-dependent process inside a model's kernel stays a setting whose value says it: `bucket_max_runoff_fraction = 0` is "no surface runoff", documented as such.

A node and a setting cannot share a name in Hamilton, so a constant variant's setting is named for the value, not the node: `bucket_field_capacity_fraction__constant` reads `bucket_constant_field_capacity_fraction`.

### Evaporative quantities have one meaning each

| Node | Unit | Meaning |
| --- | --- | --- |
| `reference_evapotranspiration` | `mm d-1` | ET₀, FAO-56's grass reference (Allen et al. 1998) |
| `crop_coefficient` | `1` | K_c, the surface's demand relative to the reference |
| `crop_evapotranspiration` | `mm d-1` | ET_c = K_c × ET₀, FAO-56's term, used for any vegetated surface |
| `throughfall` | `mm d-1` | Precipitation reaching the soil |
| `interception_evaporation` | `mm d-1` | Evaporation of intercepted water, limited by ET_c |
| `residual_evaporative_demand` | `mm d-1` | ET_c less interception evaporation: the demand left for the soil and plants |
| `potential_evapotranspiration` | `mm d-1` | SPLASH's Priestley–Taylor demand, as before |

A soil water model consumes `throughfall` and `residual_evaporative_demand`, so it sits downstream of any choice of ET₀, K_c and interception.
Another estimate of ET₀ (Hargreaves) is a model producing `reference_evapotranspiration`, an alternative to `viresco.models.penman_monteith`; a demand that is not ET₀ (Priestley–Taylor outside SPLASH) gets a name of its own.
Data loaded under one of these names says how it differs from the definition: COSMOS-UK's `pe` is FAO-56 Penman–Monteith on the site's measured net radiation, so it is ET₀ at grassland sites and higher over darker surfaces.

### The soil store is measured from the wilting point

`max_soil_moisture` is plant-available water at field capacity, (θ_fc − θ_wp) × rooting depth, and `soil_moisture` is the water held above the wilting point, in every model that declares them.
A model whose store holds water above field capacity, as the bucket's does, sizes it from `max_soil_moisture` and its own field-capacity fraction.

## Rejected

- **Leaving the default implicit**, a model consuming its forcing directly until a better one exists: the assumption is then invisible in the DAG and the config, and the real process changes the consumer's inputs when it arrives.
- **Defaults inside the consumer**, as bucket-internal nodes: smallest at first, but every model that needs the same quantity repeats them, and they move module when the real process arrives.
- **No default variant**, so a config must always name the choice: explicit, but a module could no longer run alone on synthetic data, and generated configs writing the key gives the same visibility.
- **Giving `potential_evapotranspiration` to K_c × ET₀ and renaming SPLASH's output**: it changes SPLASH and the aridity coupling for a name, and "potential" is used for too many quantities to pin one down.
- **Each soil water model subtracting interception from demand itself**: the subtraction is part of the interception hypothesis, since interception evaporation is limited by demand, so it belongs with it.

## Consequences

- `viresco.models.crop_coefficient` and `viresco.models.interception` exist holding only their default variants, each with a model page that says so.
- The bucket consumes `throughfall` and `residual_evaporative_demand`, so a bucket pipeline loads both modules and ET₀ from data or from `penman_monteith`.
- The planned K_c from LAI and interception from LAI each add a variant, and `penman_monteith` adds an ET₀ model; none changes a consumer.
- A reviewer asks of a new model which of its inputs carry an unstated assumption.
- The water-content couplings' porosity form is the default for pipelines without soil data; `volumetric_water_content__pedotransfer` replaces it with θ = θ_wp + (θ_fc − θ_wp) S / S_fc, the store reaching it through `relative_available_water`, and `generate_config` prefers it whenever pedotransfer is loaded.
  Scaling by S_fc rather than a rooting depth keeps it consistent with a capacity read from a file.
