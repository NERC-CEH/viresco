# AGENTS.md

Viresco is in **alpha** with no users outside the core collaboration. Backwards
compatibility is *not* a constraint: prefer the cleanest design and make breaking
changes (config schema, public APIs, behaviour) freely rather than adding
compatibility shims.

## Architecture / what lives where

Viresco is a thin domain package on top of [**catena**](https://github.com/NERC-CEH/catena), which owns the framework:
config parsing, the DAG, contract validation, I/O, caching, blocking, subsetting,
parallel subset I/O, and the CLI (`init`, `run`, `graph`, `subset`).
viresco has no CLI of its own: users run catena's commands, which find
viresco's modules through the `catena.modules` entry points. `viresco.testing`
holds the config and synthetic-data generators, for the test suite and for
developers, not for users.
catena passes inputs to nodes with the dimensions their files have (its ADR
0003): it does not stack a grid, add `latitude`/`longitude`, or check that
gridded inputs share a grid unless a config's `[validation]` asks it to.
The **catena tag pinned in `pyproject.toml`** (`[tool.uv.sources]`) is the source
of truth — read catena at that tag (or the local checkout, if present) rather
than guessing at its API. The recipe notebooks' inline metadata pins the same
tag; `tests/test_recipes.py` checks they agree, so a catena bump updates both.
Both name it with `rev =`, not `tag =`: `dev/notebooks.py` carries a notebook's
source over as a `@<ref>` URL, which uv will not unify with a `tag =` source for
the same package.

## Template

viresco is generated from [python-package-template](https://github.com/jmarshrossney/python-package-template), at the version `.copier-answers.yml` records, and `copier update` merges the template's changes.
The template maintains `template.just`, `dev/notebooks.py`, the workflows and `.pre-commit-config.yaml`: a local edit there conflicts when the template changes the same lines.
viresco's own recipes are in `justfile`, which imports `template.just`.
A recipe there with a template recipe's name replaces it; `pre-docs` and `pre-release` add steps to `docs` and `release` instead.
CI's system dependencies (Graphviz) are in `.github/actions/setup/action.yml`, and CI tests the Pythons named by the classifiers in `pyproject.toml`.

## Gotchas

- All common tasks run via `just` (see `justfile`) — no need to invoke `pytest`/`uv run` directly.
- Pre-commit hooks only run `uv-lock`, `pyright`, `ruff` and `desphinx`, which rewrites reST markup in docstrings and comments as Markdown — not the full test suite.
- A recipe is a directory, `recipes/<name>/`, holding a `config.toml`, any node module it needs, its data (with the notebook giving the xharvest commands that fetched it) or a `make_data.py` that writes it, and the marimo notebook as `demo.py`, as catena's recipes do. A conversion between two models is a coupling in `viresco.couplings`, never a function in the recipe; put any other conversion (of a dataset's variables) in the node module as a real function rather than a `[[node]]` expression, and prefer real data to synthetic. `just docs-notebooks recipes/<name>/demo.py` renders the notebook to the page its script block names in `[tool.marimo-md-export]` (`output`, under `docs/recipes/`), beside its other export options (`overflow`); extra front matter, such as an `icon`, goes in `[tool.marimo-md-export.frontmatter]`, and a cell that raises fails the export unless marked `# @raises`. Only the recipes whose notebook declares an `output`, which must match the Recipes nav in `zensical.toml`, are published, and `just docs-notebooks` with no paths exports exactly those, while `tests/test_recipes.py` dry-runs and runs every recipe's config. The exception is `recipes/quickstart/`, which holds the two quickstart guides rather than a recipe: `demo.py`, the command-line guide, runs `catena init` and the other catena commands in a scratch `my_pipeline/`, and `python.py`, the Python guide, runs the same pipeline from the committed `config.toml` and `inputs.nc` (written by `make_data.py`). `just docs-notebooks` publishes them as `docs/guides/quickstart.md` and `quickstart-python.md`, the paths their script blocks name; `tests/test_quickstart.py` runs both, and fails if the config `demo.py` writes differs from the committed one. The command-line guide tells users to download `inputs.nc` from GitHub at the release tag, and `just release` refuses a version that URL does not name. Notebooks name `ukceh-viresco @ git+https://github.com/NERC-CEH/viresco@v<version>` in their inline `dependencies`, as a reader installs it; `just pin-notebooks` sets that requirement, found by package name, and `just run-notebook`, `just edit-notebook` and the export install the working tree in its place.
- Plain config files under `recipes/` are **not** loaded by any code or tooling — they are user-facing references only, so nothing will catch a mistake in them. Check `recipes/config.toml` by filling its inputs with `viresco.testing.data_gen.generate_synthetic_data`, then `catena run --dry-run`.
- Documentation uses **zensical** (markdown, mkdocstrings-material-like), **not** Sphinx/rst.
  Two rendering traps: `pymdownx.snippets` acts on a `--8<--` line even inside a
  fenced code block (escape it as `;--8<--`, or describe it instead), and inline
  code starting with `::: ` renders without that prefix. List continuations and
  nested blocks need four spaces; three ends the list.
- Synthetic data is table-driven: a variable is one `Var` row (units, long name,
  one generator lambda) in `testing/data_gen/daily.py` or `static.py`. Adding
  a model's inputs means adding rows, not writing generator functions. A variable
  with no row still generates — `fallback.py` infers plausible noise from the
  name, labelled with the unit the consuming node declares — so only add a row
  where the *structure* matters: the model responds to seasonality, or another
  variable derives from it. A coarse section holds a per-period total where the
  declared unit is the daily unit times a day (`mm d-1` summed onto `mm`), else a
  mean. Each entry is a module-level constant with a docstring, so the docs pick
  it up with no extra step.
- Model documentation pages have four sections, in order: Overview (ending
  with the DAG and the generated guide links), Theory (the science, ending with
  the fitted ranges, for a fitted model), Details (the implementation: which
  equations from which source, and where it departs from them) and Reference,
  with a Bibliography holding only `<!-- bibliography -->` before Reference on a
  page that cites anything.
  Reference is the snippet `just catalogue` generates from the signatures,
  contracts and docstrings, and holds no prose; do not restate in prose anything
  its tables say; that includes the inputs each non-default `@config.when`
  variant adds, which it lists from `catena.scaffold.variant_inputs`. Cite with
  pandoc's `[@key]` (zensical-pandoc-citations), against the one bibliography,
  `docs_tools/references.bib`; the build fails on a key missing from it.
  Docstrings are read as source too, so they cite as plain author-year text. Write numpydoc parameters as a bare name with no
  `: type`: griffe renders the docstring type in place of the annotation, which
  empties the Annotations column of the API reference.
- Configurable settings are keyword-only arguments, after a bare `*`, on the
  node that consumes them, with their defaults in the signature. Document them
  under numpydoc `Other Parameters`, not `Parameters`: the generated Reference
  reads its settings table from `Other Parameters` and its inputs table from
  `Parameters`. Settings on a non-model node stay on that node: rothc's per-PFT
  DPM/RPM ratios are on `dpm_rpm_ratio_monthly` and the growing-season gate on
  `sgam.disturbances`. `get_model_config` in `config_gen.py` reads the
  keyword-only defaults off every public function in the module, so a new
  setting is picked up with no change there; the keys still land flat in the one
  `[<model>]` section. Do not group settings into a config node or TypedDict.
  Prefix a setting with the model's name where it would otherwise be generic
  (`acm_canopy_height`, but `dpm_rate`).
- A model with state, or one wrapping an upstream package, is one node; a model
  without state whose science is written here may be several, split where
  variants of the model differ (`models/acm.py`). How a node computes is the
  developer's call, subject to review: a numpy kernel mapped by an
  `apply_ufunc` seam (`models/rothc.py`) or xarray throughout
  (`models/acm.py`). Intermediate nodes carry the model's prefix, return time
  first, and in xarray use `stamp_output_units(overwrite=True)` and
  `xr.ufuncs`. A seam with no core dimension still needs one `[]` per output in
  `output_core_dims`.
- Model DAG graphs are generated, not committed: `just graph <model>` writes
  `docs_tools/_generated/graphs/<model>.html`, drawn with dotdoc so each node a
  registered module defines links to its API reference entry, and `just docs`
  depends on `graph-all` so a docs build always renders them fresh. `graph-all`
  loops over the registered models. `just graph-couplings` writes
  `coupling_graphs.md` for `models/couplings.md`: the path between each ordered pair of
  models that connect, in the config `config_gen` writes for the two; a
  coupling only a non-default setting selects gets that setting from `SETTINGS`
  in `scripts/render_coupling_graphs.py`. Likewise `just catalogue` (`scripts/render_catalogue.py`) writes the
  models overview table, the variable catalogue, the couplings table and API entries, the drivers page, the table of synthetic variables, each model page's Reference section
  (`reference/<model>.md`, ending with each node's API entry, which the DAG links to) and its links to guides (`guides/<model>.md`) into
  `docs_tools/_generated/`, which the pages
  include as snippets; edit the script, not the pages, to change them.
- The `catena.modules` entry points in `pyproject.toml` are the one list of
  model, driver and coupling modules, read through `viresco.registry`; run `uv sync` after
  adding one. `tests/test_registry.py` checks the `__all__` lists, docs pages,
  model pages and nav against it, and `tests/test_model_conformance.py` checks every registered
  module's signatures and docstrings, and runs each model alone on synthetic data
  with contracts enforced, once with the defaults and once for every value a
  `@config.when*` decorator names (`catena.scaffold.variant_inputs`). A variant
  that fails for a reason outside viresco goes in `KNOWN_FAILURES` there, with
  the reason.
- `docs/contributing/models.md` is the contributor-facing checklist: the
  decisions the tests cannot make, and pointers to example code and tests. It
  summarises the conventions here rather than restating them; change it when a
  convention it names changes. Dev setup lives in `CONTRIBUTING.md`, whose
  `setup` snippet section `docs/contributing/setup.md` includes, so links in
  that section must be absolute.
- A model's required tests are the ones that run with nothing written: the
  declared contracts and the run alone on synthetic data, in
  `tests/test_model_conformance.py`. Plausibility of that run (#80) is not
  required yet. Highly recommended, and asked for in review: a seam test,
  subclassing `SeamContract` in `tests/seam.py`, which needs the seam, an
  independent reference (usually a per-cell loop over the upstream package) and
  inputs for a cached node run; and a test reproducing a paper's or another
  implementation's numbers. For a model of stateless nodes the seam is
  `driver_seam`, which runs the module through a catena driver, and where the
  science is written here the reference is a scalar transcription of the
  equations. A new model's tests go in `tests/test_<model>.py`. An input read
  only for its calendar goes in `TIME_ONLY` in
  `tests/test_model_conformance.py`.
- A model is a module, `models/<name>.py`, or a subpackage, `models/<name>/`, as
  the developer prefers, subject to review. A subpackage's `__init__.py` imports its nodes and their output
  `TypedDict`s from the submodules, lists them in `__all__`, and exports
  nothing else. A module's nodes are
  whatever `hamilton.graph_utils.find_functions` returns, which takes in a
  subpackage's submodules; `config_gen` and the tests use it, and must not
  filter on `func.__module__ == module.__name__`. `tests/toy_subpackage/` is the
  test-only example that fails a check which misses submodule nodes.
- A node is placed by what it is, not by who uses it
  (`docs/adr/0003-component-kinds.md`). A **model** (variants that differ by
  scientific hypothesis or fitted data; stateful, stateless or static) is
  `viresco.models.<name>`. A **model-internal node** (the model's own
  definitions or parameters) stays in its model's module, prefixed with the
  model's name where the name is otherwise generic; one at another frequency
  goes in `OFF_FREQUENCY` in `tests/test_module_frequency.py`. A **driver**
  (derives a forcing variable from data, variants differ only by the data
  available, consumes no model output) goes in `viresco.drivers`, one module
  per variable family. A **coupling** (one model's output to another's input)
  goes in `viresco.couplings`, named `<target>__<source>` and selected by
  `@config.when(<target>_from="<source>")` with no default. Never copy a
  conversion into a recipe's `nodes.py`.
- An assumption about a process a model does not represent is a variant, not
  a constant inside the model (`docs/adr/0004-assumptions-are-variants.md`):
  the default variant of a node in the module of the process it stands in for,
  selected by `<quantity>_from` (`crop_coefficient_from = "reference"`, K_c =
  1, a grass surface; `interception_from = "none"`). It is the default with
  `@config.when_not_in(<key>=[...the other values])`, and takes `<key>` itself
  as a keyword-only setting defaulting to its own value, raising on any other,
  so generated configs write the key and a misspelt value is not silently the
  default. A constant variant's setting cannot share the node's name
  (`bucket_constant_field_capacity_fraction` for
  `bucket_field_capacity_fraction`). An assumption inside a state kernel stays
  a setting whose value says it (`bucket_max_runoff_fraction = 0`).
- Every node that is not `pointwise` declares its time behaviour with
  `@time_behaviour("record")` or `@time_behaviour("stateful")` from
  `viresco.temporal`; `tests/test_time_behaviour.py` checks the declarations. A
  stateful node takes a `<model>_spinup_years` setting or an `initial_<state>`
  input.
- A node name has one unit and one frequency across every registered module
  (`tests/test_variables.py`). Structure several models must agree on (soil
  layer thicknesses) is a node they consume, not a setting each declares.
- Every model module sets `DOMAIN` to one of `viresco.registry.DOMAINS`.
- Module settings share one flat namespace: catena merges every section's keys
  into a single Hamilton config, and raises if two sections set the same key. A
  keyword-only default is not a setting until a config sets it, so two nodes may
  share a setting name, and then one value serves both, as
  `par_photons_per_mj` does for `radiation.ppfd__shortwave` and
  `couplings.lue__pmodel`. Set it in one section only; `config_gen` writes it in
  the first section that declares it, and raises if two defaults differ.
- xarray-annotated checks units, it never converts them: an input whose
  `units` attribute differs from the declared one raises, even where pint could
  convert (kelvin for degC, `%` for `1`). Convert at the point data
  enters, with `xarray_annotated.units.convert` or in the fetching notebook, and
  do not loosen a declaration to accept a second unit.
- Models work on whatever non-time dimensions their inputs have: `(y, x)`, a
  `site`, or none. Each takes the time dimension from `sole_time_dim` and lets
  `xarray.apply_ufunc` map over the rest; nothing stacks to one spatial
  dimension, and no dimension name is written into the source.
  `tests/test_dims.py` runs the example pipeline on a grid, on the same data
  stacked to `site`, and with every dimension renamed, and expects the same
  numbers. A kernel that needs a flat axis of cells (SPLASH, to drop masked
  cells) reshapes in numpy inside its block function.
- `latitude` is an ordinary input, read from a file: a variable, as `data_gen`
  writes it, or a coordinate bound with the mapping form of `vars` (`{ latitude
  = "y" }` on a latitude-longitude grid, `{ latitude = "lat" }` for a CF
  projected grid's 2-D coordinate or a station file). `config_gen` also writes
  `crs_equal` and `coords_equal` checks over the gridded input sections.
- Generic behaviour belongs upstream. If a change would be useful to a pipeline
  that is not about carbon, it probably belongs in catena, not here.

## Releasing

Every PR merges to `main`; a release is a tag on it, made by the maintainer only.
Nothing is published to PyPI: users install a tag from GitHub.

1. `uv version --bump rc` (giving e.g. `0.9.0rc1`), or `--bump stable` for a
   full release. Set the `raw/v<version>/` download URL in
   `recipes/quickstart/demo.py` to match, run `just pin-notebooks` and
   `just docs-notebooks`, and commit.
2. `just release` tags, pushes and creates the GitHub release. It refuses if a
   notebook pin or the download URL is stale and, for a full release, if a
   runtime dependency is a pre-release (`ukceh-catena`, while catena has none).
3. After a full release, `uv version --bump minor --bump dev` and commit, so a
   git install of `main` does not report the released version. The pins and
   the download URL keep naming the released tag, which exists.

The docs site deploys only on a stable release (or a manual `workflow_dispatch`),
so it documents the latest release.

## Config schema

The schema is catena's; there is no viresco-specific config code.


## Block size is not numerically free

`[blocking]` and `[subset]` partition one dimension of the inputs (`y` on a grid,
so a block is whole rows), and SPLASH's results
depend slightly on that partition: `estimate_initial_soil_moisture` iterates to a
convergence tolerance evaluated over the whole block, so a different block size
stops at a different iteration. The effect is ~1e-4 relative on `soil_moisture`
and `actual_evapotranspiration`.
Therefore, don't expect bit-identical output when comparing runs with different
`block_size`, different `[subset]` ranges, or blocked against unblocked. Do
expect it for the same partition.
