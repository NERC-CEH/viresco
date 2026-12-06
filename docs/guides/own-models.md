---
title: Bringing your own models
icon: lucide/puzzle
---

# Bringing your own models

<!-- stub: the situation: a model, or a calculation on a model's output, that viresco does not have, and that you want in the same pipeline as viresco's. -->

- Your model is a Python module of plain functions, one per node. Nothing needs registering or subclassing.
- It joins the pipeline by name: a parameter called `soil_moisture` reads SPLASH's `soil_moisture`.
- The example below adds two nodes downstream of SPLASH, and runs on the [quickstart](quickstart.md)'s `inputs.nc`.

## Write the module

`wetness.py`, beside the config:

```python
"""Soil wetness and dry days, from SPLASH's soil moisture."""

from typing import Annotated

from xarray import DataArray
from xarray_annotated import Unit, check_annotations, stamp_output_units

from viresco.temporal import DAILY


@check_annotations
@stamp_output_units(overwrite=True)
def soil_wetness(
    soil_moisture: Annotated[DataArray, Unit("mm"), DAILY],
    max_soil_moisture: Annotated[DataArray, Unit("mm")],
) -> Annotated[DataArray, Unit("1"), DAILY]:
    """Soil moisture as a fraction of the bucket's capacity."""
    return soil_moisture / max_soil_moisture


@check_annotations
@stamp_output_units(overwrite=True)
def dry_day(
    soil_wetness: Annotated[DataArray, Unit("1"), DAILY],
    *,
    dry_threshold: float = 0.3,
) -> Annotated[DataArray, Unit("1"), DAILY]:
    """1 on days the soil is drier than ``dry_threshold``, else 0."""
    return (soil_wetness < dry_threshold).astype(float)
```

| In the function | Becomes |
|---|---|
| Its name | The node it produces |
| A parameter | The node it reads: a loaded input, a viresco model's output, or another of your functions |
| A keyword-only parameter, after `*` | A setting, read from the module's config section |
| `Unit(...)`, `DAILY` | The unit and frequency catena checks on every edge before anything runs |

- Use the names, units and frequencies viresco already uses; the [variable catalogue](../models/variables.md) lists them all.
- `@check_annotations` checks the data against the annotations when the node runs; `@stamp_output_units` labels the result. `overwrite=True` because `soil_moisture / max_soil_moisture` would otherwise carry `mm` along.
- `DAILY`, `WEEKLY` and `MONTHLY` come from `viresco.temporal`; leave them out for a static node.
- Function names starting with `_` are not nodes, so helpers can live in the same module.

## Point the config at it

A section, named as you like, with `_import_path` set to the file:

```toml
[splash]

[wetness]
_import_path = "wetness.py"
dry_threshold = 0.25

[inputs]
path = "inputs.nc"
vars = [
    "elevation",
    "latitude",
    "max_soil_moisture",
    "precipitation",
    "sunshine_fraction",
    "temperature",
]

[outputs]
path = "outputs.nc"
vars = ["soil_moisture", "soil_wetness", "dry_day"]
```

- `_import_path` is relative to the config; a module in an installed package takes its dotted name instead (`"mypackage.wetness"`).
- `catena init -m splash -m wetness.py` writes this section for you, with every setting at its default, and lists the inputs nothing in either module produces.
- Settings from every section share one namespace, and catena refuses two sections setting the same key: name settings specifically (`dry_threshold`, not `threshold`).
- `catena run --dry-run config.toml` checks the joins. Declaring `soil_moisture` in `m`, say, fails there, naming the edge and both units.

## Next steps

- In a package of your own, register the module with an entry point, and a config can name it by its section alone, as it does viresco's: catena's [Register modules from a package](https://nerc-ceh.github.io/catena/extending/register-modules.html).
- catena's [Declaring contracts](https://nerc-ceh.github.io/catena/guides/nodes/contracts.html) covers every facet a node can declare.
- A model you think belongs in viresco: [Adding a model](../contributing/models.md).
