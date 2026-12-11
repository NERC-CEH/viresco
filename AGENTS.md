# AGENTS.md

Read `CONTRIBUTING.md` first.
Viresco is in alpha: make breaking changes freely rather than adding shims.

## Architecture

Viresco is a thin domain package on [catena](https://github.com/NERC-CEH/catena), which owns config, the DAG, contracts, I/O, caching, blocking, subsetting and the CLI.
Viresco has no CLI or config code of its own; catena finds its modules through the `catena.modules` entry points in `pyproject.toml`.
Read catena at the tag pinned in `[tool.uv.sources]` (or the local checkout) rather than guessing at its API.
The pin uses `rev =`, not `tag =`, because uv will not unify a `tag =` source with the `@<ref>` URL `dev/notebooks.py` writes into notebooks.

`template.just`, `dev/notebooks.py`, the workflows and `.pre-commit-config.yaml` come from python-package-template via copier; don't edit them here.
Viresco's own recipes are in `justfile`.

## Tooling

- Run tasks through `just`, prefixed with `uv run` unless the venv is active (some recipes call tools only on its PATH).
- Pre-commit runs linters only, not the tests.
- Docs use zensical, not Sphinx.
  Traps: `pymdownx.snippets` acts on a `--8<--` line even inside a code fence (escape as `;--8<--`); inline code starting with `::: ` loses that prefix; list continuations need four spaces.
- Everything under `docs_tools/_generated/` is rendered by `scripts/` (`just catalogue`, `just graph-all`, `just graph-couplings`); edit the script, not the output.
  A model with no node named after it is anchored on the module's one node that no other node consumes (`_main_node`, `_anchor`); a module with two such nodes needs one named after it, or the scripts extending.

## Models, drivers and couplings

`docs/contributing/models.md` and `docs/adr/` set out the conventions, and the tests enforce most of them.
Traps they do not make obvious:

- Model-to-model conversions are couplings in `viresco.couplings` (`<target>__<source>`, selected by `@config.when(<target>_from="<source>")`), never functions in a recipe.
- Settings from every config section land in one flat Hamilton namespace, and catena raises if two sections set the same key.
  A setting shared by two nodes is set in one section only.
- xarray-annotated checks units but never converts them.
  Convert where data enters; never loosen a declaration to accept a second unit.
- Docstrings cite as plain author-year text; docs pages cite as `[@key]`.
- Nodes are found with `hamilton.graph_utils.find_functions`, which includes a subpackage's submodules; never filter on `func.__module__`.
- No dimension name appears in the source.
  `latitude` is an ordinary input read from a file, never a coordinate looked up in code.

## Recipes

- A recipe is `recipes/<name>/`, laid out as catena's recipes are; see an existing one.
  `recipes/quickstart/` holds the two quickstart guides instead.
- `recipes/*/data/` is gitignored; a recipe that commits its data needs `!recipes/<name>/data/` and `!recipes/<name>/data/<file>` exceptions in `.gitignore`.
- Plain config files directly under `recipes/` are checked by nothing.
  Check `recipes/config.toml` by filling its inputs with `viresco.testing.data_gen.generate_synthetic_data` and running `catena run --dry-run`.

## Block size is not numerically free

SPLASH's `estimate_initial_soil_moisture` converges over a whole block, so results differ by ~1e-4 relative between different `block_size` or `[subset]` partitions.
Expect bit-identical output only for the same partition.
