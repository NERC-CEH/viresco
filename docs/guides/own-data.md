---
title: Running on your own data
icon: lucide/database
---

# Running on your own data

<!-- stub: the situation: you have a dataset and a model in mind, and the dataset's variables are not quite the model's inputs. -->

[My first pipeline](../recipes/my_first_pipeline.md) does all of this for SPLASH at a COSMOS-UK site.

## Start from `catena init`

- `catena init -m <model>` writes a config listing every input the model needs, with placeholder paths.
- The model's page gives each input's unit, frequency and meaning, under Reference.
- Comments at the top of the file name the inputs a non-default setting adds.

## Match the names

A model reads a node by name, so each variable you load must arrive under the name the model expects.

| Your file has | Config |
|---|---|
| The model's name for it | `vars = ["temperature"]` |
| Another name | `vars = { temperature = "t2m" }` |
| `latitude` as a coordinate | `vars = { latitude = "lat" }`, or `{ latitude = "y" }` on a lat-lon grid |

- A labelled section, `[inputs.<label>]`, appends `_<label>` to every name unless it sets `suffix = ""`.
- Daily and static names are bare; weekly and monthly ones end in `_weekly` and `_monthly`.
- The [variable catalogue](../models/variables.md) lists every name, unit and frequency.

## Match the units

- Every variable needs a `units` attribute.
- Units are checked, never converted: kelvin where `degC` is declared fails, though pint could convert it.
- Convert before the data enters the pipeline (e.g. with [`xarray_annotated.units.convert`](https://jmarshrossney.github.io/xarray-annotated)), or in a node of your own (below).
- If the dataset has a different variable altogether (dewpoint rather than VPD, coarse fAPAR composites), a [driver](../models/drivers.md) may derive it.

## Write nodes of your own

For anything a rename can't fix: unit changes, gap filling, a derived variable.

- A node is a function in a `.py` file beside the config: its name is the node it produces, its parameters the nodes it reads.
- Declare units with `Unit` annotations; catena checks them before anything runs.
- Load the file with a section of any name: `_import_path = "nodes.py"`.
- [`recipes/my_first_pipeline/nodes.py`](https://github.com/SatTerC/viresco/blob/main/recipes/my_first_pipeline/nodes.py) is a short example.
- catena's [Bring your own module](https://nerc-ceh.github.io/catena/guides/nodes/bring-your-own-module.html) covers the rest.

## Grids and sites

- A model runs on whatever dimensions its inputs have besides time: a grid, a list of sites, or one point.
- Every cell is computed independently.
- catena does not check that gridded inputs share a grid, and xarray's default join silently drops cells that don't line up. With gridded inputs in more than one section, add:

    ```toml
    [validation]
    checks = [
      { check = "crs_equal", inputs = ["daily", "static"] },
      { check = "coords_equal", inputs = ["daily", "static"], coords = ["y", "x"] },
    ]
    ```

- Name only gridded sections: `crs_equal` fails on a table of sites.

## Check before running

- `catena run --dry-run config.toml` loads the inputs and checks every name, unit and frequency without running a model.
- Read each model page's Details for what it needs beyond that, e.g. SPLASH needs at least a full calendar year with no gaps.
