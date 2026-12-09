---
title: Adding a model
icon: lucide/hammer
---

# Adding a model

<!-- stub: who this page is for, and the deal: the tests enforce the conventions, this page covers the decisions they can't. -->

- Read alongside a real model: `src/viresco/models/rothc.py` (one node around an upstream package) or `src/viresco/models/acm.py` (stateless nodes written here, in xarray).
- `AGENTS.md` lists the traps the tests do not make obvious.

## Before you start

Open a [model proposal][proposal], or answer its questions on an existing issue, so these are settled while cheap to change:

- **In scope?** Terrestrial carbon, water and energy processes of intermediate complexity, daily or coarser.
- **Fits a driven pipeline?** ([ADR 0002](../adr/0002-driven-pipelines.md))
    - State lives inside one node, and never crosses a node boundary.
    - Feedbacks between models are closed with observations (observed LAI, not modelled).
    - A model that must exchange state with another every step does not fit.
- **Model, driver or coupling?** ([ADR 0003](../adr/0003-component-kinds.md))

    | Kind | Variants differ by | Goes in |
    | --- | --- | --- |
    | Model | Hypothesis, or the data it was fitted to | `viresco.models.<name>` |
    | Model-internal node | — (the model's own definitions) | The model's module, prefixed with its name if the name is generic |
    | Driver | Only the data it starts from | `viresco.drivers.<variable family>` |
    | Coupling | — (one model's output to another's input) | `viresco.couplings`, as `<target>__<source>` |

- **Where does the science live?** Wrap a maintained package where one exists (pyrealm, RothC_Py, sgam); otherwise write it here from published equations. Check the licence: viresco is MIT, and unlicensed code cannot be ported.

## Write it

- **One node or several:** a stateful model, or one wrapping a package, is one node. A stateless model written here is several, split where variants differ.
- **Frequency:** a model module runs at one frequency, or is static ([ADR 0001](../adr/0001-node-names-and-module-frequency.md)).
- **Names:** parameters and outputs are node names, shared with every other module. Reuse an existing name only for the same quantity in the same unit; check the [variable catalogue](../models/variables.md).
- **Units** on every data input and output; checked, never converted.
- **Settings** are keyword-only, after `*`, with defaults in the signature, documented under `Other Parameters`. They share one namespace across sections, so name them specifically (`dpm_rate`, `acm_canopy_height`).
- **Assumptions are variants** ([ADR 0004](../adr/0004-assumptions-are-variants.md)). Where a model assumes a value for a process it does not model (a grass surface, no interception), make the assumption a node: the default variant, selected by `<quantity>_from`, in the module of the process it stands in for. The default node takes its key as a keyword-only setting defaulting to its own value, and raises on any other. An assumption inside a stateful model's kernel stays a setting whose value says it (`bucket_max_runoff_fraction = 0`, no surface runoff).
- **A setting is one value for the whole domain.** A parameter that varies in space (foliar nitrogen) is better a static input.
- **Time behaviour:** declare `@time_behaviour("record")` or `("stateful")`; a stateful node takes `<model>_spinup_years` or an `initial_<state>` input.
- **Dimensions:** never write a dimension name in the source; take time from `sole_time_dim` and let `apply_ufunc` or xarray broadcast the rest.

## Register it

1. Add the module to `[project.entry-points."catena.modules"]` in `pyproject.toml`; run `uv sync`.
2. Add it to `__all__` in `src/viresco/models/__init__.py`; set `DOMAIN` to one of `viresco.registry.DOMAINS`.
3. Run `just test`; failures name what is missing.

## Test it

Cutting a corner is fine: say so in the pull request and open an issue.

**Required, and run with nothing written:**

| Test | Checks |
| --- | --- |
| `test_model_conformance.py` | Units, docstrings, settings; the model alone on synthetic data, on a grid, on sites, with renamed dimensions, and once per `@config.when` variant |
| `test_module_frequency.py` | One frequency per module |
| `test_dims.py` | No dimension names in the source |
| `test_registry.py` | Entry points, `__all__`, docs pages, nav |
| `test_variables.py` | One unit and frequency per name |

- Synthetic data comes from `viresco.testing.data_gen`. Add a `Var` row to `daily.py` or `static.py` only where structure matters (seasonality, derived variables, ordering such as Tmax > Tmin). See [Synthetic data](synthetic-data.md).
- The conformance run checks the model runs, not that its output is plausible: look at it once.

**Recommended, and asked for in review:**

- A seam test: subclass `SeamContract` from `tests/seam.py` in `tests/test_<model>.py`. Examples: `tests/test_rothc_seam.py`, and `driver_seam` in `tests/test_acm.py` for stateless nodes.
- A test reproducing published or upstream numbers: `tests/test_pyrealm_units.py`, `tests/test_acm.py`.

## Document it

1. `docs/models/<name>.md`, copied from `acm.md`: Overview, Theory, Details, Reference.

    | Section | Holds |
    | --- | --- |
    | Overview | What it does, where the code comes from; then the generated DAG and guide links |
    | Theory | The science, ending with fitted ranges for a fitted model |
    | Details | Which equations from which source; where viresco departs from them |
    | Bibliography | `<!-- bibliography -->`, where the cited works are listed; only on a page that cites |
    | Reference | Generated from the code: settings, inputs, outputs, and each node's API entry; no prose |

    - Cite as `[@key]` (pandoc syntax), adding the entry, with its DOI, to `docs_tools/references.bib`.
    - Don't restate the Reference tables: units and meanings belong in docstrings.

2. The page in the `zensical.toml` nav, under its `DOMAIN`'s section.
3. `just docs` to build; everything else (Reference tables, API entries, graphs, drivers and couplings pages) is generated.

A recipe in `recipes/<name>/` is welcome but not required.

## What a reviewer looks for

- State stays inside its node.
- Science upstream or in its own module, cited inline; assumptions in Theory, departures in Details.
- An assumed value for a process the model does not represent is a default variant, not a constant inside the model.
- Units declared everywhere.
- Upstream or published values reproduced, or the pull request says why not.
- Fitted ranges stated for a fitted model.
- Each corner cut has an issue.
- `just` passes.

[proposal]: https://github.com/NERC-CEH/viresco/issues/new?template=model-proposal.yml
