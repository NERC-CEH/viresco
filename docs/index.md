---
title: Home
icon: lucide/house
---

# Viresco

Composable intermediate-complexity terrestrial ecosystem models of the carbon and water cycles, for [catena][catena] pipelines.

!!! warning "Alpha status"

    `viresco` is an early-stage project under active development. Things will change without warning.

viresco is a library of terrestrial ecosystem models (soil water, photosynthesis, vegetation and soil carbon) written as [catena](https://github.com/NERC-CEH/catena) nodes which operate on and return [xarray](https://docs.xarray.dev/en/stable/) `DataArray`s.

## Installation

- Python 3.12 or later.
- viresco is not on PyPI; install it from GitHub:

    ```sh
    uv add git+https://github.com/NERC-CEH/viresco
    ```

- That installs `main`. Pin a release by appending its tag: `git+https://github.com/NERC-CEH/viresco@v0.8.0`.
- `catena graph` also needs the Graphviz binaries: `sudo apt install graphviz`, or `brew install graphviz`.

## Where to start

- **Running models:** the [Quickstart](guides/quickstart.md).
- **Worked examples:** the [Recipes](recipes/my_first_pipeline.md), as marimo notebooks.
- **What a model does, and what it needs:** [Models](models/index.md).
- **Adding a model:** [Contributing](contributing/models.md).

## In catena's documentation

viresco supplies the models; catena runs them.
The `catena` command, the config file and the file formats are all catena's.

- [Configuration reference][catena-config]: every TOML section and key.
- [CLI][catena-cli]: `init`, `run`, `graph`, `subset`.
- [Bring your own module][catena-module]: writing nodes of your own.
- [Scale up][catena-scale]: caching, blocking and parallel runs.
- [Data formats][catena-formats].

## Built on

- [catena][catena]: the pipeline framework, built on [Hamilton][hamilton] and [xarray][xarray].
- [pyrealm][pyrealm]: SPLASH and the P-model.
- [RothC_Py](https://github.com/NERC-CEH/RothC_Py): our fork of the Rothamsted carbon model.
- [SGAM](https://github.com/SatTerC/sgam): the vegetation carbon model, experimental and removed in 0.10 ([why](models/sgam.md)).

## Roadmap

- 0.10 replaces SGAM with DALEC-style vegetation carbon nodes written in viresco ([#100](https://github.com/NERC-CEH/viresco/issues/100)).
- More of [pyrealm](https://pyrealm.readthedocs.io/)'s models ([#51](https://github.com/NERC-CEH/viresco/issues/51)).
- Soil layers and plant functional types as dimensions ([#66](https://github.com/NERC-CEH/viresco/issues/66)), which multi-layer soil water, soil temperature profiles and vegetation dynamics need.
- A state machine in place of the DAG, so that models can feed back on one another in prognostic runs.

## Acknowledgements

This work was funded by NC-International.

[pyrealm]: https://github.com/ImperialCollegeLondon/pyrealm
[catena]: https://github.com/NERC-CEH/catena
[catena-config]: https://nerc-ceh.github.io/catena/reference/configuration.html
[catena-cli]: https://nerc-ceh.github.io/catena/reference/cli.html
[catena-module]: https://nerc-ceh.github.io/catena/guides/nodes/bring-your-own-module.html
[catena-scale]: https://nerc-ceh.github.io/catena/guides/run/scale-up.html
[catena-formats]: https://nerc-ceh.github.io/catena/reference/data-formats.html
[hamilton]: https://github.com/dagworks-inc/hamilton
[xarray]: https://docs.xarray.dev/
