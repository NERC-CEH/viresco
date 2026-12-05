"""Checks the linked graphs on the model pages and the combining-models guide.

The model pages include `scripts/render_model_graph.py`'s DAGs, and
`guides/combining-models.md` includes `scripts/render_coupling_graphs.py`'s
paths between pairs of models.
"""

import runpy
import shutil
from pathlib import Path

import pytest
from hamilton.graph_utils import find_functions

from viresco.registry import COUPLINGS, MODELS, import_registered

SCRIPT = Path(__file__).parents[1] / "scripts" / "render_model_graph.py"
MODULES = import_registered(MODELS)


@pytest.fixture(scope="module")
def script():
    return runpy.run_path(str(SCRIPT))


@pytest.mark.parametrize("model", MODULES)
def test_every_drawn_function_of_the_model_links_to_its_api_entry(script, model):
    # Only the variants the default config selects are drawn, each as a node
    # named for the function without its `__<variant>` suffix.
    source = script["digraph"](model).source
    module = MODULES[model]
    variants = {}
    for name, _ in find_functions(module):
        variants.setdefault(name.split("__")[0], []).append(name)
    drawn = [node for node in variants if f"\n\t{node} [label=" in source]
    assert drawn
    for node in drawn:
        urls = [f'URL="autoref:{module.__name__}.{name}"' for name in variants[node]]
        assert sum(url in source for url in urls) == 1, node


@pytest.mark.parametrize("model", MODULES)
def test_only_registered_functions_are_linked(script, model):
    identifiers = set(script["identifiers"]().values())
    source = script["digraph"](model).source
    linked = {part.split('"', 1)[0] for part in source.split('URL="autoref:')[1:]}
    assert linked <= identifiers


@pytest.mark.skipif(shutil.which("dot") is None, reason="needs Graphviz's dot")
@pytest.mark.parametrize("model", MODULES)
def test_snippet_is_one_block_with_a_preview_per_link(script, model):
    source = script["digraph"](model).source
    snippet = script["render"](model)
    links = source.count('URL="autoref:')
    assert snippet.count("<autoref ") == links
    assert snippet.count("data-preview") == links
    assert "\n\n" not in snippet.strip()


COUPLING_SCRIPT = SCRIPT.with_name("render_coupling_graphs.py")


@pytest.fixture(scope="module")
def coupling_script():
    with pytest.MonkeyPatch.context() as mp:
        mp.syspath_prepend(str(SCRIPT.parent))
        yield runpy.run_path(str(COUPLING_SCRIPT))


@pytest.fixture(scope="module")
def pairs(coupling_script):
    return {pair: graph.source for pair, graph in coupling_script["pairs"]().items()}


def test_every_coupling_is_drawn_in_some_pair(pairs):
    couplings = import_registered(COUPLINGS)["couplings"]
    drawn = "".join(pairs.values())
    missing = [
        name
        for name, _ in find_functions(couplings)
        if f'URL="autoref:{couplings.__name__}.{name}"' not in drawn
    ]
    assert missing == []


def test_every_pair_given_settings_is_drawn(coupling_script, pairs):
    # A pair in SETTINGS that no longer connects would keep a stale entry.
    assert set(coupling_script["SETTINGS"]) <= set(pairs)


def test_pair_graphs_link_only_registered_functions(script, pairs):
    identifiers = set(script["identifiers"]().values())
    for pair, source in pairs.items():
        linked = {part.split('"', 1)[0] for part in source.split('URL="autoref:')[1:]}
        assert linked <= identifiers, pair


@pytest.mark.skipif(shutil.which("dot") is None, reason="needs Graphviz's dot")
def test_coupling_snippet_has_a_section_and_a_preview_per_link(coupling_script, pairs):
    snippet = coupling_script["render"]()
    links = sum(source.count('URL="autoref:') for source in pairs.values())
    assert snippet.count("<autoref ") == links
    for source, target in pairs:
        assert f"{{ #{source}--{target} }}" in snippet
    for block in snippet.split("### ")[1:]:
        graph = block[block.index('<div class="dotdoc-graph"') :]
        assert "\n\n" not in graph.strip()
