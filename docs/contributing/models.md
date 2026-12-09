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

    The tests treat models and drivers alike; the kind decides where the module is documented.
    A model has a page of its own, with Theory and Details; a driver is a section of the generated drivers page.
    With only one method so far, ask what a second would disagree about: a method whose science is worth a page (Penman–Monteith) is a model, a conversion between representations of the same data (VPD from dewpoint) is a driver.

- **Where does the science live?** Wrap a maintained package where one exists (pyrealm, RothC_Py, sgam); otherwise write it here from published equations. Check the licence: viresco is MIT, and unlicensed code cannot be ported.

## Write it

- **One node or several:** a stateful model, or one wrapping a package, is one node. A stateless model written here is several, split where variants differ.
- **Frequency:** a model module runs at one frequency, or is static ([ADR 0001](../adr/0001-node-names-and-module-frequency.md)).
- **Names:** parameters and outputs are node names, shared with every other module. Reuse an existing name only for the same quantity in the same unit, copied exactly from the [variable catalogue](../models/variables.md).
- **Alternatives:** a model that computes a quantity another model already produces (Hargreaves beside Penman–Monteith, the bucket beside SPLASH) is a module of its own producing the same name. Nothing is declared: catena loads only one, and `tests/test_alternatives.py` and the models table find the pair by the shared name.
- **Shared helpers:** code that several models need but that is not a node (FAO-56's extraterrestrial radiation) goes in a private `_<name>.py` in the same package. It needs no entry point, and its functions never become nodes.
- **Units** on every data input and output; checked, never converted.
    A private helper taking or returning a DataArray declares units too, with `@check_annotations` and `@stamp_output_units`.
- **Coefficients:** name every number that is not a unit conversion, and give the equation it comes from (`emissivity_offset, emissivity_slope = 0.34, 0.14` under a comment citing FAO-56 equation 39).
    A coefficient one function uses is a local there; one several use is a documented module constant, or lives in the shared helper module.
    Write a published, rounded coefficient as what it rounds where that is known (0.408 as 1 / 2.45), and list the change as a departure.
- **Symbols:** where the numerics allow, write the expression in the paper's symbols (`R_n`, `e_a`, `Delta`), so it can be read against the equation.
- **Settings** are keyword-only, after `*`, with defaults in the signature, documented under `Other Parameters`. They share one namespace across sections, so name them specifically (`dpm_rate`, `acm_canopy_height`).
- **Assumptions are variants** ([ADR 0004](../adr/0004-assumptions-are-variants.md)). Where a model assumes a value for a process it does not model (a grass surface, no interception), make the assumption a node: the default variant, selected by `<quantity>_from`, in the module of the process it stands in for. The default node takes its key as a keyword-only setting defaulting to its own value, and raises on any other. An assumption inside a stateful model's kernel stays a setting whose value says it (`bucket_max_runoff_fraction = 0`, no surface runoff).
    Where the quantity may also come from a file, the value `"data"` of the same key turns the default node off, so the name is read as an input (`wind_speed_from = "data"`).
- **A setting is one value for the whole domain.** A parameter that varies in space (foliar nitrogen) is better a static input.
- **Time behaviour:** declare `@time_behaviour("record")` or `("stateful")`; a stateful node takes `<model>_spinup_years` or an `initial_<state>` input.
- **Dimensions:** never write a dimension name in the source; take time from `sole_time_dim` and let `apply_ufunc` or xarray broadcast the rest. The calendar is that dimension's coordinate (`da[time].dt.dayofyear`), or `viresco.temporal.time_index` for a `pandas.DatetimeIndex`.
- **Array maths:** use `xr.ufuncs` (`xr.ufuncs.exp`) and DataArray methods (`.clip`), not `np.exp` or `np.clip`, on annotated arrays; pyright types the numpy versions as returning arrays, not DataArrays.
- **Inputs outside the method's range** (polar night, T<sub>min</sub> > T<sub>max</sub>, a negative flux): clip or return NaN, and list each as a departure under the page's Details.
- **Docstrings:** a parameter's description says what the input is, its unit and any range; caveats and advice go under `Notes`, other nodes or modules under `See Also`, and the cited works under `References`, in plain author-year text.
- **D401:** ruff's D401 rejects some noun-phrase first lines (`A constant wind speed …`, `Reference evapotranspiration …`); start with the quantity instead (`Constant wind speed …`).

## Register it

A coupling is a function in `src/viresco/couplings.py`, which is registered already: skip to step 3.

1. Add the module to `[project.entry-points."catena.modules"]` in `pyproject.toml`; run `uv sync`.
    The module's name is its config section, so it must be unique across models, drivers and couplings.
2. Add it to `__all__` in `src/viresco/models/__init__.py` or `src/viresco/drivers/__init__.py`.
    A model also sets `DOMAIN` to one of `viresco.registry.DOMAINS`.
3. Run `just test`; failures name what is missing.

To rename a module, change the file, its entry point, `__all__`, its page and that page's three `--8<--` includes, the nav, and every config section that names it (`recipes/`, `tests/`); `just test` fails on each one missed.

## Test it

Cutting a corner is fine: say so in the pull request and open an issue.

**Required, and run with nothing written:**

| Test | Checks |
| --- | --- |
| `test_model_conformance.py` | Units, docstrings, settings; the model alone on synthetic data, on a grid, on sites, with renamed dimensions, and once per `@config.when` variant |
| `test_module_frequency.py` | One frequency per module |
| `test_dims.py` | No dimension names in the source; the example pipeline gives the same numbers on a grid, on sites and with renamed dimensions |
| `test_time_behaviour.py` | A node that is not pointwise declares it, and a stateful one says how its state starts |
| `test_registry.py` | Entry points, `__all__`, docs pages, nav |
| `test_variables.py` | One unit and frequency per name |

- Synthetic data comes from `viresco.testing.data_gen`. Add a `Var` row to `daily.py` or `static.py` only where structure matters (seasonality, derived variables, ordering such as Tmax > Tmin). See [Synthetic data](synthetic-data.md).

**Recommended, and asked for in review:**

- A seam test: subclass `SeamContract` from `tests/seam.py` in `tests/test_<model>.py`. Examples: `tests/test_rothc_seam.py`, and `driver_seam` in `tests/test_acm.py` for stateless nodes.
- A test reproducing published or upstream numbers: `tests/test_pyrealm_units.py`, `tests/test_acm.py`, `tests/test_penman_monteith.py` (FAO-56's worked examples).
    Where the source has none, test an independent hand calculation, anchored on any published intermediate value, and say in the test's docstring that it is one.

## Document it

A driver or coupling has no page of its own: its docstrings fill the generated drivers and couplings pages, so skip to step 3.

1. `docs/models/<name>.md`, copied from `acm.md`: Overview, Theory, Details, Bibliography, Reference.
    Rename its three `--8<--` includes from `acm` to your module, and delete its `<!-- stub -->` comment.

    | Section | Holds |
    | --- | --- |
    | Overview | What it does, where the code comes from; then the generated DAG and guide links |
    | Theory | The science, ending with fitted ranges for a fitted model |
    | Details | Which equations from which source; where viresco departs from them |
    | Bibliography | `<!-- bibliography -->`, where the cited works are listed; only on a page that cites |
    | Reference | Generated from the code: settings, inputs, outputs, and each node's API entry; no prose |

    - Cite as `[@key]` (pandoc syntax), adding the entry, with its DOI where one exists, to `docs_tools/references.bib`.
    - Don't restate the Reference tables: units and meanings belong in docstrings.
    - Link the new page from the pages of its alternatives and of the models that consume its outputs.

2. The page in the `zensical.toml` nav, under its `DOMAIN`'s section.
3. `just docs` to build, after `just docs-notebooks` once; everything else (Reference tables, API entries, graphs, drivers and couplings pages) is generated.
    A warning from `docs/recipes/` is a stale notebook export: rerun `just docs-notebooks <path>`.

A recipe in `recipes/<name>/` is welcome but not required.

[proposal]: https://github.com/NERC-CEH/viresco/issues/new?template=model-proposal.yml
