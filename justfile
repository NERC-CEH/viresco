# This project's recipes. `copier update` never writes this file; the recipes it
# maintains are in `template.just`, imported below. A recipe here with the name
# of one there replaces it, and then no longer receives template changes.
#
# To add a step without replacing a recipe, redefine its hook:
#   pre-docs: generate     runs `generate` before `docs` builds
#   pre-release: check     runs `check` before `release` tags

import 'template.just'

# Replaces the template's, which given no paths fails on the recipes that have no
# page (full_pipeline, pft_parameters): given none, this exports only the notebooks
# that declare one.
[doc('Export notebooks into the docs, or all with a page if none given')]
[group('docs')]
[arg('paths', pattern='\S+\.py')]
[script]
docs-notebooks *paths:
  (( $# )) || set -- $(git grep -l '^# output = "docs/' -- 'recipes/*.py')
  uv run --quiet --script dev/notebooks.py export "$@"

# Renders the generated docs snippets, which are not committed: rendering takes
# well under a second, so a committed copy would only go stale silently.
[private]
pre-docs: graph-all graph-couplings catalogue
  #!/usr/bin/env bash
  set -euo pipefail
  # `docs` does not export notebooks, which takes minutes, but every link to a
  # missing export would break.
  for md in $(sed -n 's/^# output = "\(.*\)"$/\1/p' $(git ls-files 'recipes/*.py')); do
    [[ -f $md ]] || { echo "error: $md is missing; run \`just docs-notebooks\` first" >&2; exit 1; }
  done

# The command-line quickstart downloads its inputs from GitHub at the release tag.
[private]
pre-release:
  #!/usr/bin/env bash
  set -euo pipefail
  v=$(uv version --short)
  grep -q "raw/v$v/recipes/quickstart/inputs.nc" recipes/quickstart/demo.py \
    || { echo "recipes/quickstart/demo.py does not download inputs.nc from v$v" >&2; exit 1; }

# Only after reviewing *why* pyrealm's output changed. If a unit convention
# moved, correct the annotation rather than the recorded numbers.
[doc('Re-record the pyrealm unit anchor in tests/data/pyrealm_golden.json')]
[group('maintain')]
regen-pyrealm-golden:
  uv run python scripts/regen_pyrealm_golden.py

# Each node links to its API reference entry. Needs Graphviz.
[doc("Render a model's DAG to the snippet its docs page includes")]
[group('docs')]
graph model:
  uv run python scripts/render_model_graph.py {{model}} docs_tools/_generated/graphs/{{model}}.html

# Render the DAG of every registered model
[group('docs')]
graph-all:
  @for m in $(uv run python -c 'from viresco.registry import MODELS, registered; print(*registered(MODELS))'); do just graph "$m"; done

# Needs Graphviz.
[doc('Render the path between each pair of connected models')]
[group('docs')]
graph-couplings:
  uv run python scripts/render_coupling_graphs.py docs_tools/_generated/coupling_graphs.md

# The models table, variable catalogue, couplings table, and each model page's
# Reference section and guide links.
[doc('Render the generated docs tables into docs_tools/_generated/')]
[group('docs')]
catalogue:
  uv run python scripts/render_catalogue.py docs_tools/_generated
