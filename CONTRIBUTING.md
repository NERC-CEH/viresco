# Contributing

Adding a model, driver or coupling: [Adding a model](docs/contributing/models.md).
Design decisions: [`docs/adr/`](docs/adr/).

<!-- The section below is included in docs/contributing/setup.md: keep its links absolute. -->
<!-- --8<-- [start:setup] -->

viresco is in alpha: breaking changes to the config schema, the Python API and behaviour are made freely, without compatibility shims.

## Where a change belongs

- viresco: models, drivers, couplings, `viresco.testing`, and the docs of the science.
- [catena](https://github.com/NERC-CEH/catena): config parsing, the DAG, contract checks, I/O, caching, blocking, subsetting, the CLI.
- A change useful to a pipeline that is not about carbon probably belongs in catena.

## Development setup

Needs Python 3.12 or later, [uv](https://docs.astral.sh/uv/getting-started/installation/) and [just](https://github.com/casey/just).

```sh
git clone https://github.com/NERC-CEH/viresco.git
cd viresco
uv sync
source .venv/bin/activate
pre-commit install
just docs-notebooks
```

The pre-commit hooks run `uv-lock`, pyright, ruff and desphinx, not the tests.
`just docs-notebooks` runs and exports the notebooks the docs link to, which takes a few minutes and needs the network; `just docs` refuses to build until they exist.

## Common tasks

```sh
just                        # lint, type check, test and build the docs
just test                   # the test suite
just lint                   # ruff, and marimo check on the notebooks
just typecheck              # pyright
just docs                   # render graphs and tables, then build the site into site/
just docs-notebooks         # run and export every notebook with a docs page
just docs-notebooks <path>  # just that notebook
just run-notebook <path>    # run a notebook as a script, against the working tree
just edit-notebook <path>   # open a notebook in marimo, against the working tree
just --list                 # the rest
```

## Documentation

- Markdown, built with [zensical](https://zensical.org/), not Sphinx.
- A model's tables of inputs, outputs and settings come from its signatures and docstrings: change the docstring, not the page.

## Pull requests

- One change per pull request.
- Add tests for new behaviour, and run `just` before opening it.
- Update the documentation the change affects.
- A design decision too large for a commit message goes in `docs/adr/`.

<!-- --8<-- [end:setup] -->
